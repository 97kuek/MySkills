"""Collect explicitly future-facing feedback and review tested skill patches."""

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import time
from contextlib import closing


DIRECTIVE = re.compile(r"(?:^|[。！？]\s*)(?:次から|次回から|今後は|今後も|これからは)[はも、,\s]*(.+)")
QUESTION = re.compile(r"[?？]|どうすれ|どうしたら|どう思|必要かな|できますか")
APPROVAL = re.compile(r"MySkills\s+提案\s*([0-9a-f]{16})\s*を承認(?:します|しました)?[。.]?")
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-|gh[pousr]_)[A-Za-z0-9_-]{16,}"
    r"|\b(?:api[_ -]?key|token|password|secret|authorization)\s*[:=]\s*\S+",
    re.IGNORECASE,
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY, scope TEXT NOT NULL, text TEXT NOT NULL, count INTEGER NOT NULL,
    event TEXT NOT NULL, modified INTEGER NOT NULL, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS proposal (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, path TEXT NOT NULL,
    base TEXT NOT NULL, text TEXT NOT NULL, feedback TEXT NOT NULL, cases TEXT NOT NULL,
    test TEXT, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS regression (
    skill TEXT NOT NULL, content TEXT NOT NULL, PRIMARY KEY(skill, content)
);
CREATE TABLE IF NOT EXISTS approval (proposal TEXT PRIMARY KEY);
"""


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def compare(repo, relative, proposed_text, cases):
    from evaluate import compare as run_comparison
    return run_comparison(repo, relative, proposed_text, cases)


def future_instruction(prompt):
    fenced = False
    for line in prompt.splitlines():
        clean = line.strip()
        if clean.startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced or clean.startswith((">", "「", "『")):
            continue
        match = DIRECTIVE.search(clean)
        if not match:
            continue
        text = re.split(r"(?<=。)|(?<=[!?！？])", match.group(1), maxsplit=1)[0].strip()
        if 3 <= len(text) <= 320 and not QUESTION.search(text) and not SECRET.search(text):
            return text
    return None


def source_scope(source, event, profile):
    transcript = str(event.get("transcript_path") or "")
    cwd = Path(str(event.get("cwd") or "/")).resolve()
    work_profile = os.environ.get("MYSKILLS_FEEDBACK_WORK_PROFILE")
    if source == "claude" and work_profile and (
        Path(profile).name == work_profile or work_profile in Path(transcript).parts
    ):
        return "work"
    work_root = os.environ.get("MYSKILLS_FEEDBACK_WORK_ROOT")
    if work_root and cwd.is_relative_to(Path(work_root).expanduser().resolve()):
        return "work"
    return "codex" if source == "codex" else "personal"


class Store:
    def __init__(self, state_dir, repo):
        self.state_dir = Path(state_dir)
        self.repo = Path(repo).resolve()

    def connect(self):
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        db_path = self.state_dir / "feedback.sqlite3"
        fd = os.open(db_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        db = sqlite3.connect(db_path, timeout=2)
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        return closing(db)

    def remember(self, db, scope, text, event=""):
        key = digest(f"{scope}\0{text}")[:16]
        db.execute(
            """INSERT INTO feedback VALUES(?,?,?,1,?,?,'pending')
            ON CONFLICT(id) DO UPDATE SET count=count+1, event=excluded.event, modified=excluded.modified
            WHERE excluded.event='' OR excluded.event<>feedback.event""",
            (key, scope, text, event, int(time.time())),
        )
        return key

    def capture(self, source, event, profile):
        if event.get("hook_event_name") != "UserPromptSubmit" or not isinstance(event.get("prompt"), str):
            return None
        approval = APPROVAL.fullmatch(event["prompt"].strip())
        if approval:
            with self.connect() as db, db:
                row = db.execute("SELECT status,test FROM proposal WHERE id=?", (approval[1],)).fetchone()
                if row and row["status"] == "pending" and row["test"] and json.loads(row["test"]).get("passed") is True:
                    db.execute("INSERT OR IGNORE INTO approval VALUES (?)", (approval[1],))
                    return approval[1]
            return None
        directive = future_instruction(event["prompt"])
        if not directive:
            return None
        turn = event.get("turn_id") or event.get("prompt_id")
        event_id = digest(f"{source}:{event.get('session_id')}:{turn}") if turn else ""
        with self.connect() as db, db:
            return self.remember(db, source_scope(source, event, profile), directive, event_id)

    def inbox(self):
        with self.connect() as db:
            feedback = db.execute(
                "SELECT id, scope, text, count AS occurrences FROM feedback WHERE status='pending' AND scope<>'work' ORDER BY modified,id"
            )
            work_ids = [row[0] for row in db.execute("SELECT id FROM feedback WHERE status='pending' AND scope='work'")]
            proposals = db.execute(
                "SELECT id, kind, title, path, test IS NOT NULL AS tested FROM proposal WHERE status='pending' ORDER BY rowid"
            )
            return {"feedback": list(map(dict, feedback)), "work_pending": len(work_ids),
                    "work_ids": work_ids, "proposals": list(map(dict, proposals))}

    def promote(self, work_id, summary):
        if not 3 <= len(summary) <= 320 or SECRET.search(summary):
            raise ValueError("共有できる短い一般化済みの文を指定してください。")
        with self.connect() as db, db:
            row = db.execute("SELECT id FROM feedback WHERE id=? AND scope='work' AND status='pending'", (work_id,)).fetchone()
            if row is None:
                raise ValueError("指定された仕事用の未処理IDはありません。")
            key = self.remember(db, "shared", summary)
            db.execute("UPDATE feedback SET status='promoted', text='' WHERE id=?", (work_id,))
            return key

    def skill_path(self, relative):
        if not isinstance(relative, str) or not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*/(?:SKILL\.md|references/[A-Za-z0-9_.-]+\.md)", relative
        ):
            raise ValueError("対象は既存スキルの SKILL.md または references の Markdown です。")
        path = self.repo / relative
        if path.resolve() != path or not path.is_file() or not (self.repo / relative.split("/")[0] / "SKILL.md").is_file():
            raise ValueError("対象ファイルを MySkills 内で確認できません。")
        return path

    def cases(self, value):
        if not isinstance(value, list) or not value:
            raise ValueError("架空の入力と期待する挙動を指定してください。")
        cleaned = []
        for case in value:
            if (not isinstance(case, dict) or not isinstance(case.get("prompt"), str)
                    or not 3 <= len(case["prompt"]) <= 3000 or SECRET.search(case["prompt"])
                    or type(case.get("expect_skill")) is not bool):
                raise ValueError("テストには架空の prompt と真偽値 expect_skill が必要です。")
            result = {"prompt": case["prompt"], "expect_skill": case["expect_skill"]}
            for name in ("contains", "omits"):
                terms = case.get(name, [])
                if not isinstance(terms, list) or any(not isinstance(x, str) or not x or SECRET.search(x) for x in terms):
                    raise ValueError("contains と omits には確認する語句を指定してください。")
                if terms:
                    result[name] = terms
            cleaned.append(result)
        if {case["expect_skill"] for case in cleaned} != {False, True}:
            raise ValueError("呼び出すケースと呼び出さないケースを用意してください。")
        return cleaned

    def propose(self, kind, data):
        title = data.get("title")
        text = data.get("text")
        relative = data.get("path")
        feedback = data.get("feedback_ids", [])
        path = self.skill_path(relative)
        before = path.read_text(encoding="utf-8")
        if (not isinstance(title, str) or not title.strip() or len(title) > 120 or SECRET.search(title)
                or not isinstance(text, str) or not text.strip() or text == before or SECRET.search(text)):
            raise ValueError("秘密情報を含まない見出しと、変更後の本文を指定してください。")
        if path.name == "SKILL.md":
            front = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
            if not front or not re.search(r"(?m)^name:\s*" + re.escape(path.parent.name) + r"\s*$", front[1]) or not re.search(r"(?m)^description: .+", front[1]):
                raise ValueError("SKILL.md の名前と説明欄を確認してください。")
        if kind == "monthly" and len(text) > len(before):
            raise ValueError("月次の棚卸しでは既存の指示を削るか統合する候補を指定してください。")
        if not isinstance(feedback, list) or any(not isinstance(key, str) for key in feedback):
            raise ValueError("feedback_ids は改善候補IDのリストです。")
        if kind == "weekly" and not feedback:
            raise ValueError("週次の変更には、根拠となる改善候補IDが必要です。")
        cases = self.cases(data.get("cases"))
        base = digest(before)
        key = digest(json_text([relative, base, text, cases]))[:16]
        with self.connect() as db, db:
            for candidate_id in set(feedback):
                row = db.execute("SELECT scope,status FROM feedback WHERE id=?", (candidate_id,)).fetchone()
                if not row or row["scope"] == "work" or row["status"] != "pending":
                    raise ValueError("週次で参照できる未処理の改善候補IDを指定してください。")
            db.execute("INSERT OR IGNORE INTO proposal VALUES (?,?,?,?,?,?,?,?,NULL,'pending')",
                       (key, kind, title, relative, base, text, json_text(sorted(set(feedback))), json_text(cases)))
        return key

    def find(self, db, key):
        row = db.execute("SELECT * FROM proposal WHERE id=?", (key,)).fetchone()
        if row is None:
            raise ValueError("指定された提案IDはありません。")
        return row

    def inspect(self, key):
        with self.connect() as db:
            row = self.find(db, key)
        result = {field: row[field] for field in ("id", "kind", "title", "path", "status")}
        if row["status"] != "pending":
            return result
        before = self.skill_path(row["path"]).read_text(encoding="utf-8")
        stale = digest(before) != row["base"]
        result["stale"] = stale
        result["diff"] = "" if stale else "\n".join(difflib.unified_diff(
            before.splitlines(), row["text"].splitlines(), "a/" + row["path"], "b/" + row["path"], lineterm=""
        ))
        result["feedback_ids"] = json.loads(row["feedback"])
        result["cases"] = json.loads(row["cases"])
        result["test"] = json.loads(row["test"]) if row["test"] else None
        result["approval_text"] = f"MySkills 提案 {key} を承認"
        return result

    def regressions(self, skill):
        with self.connect() as db:
            return [json.loads(record[0]) for record in db.execute(
                "SELECT content FROM regression WHERE skill=? ORDER BY rowid", (skill,)
            )]

    def test(self, key):
        with self.connect() as db:
            row = self.find(db, key)
        if row["status"] != "pending" or digest(self.skill_path(row["path"]).read_text(encoding="utf-8")) != row["base"]:
            raise ValueError("元のファイルが変わっています。最新の内容から候補を作り直してください。")
        cases = {
            json_text(case): case for case in
            json.loads(row["cases"]) + self.regressions(row["path"].split("/")[0])
        }
        result = compare(self.repo, row["path"], row["text"], list(cases.values()))
        with self.connect() as db, db:
            db.execute("UPDATE proposal SET test=? WHERE id=? AND status='pending'", (json_text(result), key))
            db.execute("DELETE FROM approval WHERE proposal=?", (key,))
        return result

    def finalize(self, db, row, status):
        for key in json.loads(row["feedback"]):
            db.execute("UPDATE feedback SET status=?, text='' WHERE id=? AND status='pending'", (status, key))
        db.execute(
            "UPDATE proposal SET status=?, text='', cases='[]', feedback='[]', test=NULL WHERE id=?",
            (status, row["id"]),
        )
        db.execute("DELETE FROM approval WHERE proposal=?", (row["id"],))

    def apply(self, key, approval):
        if key != approval:
            raise ValueError("人が承認した差分と一致する提案IDが必要です。")
        with self.connect() as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = self.find(db, key)
            if row["status"] == "applied":
                return row["path"]
            if row["status"] != "pending" or not row["test"] or json.loads(row["test"]).get("passed") is not True:
                raise ValueError("反映には未処理で検証を通過した提案が必要です。")
            if db.execute("SELECT proposal FROM approval WHERE proposal=?", (key,)).fetchone() is None:
                raise ValueError("入力フックに、対象IDの明示的な承認が記録されていません。")
            path = self.skill_path(row["path"])
            current = path.read_text(encoding="utf-8")
            if current != row["text"]:
                if digest(current) != row["base"]:
                    raise ValueError("承認対象の元ファイルが変わっています。")
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
                    temporary.write(row["text"].encode("utf-8"))
                    staged = Path(temporary.name)
                try:
                    staged.chmod(stat.S_IMODE(path.stat().st_mode))
                    os.replace(staged, path)
                finally:
                    staged.unlink(missing_ok=True)
            for case in json.loads(row["cases"]):
                db.execute("INSERT OR IGNORE INTO regression VALUES (?,?)", (row["path"].split("/")[0], json_text(case)))
            self.finalize(db, row, "applied")
            return row["path"]

    def reject(self, key, approval):
        if key != approval:
            raise ValueError("却下を確認した提案IDが必要です。")
        with self.connect() as db, db:
            row = self.find(db, key)
            if row["status"] != "pending":
                raise ValueError("未処理の提案のみ却下できます。")
            self.finalize(db, row, "rejected")


def main():
    parser = argparse.ArgumentParser(description="MySkills の改善候補。採用はこのチャットで承認された提案IDに限る。")
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture", help="入力フックから明示的な改善要望を拾う")
    capture.add_argument("source", choices=("claude", "codex"))
    commands.add_parser("inbox", help="未処理の候補と仕事用の件数")
    propose = commands.add_parser("propose", help="候補の JSON を標準入力から受け取る")
    propose.add_argument("kind", choices=("weekly", "monthly"))
    for name in ("show", "test", "apply", "reject", "promote"):
        action = commands.add_parser(name)
        action.add_argument("id")
        if name in {"apply", "reject"}:
            action.add_argument("--user-confirmed", required=True)
        if name == "promote":
            action.add_argument("--summary", required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    store = Store(repo / ".myskills-feedback", repo)
    try:
        if args.command == "capture":
            if os.environ.get("MYSKILLS_FEEDBACK_INTERNAL") == "1":
                return 0
            text = sys.stdin.read(65537)
            if len(text) <= 65536:
                event = json.loads(text)
                if isinstance(event, dict):
                    store.capture(args.source, event, os.environ.get("CLAUDE_CONFIG_DIR", ""))
            return 0
        if args.command == "inbox":
            result = store.inbox()
        elif args.command == "propose":
            result = {"id": store.propose(args.kind, json.load(sys.stdin))}
        elif args.command == "show":
            result = store.inspect(args.id)
        elif args.command == "test":
            result = store.test(args.id)
        elif args.command == "apply":
            result = {"applied": store.apply(args.id, args.user_confirmed)}
        elif args.command == "reject":
            store.reject(args.id, args.user_confirmed)
            result = {"rejected": args.id}
        else:
            result = {"id": store.promote(args.id, args.summary)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, sqlite3.Error) as error:
        if args.command == "capture":
            return 0
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

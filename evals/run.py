"""Measure how much a skill changes answers, by rubric grading over repeated samples.

Example:
    python3 evals/run.py --engine codex --out evals/results \
        --conditions none,修正前=HEAD,修正後=WORKTREE

A condition is `none` (no skill), `WORKTREE` (files on disk), a folder that holds skill
folders, or a git ref, optionally prefixed with a display name (`name=condition`). Every condition answers every case
`--samples` times, and each answer is graded alone against the case's rubric, so the
grader never sees which condition wrote it.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "skills"
CASES = Path(__file__).with_name("cases.json")
TIMEOUT = 900

GRADE_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"met": {"type": "boolean"}, "evidence": {"type": "string"}},
                "required": ["met", "evidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["items"],
    "additionalProperties": False,
}

GRADE_PROMPT = """あなたは回答の採点者です。依頼に対する回答を読み、評価項目ごとに満たしているかを判定してください。

- 回答に書かれている内容だけで判断する。言い回しが違っても、同じ内容があれば満たしているとする。
- 回答の長さ、丁寧さ、見た目の整い方は判定に使わない。
- evidence には、判定の根拠になった回答の箇所を短く引用する。該当がなければ「なし」と書く。
- items は評価項目と同じ順番、同じ数で返す。

## 依頼
{prompt}

## 評価項目
{rubric}

## 回答
{answer}
"""

# Both conditions get the same framing, so the only difference is the skill.
TASK_PREAMBLE = "これはチャットでの相談です。作業フォルダは空なので、依頼文の情報だけで答えてください。\n\n"

SKILL_PREAMBLE = """以下はスキル「{name}」の SKILL.md です。ユーザーの依頼はこのスキルの対象なので、スキルの指示に従って回答してください。
SKILL.md が参照するファイルは {root} にあります。必要なときだけ読んでください。

<file path="{name}/SKILL.md">
{body}
</file>
"""


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                          check=True).stdout


def parse_condition(text: str) -> tuple[str, str]:
    """Return (display name, condition) from `name=condition` or a bare condition."""
    if "=" in text:
        name, condition = text.split("=", 1)
        return name, condition
    return {"none": "スキルなし", "WORKTREE": "スキルあり"}.get(text, text), text


@lru_cache
def label(condition: str) -> str:
    """Directory name for a condition's answers."""
    if condition == "none":
        return "none"
    if condition == "WORKTREE":
        return "skill"
    if Path(condition).is_dir():
        return Path(condition).name
    return git("rev-parse", "--short", condition).strip()


def write_skill(skill: str, condition: str, dest: Path) -> Path:
    """Copy a skill as it is in `condition` into dest and return its folder."""
    root = dest / skill
    if condition == "WORKTREE" or Path(condition).is_dir():
        shutil.copytree((SKILLS if condition == "WORKTREE" else Path(condition)) / skill, root)
        return root
    # Skills moved from the repository root into skills/; older commits keep them at the root.
    for prefix in ("skills/", ""):
        paths = git("ls-tree", "-r", "--name-only", condition, prefix + skill).split()
        if paths:
            break
    for path in paths:
        target = dest / path.removeprefix(prefix)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(git("show", f"{condition}:{path}"), encoding="utf-8")
    return root


def skill_preamble(skill: str, root: Path) -> str:
    return SKILL_PREAMBLE.format(name=skill, root=root,
                                 body=(root / "SKILL.md").read_text(encoding="utf-8").strip())


def model_name(engine: str, model: str | None) -> str:
    """Name the model and, for Codex, the reasoning effort from its config, for the report."""
    if engine == "codex":
        import tomllib
        config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
        settings = tomllib.loads(config.read_text(encoding="utf-8")) if config.is_file() else {}
        model = model or settings.get("model")
        effort = settings.get("model_reasoning_effort")
        if model:
            return model + (f", {effort}" if effort else "")
    return model or "既定"


def claude(prompt: str, model: str | None, schema: dict | None, read_dir: Path | None) -> str:
    command = [shutil.which("claude") or "claude", "--print", "--output-format", "json",
               "--tools", "Read" if read_dir else "", "--disable-slash-commands",
               "--no-session-persistence", "--setting-sources", "project",
               "--settings", '{"disableAllHooks":true,"autoMemoryEnabled":false}',
               "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}']
    if read_dir:
        command += ["--add-dir", str(read_dir), "--allowedTools", "Read"]
    if model:
        command += ["--model", model]
    if schema:
        command += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="skill-benchmark-") as cwd:
        result = subprocess.run(command, cwd=cwd, input=prompt, capture_output=True, text=True,
                                timeout=TIMEOUT, check=False)
    response = json.loads(result.stdout) if result.stdout.strip().startswith("{") else {}
    if result.returncode or response.get("is_error"):
        raise RuntimeError(response.get("result") or result.stderr.strip())
    if schema and response.get("structured_output"):
        return json.dumps(response["structured_output"])
    return response["result"]


def codex_skill_table() -> str:
    """A Codex `skills.config` override that keeps the user's entries and disables this repo's skills."""
    import tomllib
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    config = codex_home / "config.toml"
    entries = {}
    if config.is_file():
        for record in tomllib.loads(config.read_text(encoding="utf-8")).get("skills", {}).get("config", []):
            if isinstance(record.get("path"), str):
                entries[record["path"]] = bool(record.get("enabled", True))
    for skill in sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        for root in (SKILLS, Path.home() / ".agents/skills", codex_home / "skills"):
            path = root / skill / "SKILL.md"
            if path.is_file():
                entries[str(path)] = False
                entries[str(path.resolve())] = False
    records = (f"{{path={json.dumps(path, ensure_ascii=False)},enabled={str(on).lower()}}}"
               for path, on in sorted(entries.items()))
    return "skills.config=[" + ",".join(records) + "]"


def codex_mcp_table(name: str | None) -> str:
    """A Codex `mcp_servers` override with only the named server from the user's config, or none."""
    if not name:
        return "mcp_servers={}"
    import tomllib
    config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    server = tomllib.loads(config.read_text(encoding="utf-8")).get("mcp_servers", {}).get(name)
    if not server:
        raise RuntimeError(f"MCP server {name} is not registered in {config}; run its setup first")
    def toml(value):
        if isinstance(value, dict):
            return "{" + ",".join(f"{json.dumps(k)}={toml(v)}" for k, v in value.items()) + "}"
        if isinstance(value, list):
            return "[" + ",".join(toml(v) for v in value) + "]"
        return str(value).lower() if isinstance(value, bool) else json.dumps(value)
    return f"mcp_servers={{{json.dumps(name)}={toml(server)}}}"


def codex(prompt: str, model: str | None, schema: dict | None, read_dir: Path | None,
          mcp: str | None = None, trace: Path | None = None) -> str:
    # Switch off this repo's skills so no condition can load them on its own.
    # The read-only sandbox still lets the model read the skill copy in read_dir.
    # Only a skill's own MCP server (a case's "mcp") is turned on, and only with the skill.
    disabled = codex_skill_table()
    with tempfile.TemporaryDirectory(prefix="skill-benchmark-") as tmp:
        cwd = Path(tmp) / "work"
        cwd.mkdir()
        last = Path(tmp) / "last.txt"
        command = [shutil.which("codex") or "codex", "exec", "--ephemeral", "--sandbox", "read-only",
                   "--skip-git-repo-check", "--disable", "hooks", "--disable", "plugins",
                   "--disable", "apps", "-c", codex_mcp_table(mcp), "-c", 'web_search="disabled"',
                   "-c", 'approval_policy="never"', "-c", disabled, "-o", str(last), "--json"]
        if model:
            command += ["-m", model]
        if schema:
            (Path(tmp) / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
            command += ["--output-schema", str(Path(tmp) / "schema.json")]
        result = subprocess.run(command + ["-"], cwd=cwd, input=prompt, capture_output=True,
                                text=True, timeout=TIMEOUT, check=False)
        if result.returncode or not last.is_file():
            raise RuntimeError(result.stderr.strip()[-2000:])
        if trace:  # every event of the run, to see which tools the answer used
            trace.parent.mkdir(parents=True, exist_ok=True)
            trace.write_text(result.stdout, encoding="utf-8")
        return last.read_text(encoding="utf-8")


def ask(args, prompt: str, model: str | None, schema: dict | None = None,
        read_dir: Path | None = None, engine: str | None = None, mcp: str | None = None,
        trace: Path | None = None) -> str:
    engine = engine or args.engine
    if engine == "claude":
        if mcp:
            raise RuntimeError("Cases with an MCP server can only be answered with --engine codex")
        return claude(prompt, model, schema, read_dir)
    return codex(prompt, model, schema, read_dir, mcp, trace)


def grades_dir(args) -> Path:
    """Keep each grader's marks apart, so another grader can be compared on the same answers."""
    return args.out / ("grades" if args.judge_engine == args.engine else f"grades-{args.judge_engine}")


def answer(case: dict, condition: str, sample: int, args) -> str:
    path = args.out / "answers" / label(condition) / f"{case['id']}-{sample}.md"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="skill-copy-") as tmp:
        prompt = TASK_PREAMBLE + case["prompt"]
        read_dir = None
        mcp = None
        if condition != "none":
            mcp = case.get("mcp")
            root = write_skill(case["skill"], condition, Path(tmp))
            prompt = skill_preamble(case["skill"], root) + "\n---\n\n" + prompt
            read_dir = Path(tmp)
        text = ask(args, prompt, args.model, read_dir=read_dir, mcp=mcp, trace=path.with_suffix(".jsonl"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def grade(case: dict, condition: str, sample: int, args) -> list[bool]:
    path = grades_dir(args) / label(condition) / f"{case['id']}-{sample}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))["met"]
    rubric = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(case["rubric"]))
    text = answer(case, condition, sample, args)
    verdict = json.loads(ask(args, GRADE_PROMPT.format(prompt=case["prompt"], rubric=rubric,
                                                       answer=text),
                             args.judge_model, schema=GRADE_SCHEMA, engine=args.judge_engine))
    if len(verdict["items"]) != len(case["rubric"]):
        raise ValueError(f"{case['id']}: grader returned {len(verdict['items'])} items")
    met = [item["met"] for item in verdict["items"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"met": met, "items": verdict["items"]}, ensure_ascii=False,
                               indent=2), encoding="utf-8")
    return met


def rate(results: list[dict], cond: str, sample: int | None = None) -> float:
    marks = [m for r in results for s, met in enumerate(r["met"][cond])
             if sample is None or s == sample for m in met]
    return sum(marks) / len(marks) * 100


def report(results: list[dict], cases: list[dict], conditions: list[tuple[str, str]],
           args) -> str:
    by_id = {case["id"]: case for case in cases}
    names = [name for name, _ in conditions]
    labels = [label(cond) for _, cond in conditions]
    lines = [f"# スキルの効果：{' / '.join(names)}", "",
             f"- 実行：{args.engine} CLI、回答モデル：`{model_name(args.engine, args.model)}`、"
             f"採点：{args.judge_engine} CLI、`{model_name(args.judge_engine, args.judge_model)}`",
             f"- 各条件で、1つの依頼に {args.samples} 回ずつ回答を作り、それぞれ1回採点した。",
             "- 採点者は回答を1つずつ読み、どの条件の回答かは知らない。",
             "- スキルありの条件では SKILL.md を渡し、参照ファイルは必要なときに読めるようにした。",
             "", "## スキル別", "",
             "数字は評価項目の達成率。括弧内は回ごとの最小〜最大。", "",
             "| スキル | " + " | ".join(names) + " | 回答の長さ（文字、平均） |",
             "|---|" + "---|" * len(names) + "---|"]
    for skill in sorted({r["skill"] for r in results}):
        rows = [r for r in results if r["skill"] == skill]
        cells = []
        for lab in labels:
            per = [rate(rows, lab, s) for s in range(args.samples)]
            cells.append(f"{rate(rows, lab):.0f}%（{min(per):.0f}〜{max(per):.0f}）")
        lengths = " → ".join(f"{sum(sum(r['length'][lab]) for r in rows) // (len(rows) * args.samples):,}"
                             for lab in labels)
        lines.append(f"| {skill} | " + " | ".join(cells) + f" | {lengths} |")
    totals = [f"**{rate(results, lab):.0f}%**" for lab in labels]
    lines.append("| **全体** | " + " | ".join(totals) + " | |")
    held = {case["id"] for case in cases if case.get("holdout")}
    if held:
        # Cases marked holdout were written after the skills were tuned and are never used to tune
        # them, so their total is the fairer estimate.
        for name, rows in (("調整に使った依頼", [r for r in results if r["id"] not in held]),
                           ("調整に使っていない依頼", [r for r in results if r["id"] in held])):
            if rows:
                lines.append(f"| {name} | " + " | ".join(f"{rate(rows, lab):.0f}%" for lab in labels) + " | |")
    lines += ["", "## 依頼別", "",
              f"数字は {args.samples} 回の回答のうち、その項目を満たした回数（採点ごとの平均）。", ""]
    for r in results:
        case = by_id[r["id"]]
        source = "（新しい依頼）" if case.get("new") else ""
        lines += [f"### {r['id']}{source}", "",
                  f"> {case['prompt'].replace(chr(10), chr(10) + '> ')}", "",
                  "| 評価項目 | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        for i, text in enumerate(case["rubric"]):
            counts = [sum(met[i] for met in r["met"][lab]) for lab in labels]
            lines.append(f"| {text} | " + " | ".join(f"{c:g}" for c in counts) + " |")
        links = "、".join(f"[{name} {s + 1}](answers/{lab}/{r['id']}-{s + 1}.md)"
                         for name, lab in zip(names, labels) for s in range(args.samples))
        lines += ["", f"回答の全文：{links}", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conditions", default="none,WORKTREE")
    parser.add_argument("--skills", help="カンマ区切り。省略するとすべて")
    parser.add_argument("--samples", type=int, default=3, help="1つの依頼に回答を作る回数")
    parser.add_argument("--out", type=Path, default=REPO / "evals" / "results")
    parser.add_argument("--engine", choices=["claude", "codex"], default="codex")
    parser.add_argument("--model", help="回答に使うモデル。省略すると各CLIの既定")
    parser.add_argument("--judge-model", help="採点に使うモデル。省略すると各CLIの既定")
    parser.add_argument("--judge-engine", choices=["claude", "codex"],
                        help="採点に使うCLI。省略すると --engine と同じ")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.judge_engine = args.judge_engine or args.engine

    conditions = [parse_condition(text) for text in args.conditions.split(",")]
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.skills:
        cases = [case for case in cases if case["skill"] in args.skills.split(",")]
    jobs = [(case, cond, s) for case in cases for _, cond in conditions
            for s in range(1, args.samples + 1)]
    with ThreadPoolExecutor(args.jobs) as pool:
        # Answers first, so no grader waits on an answer another thread is writing.
        list(pool.map(lambda job: answer(*job, args), jobs))
        grades = list(pool.map(lambda job: grade(*job, args), jobs))
    met = {(case["id"], label(cond), s): g for (case, cond, s), g in zip(jobs, grades)}
    results = []
    for case in cases:
        labs = [label(cond) for _, cond in conditions]
        results.append({
            "id": case["id"], "skill": case["skill"],
            "met": {lab: [met[(case["id"], lab, s)] for s in range(1, args.samples + 1)]
                    for lab in labs},
            "length": {lab: [len(answer(case, cond, s, args)) for s in range(1, args.samples + 1)]
                       for lab, (_, cond) in zip(labs, conditions)},
        })
    name = "" if args.judge_engine == args.engine else f"-{args.judge_engine}"
    (args.out / f"results{name}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
    (args.out / f"report{name}.md").write_text(report(results, cases, conditions, args),
                                              encoding="utf-8")
    print(args.out / f"report{name}.md")


if __name__ == "__main__":
    main()

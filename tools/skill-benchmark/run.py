"""Compare answers with and without a skill, judged blind by another model.

Example:
    python3 tools/skill-benchmark/run.py --conditions none,WORKTREE --out benchmarks
    python3 tools/skill-benchmark/run.py --conditions HEAD,WORKTREE --out /tmp/rewrite-check

A condition is `none` (no skill), `WORKTREE` (files on disk) or a git ref.
The first condition is the baseline and the second is the candidate.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name("cases.json")
TIMEOUT = 600

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"A": {"type": "boolean"}, "B": {"type": "boolean"}},
                "required": ["A", "B"],
                "additionalProperties": False,
            },
        },
        "preferred": {"type": "string", "enum": ["A", "B", "tie"]},
        "reason": {"type": "string"},
    },
    "required": ["items", "preferred", "reason"],
    "additionalProperties": False,
}

JUDGE_PROMPT = """あなたは回答の評価者です。依頼に対する2つの回答AとBを読み、評価項目ごとに満たしているかを判定してください。

- 項目を満たしているかは、回答に書かれている内容だけで判断する。言い回しが違っても、同じ内容があれば満たしているとする。
- 回答の長さや見た目の整い方では判断しない。
- preferred は、依頼者にとってどちらが役に立つかで選ぶ。差がほとんどなければ tie にする。
- reason は日本語で2文以内。
- items は評価項目と同じ順番、同じ数で返す。

## 依頼
{prompt}

## 評価項目
{rubric}

## 回答A
{a}

## 回答B
{b}
"""

SKILL_PREAMBLE = (
    "以下はスキル「{name}」の内容です。ユーザーの依頼はこのスキルの対象なので、"
    "スキルの指示に従って回答してください。参照ファイルの内容も含めています。\n\n"
)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                          check=True).stdout


def skill_text(skill: str, condition: str) -> str | None:
    if condition == "none":
        return None
    if condition == "WORKTREE":
        files = [p.relative_to(REPO).as_posix() for p in sorted((REPO / skill).rglob("*.md"))]
        read = lambda path: (REPO / path).read_text(encoding="utf-8")
    else:
        files = [p for p in git("ls-tree", "-r", "--name-only", condition, skill).split()
                 if p.endswith(".md")]
        read = lambda path: git("show", f"{condition}:{path}")
    files.sort(key=lambda path: (not path.endswith("SKILL.md"), path))
    body = "".join(f'<file path="{path}">\n{read(path)}\n</file>\n\n' for path in files)
    return SKILL_PREAMBLE.format(name=skill) + body


def label(condition: str) -> str:
    """Directory name for a condition's answers."""
    if condition == "none":
        return "none"
    if condition == "WORKTREE":
        return "skill"
    return git("rev-parse", "--short", condition).strip()


def default_model(engine: str) -> str:
    """Name the model a CLI uses when --model is omitted, for the report."""
    if engine == "codex":
        import tomllib
        config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
        if config.is_file():
            settings = tomllib.loads(config.read_text(encoding="utf-8"))
            if settings.get("model"):
                effort = settings.get("model_reasoning_effort")
                return settings["model"] + (f", {effort}" if effort else "")
    return "既定"


def display(name: str) -> str:
    return {"none": "スキルなし", "skill": "スキルあり"}.get(name, f"旧版 {name}")


def claude(prompt: str, model: str | None, system: str | None, schema: dict | None) -> str:
    command = [shutil.which("claude") or "claude", "--print", "--output-format", "json",
               "--tools", "", "--disable-slash-commands",
               "--no-session-persistence", "--setting-sources", "project",
               "--settings", '{"disableAllHooks":true,"autoMemoryEnabled":false}',
               "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}']
    if model:
        command += ["--model", model]
    if system:
        command += ["--append-system-prompt", system]
    if schema:
        command += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="skill-benchmark-") as cwd:
        result = subprocess.run(command, cwd=cwd, input=prompt, capture_output=True, text=True,
                                timeout=TIMEOUT, check=False)
    response = json.loads(result.stdout) if result.stdout.strip().startswith("{") else {}
    if result.returncode or response.get("is_error"):
        raise RuntimeError(response.get("result") or result.stderr.strip())
    if schema:
        return json.dumps(response.get("structured_output")) if response.get("structured_output") else response["result"]
    return response["result"]


def codex(prompt: str, model: str | None, system: str | None, schema: dict | None) -> str:
    # Reuse the feedback tool's table that switches off this repo's skills for Codex,
    # so the "none" condition cannot load them on its own.
    sys.path.insert(0, str(REPO / "tools/skill-feedback"))
    from evaluate import _skill_paths, _table_for_codex
    disabled = _table_for_codex(_skill_paths(REPO), dict(os.environ))
    with tempfile.TemporaryDirectory(prefix="skill-benchmark-") as cwd:
        last = Path(cwd) / "last.txt"
        command = [shutil.which("codex") or "codex", "exec", "--ephemeral", "--sandbox", "read-only",
                   "--skip-git-repo-check", "--disable", "hooks", "--disable", "plugins",
                   "--disable", "apps", "-c", "mcp_servers={}", "-c", 'web_search="disabled"',
                   "-c", 'approval_policy="never"', "-c", disabled, "-o", str(last)]
        if model:
            command += ["-m", model]
        if schema:
            (Path(cwd) / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
            command += ["--output-schema", str(Path(cwd) / "schema.json")]
        text = f"{system}\n\n---\n\n{prompt}" if system else prompt
        result = subprocess.run(command + ["-"], cwd=cwd, input=text, capture_output=True,
                                text=True, timeout=TIMEOUT, check=False)
        if result.returncode or not last.is_file():
            raise RuntimeError(result.stderr.strip()[-2000:])
        return last.read_text(encoding="utf-8")


def ask(args, prompt: str, model: str | None, system: str | None = None,
        schema: dict | None = None) -> str:
    return (claude if args.engine == "claude" else codex)(prompt, model, system, schema)


def answer(case: dict, condition: str, out: Path, args) -> str:
    path = out / "answers" / label(condition) / f"{case['id']}.md"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    text = ask(args, case["prompt"], args.model, skill_text(case["skill"], condition))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def judge(case: dict, a: str, b: str, args) -> dict:
    rubric = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(case["rubric"]))
    verdict = json.loads(ask(args, JUDGE_PROMPT.format(prompt=case["prompt"], rubric=rubric,
                                                       a=a, b=b),
                             args.judge_model, schema=JUDGE_SCHEMA))
    if len(verdict["items"]) != len(case["rubric"]):
        raise ValueError(f"{case['id']}: judge returned {len(verdict['items'])} items")
    return verdict


def evaluate(case: dict, baseline: str, candidate: str, out: Path, args) -> dict:
    base = answer(case, baseline, out, args)
    cand = answer(case, candidate, out, args)
    # Judge twice with the order swapped to cancel position bias.
    first = judge(case, base, cand, args)
    second = judge(case, cand, base, args)
    items = [{"baseline": (f["A"] + s["B"]) / 2, "candidate": (f["B"] + s["A"]) / 2}
             for f, s in zip(first["items"], second["items"])]
    votes = {"A": "baseline", "B": "candidate", "tie": "tie"}, {"A": "candidate", "B": "baseline", "tie": "tie"}
    picks = votes[0][first["preferred"]], votes[1][second["preferred"]]
    winner = picks[0] if picks[0] == picks[1] else "tie"
    return {"id": case["id"], "skill": case["skill"], "items": items, "winner": winner,
            "reasons": [first["reason"], second["reason"]],
            "length": {"baseline": len(base), "candidate": len(cand)}}


def report(results: list[dict], cases: list[dict], base_dir: str, cand_dir: str, args) -> str:
    by_id = {case["id"]: case for case in cases}
    baseline, candidate = display(base_dir), display(cand_dir)
    lines = [f"# スキル比較：{baseline} → {candidate}", "",
             f"- 実行：{args.engine} CLI、回答モデル：`{args.model or default_model(args.engine)}`、"
             f"評価モデル：`{args.judge_model or default_model(args.engine)}`",
             "- 評価は回答の順番を入れ替えて2回行い、項目の達成率は2回の平均。",
             "- 「勝ち」は2回とも同じ側を選んだ場合だけ数え、判定が割れたら引き分けにする。", "",
             "## スキル別", "",
             f"| スキル | 評価項目の達成率（{baseline} → {candidate}） | 勝ち / 引き分け / 負け | 回答の長さ（文字） |",
             "|---|---|---|---|"]
    skills = sorted({r["skill"] for r in results})
    for skill in skills:
        rows = [r for r in results if r["skill"] == skill]
        items = [item for r in rows for item in r["items"]]
        rate = lambda side: sum(i[side] for i in items) / len(items) * 100
        count = lambda value: sum(r["winner"] == value for r in rows)
        length = lambda side: sum(r["length"][side] for r in rows) // len(rows)
        lines.append(f"| {skill} | {rate('baseline'):.0f}% → **{rate('candidate'):.0f}%** | "
                     f"{count('candidate')} / {count('tie')} / {count('baseline')} | "
                     f"{length('baseline'):,} → {length('candidate'):,} |")
    lines += ["", "## ケース別", ""]
    for r in results:
        case = by_id[r["id"]]
        lines += [f"### {r['id']}", "", f"> {case['prompt'].replace(chr(10), chr(10) + '> ')}", "",
                  f"| 評価項目 | {baseline} | {candidate} |", "|---|---|---|"]
        mark = lambda v: {1.0: "○", 0.5: "△", 0.0: "×"}[v]
        for text, item in zip(case["rubric"], r["items"]):
            lines.append(f"| {text} | {mark(item['baseline'])} | {mark(item['candidate'])} |")
        winner = {"candidate": candidate, "baseline": baseline, "tie": "引き分け"}[r["winner"]]
        lines += ["", f"評価者の判定：**{winner}**。{r['reasons'][0]}", "",
                  f"回答の全文：[{baseline}](answers/{base_dir}/{r['id']}.md)、"
                  f"[{candidate}](answers/{cand_dir}/{r['id']}.md)", ""]
    lines += ["○は2回とも満たす、△は1回だけ満たす、×は満たさないと判定された項目。", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conditions", default="none,WORKTREE")
    parser.add_argument("--skills", help="カンマ区切り。省略するとすべて")
    parser.add_argument("--out", type=Path, default=REPO / "benchmarks")
    parser.add_argument("--engine", choices=["claude", "codex"], default="claude")
    parser.add_argument("--model", help="回答に使うモデル。省略すると各CLIの既定")
    parser.add_argument("--judge-model", help="評価に使うモデル。省略すると各CLIの既定")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()

    baseline, candidate = args.conditions.split(",")
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.skills:
        cases = [case for case in cases if case["skill"] in args.skills.split(",")]
    args.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        # Generate every answer first so the judges never wait on a shared file.
        list(pool.map(lambda job: answer(job[0], job[1], args.out, args),
                      [(case, cond) for case in cases for cond in (baseline, candidate)]))
        results = list(pool.map(lambda case: evaluate(case, baseline, candidate, args.out, args),
                                cases))
    (args.out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    (args.out / "report.md").write_text(
        report(results, cases, label(baseline), label(candidate), args), encoding="utf-8")
    print(args.out / "report.md")


if __name__ == "__main__":
    main()

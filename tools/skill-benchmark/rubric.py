"""Write rubrics for benchmark cases without showing the grader-writer any skill.

Example:
    python3 tools/skill-benchmark/rubric.py --engine codex          # cases with no rubric
    python3 tools/skill-benchmark/rubric.py --engine codex --all    # rewrite every rubric

The model sees only the request, so the rubric cannot lean toward what a skill says.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from types import SimpleNamespace

from run import CASES, ask

RUBRIC_SCHEMA = {
    "type": "object",
    "properties": {"rubric": {"type": "array", "items": {"type": "string"}}},
    "required": ["rubric"],
    "additionalProperties": False,
}

RUBRIC_PROMPT = """あなたは、次の依頼の分野で経験を積んだ専門家です。この依頼への回答を採点するための評価項目を、ちょうど5つ書いてください。

- 専門家なら押さえるが、一般的な回答では見落とされやすい点を優先する。
- 多くの回答が当然満たす条件（結論を書いている、丁寧である、など）は入れない。
- 1項目に求める条件は1つだけにする。「AとBの両方」のように2つを同時に求めない。
- 回答の文面だけで、満たしているかを判定できる書き方にする。
- 依頼の範囲内のことだけを求める。
- 例外で満たせなくなる書き方（「すべての」「各ページの」など）にしない。
- 特定の言い回しや書式（表を使う、など）は求めない。
- 日本語で、「〜している」で終わる一文にする。

## 依頼
{prompt}
"""


def write(case: dict, args) -> list[str]:
    result = json.loads(ask(args, RUBRIC_PROMPT.format(prompt=case["prompt"]), args.model,
                            schema=RUBRIC_SCHEMA))
    if len(result["rubric"]) != 5:
        raise ValueError(f"{case['id']}: got {len(result['rubric'])} items")
    return result["rubric"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=["claude", "codex"], default="claude")
    parser.add_argument("--model")
    parser.add_argument("--all", action="store_true", help="既存の評価項目も書き直す")
    args = parser.parse_args()
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    todo = [case for case in cases if args.all or not case.get("rubric")]
    ctx = SimpleNamespace(engine=args.engine, model=args.model)
    with ThreadPoolExecutor(6) as pool:
        for case, rubric in zip(todo, pool.map(lambda case: write(case, ctx), todo)):
            case["rubric"] = rubric
    CASES.write_text(json.dumps(cases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(todo)} cases updated")


if __name__ == "__main__":
    main()

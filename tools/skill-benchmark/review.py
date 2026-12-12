"""Let a person compare answers with and without a skill, blind, in the browser.

Example:
    python3 tools/skill-benchmark/review.py serve      # open http://localhost:8765
    python3 tools/skill-benchmark/review.py analyze    # compare the person with the AI grader

`serve` picks pairs once and keeps them in benchmarks/review/pairs.json, so a restart
shows the same pairs. Answers are saved to benchmarks/review/responses.json as they change.
"""

from __future__ import annotations

import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import random
import re

from run import CASES, REPO

BENCH = REPO / "benchmarks"
REVIEW = BENCH / "review"
PAIRS = REVIEW / "pairs.json"
RESPONSES = REVIEW / "responses.json"


def pick_pairs(per_skill: int, rubric_pairs: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    pairs = []
    for skill in sorted({case["skill"] for case in cases}):
        for case in rng.sample([c for c in cases if c["skill"] == skill], per_skill):
            sample = rng.randint(1, 3)
            skill_is_a = rng.random() < 0.5
            pairs.append({"id": case["id"], "sample": sample,
                          "A": "skill" if skill_is_a else "none",
                          "B": "none" if skill_is_a else "skill"})
    rng.shuffle(pairs)
    for i, pair in enumerate(pairs):
        pair["rubric"] = i < rubric_pairs
    return pairs


# --- A small Markdown renderer, enough for the answers in this benchmark ---

def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def markdown(text: str) -> str:
    out, para, lists = [], [], []
    lines = text.splitlines()

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close_lists(depth: int = 0):
        while len(lists) > depth:
            out.append(f"</{lists.pop()}>")

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush(); close_lists()
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i]); i += 1
            out.append(f"<pre>{html.escape(chr(10).join(block))}</pre>")
        elif line.lstrip().startswith("|"):
            flush(); close_lists()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head, *body = rows or [[]]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                                 for row in body) + "</table>")
            continue
        elif m := re.match(r"(#{1,6})\s+(.*)", line):
            flush(); close_lists()
            level = min(len(m.group(1)) + 2, 6)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif m := re.match(r"(\s*)([-*]|\d+\.)\s+(.*)", line):
            flush()
            depth = len(m.group(1)) // 2 + 1
            kind = "ol" if m.group(2)[0].isdigit() else "ul"
            close_lists(depth)
            while len(lists) < depth:
                out.append(f"<{kind}>"); lists.append(kind)
            out.append(f"<li>{inline(m.group(3))}</li>")
        elif not line.strip():
            flush(); close_lists()
        else:
            if lists:
                out[-1] = out[-1][:-5] + " " + inline(line.strip()) + "</li>"
            else:
                para.append(line.strip())
        i += 1
    flush(); close_lists()
    return "\n".join(out)


PAGE = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>回答の見比べ</title>
<style>
:root {{ --ink:#1d2329; --muted:#5d6a75; --line:#d9dee3; --bg:#f6f7f8; --accent:#1f5f8b; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:15px/1.75 "Hiragino Sans","Noto Sans JP",sans-serif; color:var(--ink); background:var(--bg); }}
header {{ position:sticky; top:0; background:#fff; border-bottom:1px solid var(--line); padding:12px 24px; display:flex; gap:16px; align-items:center; z-index:2; }}
header h1 {{ font-size:16px; margin:0; }}
#progress {{ color:var(--muted); font-size:14px; }}
#saved {{ margin-left:auto; color:var(--muted); font-size:13px; }}
main {{ max-width:1280px; margin:0 auto; padding:24px; }}
.intro {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px 20px; margin-bottom:24px; }}
.pair {{ background:#fff; border:1px solid var(--line); border-radius:8px; margin-bottom:32px; }}
.pair > h2 {{ font-size:15px; margin:0; padding:12px 20px; border-bottom:1px solid var(--line); }}
.prompt {{ padding:12px 20px; background:#fafbfc; border-bottom:1px solid var(--line); white-space:pre-wrap; }}
.answers {{ display:grid; grid-template-columns:1fr 1fr; }}
.answer {{ padding:16px 20px; min-width:0; }}
.answer + .answer {{ border-left:1px solid var(--line); }}
.answer h3 {{ margin:0 0 8px; font-size:14px; color:var(--accent); }}
.answer .len {{ color:var(--muted); font-weight:normal; }}
.answer table {{ border-collapse:collapse; margin:8px 0; font-size:14px; }}
.answer th, .answer td {{ border:1px solid var(--line); padding:4px 8px; vertical-align:top; }}
.answer code {{ background:#eef1f4; padding:0 4px; border-radius:3px; }}
.answer pre {{ background:#eef1f4; padding:8px; overflow:auto; }}
.answer h3 ~ h3, .answer h4, .answer h5, .answer h6 {{ font-size:15px; margin:12px 0 4px; color:var(--ink); }}
.questions {{ border-top:1px solid var(--line); padding:16px 20px; display:grid; gap:12px; }}
.q {{ display:flex; gap:16px; flex-wrap:wrap; align-items:center; }}
.q > span {{ min-width:220px; font-weight:600; }}
label {{ cursor:pointer; }}
.rubric {{ border-top:1px dashed var(--line); padding:16px 20px; }}
.rubric table {{ border-collapse:collapse; width:100%; font-size:14px; }}
.rubric th, .rubric td {{ border-bottom:1px solid var(--line); padding:6px 8px; text-align:left; }}
.rubric td.c {{ text-align:center; width:64px; }}
textarea {{ width:100%; min-height:48px; font:inherit; }}
@media (max-width: 900px) {{ .answers {{ grid-template-columns:1fr; }} .answer + .answer {{ border-left:0; border-top:1px solid var(--line); }} }}
</style></head>
<body>
<header><h1>回答の見比べ</h1><span id="progress"></span><span id="saved"></span></header>
<main>
<div class="intro">
<p>同じ依頼への2つの回答を読み、依頼者の立場で答えてください。どちらがスキルありかは伏せてあり、A と B の並びも組ごとに入れ替えています。</p>
<p>答えは入力するたびに自動で保存されます。途中でやめても、ページを開き直せば続きから答えられます。最初の4組だけ、評価項目ごとに「満たしている」と思うものにも印をつけてください。</p>
</div>
{pairs}
</main>
<script>
const state = {state};
const total = {total};
function save() {{
  fetch("/save", {{method:"POST", headers:{{"Content-Type":"application/json"}}, body:JSON.stringify(state)}})
    .then(r => {{ document.getElementById("saved").textContent = r.ok ? "保存しました " + new Date().toLocaleTimeString() : "保存に失敗しました"; }});
  progress();
}}
function progress() {{
  const done = Object.values(state).filter(v => v.useful && v.readable).length;
  document.getElementById("progress").textContent = done + " / " + total + " 組に回答済み";
}}
document.querySelectorAll("[data-pair]").forEach(el => {{
  const p = el.dataset.pair, key = el.dataset.key, s = state[p] = state[p] || {{}};
  if (el.type === "radio") {{ el.checked = s[key] === el.value; }}
  else if (el.type === "checkbox") {{ el.checked = !!s[key]; }}
  else {{ el.value = s[key] || ""; }}
  el.addEventListener("change", () => {{
    s[key] = el.type === "checkbox" ? el.checked : el.value; save();
  }});
}});
progress();
</script>
</body></html>
"""


def radio(pair: int, key: str, options: list[tuple[str, str]]) -> str:
    return "".join(f'<label><input type="radio" name="{key}-{pair}" data-pair="{pair}" '
                   f'data-key="{key}" value="{value}"> {text}</label>' for value, text in options)


def render(pairs: list[dict], responses: dict) -> str:
    cases = {case["id"]: case for case in json.loads(CASES.read_text(encoding="utf-8"))}
    blocks = []
    for i, pair in enumerate(pairs):
        case = cases[pair["id"]]
        texts = {side: (BENCH / "answers" / pair[side] / f"{pair['id']}-{pair['sample']}.md")
                 .read_text(encoding="utf-8") for side in "AB"}
        answers = "".join(f'<div class="answer"><h3>回答 {side}</h3>'
                          f"{markdown(texts[side])}</div>" for side in "AB")
        choice = [("A", "A"), ("B", "B"), ("same", "同じくらい")]
        questions = (
            f'<div class="q"><span>依頼者にとって役に立つのは</span>{radio(i, "useful", choice)}</div>'
            f'<div class="q"><span>読みやすいのは</span>{radio(i, "readable", choice)}</div>'
            f'<div class="q"><span>長すぎると感じるもの</span>'
            f'<label><input type="checkbox" data-pair="{i}" data-key="long_A"> A</label>'
            f'<label><input type="checkbox" data-pair="{i}" data-key="long_B"> B</label></div>'
            f'<div><textarea data-pair="{i}" data-key="comment" placeholder="気づいたこと（任意）"></textarea></div>')
        rubric = ""
        if pair["rubric"]:
            rows = "".join(f"<tr><td>{html.escape(item)}</td>"
                           + "".join(f'<td class="c"><input type="checkbox" data-pair="{i}" '
                                     f'data-key="item{n}_{side}"></td>' for side in "AB") + "</tr>"
                           for n, item in enumerate(case["rubric"]))
            rubric = ('<div class="rubric"><p>評価項目：回答が満たしているものに印をつけてください。</p>'
                      f'<table><tr><th>評価項目</th><th>A</th><th>B</th></tr>{rows}</table></div>')
        blocks.append(f'<section class="pair"><h2>{i + 1} / {len(pairs)}</h2>'
                      f'<div class="prompt">{html.escape(case["prompt"])}</div>'
                      f'<div class="answers">{answers}</div>'
                      f'<div class="questions">{questions}</div>{rubric}</section>')
    return PAGE.format(pairs="\n".join(blocks), state=json.dumps(responses, ensure_ascii=False),
                       total=len(pairs))


def serve(args) -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    if not PAIRS.is_file():
        PAIRS.write_text(json.dumps(pick_pairs(args.per_skill, args.rubric_pairs, args.seed),
                                    ensure_ascii=False, indent=2), encoding="utf-8")
    pairs = json.loads(PAIRS.read_text(encoding="utf-8"))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            responses = (json.loads(RESPONSES.read_text(encoding="utf-8"))
                         if RESPONSES.is_file() else {})
            body = render(pairs, responses).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            RESPONSES.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.send_response(204)
            self.end_headers()

        def log_message(self, *_):
            pass

    print(f"http://localhost:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


def analyze(args) -> None:
    pairs = json.loads(PAIRS.read_text(encoding="utf-8"))
    responses = json.loads(RESPONSES.read_text(encoding="utf-8"))
    side_of = lambda pair, answer: "none" if pair[answer] == "none" else "skill"
    tally = {"useful": {}, "readable": {}}
    too_long = {"skill": 0, "none": 0}
    by_skill = {}
    for i, pair in enumerate(pairs):
        r = responses.get(str(i), {})
        skill = pair["id"].rsplit("-", 1)[0]
        for key in tally:
            if r.get(key):
                winner = "same" if r[key] == "same" else side_of(pair, r[key])
                tally[key][winner] = tally[key].get(winner, 0) + 1
                if key == "useful":
                    by_skill.setdefault(skill, []).append(winner)
        for side in "AB":
            too_long[side_of(pair, side)] += bool(r.get(f"long_{side}"))
    print("役に立つ：", tally["useful"])
    print("読みやすい：", tally["readable"])
    print("長すぎる：", too_long)
    for skill, votes in sorted(by_skill.items()):
        print(f"  {skill}: {votes}")
    # Agreement between the person and each AI grader on rubric items.
    for folder in sorted(p.name for p in BENCH.glob("grades*")):
        agree = total = 0
        for i, pair in enumerate(pairs):
            r = responses.get(str(i), {})
            if not pair["rubric"] or not (r.get("useful") and r.get("readable")):
                continue
            for side in "AB":
                path = BENCH / folder / pair[side] / f"{pair['id']}-{pair['sample']}.json"
                if not path.is_file():
                    continue
                for n, met in enumerate(json.loads(path.read_text(encoding="utf-8"))["met"]):
                    agree += bool(r.get(f"item{n}_{side}")) == met
                    total += 1
        if total:
            print(f"評価項目の判定の一致（人と {folder}）：{agree}/{total} = {agree / total:.0%}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["serve", "analyze"])
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--per-skill", type=int, default=2)
    parser.add_argument("--rubric-pairs", type=int, default=4)
    parser.add_argument("--seed", type=int, default=20261212)
    args = parser.parse_args()
    (serve if args.command == "serve" else analyze)(args)


if __name__ == "__main__":
    main()

# MySkills

Claude Code と Codex で使う個人用のスキル集です。どのスキルも、依頼の内容に合うときにAIが自動で読み込みます。

## スキル一覧

| スキル | 使う場面 |
|---|---|
| [problem-solving](problem-solving/SKILL.md) | 曖昧な課題を整理し、何を調べ、どこから解決するかを決める |
| [prompt-engineering](prompt-engineering/SKILL.md) | プロンプトやスキルの指示、出力、呼び出し条件を直す |
| [research-advisor](research-advisor/SKILL.md) | 機械学習・AI研究で次の実験や主張を決める |
| [scientific-slides](scientific-slides/SKILL.md) | 研究発表のスライドや図を構成・点検する |
| [technical-explainer](technical-explainer/SKILL.md) | 技術の仕組み、変更、測定結果を読み手に伝える |
| [ui-ux-design](ui-ux-design/SKILL.md) | 画面と操作の流れを設計し、利用者がつまずく理由を確かめる |

## スキルの効果

同じ依頼に、スキルを読ませずに答えた場合（スキルなし）と、スキルを読ませて答えた場合（スキルあり）を比べました。

| スキル | スキルなし | スキルあり | 読み方 |
|---|---|---|---|
| [problem-solving](problem-solving/SKILL.md) | 43% | **50%** | 効果あり。同じ長さでも上回る |
| [prompt-engineering](prompt-engineering/SKILL.md) | 73% | **80%** | 効果あり。同じ長さでも上回る |
| [scientific-slides](scientific-slides/SKILL.md) | 70% | **78%** | 効果あり。同じ長さでも上回る |
| [research-advisor](research-advisor/SKILL.md) | 70% | 67% | 効果が見えない |
| [ui-ux-design](ui-ux-design/SKILL.md) | 67% | 60% | 効果が見えない |
| [technical-explainer](technical-explainer/SKILL.md) | 83% | 75% | スキルなしを下回る |
| **全体** | **68%** | **68%** | 回答の長さは同じ（583字 → 585字） |

数字は、評価項目の達成率です。

- **何を測ったか**：スキルごとに依頼を4件用意し、各依頼に「その分野の専門家が期待する点」を5つ決めました。評価項目は、スキルの中身を見せずに、依頼文だけから AI に書かせています。
- **どう測ったか**：各条件で回答を3回作り、別の AI が回答を1つずつ採点しました。採点者は、どの条件の回答かを知りません。
- **どこまで信じられるか**：1スキル4件なので、5ポイント前後の差は偶然と見分けられません。

### 分かったこと

- **AI の採点は、長い回答を高く評価する。** 以前の版はスキルなしより約45%長く、その分だけ点数が高く見えていました。長さをそろえると、効果が残ったのは上の3スキルだけでした。
- **人は短い方を選んだ。** どちらがスキルありかを伏せて見比べると、短い回答の方が役に立ち、読みやすいと判断されました。そのため、今のスキルは回答をスキルなしと同じ長さに抑えています。
- **採点するモデルを替えても、判定はおおむね同じ。** Claude（Opus）と sol の判定は 90% 一致しました。
- **参照ファイルは、ほとんど読まれない。** 回答を左右する指示は `SKILL.md` に書いています。

経緯と細かい分析は[スキルの効果の分析](benchmarks/analysis.md)、依頼と項目ごとの判定、回答の全文は[レポート](benchmarks/report.md)で読めます。

### 比較の方法

```bash
python3 tools/skill-benchmark/run.py --engine codex --out benchmarks
```

- 既定では、スキルなし（`none`）と今のファイル（`WORKTREE`）を比べます。`--conditions none,修正前=HEAD,修正後=WORKTREE` のように、Git のコミットやスキルを置いたフォルダを並べると、版どうしを比べられます。
- `--samples` で回答を作る回数（既定3回）、`--grades` で1つの回答を採点する回数（既定1回）を指定します。
- `--max-chars 600` で、どの条件にも字数の上限を指示します。長さをそろえて比べるときに使います。
- `--judge-engine claude` で、回答とは別の CLI に採点させます。採点は `grades-claude/` のように分けて保存されます。
- 依頼と評価項目は [cases.json](tools/skill-benchmark/cases.json) にあります。新しい依頼を足したら、`python3 tools/skill-benchmark/rubric.py --engine codex` で、評価項目のない依頼に評価項目を書かせます。
- 回答は `benchmarks/answers/`、採点は `benchmarks/grades/` に保存され、2回目以降は保存済みのものを使います。
- 人が見比べるときは、`python3 tools/skill-benchmark/review.py serve` で http://localhost:8765 を開きます。どちらがスキルありかを伏せた回答の組が並び、答えは自動で保存されます。`review.py analyze` で集計します。

## スキルの書き方

各スキルは、AIが読むだけでなく、人が読んでも中身が分かるように、同じ型でそろえています。

```
<スキル名>/
├── SKILL.md          # いつも読まれる本体
└── references/       # 必要なときだけ読まれる詳しい資料
```

計測すると、AI は参照ファイルをほとんど開きませんでした。そのため、回答を左右する指示はすべて `SKILL.md` に書き、参照ファイルには手法の詳しい使い方や出典だけを置きます。

`SKILL.md` は次の順で書きます。

1. **概要**：このスキルが何を、どんな手順で進めるか（番号付きの一覧）
2. **各手順**：手順ごとの見出しと、1項目に1つの指示
3. **書き方**：全スキル共通。必要十分に書き、念のための注意書きや繰り返しは書かない。人が一度読んで分かる文にする
4. **返すもの**：スキルを使ったときに何を出力するか
5. **参照ファイル**：「こういうとき → このファイルを読む」の表。`SKILL.md` で足りるときは読まなくてよいと明記する
6. **他のスキルとの分担**：ほかのスキルに任せること

参照ファイルでは、具体例を「例：」として別の行に出し、出典は節の終わりにまとめます。

## スキルの改善

使っているうちに出てきた「次からは〜して」という要望を、スキルの修正に反映する仕組みです。

1. **要望を拾う**：入力フック（`UserPromptSubmit`）に `python3 tools/skill-feedback/workflow.py capture claude`（Codex では `capture codex`）を登録すると、「次から」「今後は」などで始まる指示を候補として記録します。
2. **修正案を作る**：週に一度、候補から修正案を作ります（月に一度は、不要になった指示の棚卸しもします）。
3. **比べる**：`workflow.py test <提案ID>` で、修正前と修正後のスキルを Claude Code と Codex で動かし、想定どおりに呼び出され、回答に必要な内容が入るかを確かめます。
4. **承認して反映する**：テストを通った提案だけ、チャットで「MySkills 提案 <ID> を承認」と伝えたうえで `apply` すると反映されます。

候補や再テストの条件は、Git の管理外の `.myskills-feedback/` に保存されます。Python 3.11 以降で動きます。

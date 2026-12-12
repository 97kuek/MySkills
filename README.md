# MySkills

Claude Code と Codex で使う個人用のスキル集です。どのスキルも依頼の内容に合うときにAIが自動で読み込みます。

## スキル一覧

| スキル | 使う場面 |
|---|---|
| [problem-solving](problem-solving/SKILL.md) | 曖昧な課題を整理し、何を調べ、どこから解決するかを決める |
| [prompt-engineering](prompt-engineering/SKILL.md) | プロンプトやスキルの指示、出力、呼び出し条件を直す |
| [research-advisor](research-advisor/SKILL.md) | 機械学習・AI研究で次の実験や主張を決める |
| [scientific-slides](scientific-slides/SKILL.md) | 研究発表のスライドや図を構成・点検する |
| [technical-explainer](technical-explainer/SKILL.md) | 技術の仕組み、変更、測定結果を読み手に伝える |
| [ui-ux-design](ui-ux-design/SKILL.md) | 画面と操作の流れを設計し、利用者がつまずく理由を確かめる |
| [japanese-writing](japanese-writing/SKILL.md) | 人に読ませる日本語を、AIっぽい言い回しのない、一度読んで分かる文で書く。[yomiyasu](https://github.com/nanaism/yomiyasu)（MIT）と [stop-ai-slop-jp](https://zenn.dev/genshi_ai/articles/88f62861a953c1) の考え方を参考に、要点を絞った |

## スキルの書き方

各スキルは、AIが読むだけでなく、人が読んでも中身が分かるように、同じ型でそろえています。

```
<スキル名>/
├── SKILL.md          # いつも読まれる本体
└── references/       # 必要なときだけ読まれる詳しい資料
```

計測すると、AI は参照ファイルをほとんど開きませんでした。そのため、回答を左右する指示はすべて `SKILL.md` に書き、参照ファイルには手法の詳しい使い方や出典だけを置きます。

`SKILL.md` は次の順で書きます。

1. 概要：このスキルが何を、どんな手順で進めるか（番号付きの一覧）
2. 各手順：手順ごとの見出しと、1項目に1つの指示
3. 書き方：全スキル共通。必要十分に書き、念のための注意書きや繰り返しは書かない。人が一度読んで分かる文にする
4. 返すもの：スキルを使ったときに何を出力するか
5. 参照ファイル：「こういうとき → このファイルを読む」の表。`SKILL.md` で足りるときは読まなくてよいと明記する
6. 他のスキルとの分担：ほかのスキルに任せること

参照ファイルでは具体例を「例：」として別の行に出し、出典は節の終わりにまとめます。

## スキルの改善

使っているうちに出てきた「次からは〜して」という要望を、スキルの修正に反映する仕組みです。

1. 要望を拾う：入力フック（`UserPromptSubmit`）に `python3 tools/skill-feedback/workflow.py capture claude`（Codex では `capture codex`）を登録すると、「次から」「今後は」などで始まる指示を候補として記録します。
2. 修正案を作る：週に一度、候補から修正案を作ります（月に一度は、不要になった指示の棚卸しもします）。
3. 比べる：`workflow.py test <提案ID>` で、修正前と修正後のスキルを Claude Code と Codex で動かし、想定どおりに呼び出され、回答に必要な内容が入るかを確かめます。
4. 承認して反映する：テストを通った提案だけ、チャットで「MySkills 提案 <ID> を承認」と伝えたうえで `apply` すると反映されます。

候補や再テストの条件は、Git の管理外の `.myskills-feedback/` に保存されます。Python 3.11 以降で動きます。

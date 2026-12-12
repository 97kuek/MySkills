# MyHarness

Claude Code と Codex を使いやすくするための、個人用のハーネスです。共通の指示、設定、スキル、スキルの効果を測る仕組みを、このリポジトリにまとめています。

効果を測って確かめたものだけを置き、全体を頭に入る大きさに保ちます。

## 構成

```
MyHarness/
├── AGENTS.md            # 共通の指示の本体
├── CLAUDE.md            # @AGENTS.md の1行だけ
├── claude/
│   └── settings.json    # Claude Code の権限、フック、表示の設定
├── skills/              # スキル
├── tools/
│   └── skill-benchmark/ # スキルなし・ありで回答を比べる
└── install.sh           # ホームからこのリポジトリへのリンクを張る
```

## 入れ方

```bash
./install.sh
```

次のリンクを張ります。何度実行しても大丈夫です。リンクの場所に普通のファイルがあれば、`<名前>.bak-<日時>` に退避します。

| ホーム側 | リポジトリ側 |
|---|---|
| `~/.codex/AGENTS.md` | `AGENTS.md` |
| `~/.claude/CLAUDE.md` | `@~/.codex/AGENTS.md` の1行を書き込む |
| `~/.claude/settings.json` | `claude/settings.json` |
| `~/.agents/skills/<スキル名>` と `~/.claude/skills/<スキル名>` | `skills/<スキル名>` |

仕事用の `~/.claude-neoai` があれば、同じ指示、設定、スキルを指すリンクも張ります。zsh や git など、AI と関係ない設定は扱いません。

## スキル

依頼の内容に合うときに、AI が自動で読み込みます。

| スキル | 使う場面 |
|---|---|
| [problem-solving](skills/problem-solving/SKILL.md) | 曖昧な課題を整理し、何を調べ、どこから解決するかを決める |
| [prompt-engineering](skills/prompt-engineering/SKILL.md) | プロンプトやスキルの指示、出力、呼び出し条件を直す |

### スキルの書き方

各スキルは、AI が読むだけでなく、人が読んでも中身が分かるように、同じ型でそろえています。

```
skills/<スキル名>/
├── SKILL.md          # いつも読まれる本体
└── references/       # 必要なときだけ読まれる詳しい資料
```

計測すると、AI は参照ファイルをほとんど開きませんでした。そのため、回答を左右する指示はすべて `SKILL.md` に書きます。参照ファイルには、手法の詳しい使い方や出典だけを置きます。モデルが元からできることは書かず、見落としやすい判断だけを書きます。

`SKILL.md` は次の順で書きます。

1. 概要：このスキルが何を、どんな手順で進めるか
2. 各手順：手順ごとの見出しと、1項目に1つの指示
3. 書き方：全スキル共通。必要十分に書き、念のための注意書きや繰り返しは書かない
4. 返すもの：最初に結論を書き、そのあとに続けるもの
5. 参照ファイル：「こういうとき → このファイルを読む」の表
6. 他のスキルとの分担：ほかのスキルに任せること

## スキルを測る

`tools/skill-benchmark/run.py` で、同じ依頼にスキルなし・ありで回答させ、評価項目を満たした割合を比べます。

```bash
python3 tools/skill-benchmark/run.py --engine codex --conditions none,WORKTREE
```

- 評価項目は、スキルを見せずに依頼文だけから作ります（`rubric.py`）。
- 依頼は、スキルの調整に使った依頼と、使っていない依頼（`holdout`）に分けて集計します。
- 採点する AI は、長い回答ほど高く採点する傾向があります。回答の長さも一緒に見てください。人が見比べるときは `review.py serve` を使います。

結果は `benchmarks/` に出ます。このフォルダは Git の管理外です。

## 運用

- 新しい部品（スキル、フック、検証の道具）は、`tools/skill-benchmark` などで効果を測り、スキルなしを上回ったときだけ入れます。
- 月に1回、全部品を測り直します。調整に使っていない依頼で挙動を変えていない部品は外します。外したものは Git の履歴から戻せます。
- スキルと `AGENTS.md` の最終版は、人が手で書きます。AI に頼むのは下書きまでにします。

2026年12月に、測っても効果が出なかった5つのスキル（research-advisor、technical-explainer、ui-ux-design、scientific-slides、japanese-writing）と、要望をスキルに足し続ける仕組み（skill-feedback）を外しました。

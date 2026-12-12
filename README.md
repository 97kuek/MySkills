# MyHarness

Claude Code と Codex を使いやすくするための、個人用のハーネスです。

自然文のルールは守られない前提で、守らせたいことはフック、権限、検証の道具で縛ります。モジュールは、効果を測ってから入れ、モデルが賢くなったら外します。

## 構成

```
MyHarness/
├── AGENTS.md            # 共通の指示（CLAUDE.md は @AGENTS.md の1行だけ）
├── claude/settings.json # Claude Code の権限とフック
├── codex/hooks.json     # Codex のフック
├── hooks/               # フックから呼ぶスクリプト
├── tools/lean/          # Lean で主張を確かめる MCP サーバー
├── skills/lean/         # lean の道具の使い方
├── evals/               # モジュールなし・ありで回答を比べる。結果は evals/results/（Git の管理外）
├── tests/               # ハーネス自体のテスト。CI でも走る
├── docs/                # 設計思想
└── install.sh           # ホームからこのリポジトリへリンクを張る
```

## 設計思想

| 文書 | 中身 |
|---|---|
| [docs/hooks.md](docs/hooks.md) | フックと権限 |
| [docs/lean.md](docs/lean.md) | Lean による検証 |
| [docs/skills.md](docs/skills.md) | スキル |
| [docs/evals.md](docs/evals.md) | 計測 |

## 入れ方

```bash
./install.sh
tools/lean/setup.sh
```

`install.sh` は、指示、設定、フック、スキルへのリンクを張ります。仕事用の `~/.claude-neoai` があれば、そこにも張ります。`tools/lean/setup.sh` は、Lean の Docker イメージを作り、Claude Code と Codex に `lean` という名前で登録します。uv と Docker が要ります。

Codex で新しいフックを使うには、`codex` の `/hooks` で一度だけ信頼してください。

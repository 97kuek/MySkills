# MySkills

| スキル | 使う場面 |
|---|---|
| [problem-solving](problem-solving/SKILL.md) | 曖昧な課題を整理し、何を調べ、どこから解決するかを決める |
| [prompt-engineering](prompt-engineering/SKILL.md) | プロンプトやスキルの指示、出力、呼び出し条件を直す |
| [research-advisor](research-advisor/SKILL.md) | 機械学習・AI研究で次の実験や主張を決める |
| [scientific-slides](scientific-slides/SKILL.md) | 研究発表のスライドや図を構成・点検する |
| [technical-explainer](technical-explainer/SKILL.md) | 技術の仕組み、変更、測定結果を読み手に伝える |
| [ui-ux-design](ui-ux-design/SKILL.md) | 画面と操作の流れを設計し、利用者がつまずく理由を確かめる |

各スキルの `SKILL.md` から必要な参考資料をたどれます。

## スキルの改善

Claude Code と Codex の入力フックで「次からは…」を候補に記録します。週次で差分と比較結果を確認し、月次で不要な指示を棚卸しします。適用できるのは、検証を通り、提案IDを指定して承認した差分です。

[改善用コマンド](tools/skill-feedback/workflow.py)は Python 3.11 以降で動きます。比較には Claude Code と Codex のCLIを使います。候補や再テスト条件は Git の対象外の `.myskills-feedback/` に保存します。

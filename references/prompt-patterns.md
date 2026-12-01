# タスク別のプロンプト設計

## 対象の範囲が伝わらない

よく似た入力でも判定が分かれる例を並べる。実際に使うモデルで、プロンプトに例を入れる前後の出力を比べる。 [Anthropic の例と区切り方のガイド](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#use-examples-effectively)

```markdown
## タスク

会議メモから、実施することに合意したと明記されている作業を抽出する。

## 出力

作業ごとに次の3項目を持つオブジェクトを作る。作ったオブジェクトを JSON 配列にまとめ、その配列だけを返す。

- `task` は作業の内容。
- `owner` は担当者の名前。
- `due_date` はメモに書かれた期限。

会議メモから担当者の名前が分からなければ `owner` を、作業の期限が分からなければ `due_date` を `null` にする。該当する作業がなければ `[]` を返す。

## 判定例

- 入力「来週までに見積もりを依頼する案を検討する」
  - 出力 []
- 入力「来週までに見積もりを依頼することで合意した」
  - 出力 [{"task":"見積もりを依頼する","owner":null,"due_date":"来週まで"}]

## 会議メモ

{{会議メモ}}
```

## 長文や複数の資料で根拠を見落とす

1. 判断に必要な資料を選ぶ。資料名や節番号など、出力から根拠をたどる手がかりを付けて渡す。 [Anthropic の根拠付けガイド](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)
2. 実際の入力に近い長さで、資料の量やプロンプト内の配置を変えて結果を比べる。 [Liu et al., Lost in the Middle](https://arxiv.org/abs/2307.03172)

## 会話で決まった要件を見落とす

1. これまでのやりとりを読み、決まった要件と、まだ確認が必要な条件を整理する。
2. モデルに成果物の作成や作業の実行を頼むときは、その時点で有効な要件を一か所にまとめて渡す。会話を使う機能なら、途中で条件が追加されたり変わったりする場合も試す。 [Laban et al., ICLR 2026](https://openreview.net/pdf/7161cfb10c26ee4c0318bd8d0c4fcb18faf47dda.pdf)

## 後続処理で形式エラーが起きる

1. 出力を受け取る側の仕様を確認する。API がスキーマを指定できる構造化出力に対応していれば、それを使う。
   - 項目と型はスキーマで指定する。
   - 値をどう選ぶかはプロンプトに書く。
2. モデルが回答を拒否したり応答が途中で終わったりした場合は、呼び出し側で対処する。出力が業務上のルールに合っているかも確認する。 [OpenAI の構造化出力ガイド](https://developers.openai.com/api/docs/guides/structured-outputs)

## どの工程で失敗したか分からない

1. 工程をはっきり分けられるなら、途中で結果を確かめられるようにする。たとえば、根拠を抽出した段階で内容を確認してから最終判定に進む。 [Anthropic のプロンプト連鎖ガイド](https://www.anthropic.com/research/building-effective-agents#workflow-prompt-chaining)
2. 元の方法と、工程を分けた方法の精度、推論時間、コストを比べる。

## 書式や例の順番で結果が変わる

少数の例を使った実験では意味を保ったまま書式や例の順番を変えるだけで成績に差が出た。 [Sclar et al., ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html) · [Lu et al., ACL 2022](https://aclanthology.org/2022.acl-long.556/)

1. 指示の意味と例の内容を保ったまま、見出し、区切り方、例の順番のうち一つだけを変える。
2. 元の案と変更案を、実際の入力に近い同じデータで試す。モデル、推論の設定、採点方法もそろえる。
3. 点数に差が出た例は実際の出力を読む。出力の意味が違ったのか、要件を満たす表現を採点器が誤りと判定したのかを確かめる。 [Hua et al., EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1006/)

## モデルや手順の指定を変える

- モデルを替える場合は、同じプロンプトと入力で、合否を左右する条件を満たせるか改めて確かめる。プロンプトに書かなくても以前のモデルが満たしていた条件も確かめる。 [Yang et al., Findings of ACL 2026](https://aclanthology.org/2026.findings-acl.441/)
- 手順の指定を見直す場合は、同じモデルと入力で、手順を書いた案と省いた案を比べる。推論モデルでは完了の条件と制約を示した案を比較の基準にする。 [OpenAI の推論モデル向けガイド](https://developers.openai.com/api/docs/guides/reasoning-best-practices)

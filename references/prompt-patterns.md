# タスク別のプロンプト設計

## 判断の境界が伝わらない

似た入力で判定が変わる例を並べ、例の追加前後を対象モデルで試す。 [Anthropic の例と区切り方のガイド](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#use-examples-effectively)

```markdown
## タスク

会議メモから、実施への合意が明記されている作業を抽出する。

## 出力

各作業を次の3項目で表し、オブジェクトの JSON 配列だけを返す。

- task は作業内容。
- owner は担当者名。
- due_date はメモにある期限。

担当者名や期限が不明なら、該当する項目に null を入れる。該当する作業がなければ [] を返す。

## 判定例

- 入力「来週までに見積もりを依頼する案を検討する」
  - 出力 []
- 入力「来週までに見積もりを依頼することで合意した」
  - 出力 [{"task":"見積もりを依頼する","owner":null,"due_date":"来週まで"}]

## 会議メモ

{{会議メモ}}
```

## 長文や複数資料から根拠を拾えない

1. 判断に必要な資料を選び、資料名や節番号など、出力から元の箇所をたどれる目印を付ける。 [Anthropic の根拠付けガイド](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)
2. 実際の入力に近い長さで、資料の量や配置を変えて比較する。 [Liu et al., Lost in the Middle](https://arxiv.org/abs/2307.03172)

## 会話で確定した要件を拾えない

1. 過去のやりとりから、確定した要件と確認が必要な条件を拾う。
2. 作成や実行を依頼する回に、その時点で有効な要件を一か所にまとめる。会話を使う機能では、途中で条件が追加・変更されるケースも試す。 [Laban et al., ICLR 2026](https://openreview.net/pdf/7161cfb10c26ee4c0318bd8d0c4fcb18faf47dda.pdf)

## 後続処理で形式エラーが起きる

1. 受け取り側の仕様を確認する。対応する API があれば、スキーマ付きの構造化出力を使う。
   - 項目や型はスキーマに置く。
   - 値を選ぶ判断基準はプロンプトに書く。
2. 呼び出し側で拒否や未完了の応答を扱い、業務上の整合性を検証する。 [OpenAI の構造化出力ガイド](https://developers.openai.com/api/docs/guides/structured-outputs)

## 複数の処理のどこで失敗したか分からない

1. 工程を明確に分けられるなら、中間結果を確認できる地点を作る。たとえば抽出した根拠を確認してから最終判定に進む。 [Anthropic のプロンプト連鎖ガイド](https://www.anthropic.com/research/building-effective-agents#workflow-prompt-chaining)
2. 元の方法と精度・推論時間・コストを比較する。

## 書式や例の順番で挙動が変わる

少数例を使った実験では、意味を保った書式の変更や、同じ例の並べ替えでも成績が変わった。 [Sclar et al., ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html) · [Lu et al., ACL 2022](https://aclanthology.org/2022.acl-long.556/)

1. 意味と例の内容を維持し、見出し・区切り方・例の順番のうち、一つだけを変える。
2. 実際の入力に近い同じデータを使い、モデル、推論設定、採点方法を揃えて、元の案と変更案を比べる。
3. 点差が出たケースの出力を読み、内容の違いか、採点器が要件上許容される表現を誤りと判定したのかを見分ける。 [Hua et al., EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1006/)

## モデルを替える・手順の指定を調整する

- **モデルを変更する場合。** 同じプロンプトと入力で、合否を左右する条件を再評価する。以前は暗黙に満たしていた条件も確認する。 [Yang et al., Findings of ACL 2026](https://aclanthology.org/2026.findings-acl.441/)
- **手順の指定を調整する場合。** 同じモデルと入力で、手順の指定の有無を比べる。推論モデルでは、到達点と制約を示した案を基準にする。 [OpenAI の推論モデル向けガイド](https://developers.openai.com/api/docs/guides/reasoning-best-practices)

# logtrim

logtrim は、大きなログファイルから指定した時間帯の行だけを取り出す CLI ツールです。抽出の対象は、ISO 8601 形式のタイムスタンプを含む行に限ります。

logtrim はファイルの途中を読みながら、二分探索で抽出の開始位置を探します。10 GB のログでは、抽出にかかる時間は `grep` の約5分の1です。

## インストール

```sh
brew install ourteam/tap/logtrim
```

## 使い方

次のコマンドは、`app.log` から 14:00〜14:30 の行を取り出します。

```sh
logtrim app.log --from 14:00 --to 14:30
```
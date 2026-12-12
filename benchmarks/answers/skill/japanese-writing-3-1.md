# logtrim

`logtrim` は、大きなログファイルから指定した時間帯の行だけを取り出す CLI ツールです。時刻が ISO 8601 形式で記録されている行にのみ対応しています。

`logtrim` はファイルの途中を読みながら、二分探索で指定した時間帯を探します。10 GB のログでも、`grep` で探す場合の約 5 倍の速さで行を取り出せます。

## インストール

```sh
brew install ourteam/tap/logtrim
```

## 使い方

`app.log` から 14:00〜14:30 の行を取り出します。

```sh
logtrim app.log --from 14:00 --to 14:30
```
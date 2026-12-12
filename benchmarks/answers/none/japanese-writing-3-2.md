# logtrim

`logtrim` は、大きなログファイルから指定した時間帯の行だけを取り出すCLIツールです。ログ行のタイムスタンプは ISO 8601 形式のみ対応しています。

ファイル内の読み始める位置を二分探索で見つけるため、10 GBのログでも `grep` で探す場合に比べて約5倍速く抽出できます。

## インストール

```sh
brew install ourteam/tap/logtrim
```

## 使い方

`app.log` から 14:00〜14:30 の行を取り出します。

```sh
logtrim app.log --from 14:00 --to 14:30
```
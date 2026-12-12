# logtrim

logtrimは、大きなログファイルから指定した時間帯の行だけを取り出すCLIツールです。ファイルの途中を読みながら二分探索で対象の時間帯を探すため、10 GBのログでは `grep` で探す場合の約5倍の速さで処理できます。

## インストール

```sh
brew install ourteam/tap/logtrim
```

## 使い方

次のコマンドは、`app.log` から14:00〜14:30の行を取り出します。

```sh
logtrim app.log --from 14:00 --to 14:30
```

logtrimが対応するのは、タイムスタンプがISO 8601形式の行だけです。
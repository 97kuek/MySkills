# 論点・検証・施策の選び方

`SKILL.md` の各段階で使える手法を、使う場面と限界とあわせてまとめる。

## 問いを絞る

### 目的が曖昧なとき

- 今回決めることと、解決したと言える基準を確かめる。
- 期限や予算は、判断に影響するものだけ確かめる。
- 例：「AIで返信の下書きを作りたい」という依頼でも、目的が初回返信までの時間短縮で、遅れの主因が承認待ちなら、先に承認の流れを調べる。

出典：[McKinseyの問題解決プロセス](https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/how-to-master-the-seven-step-problem-solving-process)、[安宅和人『イシューからはじめよ』の目次・公開抜粋](https://eijipress.co.jp/products/2356)

### 問いが広いとき（イシューツリー）

- 結論を変えうる問いから枝を分ける。
- 枝の種類は、何を並べたいかで選ぶ。
  - What：工程や指標の内訳
  - Why：原因の候補
  - How：施策
- 同じ階層の項目は、粒度をそろえる。
- MECE（漏れなく、ダブりなく）は、漏れや二重計上を見つける目安として使う。
- 原因どうしが影響し合う場合は、木ではなく矢印や流れで表す。

出典：[Conn・McLean『Bulletproof Problem Solving』公開第1章](https://catalogimages.wiley.com/images/db/pdf/9781119553021.excerpt.pdf)、[Barbara MintoのMECE解説](https://www.mckinsey.com/alumni/news-and-events/global-news/alumni-news/barbara-minto-mece-i-invented-it-so-i-get-to-say-how-to-pronounce-it)

### 手段が前提になっているとき（第一原理思考）

- 次の3つを見分ける。
  - 観測された事実
  - 守るべき要件
  - 変えられる慣行
- 要件を満たす手段を組み立て直す。
- 「この条件は変えられる」と判断する前に、現場の制約を確かめる。

出典：[The Henry Ford所蔵のインタビュー、pp.20–21](https://www.thehenryford.org/docs/thehenryfordlibraries/innovator-transcripts/transcript_musk_full-length.pdf#page=20)

## 原因を探る

### 一つの症状を掘り下げる（5 Whys）

- 観測した事実から、一段ずつ原因の候補をたどる。
- 根拠が途切れたら、推測で進めずに確認に戻る。
- 候補が複数に分かれたら、枝を分ける。
- 「5回」は目安で、回数にこだわらない。

出典：[ASQの解説](https://asq.org/quality-resources/five-whys)

### 原因の候補が十分に挙がっていない（特性要因図）

- 工程、データ、測定など、状況に合った観点ごとに候補を出す。
- 有力な候補は、比較や観測で確かめる。

出典：[ASQの解説](https://asq.org/quality-resources/fishbone)

### 再発や損失がどこに偏っているかを見る（パレート分析）

- 目的に合う単位で集計する。件数、対応時間、損失額のどれで数えるかで順位が変わることがある。
- 発生率を比べるなら、分母も確かめる。

出典：[ASQの解説](https://asq.org/quality-resources/pareto)

### 工程の一部が全体の成果を抑えている（制約理論）

- 滞留、処理能力、流量からボトルネックを探す。
- まずボトルネックの工程の能力を使い切り、周囲の工程をそれに合わせる。
- 制約を緩めた後は、全体の指標と、制約が別の工程に移っていないかを確かめる。

出典：[Goldratt Research Labsの解説](https://www.goldrattresearchlabs.com/introduction-to-toc/)

### 改善策が別の悪化を招く（システム思考）

- 何が増減し、その影響がどこに、いつ戻ってくるかを描く。
- 例：在庫を増やしたら入庫作業が滞り、補充が遅れて欠品につながった。この場合は、作業量、滞留、欠品が起きた時間の順序を確かめる。

出典：[英国政府のツールキット](https://www.gov.uk/government/publications/systems-thinking-for-civil-servants/toolkit)

## 検証と施策を選ぶ

### 仮説検証

- 初期の仮説と、別の説明を挙げる。
- それぞれが正しければ、観測がどう違うはずかを考えて確かめる。
- 例：RAGの索引とモデルを同時に変えたなら、まず既存のログで根拠文書を取得できていたかを調べる。必要なら新旧の組み合わせで比較する。
- 少数の比較から、要因の相互作用や一般性まで言えるかは、実験の設計と精度で決まる。

出典：[内田和成『仮説思考』の概要・目次](https://str.toyokeizai.net/books/9784492555552/)、[著者講演の公開レポート](https://www.keiomcc.com/magazine/sekigaku45/)、[NISTの実験設計](https://www.itl.nist.gov/div898/handbook/pri/section3/pri33.htm)

### 調べる価値があるか（情報価値）

- 調査の前に、起こりうる結果のうち、どれがどの判断を変えるかを考える。
- 既存のログや短い比較で分かるなら、高価な本格調査は後に回す。
- 追加で情報を集める価値は、その費用と、判断を遅らせる損失を差し引いて考える。

出典：[National Academiesの解説](https://www.ncbi.nlm.nih.gov/books/NBK200840/)

### 施策の比較

- 効果と工数の2軸で、実行できる施策を大まかに絞る。
- 重大なリスク、必須条件、施策どうしの依存関係で選択が変わるなら、費用や期待効果とあわせて比べる。
- 見積もりの前提によって順位が入れ替わる場合は、その条件を示す。

出典：[ASQのImpact–Effort Matrix](https://asq.org/quality-resources/impact-effort-matrix)、[NASAの意思決定分析](https://www.nasa.gov/reference/6-8-decision-analysis/)

### 実行後の見直し（PDCA・OODA）

- 繰り返し行う業務の改善には、PDCAが合う。変更を試し、同じ指標で確かめ、続けるか、直すか、やめるかを決める。
- 状況が変わり続ける場合は、OODAのように、行動の結果を見て観測と解釈を更新する。
- どちらの場合も、変化の要因を確かめたいなら比較の設計が必要になる。

出典：[ASQの問題解決](https://asq.org/quality-resources/problem-solving)、[ASQのPDCA](https://asq.org/quality-resources/pdca-cycle)、[BoydのOODA図](https://media.defense.gov/2018/May/22/2001920668/-1/-1/0/B_0151_Boyd_Discourse_Winning_Losing.pdf#page=391)

## 会議で決める

- 会議の前に、誰が何を決めるか、どの基準で選ぶかをそろえる。
- 意見が割れたら、前提、比較の基準、結論のどこが違うのかを確かめる。
- 決まったことは、理由とともに残す。
- 保留したことは、何が分かれば再び判断できるかを書く。
- 次の作業ごとに、担当者と期限を記録する。

出典：[高松智史『コンサルが「最初の3年間」で学ぶコト』](https://www.socym.co.jp/book/1398)

## 書籍の確認範囲

いずれの書籍も全文は確認していない。確認した範囲は次のとおり。

- Conn・McLean：公開されている第1章と目次
- 安宅：出版社の目次と著者による抜粋
- 内田：出版社の概要・目次と講演レポート
- 高松：Kindle版の目次と代表的な節

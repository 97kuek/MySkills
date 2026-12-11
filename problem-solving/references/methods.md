# 論点・検証・施策の選び方

## 問いを絞る

- **目的が曖昧。** 今回決めること、解決の基準、期限・予算のうち判断に効く条件を確かめる。「AIで返信の下書き」を求められていても、目的が初回返信の短縮で、承認待ちが主なら、承認の流れを先に調べる。 [McKinseyの問題解決プロセス](https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/how-to-master-the-seven-step-problem-solving-process)、[安宅和人『イシューからはじめよ』の目次・公開抜粋](https://eijipress.co.jp/products/2356)
- **問いが広い。** イシューツリーでは、結論を変え得る問いから枝を作る。Whatは工程や指標の内訳、Whyは原因候補、Howは施策を並べたいときに使う。兄弟の粒度をそろえ、MECEは漏れと二重計上を見つける目安にする。原因の相互作用は矢印や流れで表す。 [Conn・McLean『Bulletproof Problem Solving』公開第1章](https://catalogimages.wiley.com/images/db/pdf/9781119553021.excerpt.pdf)、[Barbara MintoのMECE解説](https://www.mckinsey.com/alumni/news-and-events/global-news/alumni-news/barbara-minto-mece-i-invented-it-so-i-get-to-say-how-to-pronounce-it)
- **手段が前提になっている。** First Principles Thinkingでは、観測された事実、守るべき要件、変更可能な慣行を見分け、要件を満たす手段を組み立て直す。条件を変えられるという判断には、現場の制約を確かめる。 [The Henry Ford所蔵のインタビュー、pp.20–21](https://www.thehenryford.org/docs/thehenryfordlibraries/innovator-transcripts/transcript_musk_full-length.pdf#page=20)

## 原因を探る

| 状況 | 使い方と限界 |
|---|---|
| 一つの症状を掘り下げる | 5 Whysで観測から一段ずつ原因候補をたどる。根拠が切れたら確認に戻り、候補が分かれるなら枝を作る。5回は目安。 [ASQの解説](https://asq.org/quality-resources/five-whys) |
| 原因候補が十分に挙がっていない | 特性要因図を使い、工程・データ・測定など状況に合った観点から候補を出す。有力な候補は比較や観測で確かめる。 [ASQの解説](https://asq.org/quality-resources/fishbone) |
| 再発や損失がどこに偏るかを見る | パレート分析では目的に合う単位で集計する。件数・対応時間・損失額で順位が変わり得る。発生率を比べるなら分母も見る。 [ASQの解説](https://asq.org/quality-resources/pareto) |
| 工程の一部が全体の成果を制約する | 滞留、処理能力、流量からボトルネックを探す。制約理論では、まずその工程の能力を生かし、周囲の工程を合わせる。制約を緩めた後は、全体指標と制約の移動を確かめる。 [Goldratt Research Labsの解説](https://www.goldrattresearchlabs.com/introduction-to-toc/) |
| 改善策が別の悪化を招く | システム思考では、何が増減し、その影響がどこにいつ戻るかを描く。在庫を増やして入庫作業が滞り、補充遅れが欠品につながる場合、作業量・滞留・欠品の時間順を確かめる。 [英国政府のツールキット](https://www.gov.uk/government/publications/systems-thinking-for-civil-servants/toolkit) |

## 検証と施策を選ぶ

- **仮説検証。** 初期仮説と別の説明を挙げ、観測がどう違うはずかを確かめる。RAGの索引とモデルを同時に変えたなら、まず既存ログで根拠文書が取得できたかを調べ、必要に応じて新旧の組み合わせで比較する。少数の比較で相互作用や一般性まで言えるかは、設計と精度で決まる。 [内田和成『仮説思考』の概要・目次](https://str.toyokeizai.net/books/9784492555552/)、[著者講演の公開レポート](https://www.keiomcc.com/magazine/sekigaku45/)、[NISTの実験設計](https://www.itl.nist.gov/div898/handbook/pri/section3/pri33.htm)
- **情報価値。** 調査の前に、現実に起こり得る結果のうち、どれがどの判断を変えるかを考える。既存ログや短い比較でそれが分かるなら、高価な本試験を後に回す。追加情報の価値には、費用と判断を遅らせる損失を考慮する。 [National Academiesの解説](https://www.ncbi.nlm.nih.gov/books/NBK200840/)
- **施策の比較。** 効果と工数の2軸で、実行可能な施策を大まかに絞る。重大なリスク、必須条件、依存関係で選択が変わるなら、費用や期待効果とあわせて比較する。見積もりで順位が変わる場合は条件を示す。 [ASQのImpact–Effort Matrix](https://asq.org/quality-resources/impact-effort-matrix)、[NASAの意思決定分析](https://www.nasa.gov/reference/6-8-decision-analysis/)
- **実行後の見直し。** 反復する業務改善には、変更を試して同じ指標で確認し、続行・修正・撤回を決めるPDCAが合う。状況が変わり続けるときは、OODAのように観測と解釈を行動の結果で更新する。どちらでも、変化の要因を確かめたいなら比較の設計が必要。 [ASQの問題解決](https://asq.org/quality-resources/problem-solving)、[ASQのPDCA](https://asq.org/quality-resources/pdca-cycle)、[BoydのOODA図](https://media.defense.gov/2018/May/22/2001920668/-1/-1/0/B_0151_Boyd_Discourse_Winning_Losing.pdf#page=391)

## 会議で決める

- 会議の前に、誰が何を決め、どの基準で選ぶかをそろえる。意見が割れたら、前提・比較基準・結論のどこが違うかを確かめる。
- 決まったことは理由とともに残す。保留したことは、何が分かれば再び判断できるかを記す。次の作業ごとに担当者と期限を記録する。 [高松智史『コンサルが「最初の3年間」で学ぶコト』](https://www.socym.co.jp/book/1398)

書籍の確認範囲は、Conn・McLeanが公開第1章と目次、安宅が出版社の目次と著者抜粋、内田が出版社の概要・目次と講演レポート、高松がKindle版の目次と代表節。いずれも書籍全文は未確認。

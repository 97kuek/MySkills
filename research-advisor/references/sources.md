# 調査した資料と使いどころ

研究相談で判断が分かれたときに、該当する資料をたどる。投稿先固有の要件が問題になる場合は、対象年・トラックの現行版を確認する。

## 機械学習・AI研究の評価と報告

- **NeurIPS Paper Checklist Guidelines**。主張と証拠の範囲、結果を再現するための設定、誤差の由来、計算資源、限界などを扱う。主結果に何の変動が効くかを特定し、反復、区間推定、追加評価のどれに資源を使うか考えるときに参照する。[NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist)
- **ICML 2026 Reviewer Instructions**。妥当性、意義、新規性、説明の明瞭さを個別に評価し、既存手法への新しい理解も貢献として扱う。相談では、提案の価値と検証の妥当性で結論が分かれる理由を説明し、どの問いへの答えで判断が変わるかを明らかにする。[ICML Reviewer Instructions](https://icml.cc/Conferences/2026/ReviewerInstructions)
- **ICLR 2026 Reviewer Guide**。査読の例では、そもそも解くべき問題の存在を示したか、アルゴリズムを理論または実証で裏づけたか、比較条件を説明できるかを具体的に問う。実装を進める前に、問題の起きる条件と既存手法との差を確かめる検証を考えるときに使う。[ICLR Reviewer Guide](https://iclr.cc/Conferences/2026/ReviewerGuide)
- **ACL Rolling Review Responsible NLP Research Checklist**。限界、データ・モデルの来歴と利用条件、実験設定、人手アノテーションや参加者の扱いを整理する。データの取得方法や公開条件が研究計画を変えるとき、また集計スコアの裏にある評価・注釈の条件を確かめるときに使う。[ACL Responsible NLP Research Checklist](https://aclrollingreview.org/responsibleNLPresearch/)
- **JMLR Reviewer Guidelines**。研究目的と想定用途、先行研究に対する新規性、論拠、限界と一般性を結びつける。目的を説明できるか、得られた結果が既存理解をどう変えるかを研究者と議論するときに使う。[JMLR Reviewer Guidelines](https://jmlr.org/reviewer-guide.html)
- **Kapoor et al.（2024）REFORMS**。機械学習を用いた科学研究の合意ベースの勧告。科学的な問いと予測課題の関係、データ来歴、モデル比較、漏洩、不確実性、外的妥当性を扱う。高い予測性能が、研究対象について何を示すかを判断するときに使う。[REFORMS 原著](https://pmc.ncbi.nlm.nih.gov/articles/PMC11092361/)
- **Lones（2024）Avoiding Common Machine Learning Pitfalls**。評価データの独立性、前処理のリーク、時間的な依存、モデル選択と比較の落とし穴を説明する。モデルの性能を論じる前に、評価値が何を測っているかを再点検するときに使う。[Patterns 掲載論文](https://www.sciencedirect.com/science/article/pii/S2666389924001880)
- **Google Research, Deep Learning Tuning Playbook**。比較したい条件と調整・固定する条件を実験目的に応じて決め、実験の各巡回で学ぶことを明確にする。モデルの規模を上げるか、ベースラインの調整や小規模比較を優先するかを検討するときに使う。[Deep Learning Tuning Playbook](https://github.com/google-research/tuning_playbook)

## 科学的方法、実験設計、メンタリング

- **National Academies（2019）Reproducibility and Replicability in Science**。仮説と観測の関係、証拠の不確実性を述べる。同じデータと手順での計算再現、新しいデータでの追試、異なる文脈での一般化を区別する。「追加実験で再現したい」の具体的な目的をそろえるときに使う。[第2章 科学的方法と知識](https://www.nationalacademies.org/read/25303/chapter/5)・[第3章 再現性と追試の定義](https://www.nationalacademies.org/read/25303/chapter/6)
- **NIST/SEMATECH e-Handbook of Statistical Methods**。実験目的によって設計を選び、分かっている変動源をブロックに取る考え方を示す。比較したい要因と、同じ課題や条件の中で対応づけられる変動源を整理する際に使う。[実験設計の選択](https://itl.nist.gov/div898/handbook/pri/section3/pri3.htm)・[ランダム化ブロック計画](https://itl.nist.gov/div898/handbook/pri/section3/pri332.htm)
- **Center for Open Science, Preregistration**。結果を見る前に行う判断と、観測から生まれた探索的な判断を区別し、計画を変えた経緯を説明する。研究段階に応じて、主比較や分析方針を先に記録し、探索から得た仮説を新しいデータで検証するために使う。[Preregistration と FAQ](https://www.cos.io/initiatives/prereg)
- **National Academies（2019）The Science of Effective Mentorship in STEMM**。期待のすり合わせ、相手の状況に応じた支援、自立を育てることを重視する。助言する際は自分の理由を言葉にし、研究者の優先事項や新しい情報を踏まえて次の判断を一緒に更新する。[第5章 メンタリング行動と教育](https://www.nationalacademies.org/read/25568/chapter/7)・[第8章 結論と提言](https://www.nationalacademies.org/read/25568/chapter/10)

領域固有の実証研究は、各節の末尾にまとめている。[領域別の判断](domains.md)

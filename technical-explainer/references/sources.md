# 参考資料と採用した原則

各資料で確認した考え方を、研究・開発の結果報告や、日本語の技術説明で使える判断に結びつけた。

## 読み手・説明の構成・文体

- **Google Technical Writing Courses**。エンジニア向けのコース構成を確認し、説明を書く前に目的と読み手を決める考え方を採用した。[コース概要](https://developers.google.com/tech-writing)
- **Google Technical Writing One — Audience**。読み手の役割や既知の語彙を確認し、チーム内の略語や実装の前提を共有していると思い込まない。スキルでは、会話で分かっている知識を使い、理解に必要な用語と前提だけを補う。[Audience](https://developers.google.com/tech-writing/one/audience)
- **Google Technical Writing One — Documents**。範囲と前提を要点に合わせ、読み手の知りたいことを冒頭で扱い、段落の対象を読者の目的で選ぶ。スキルでは、資料や作業の順序と、説明する順序を分けて考える。[Documents](https://developers.google.com/tech-writing/one/documents)
- **Microsoft Writing Style Guide**。簡潔で親しみやすい語彙、重要な情報を前に置く構成、動作が伝わる文を参考にした。和文では主語や動作が曖昧なときだけ補い、英語の語順や大文字の規則は英語の表記に適用する。[ガイド概要](https://learn.microsoft.com/en-us/style-guide/welcome/)・[Top 10 tips for Microsoft style and voice](https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice)
- **Diátaxis — Explanation**。説明で扱う対象を絞り、部品間の関係、設計の理由、選択の背景をつなぐ考え方を採用した。技術比較では、その違いが何に効くのかを明らかにする。操作手順や仕様表が必要な依頼では、問いに答える範囲で添える。[Explanation](https://diataxis.fr/explanation/)

## 認知負荷と数値の伝達

- **Paas & van Merriënboer（2020）**。複雑な課題を学ぶ際の作業記憶の負荷に関する論考。説明と図などの参照先が分かれると注意が分散する。解法つきの例は初学者の助けになり、習熟した人には詳細な途中説明が冗長になり得る。技術解説への応用として、最小の例を入力から出力まで追い、定義を利用箇所に置き、読み手に合わせて途中式や補足の量を変える。[Cognitive-Load Theory](https://doi.org/10.1177/0963721420922183)
- **CDC Clear Communication Index**。公衆向け資料の評価ガイド。読み手・目的・主メッセージを決めてから、重要な情報を早めに示し、必要な数値が何を意味するかを説明する。技術解説への応用として、数値に単位と比較の基準を添え、計算や意味の読み取りを読み手だけに任せない。健康行動やリスクに関する項目は、その用途に合わせて参照する。[CDC Clear Communication Index](https://www.cdc.gov/ccindex/)・[User Guide](https://www.cdc.gov/ccindex/tool/)

## 日本語での読みやすさと表記

- **文化審議会「公用文作成の考え方」（2022年1月7日）**。「基本的な考え方」「用語の使い方」と、付属解説の「標題、見出しの付け方」「文の書き方」「文書の構成」を確認した。元の意味を保ち、読み手に必要な用語を選び、主旨と根拠の関係を明らかにする。技術対話では、一文に条件を重ねすぎていないかや、どこに何を書くと伝わるかの判断に使う。[文化庁の掲載ページ](https://www.bunka.go.jp/seisaku/bunkashingikai/kokugo/hokoku/93650001_01.html)・[公式PDF](https://www.bunka.go.jp/seisaku/bunkashingikai/kokugo/hokoku/pdf/93651301_01.pdf)
- **JTF日本語標準スタイルガイド（翻訳用）第4.0版（2026年7月25日）**。公式PDFの「はじめに」と文体、句読点、文字間のスペース、分野別の傾向を確認した。和文の表記をそろえるときに参照し、分野・組織の規定と原文の製品名や識別子を尊重する。掲載ページからリンクされる第3.0版のGoogleドキュメントは本文を確認できなかったため、公式の第4.0版PDFを使った。[JTFの掲載ページ](https://www.jtf.jp/tips/styleguide)・[第4.0版公式PDF](https://www.jtf.jp/pdf/jtf_style_guide.pdf)

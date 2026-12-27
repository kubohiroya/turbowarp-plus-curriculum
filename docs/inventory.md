# プラとモコの単元棚卸し（#275）

## 初回照合

[講座一覧](https://kubohiroya.github.io/turbowarp-plus-packages/courses.html)の14講座を対象に、各リポジトリの固定コミットを読み取った。講座別の版は [inventory.json](../data/inventory.json) の courses に記載。表示順は講座内の順序を保持する。

|講座|原本の単元数|取込数|操作待ちを持つ単元数|
|---|---:|---:|---:|
|intro|56|56|1|
|git|15|15|0|
|vibe-coding|15|15|0|
|functions|6|6|2|
|pair-programming|6|6|2|
|debugging|6|6|1|
|distribution|6|6|1|
|events|6|6|1|
|extension-authoring|6|6|1|
|playtesting|6|6|1|
|refactoring|6|6|1|
|remix|6|6|1|
|state-design|6|6|1|
|kamishibai-authoring|6|6|0|
|計|152|152|13|

初回の並列講座（体験版と制作計画）は、#276 で全15単元の台本と練習作品に更新した。アルゴリズム講座を追加し、現在は全19講座の通常編236単元。さらに紙芝居制作のブロック台本編19単元を加えた計255単元。並列の評価は presentation の rubric を参照する。再利用のための部品づくりの15単元は固定版の台本・活動課題を照合し、J17の分野、情報Ⅱの機能分割・統合と制作過程の改善の一部に限定して部分対応とした。GitHub活用の10単元は、GitHubに接続しない模擬実習と応用課題の観点を根拠に、J17の分野と情報Ⅰ・Ⅱの一部（社会のルールと安全、通信と安全確保、開発工程と管理）への部分対応（説明）とした。実際のリポジトリでの操作は確認していない。

## 判定と不足

- 既存152件のうち126件は課題内容から部分対応の候補とした。初回に保留した入門26件は、追加した応用課題を実施する場合に限り、課題と記録内容を根拠にJ17-CSの分野に部分対応とした。操作確認のみの実施とは区別する。
- アルゴリズム講座も inventory.json で部分対応として扱う。完成例の変更・説明と独力実装を区別する。対象は課題が要求する活動。学習者の合否や基準全体の達成率は示さない。J17はエリアへの関連、学習指導要領は下位項目の一部に限る。比較評価には独力での適用や判断根拠の採点例を補う必要がある。
- debugging-repair の修正実習は中学校D(2)の一部に関連する。実通信を含む課題は別途 #283 で補う。計測・制御と統計も #284・#285 で補強する。
- Gitの内部区分 part 1・2 は前編10件でGitHub不要。part 3 は後編5件で、実操作には認証と練習先の権限が必要。part 4 は応用編10件。冒頭の見本比較はメディア表現、続く共同制作・レビュー・検査と公開判断はソフトウェア工学に関連付けた。模擬演習と実操作を区別する。
- 紙芝居の第7〜25単元では構造・状態・反復を扱う8件をソフトウェア開発基礎、読み手の操作に関わる6件をHCI、視聴覚表現に関わる5件をメディア表現に分類した。台本と blocks/assessment-checks.json を照合し、明示的な変更・記録を求める8件を利用・実装とした。

## 入門の応用課題

操作の説明や画面の比較・改善はHCI（5件）、処理と実行結果の照合はソフトウェア開発基礎（9件）、復元・整理・変更管理はソフトウェア工学（8件）、絵や音の比較はメディア表現（3件）、拡張ブロックの利用はプラットフォーム別開発（1件）に整理した。いずれも分野への関連を示し、個別到達目標の認定には使わない。

入門の story/transfer-checks.json が正本。通常の確認課題と台本URLを保ち、transfer に課題・記録項目・根拠を取り込む。固定版の行に直接移動できるよう1単元を1行に記載する。更新時には課題の内容と TRANSFER_AREAS を再照合する。

## 根拠と更新

story/course.json の単元と台本の practice 場面を照合。url は固定版の台本行、notes の先頭は発話アンカー。評価課題は同じ版の story/assessment-checks.json の単元IDで引く。Gitは story/course.json の end が終了条件。台本の broadcastMessageAndWait と presentation の operationWaits を照合し、クリック11件・編集イベント2件を収録した。会話を進める advance は除外。操作待ちは画面操作の検知に限られ、課題達成の自動採点は行わない。

環境に依存しない通常ビルドには同梱のJSONを使用する。更新時は各講座のリポジトリを sources 以下に正式名または接尾辞で配置し、各版を checkout して次を実行する。

```sh
python scripts/inventory.py ../sources --check
python scripts/catalog.py ../sources/catalog.yaml
```

差分を確認後、--check を外して再生成する。追加・欠落や未登録形式はカタログとの差分も調べる。版変更時には従来の対応を未確認に戻す。新しい課題を確認してから scripts/inventory.py の REVISIONS、対応辞書とテスト、集計を更新する。講座への書き戻しは行わない。

## ダッシュボードの差分

初回に照合した [catalog.yaml](https://github.com/kubohiroya/turbowarp-plus-packages/blob/main/catalog.yaml) のGit blobは `ec00d704890ff7e06027da9acb5f7ab0bd183478`。講座の追加・削除と体験版の正式掲載は次のコマンドで検知する。掲載後は preview 指定を外し、単元の実装状況を再確認する。

```sh
python scripts/catalog.py ../turbowarp-plus-packages/catalog.yaml
```

別ファイル [practice.json](../data/practice.json) にJ17-CSの個別目標4件に対する部分対応5組を記載。対応先のコミットが変わるとビルドで検出する。デバッグ実習とリファクタリングを連続して学ぶ経路では、各講座の練習作品を順に開き、修正前後の再現手順を次の講座でも活用する。

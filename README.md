# turbowarp-plus-curriculum

[中学校D・情報Ⅰ・Ⅱの横断課題と採点例](docs/school.md)

[全件監査と初回との差分](https://kubohiroya.github.io/turbowarp-plus-packages/curriculum/audit.html) ・ [再現方法と判定の限界](docs/audit.md)

[プラとモコの情報教育計画 #271](https://github.com/kubohiroya/turbowarp-plus-packages/issues/271) の基準と教材を照合する。各講座が教材・評価課題・単元順を管理し、このリポジトリが基準、横断対応と履修経路を管理する。教材の再配布やランタイムの更新は行わない。

|調べたい内容|資料|
|---|---|
|中学校技術分野D・高校情報Ⅰ・Ⅱの下位項目と活動例|[学習指導要領](docs/mext.md)|
|J17-CSの19エリア、ユニット、トピック、到達目標と要求水準|[J17-CS索引](docs/j17.md)|
|各講座の単元数・評価の根拠・未対応箇所・更新方法|[初回棚卸し](docs/inventory.md)|
|授業での使い方と対応理由の例|[デバッグとリファクタリング](data/practice.json)|

## 講座一覧と教育課程の役割分担

[全講座の推奨学習経路](https://kubohiroya.github.io/turbowarp-plus-packages/courses.html#recommended-learning-paths) は講座間のナビゲーションです。設計の正本は `overview/course-paths.json`。現在の講座ID、推奨する前の講座、発展経路を管理し、`scripts/site.py` が `v1/course-paths.json` に出力します。必須前提・教育課程の到達認定ではありません。各講座の公開URL・表示・公開状態は packages 側のカタログを使用し、講座内の単元順と教材は各講座が管理します。

このリポジトリの `data/routes.json` は授業目的に合わせて単元を選ぶ詳細な学習経路、`data/mext.json` 等は教育課程対応、評価・監査の根拠を扱います。講座単位の全体図と単元単位の授業設計を区別します。新講座は正式公開に合わせて両リポジトリでIDを更新します。企画段階の講座は公開済みの経路に混ぜません。テンプレートの旧観察補助教材は単元別の根拠として保持しますが、公開講座の全体図からは除外します。

## ローカルで検証する

Python 3.12で次を実行する。依存導入後はオフラインで再生成できる。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python scripts/build.py
```

入力は `data/*.json` をファイル名順に読み、配列内の順序を保持する。出力は `build/schema.json`（入力のJSON Schema）と `build/curriculum.json`（展開・照合済みの一覧）。外部の講座を更新しても自動で参照版は動かない。固定版の再取得と確認は各資料を参照。

## 追加・移行の手順

1. 入力の `schema` は整数の1。下表の配列から必要なものを追加する。最小の動作例は [契約テスト](tests/test_contract.py) の example 関数を参照。
2. 旧IDを `aliases` に残す。廃止のみの場合は `retired` を true とし、現行の参照を移行する。基準改訂時は旧版を保持し、新しい基準ID・項目IDと版を発行する。
3. 基準と単元を結ぶ際は根拠の版を固定し、課題と判定理由をレビューする。再生成後にテストとビルドを実行する。

|配列|主な規約|
|---|---|
|standards / items|基準ID、版、出典、項目の種別・親・参照位置。expected は要求水準。|
|courses / lessons|リポジトリとコミットSHA、講座IDと単元IDの組。goals、activities、assessment、minutes、environment は教材から取得できるものを記録。requires は必須前提の講座ID/単元ID。|
|mappings|lesson と item の組で一意。version は基準の版。部分対応以上では evidence、sha、reason を必須とする。|
|paths|L0創作・L1中学・L2情報Ⅰ・L3情報Ⅱ・L4大学を目安にし、単元参照を順に並べる。|

教材の水準は0（根拠未確定）、1（説明）、2（利用・実装）、3（比較・評価）。レビュー状態は unknown（未調査）、gap（不足）、na（対象外）、partial（部分対応）、reviewed（確認済み）。単元の対応候補、要求水準、個々の学習者の成績は区別する。上位区分との関連から下位目標の達成を推定しない。対応レコードのない項目も一覧に残す。

## 公開用サイト

`python scripts/site.py` は build/site 以下に検索画面と v1/curriculum.json を生成する。ダッシュボードの Pages ビルドでこのリポジトリの固定コミットを取得し、[授業と教材](https://kubohiroya.github.io/turbowarp-plus-packages/curriculum/) に配置する。教材からこのデータへの実行時依存はない。講座一覧と用語索引のリンクは親ディレクトリを参照する。

全17講座の通常編207単元と紙芝居制作のブロック台本編19単元を収録。ブロック台本編は課題ごとにJ17-CSの分野を関連付けた。版が異なる公開教材の更新時は台本・評価課題・作品URLを再確認する。J17-CSの目標は原典を参照し、日本語要約のない項目はユニット名やIDで検索できる。

### 課題別の確認根拠（#317）

単元と基準項目の対応を1行に保ち、同時に必要な課題を対応行の任意の `assessments` 配列に列挙する。各要素には課題ID、正整数の版、台本アンカー、形式、実施条件、確認する成果を記載する。旧台本は既存のアンカーを初版のIDとして使う。講座側で課題が版管理されたら、参照するコミットとともに照合して更新する。

- 部分対応には課題ごとに不足点を記す。設問を選ぶだけで利用・実装や比較・評価を満たしたことにはしない。記録するのは教材の設計であり、本人の解答や氏名は登録しない。
- [関数への抽出](data/practice.json)と[並列処理の速度の予測](data/parallel.json)は、見本を離れた課題が未確認のため partial を維持。課題数は到達目標数に加算しない。
- ビルドはローカルの固定データだけを検査する。参照先台本の実在と課題内容は教材の更新時に固定コミットで確認する。

## 探索・整列の観察実習

旧補助教材2単元はテンプレート見本として保持し、情報Ⅰの経路は新しい [アルゴリズムとデータ構造講座](https://kubohiroya.github.io/turbowarp-plus-guides-algorithms/) の第4・5単元へ移行。情報Ⅰの50分経路で二分探索・バブルソートの完成例を観察し、条件を変更して検証する。教材と作品は guides-template の同一コミットを参照する。学習者の独力実装や計算量の分析は未評価のため、各基準は部分対応として扱う。

### 作品の課題と教員用の参照範囲（#271）

学習指導要領とJ17-CSの項目は、作品で確かめられる範囲を教員が判断するために使う。
`audit/review.json` は精査した目標IDと理由を保持する。Aは既存活動を維持、Bは作品で扱える範囲に再編、Cは教員参照のみ。未精査の項目は自動的にCにしない。
`school/activities.json` に課題IDごとの活動と提出物を置く。同じIDの課題は一度だけ実施し、各目標との対応は個別に判断する。CSVは目標ごとに1行を出力する。
旧シートのURLは、活動を残した場合は該当シート、Cの場合は原典と理由を示す台帳へ移動する。これらの分類やシートの点数は単元の直接根拠を変更しない。

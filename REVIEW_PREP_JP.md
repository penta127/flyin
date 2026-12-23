# Fly-in レビュー対策シート

この資料は、提示されたレビュー基準を使って、提出前の確認と当日の説明を
準備するためのものです。回答例は暗記用ではありません。実際にコードを開き、
自分の言葉で説明できるかを確認してください。

## まず押さえること

- レビューには学習者本人が出席する必要があります。欠席時はレビューを
  実施できません。
- 最初にGitリポジトリ内の提出物が確認されます。作業ツリーにあるだけで
  Gitに追加されていないファイルは、レビュー担当者から見えません。
- コア機能が動かない場合、レビューはそこで終了します。READMEやアルゴ
  リズムの説明だけでなく、実際の実行を先に確認してください。
- 課題文にはAI生成物を理解して説明し、責任を持てる状態にするよう書かれて
  います。わからないコードが残っていれば、レビュー前に読み直してください。

## 提出前チェックリスト

### Gitと提出物

- [ ] `git status --short --branch` で提出対象を確認した。
- [ ] 必要なソース、テスト、README、Makefile、依存関係をリポジトリへ追加し、
  コミットした。
- [ ] `.venv/`、キャッシュ、個人情報や不要ファイルを提出対象に含めていない。
- [ ] README冒頭の42 loginが自分の正しいloginか確認した。現在のREADMEには
  `penta127` が記載されているため、本人のloginと一致するか要確認。
- [ ] レビュー環境で、リポジトリをcloneした直後の手順から実行できる。

> 直近の確認時点では、`srcs/`、`tests/`、Makefileなどが未追跡でした。
> 変更をコミットする前に、`git status` をもう一度確認してください。

### クリーンな環境からの基本動作

リポジトリのルートで実行します。

```bash
make install
make run MAP=easy/01_linear_path.txt
make test
make lint
```

直接実行する場合:

```bash
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt --visual
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt --capacity-info
```

確認済みの例では、`easy/01_linear_path.txt` は4ターンで完了します。通常出力は
stdout、visualと容量診断はstderrです。

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

## 採点項目ごとの状態

| 項目 | 現在の状態 | レビュー時に見せるもの |
|---|---|---|
| README | 実装済み | Description、Instructions、Algorithm explanation、visual説明、入出力例、Resources、AI利用の説明 |
| OOP・独自グラフ | 実装済み | `MapParser`、`PathFinder`、`Simulator`、`Renderer`と独自の隣接リスト |
| 型安全性 | 確認済み | `make lint`。直近はflake8成功、mypy成功 |
| 入力形式・パーサ | 実装・テスト済み | 正常形式、metadata、コメント、重複、不正容量、未定義接続先など |
| zone/link容量 | 実装・テスト済み | 既定値1、明示容量、start/endの例外、同時移動 |
| 移動コスト | 実装・テスト済み | normal/priorityは1ターン、restrictedは2ターン、blockedは移動不可 |
| 通常出力 | 実装・テスト済み | 1ターン1行、`D<ID>-<destination>`、待機機を出さない |
| visual表示 | 実装・テスト済み | `--visual`、位置・移動・metadataの色 |
| ライブコーディング課題 | 機能実装・自動テスト済み | `--capacity-info` と対応テスト。レビュー当日の変更依頼への対応実績とは別 |
| 性能目標 | 添付マップで確認済み | 下表を参照。Challengerのみ記録未達 |
| レビュー出席 | 当日確認 | 学習者本人が出席すること |

自動テストの直近結果は **22 passed、14 subtests passed** です。
ただし、テストが通ることと、本人が各設計を説明できることは別の確認です。

## 添付マップの実測ターン数

基準値は「参考ターゲット」として扱い、Challengerの記録は別枠で記載します。

| 区分 | マップ | 実測 | 参考値 | 判定 |
|---|---|---:|---:|---|
| Easy | Linear path | 4 | 6以下 | 達成 |
| Easy | Simple fork | 5 | 6以下 | 達成 |
| Easy | Basic capacity | 6 | 8以下 | 達成 |
| Medium | Dead end trap | 8 | 15以下 | 達成 |
| Medium | Circular loop | 16 | 20以下 | 達成 |
| Medium | Priority puzzle | 7 | 12以下 | 達成 |
| Hard | Maze nightmare | 14 | 45以下 | 達成 |
| Hard | Capacity hell | 18 | 60以下 | 達成 |
| Hard | Ultimate challenge | 26 | 35以下 | 達成 |
| Challenger | The Impossible Dream | 43 | 記録41 | 2ターン差 |

Challengerは完走しますが、READMEにある「41-turn record」には届きません。
このマップではstartから出るconnectionの容量が1です。最後のドローンが
startから出られるのは最短でも25ターン目で、その後のルートが18ターン必要な
ため、このシミュレーションの結果は43ターンです。提出時は、記録達成と
完走を混同せず「完走するが記録未達」と説明してください。

## レビュー当日のデモ順

1. 出席したうえで、提出リポジトリのルートとREADMEを見せる。
2. `make run MAP=easy/01_linear_path.txt` で基本動作を示す。
3. stdoutの1行が1ターンであること、待機ドローンが出力されないことを示す。
4. `make test` と `make lint` を実行する。
5. restricted、容量制限、複数経路を含むテストやマップを説明する。
6. `--visual` と `--capacity-info` はstderrに出ることを見せる。
7. 難しいケースや未達目標を尋ねられたら、実測値と制約を正直に説明する。

## 10分ライブコーディング課題への準備

課題例の `--capacity-info` はすでに実装されています。実装箇所を短時間で
案内できるように、次の流れを自分で追ってください。

1. `srcs/fly_in/cli.py` の `build_parser()` がCLIフラグを登録する。
2. `main()` がその値を `Config` に渡し、マップを解析してシミュレーションする。
3. `Simulator` が各ターンの `TurnReport` にzone occupancyとconnection使用量を
   保存する。
4. `Renderer.render_capacity()` が `Y/Z` 形式で容量を表示する。
5. `main()` がその表示をターンごとに呼び出す。
6. `tests/test_cli.py` がstdoutの通常ログを変えず、stderrに容量情報が出ることを
   検証する。

実演例:

```bash
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt --capacity-info
```

すでに完成したフラグを見せるだけでなく、レビュー担当者から別の小変更を
求められた場合に備え、引数追加・表示処理・テストの3箇所を自分で変更できる
よう練習してください。課題例が事前に実装済みであることを、当日の変更実績と
して説明してはいけません。

## 想定質問と、自分で答えるための要点

### なぜ独自のグラフを作りましたか？

課題でグラフ処理ライブラリが禁止されているためです。zoneを名前から引ける
辞書、connectionを順序に依存しない`frozenset`で引く辞書、隣接先一覧である
`adjacency`を組み合わせています。connectionは双方向です。

### Dijkstraをどのように使っていますか？

goalを始点にして、各zoneからgoalまでの残り評価コストを計算します。
restrictedへの移動には2、priorityには0.8、normalには1を使います。この値は
シミュレーションの実ターン数ではなく、次のzoneを選ぶための評価値です。

### BFSもあるのに、なぜターンごとにrouteを割り当てないのですか？

BFSは上限付きの候補routeを集める補助処理です。実際の移動は固定routeではなく、
各ターンに現在位置からDijkstra距離が小さくなる隣接zoneを選びます。混雑して
動けないときは待ち、次のターンに再評価します。

### 容量はどのタイミングで確認しますか？

同じターンに出ていく移動を`projected` occupancyから減らし、その後に入る
移動を加味します。connectionはターン内の使用数を数え、上限に達した候補を
選びません。restricted移動は到着zoneの空きを予約して、次のターンに必ず到着
させます。

### restricted移動を2ターンとしてどう出力しますか？

進入したターンは`A-B`形式のconnection名と`is_transit=True`を出力し、次の
ターンにrestricted zone名を出力します。移動中のドローンはその間、次の行動
候補になりません。

### 最適なターン数を保証しますか？

保証しません。Dijkstraはzone種別に基づく残り評価を作りますが、複数ドローンの
容量競合を含む全体スケジュールを最適化する探索ではありません。現在は決定的な
greedy next-hop方式で、レビュー時は「全マップで最適」と言わず、実測結果と
制約を説明します。

### 計算量はどれくらいですか？

zone数を`V`、connection数を`E`とすると、ヒープを使うDijkstraはおおむね
`O((V + E) log V)`、メモリは`O(V + E)`です。BFSの単純経路列挙は候補経路数が
多いグラフで指数的になり得るため、`max_routes`で保存数を制限しています。
シミュレーションはターン数、ドローン数、各zoneの隣接数に応じて増えます。

### 視覚表示の色はすべての値に対応していますか？

既知の色名はANSI色に対応し、zone typeごとにデフォルト色も選びます。
課題のcolor値は任意の単語を許すため、未登録の色名には色コードを付けず、
ラベル自体は表示します。「任意の色名をすべて正確に色再現する」とは説明
しないでください。

### エラーはどのように利用者へ届きますか？

パーサは行番号と理由を含む`ParseError`を発生させます。CLIは想定される
`FlyInError`をstderrへ表示して、終了コード1を返します。到達可能な経路が
ない場合は`PathfindingError`、ターン安全上限を超えた場合は`SimulationError`
です。

## 最後の自己確認

- [ ] コードを見ずに、入力から出力までのデータの流れを説明できる。
- [ ] capacity確認時の`projected`とreservationの意味を説明できる。
- [ ] restricted移動の「出発・移動中・到着」の順を説明できる。
- [ ] greedy方式が最適性を保証しない理由を説明できる。
- [ ] 22テストの代表例を自分で再実行できる。
- [ ] 未追跡ファイルを含めてGit提出物を確認した。
- [ ] Challengerは43ターンで、41ターン記録には未達だと正確に説明できる。
- [ ] AI支援を受けた範囲を隠さず、理解したうえで責任を持てる。

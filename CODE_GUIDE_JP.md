# Fly-in コード解説

この資料は、レビュー担当者にコードを案内するときの順番に沿っています。
細部を丸暗記するより、入力がどのオブジェクトに変わり、各ターンでどの状態が
更新され、最後にどう表示されるかを説明できることが大切です。

## 全体の流れ

```text
python -m fly_in MAP
        |
        v
__main__.py -> cli.main()
        |
        +-> MapParser.parse() -> (Graph, drone_count)
        |
        +-> Simulator(graph, drone_count, config)
        |       |
        |       +-> PathFinder: 距離と候補routeを事前計算
        |       +-> turnごとの移動、capacity、restricted移動を管理
        |       +-> list[TurnReport]を返す
        |
        +-> Renderer: stdoutの通常ログ / stderrのvisual・capacity情報
```

入口は`srcs/fly_in/__main__.py`です。CLIの引数解析は`cli.py`、入力形式の検証は
`parser.py`、移動先評価は`pathfinder.py`、状態を進めるのは`simulator.py`、
表示は`rendering.py`が担当します。共有するデータの型は`models.py`、設定は
`config.py`、想定エラーの階層は`errors.py`にあります。

## 1. モデルと設定

### `models.py`

主なクラスはデータを保持するdataclassです。

- `Zone`: 名前、座標、zone種別、色、zone容量
- `Connection`: 両端zoneとconnection容量
- `Graph`: zone辞書、connection辞書、隣接リスト、startとgoal
- `Drone`: 識別子、現在地、直前のzone、到着状態、移動中状態、待機数
- `TransitState`: restricted zoneへの移動で、出発地・到着地・接続を保持
- `Move`: 1ターンに出力する移動
- `TurnReport`: 1ターン分の移動・occupancy・link使用数・位置
- `ZoneType`: `normal`、`restricted`、`priority`、`blocked`のEnum

connection辞書のキーは`frozenset({A, B})`です。通常のsetと違い変更不可で、
`A-B`と`B-A`を同じキーとして検索できます。Graph自体がクラスですが、内部の
対応表にはPythonの辞書を利用しています。

`Route`や`TurnState`もモデルにあります。現状の移動選択は`Route`にドローンを
固定する設計ではなく、`PathFinder.next_zones()`を各ターンに使います。
`TurnState`も現在のsimulation実装の中心状態ではありません。クラスが定義
されていることと、全機能がそのクラスを経由することは区別して説明します。

### `config.py`

`Config`にCLI設定と評価コストをまとめます。初期値はnormal `1.0`、priority
`0.8`、restricted `2.0`です。`resolve_max_routes()`は候補routeの上限を
`min(100, max(10, drones * 2, zones, connections))`で決め、
`resolve_max_turns()`は安全停止ターン数を決めます。

`priority_bonus`や`backtrack_penalty`なども定義されていますが、現状の
`PathFinder` / `Simulator`はこれらの係数をすべて使用してはいません。
説明するときは「設定値がある」ことと「現在のアルゴリズムで使っている」ことを
混同しないでください。

## 2. 入力をGraphにする

`parser.py`の`MapParser.parse(path)`がUTF-8で読み込み、`parse_text()`が
テキストを検証します。

1. `#`以降をコメントとして取り除き、空行を無視する。
2. 最初の有効行で`nb_drones`を正の整数として読む。
3. 正規表現で`start_hub`、`end_hub`、`hub`の定義を識別する。
4. zone名、重複、metadata、種別、容量を検証して`Zone`にする。
5. connectionの両端が既に定義済みかを確認する。
6. `frozenset`をkeyにconnectionの重複を検出し、両方向の隣接リストを作る。
7. startとendが1つずつそろっているか確認し、`(Graph, drone_count)`を返す。

metadataの解析は`_metadata()`、容量の整数チェックは`_positive_integer()`に
分けています。`ParseError`には原因と行番号を含め、ファイル読み込み失敗も
`ParseError`に変換します。

レビュー時の説明例:

> 入力行を正規表現でzone定義とconnection定義に分けます。zoneを先に登録し、
> connectionは既存zoneだけを参照できるよう検査します。双方向connectionの
> 重複は、端点を`frozenset`にして順序に依存しないkeyで判定します。

## 3. 経路情報を計算する

`PathFinder`は初期化時に`_distances_to_goal()`を呼び、goalを起点に
Dijkstraの距離表を作ります。

```text
distances[zone] = zoneからgoalまでの評価コスト
```

priorityへの進入は`0.8`、normalは`1.0`、restrictedは`2.0`として評価します。
blocked zoneはDijkstraの探索から除外します。goalから逆向きに探索するとき、
隣接zoneへのrelaxationに現在zoneへの進入コストを足すことで、元の移動方向の
destination costを評価しています。

`next_zones(current_zone)`は隣接zoneから、距離が現在より小さくなる候補だけを
返します。候補は残り距離、進入コスト、zone容量、名前で安定して並べます。
これが毎ターンのgreedyなnext-hop選択に使われます。

`find_routes(max_routes)`はstartからの単純routeをBFSで集めます。route内の
再訪を避け、到達可能でblockedでないzoneだけをたどり、結果を評価コスト順に
並べます。これは候補routeの事前計算ですが、現在の`Simulator`はこのroute一覧を
各ドローンへの固定割り当てには使いません。`--max-routes`は候補収集数に影響
しますが、現状のnext-hop候補そのものを絞り込む設定ではありません。

## 4. ターンを進める

`Simulator.__init__()`はPathFinderと候補routeを作成し、D1からドローンを作って
全機をstartに置きます。`run()`はターンを繰り返し、全機が到着すれば
`TurnReport`一覧を返します。安全上限を超えたら`SimulationError`です。

### `_run_turn()`の処理順

1. 前ターンにrestricted移動を始めた機体を到着処理対象として集める。
2. 現在のzone occupancyから、このターン終了時に向けた`projected`数を作る。
3. restricted移動中の機体を予約済みzoneへ到着させ、予約を解除する。
4. 到着済み・移動中でない機体を、goalまでの距離、待機ターン、IDで並べる。
5. 各機体の候補next-hopを確認する。
6. connectionの残り容量を確認する。
7. restricted zoneなら到着容量を予約してTransitStateを作る。
8. その他のzoneなら、同ターンに出る機体も反映した`projected`容量を確認する。
9. 移動・到着状態を更新し、capacityを再検証してTurnReportを返す。

### capacity管理

`projected`はこのターンの出入りを順に反映するzone人数です。機体がzoneを出ると
減り、入ると増えます。そのため、出発で空いた枠を同じターンに別の機体が使え
ます。`start_name`と`goal_name`は容量例外として判定対象外です。

restrictedへの進入は到着までzoneにはいませんが、到着先のcapacityを先に
`next_reservations`へ記録します。`TransitState`は接続を保持し、次のターンに
必ず到着させます。connection使用数は`Counter[frozenset[str]]`で集計し、
逆方向移動も同じkeyを共有します。

最後の`_validate_capacities()`は、zoneの実人数・予約数とrestricted移動中の
connection人数を検証します。想定外の超過があれば、成功したように続行せず
`SimulationError`を発生させます。

### 現在の方針とtrade-off

この実装は毎ターン、残り距離を減らす候補を優先するgreedy方式です。容量競合は
候補を順番に検査し、入れない場合は別候補を試します。単純で追いやすく、添付
EasyからHardまでのマップを実行できます。一方、全ドローンの先読みスケジュール
を探索していないため、任意のグラフで最小ターン数を保証するものではありません。

また、ドローンの並び順は距離を待機時間より先に比較します。したがって、同じ
距離のドローン間では長く待った機体が優先されますが、待機時間が長ければ常に
他のすべてより優先される仕様ではありません。

## 5. 出力とCLI

`cli.py`の`build_parser()`がMAP、`--visual`、`--capacity-info`、`--max-routes`、
`--max-turns`を受け取ります。`main()`はConfigを組み立て、Parser、Simulator、
Rendererの順に呼び出します。想定された`FlyInError`はstderrに表示し、終了値1を
返します。

`Renderer.render()`は各TurnReportの移動を`D<ID>-<destination>`にしてstdoutへ
出力します。restricted移動開始時はconnection名をdestinationにします。
`render_visual()`と`render_capacity()`はstderr向けです。標準の移動ログと
診断表示が混ざらないため、採点用出力を保てます。

`--capacity-info`はこの構成です。

```text
CLI引数 -> Config.capacity_info
        -> main()の各TurnReportループ
        -> Renderer.render_capacity()
        -> stderrにzoneとconnectionの使用量
```

## 6. テストの見方

`tests/`はunittest形式で書かれ、pytestで実行します。`pytest.ini`が`srcs`を
import pathに設定します。

- `test_parser.py`: 正常metadata、デフォルト値、コメント、不正値、欠落、
  重複、未定義接続先。
- `test_pathfinder.py`: blocked回避、priorityの評価、到達不能、
  restrictedコスト。
- `test_simulator.py`: 基本移動、zone/link容量、複数経路、restrictedの
  2ターン、安全上限。
- `test_rendering.py`: 通常ログ形式、容量表示、位置・色のvisual表示。
- `test_cli.py`: `--capacity-info`のstdout/stderr分離と不正入力の終了値。

実行コマンド:

```bash
make test
make lint
```

直近の記録は22テスト成功、flake8成功、mypy成功です。テスト成功は実装の全ての
入力組合せや最適性を証明するものではありません。

## 7. 口頭で2分説明する例

> まずParserがマップを検証し、ZoneとConnectionからGraphを作ります。
> PathFinderはグラフライブラリを使わず、隣接リスト上でDijkstraを実行して
> 各zoneからgoalまでの評価距離を作ります。Simulatorはこの距離が減る隣接zoneを
> 毎ターンの候補にし、connection容量と、出入りを反映したzone容量をチェック
> します。restricted zoneへの移動は接続上のTransitStateとして記録し、次の
> ターンに到着させます。各ターンの結果はTurnReportにまとめ、Rendererが通常
> ログをstdout、visualやcapacity情報をstderrへ出します。これは全体最適を
> 保証する探索ではなく、説明しやすく決定的なgreedy next-hop方式です。

この説明を自分の言葉で話し、聞かれた箇所を実際の関数とテストで示せるように
してください。

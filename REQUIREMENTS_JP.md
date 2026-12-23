# Fly-in 要件定義書

## 1. 目的

Fly-in は、マップファイルに定義されたゾーンネットワーク上で、複数のドローンを `start_hub` から `end_hub` まで移動させるターン制シミュレーションプログラムである。

プログラムは、ゾーン容量、接続容量、ゾーンタイプ、移動コストを守りながら、全ドローンをできるだけ少ないターン数で goal に到着させる。

本実装では、固定ルート方式ではなく、各ターンで現在位置から最良の次ゾーンを選ぶ **next-hop 方式** を主方針とする。

## 2. 必須要件

- Python 3.10 以降で実装する。
- 完全にオブジェクト指向で設計する。
- `networkx` などのグラフ処理ライブラリは使用しない。
- `flake8` と `mypy` に通す。
- 関数・クラスには型ヒントと docstring を付ける。
- パーサ、経路探索、シミュレーション、出力、視覚表示を含める。
- `Makefile` を用意する。
- 英語の提出用 `README.md` を用意する。

### 2.1 CLI仕様

CLI は以下の形式で実行する。

```bash
python -m fly_in MAP
python -m fly_in MAP --visual
python -m fly_in MAP --max-routes 50
python -m fly_in MAP --max-turns 1000
```

実装パッケージは `srcs/fly_in/` 配下に置くため、Makefile では `PYTHONPATH=srcs` を付けて実行する。手動実行する場合は以下の形式も許可する。

```bash
PYTHONPATH=srcs python -m fly_in MAP
```

| 引数 | 意味 |
| --- | --- |
| `MAP` | 読み込むマップファイル |
| `--visual` | visualモードを有効にする |
| `--max-routes N` | BFSで収集する候補経路数の上限を上書きする |
| `--max-turns N` | シミュレーション安全停止ターン数を上書きする |

`MAP` が指定されていない場合、CLI はエラーを表示して終了する。

### 2.2 ファイル構成

実装は以下の構成を基本とする。

```txt
srcs/
  fly_in/
    __init__.py
    __main__.py
    cli.py
    config.py
    errors.py
    models.py
    parser.py
    pathfinder.py
    simulator.py
    rendering.py
tests/
  test_parser.py
  test_pathfinder.py
  test_simulator.py
  test_rendering.py
requirements.txt
Makefile
README.md
```

`srcs/fly_in/` はアプリケーション本体、`tests/` はテスト、ルート直下は実行・提出用ファイルを置く場所とする。

```txt
srcs/fly_in/
  __init__.py
  __main__.py
  cli.py
  config.py
  errors.py
  models.py
  parser.py
  pathfinder.py
  simulator.py
  rendering.py
```

| ファイル | 役割 | 実装する内容 |
| --- | --- | --- |
| `srcs/fly_in/__init__.py` | パッケージ初期化 | バージョンや公開APIが必要になった場合だけ置く。基本は空でよい |
| `srcs/fly_in/__main__.py` | `python -m fly_in` の入口 | `cli.main()` を呼び出すだけの薄いエントリーポイント |
| `srcs/fly_in/cli.py` | CLI引数処理、例外捕捉、実行制御 | `MAP`, `--visual`, `--max-routes`, `--max-turns` を受け取り、parse、pathfinding、simulation、rendering を順番に呼ぶ。`ParseError` / `SimulationError` を捕捉して stderr に出す |
| `srcs/fly_in/config.py` | 設定値、スコア係数、デフォルト値 | `Config` クラス、`normal_cost`, `priority_cost`, `restricted_cost`, `backtrack_penalty`, `max_turns` 初期式、`max_routes` 初期式を定義する |
| `srcs/fly_in/errors.py` | 例外クラス | `FlyInError`, `ParseError`, `PathfindingError`, `SimulationError` を定義する。`ParseError` は行番号と理由を保持できる形にする |
| `srcs/fly_in/models.py` | ドメインモデル | `ZoneType`, `Zone`, `Connection`, `Graph`, `Drone`, `TransitState`, `Route`, `Move`, `TurnState` を定義する。辞書の値として使うクラス群をここに集約する |
| `srcs/fly_in/parser.py` | マップファイルのパース | ファイルを行単位で読み、コメント除去、metadata解析、zone生成、connection生成、重複チェック、未定義zoneチェックを行い、`Graph` と `nb_drones` を返す |
| `srcs/fly_in/pathfinder.py` | 経路情報の事前計算 | BFSで候補経路を複数収集し、Dijkstraで各zoneからgoalまでの距離スコアを作る。候補経路のスコアリングとボトルネック検出もここで行う |
| `srcs/fly_in/simulator.py` | next-hop シミュレーション | ドローンを生成し、各ターンで評価順を決め、next-hop候補をスコアリングし、zone/link capacity、restricted移動、待機、到着済み処理、`max_turns` を管理する |
| `srcs/fly_in/rendering.py` | 通常出力とvisual出力 | 通常モードでは `D<ID>-<destination>` の行を作る。visualモードではゾーン状態、ドローン位置、移動ログを色付きで stderr に出す |
| `tests/test_parser.py` | パーサテスト | 正常入力、metadata、コメント、重複、未定義zone、不正値、行番号付きエラーを検証する |
| `tests/test_pathfinder.py` | 経路探索テスト | blocked回避、loop防止、Dijkstra距離、priority/restricted評価、max_routesの自動決定を検証する |
| `tests/test_simulator.py` | シミュレーションテスト | zone/link capacity、restricted 2ターン、start/end例外、next-hopの往復抑制、`max_turns` を検証する |
| `tests/test_rendering.py` | 出力テスト | 通常出力形式、turn 0非表示、restricted connection名、visualとstdout分離を検証する |
| `requirements.txt` | 依存関係 | `flake8`, `mypy`, `pytest` を記載する。グラフ処理ライブラリは入れない |
| `Makefile` | 開発コマンド | `install`, `run`, `debug`, `clean`, `lint` を定義する |
| `README.md` | 提出用README | 英語で、概要、実行方法、アルゴリズム、visual、AI利用、参考資料を書く |

### 2.3 例外クラス

例外は以下の階層で定義する。

```txt
FlyInError
  ParseError
  PathfindingError
  SimulationError
```

| 例外 | 用途 |
| --- | --- |
| `FlyInError` | プロジェクト共通の基底例外 |
| `ParseError` | 入力ファイルの形式・意味エラー |
| `PathfindingError` | goal 到達経路がない等の経路探索エラー |
| `SimulationError` | シミュレーション中の矛盾・安全停止 |

`ParseError` には可能な限り行番号と原因を含める。

## 3. 入力仕様

入力は `.txt` のマップファイルである。

```txt
nb_drones: 3

start_hub: start 0 0 [color=green max_drones=3]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [zone=priority color=cyan]
hub: path_b 2 -1 [zone=normal color=blue]
end_hub: goal 3 0 [color=red max_drones=3]

connection: start-junction [max_link_capacity=1]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

### 3.1 定義行

- `nb_drones`: ドローン数。
- `start_hub`: 開始ゾーン。1つだけ必要。
- `end_hub`: 目的地ゾーン。1つだけ必要。
- `hub`: 通常ゾーン。
- `connection`: 2つのゾーンをつなぐ双方向接続。
- `#` から行末まではコメントとして無視する。
- 空行は無視する。
- 行中コメントも許可する。

例:

```txt
hub: a 1 0 [color=blue] # this is a comment
```

### 3.2 ゾーンメタデータ

`start_hub`、`end_hub`、`hub` では以下のメタデータを扱う。

| key | 意味 | デフォルト |
| --- | --- | --- |
| `zone` | ゾーンタイプ | `normal` |
| `color` | visual 表示用の色 | なし |
| `max_drones` | 同時に入れるドローン数 | `1` |

`zone` は以下の4種類のみ有効である。

| zone type | 意味 |
| --- | --- |
| `normal` | 移動コスト1ターン |
| `restricted` | 入るのに2ターン必要 |
| `priority` | 移動コスト1ターン。経路選択で優先 |
| `blocked` | 立入禁止 |

`start_hub` と `end_hub` は zone として定義されるが、capacity については例外扱いにする。`start_hub` は初期状態で全ドローンを収容でき、`end_hub` は到着した全ドローンを収容できる。

### 3.3 接続メタデータ

`connection` では以下のメタデータを扱う。

| key | 意味 | デフォルト |
| --- | --- | --- |
| `max_link_capacity` | 同じターンにその接続を通れるドローン数 | `1` |

## 4. エラー条件

パース時のエラーは `ParseError` として raise する。

### 4.1 `nb_drones`

- 1行目に `nb_drones` がない。
- 値が整数ではない。
- 値が0以下。

### 4.2 行形式

- 未知の prefix がある。
- 必要な項目数が足りない。
- 余計な項目がある。
- コメントと空行以外で解釈できない行がある。
- パースエラーには行番号と原因を含める。

### 4.3 ゾーン定義

- `start_hub` が存在しない。
- `start_hub` が複数ある。
- `end_hub` が存在しない。
- `end_hub` が複数ある。
- ゾーン名が重複している。
- ゾーン名に `-` が含まれる。
- ゾーン名に空白が含まれる。
- x/y 座標が整数ではない。
- `start_hub` または `end_hub` が `zone=blocked` になっている。

### 4.4 メタデータ

- `[]` の形式が壊れている。
- `key=value` 形式ではない。
- 同じ key が重複している。
- 未知の key がある。
- `zone` が `normal`、`restricted`、`priority`、`blocked` 以外。
- `max_drones` が正の整数ではない。
- `max_link_capacity` が正の整数ではない。
- ゾーン定義に `max_link_capacity` が指定されている。
- 接続定義に `zone`、`color`、`max_drones` が指定されている。

### 4.5 接続定義

- `connection: A-B` 形式ではない。
- 接続先ゾーンが定義されていない。
- `A-A` の自己接続。
- 同じ接続が重複している。
- 逆順の接続が重複している。

### 4.6 実行時エラー

シミュレーション開始前または実行中のエラーは `SimulationError` として raise する。

- start から goal に到達可能な経路が存在しない。
- 全候補が `blocked` 等で無効。
- 安全上限ターンを超えても全ドローンが到着しない。
- 内部処理で zone capacity 違反が発生した。
- 内部処理で link capacity 違反が発生した。
- `restricted` 移動の到着処理に矛盾が発生した。

## 5. 内部データ構造

内部データは辞書型を中心に管理する。ただし、完全 OOP 要件を満たすため、辞書に格納する値はクラスインスタンスとする。

### 5.1 主な辞書

```txt
zones: dict[str, Zone]
connections: dict[frozenset[str], Connection]
adjacency: dict[str, list[str]]
drones: dict[int, Drone]
occupancy: dict[str, set[int]]
```

### 5.2 クラス設計

| クラス | 役割 | 持つもの |
| --- | --- | --- |
| `ZoneType` | ゾーンタイプの enum | `NORMAL`, `RESTRICTED`, `PRIORITY`, `BLOCKED` |
| `Zone` | 1つのゾーン | `name`, `x`, `y`, `zone_type`, `color`, `max_drones` |
| `Connection` | 双方向接続 | `zone_a`, `zone_b`, `max_link_capacity` |
| `Graph` | マップ全体 | `zones`, `connections`, `adjacency`, `start_name`, `goal_name` |
| `Drone` | ドローン状態 | `id`, `current_zone`, `previous_zone`, `delivered`, `in_transit` |
| `TransitState` | restricted 移動中状態 | `from_zone`, `to_zone`, `remaining_turns`, `connection_key` |
| `Route` | BFSで得た候補経路 | `zones`, `cost`, `score`, `bottleneck_score` |
| `Move` | 1つの移動ログ | `drone_id`, `destination`, `is_transit` |
| `TurnState` | 1ターン内の予定 | `entering`, `leaving`, `link_usage`, `moves` |
| `Parser` | 入力パース | ファイルから `Graph` と `nb_drones` を生成 |
| `PathFinder` | 経路情報の計算 | BFS候補探索、Dijkstra距離計算、スコアリング |
| `Simulator` | ターン制実行 | next-hop 選択、capacity管理、restricted処理 |
| `Renderer` | 通常出力 | `D<ID>-<destination>` 形式に変換 |
| `Visualizer` | visual 出力 | 色付きゾーン状態と移動ログを表示 |
| `Config` | 設定値 | `max_routes`, `max_turns`, `visual`, スコア係数 |

### 5.3 クラスの型定義イメージ

`models.py` では、データ保持が主目的のクラスは `@dataclass` を使う。種類を表す `ZoneType` は `Enum` を使う。

基本型:

```txt
str         文字列
int         整数
float       小数を含む評価値
bool        真偽値
str | None  文字列または値なし
list[T]     順序付きの複数要素
set[T]      重複なしの集合
dict[K, V]  key から value を引く辞書
frozenset[T] 変更できない集合。connection key に使う
```

`ZoneType`:

```txt
NORMAL = "normal"
RESTRICTED = "restricted"
PRIORITY = "priority"
BLOCKED = "blocked"
```

| 値 | 表すもの |
| --- | --- |
| `NORMAL` | 通常ゾーン。移動コストは1ターン |
| `RESTRICTED` | 制限ゾーン。入るのに2ターンかかる |
| `PRIORITY` | 優先ゾーン。移動コストは1ターンだが経路選択で優遇する |
| `BLOCKED` | 立入禁止ゾーン。ドローンは入れない |

`Zone`:

```txt
name: str
x: int
y: int
zone_type: ZoneType
color: str | None
max_drones: int
```

| フィールド | 表すもの |
| --- | --- |
| `name` | ゾーン名。`connection` から参照される識別子 |
| `x` | visual表示用のx座標。移動可否や移動コストには直接使わない |
| `y` | visual表示用のy座標。移動可否や移動コストには直接使わない |
| `zone_type` | `normal`, `restricted`, `priority`, `blocked` の種別 |
| `color` | visual表示用の色。指定がなければ `None` |
| `max_drones` | そのゾーンに同時に入れるドローン数。start/end は例外的に全ドローン許容 |

`Connection`:

```txt
zone_a: str
zone_b: str
max_link_capacity: int
```

| フィールド | 表すもの |
| --- | --- |
| `zone_a` | 接続の片側のゾーン名 |
| `zone_b` | 接続のもう片側のゾーン名 |
| `max_link_capacity` | 同じターンにこの接続を通れるドローン数 |

`Connection` は双方向接続なので、`frozenset[str]` の key を返せるようにする。

```txt
connection_key: frozenset[str]
```

`connection_key` は、`A-B` と `B-A` を同じ接続として扱うための辞書キーである。

`Graph`:

```txt
zones: dict[str, Zone]
connections: dict[frozenset[str], Connection]
adjacency: dict[str, list[str]]
start_name: str
goal_name: str
```

| フィールド | 表すもの |
| --- | --- |
| `zones` | ゾーン名から `Zone` を引く辞書 |
| `connections` | connection key から `Connection` を引く辞書 |
| `adjacency` | 各ゾーンから直接行ける隣接ゾーン名の一覧 |
| `start_name` | `start_hub` のゾーン名 |
| `goal_name` | `end_hub` のゾーン名 |

`adjacency` は移動候補をすぐ取得するための隣接リストである。名前を変える場合は、`next_zones` など「そのゾーンから行ける先」が分かる名前にする。

`Drone`:

```txt
drone_id: int
current_zone: str
previous_zone: str | None
delivered: bool
in_transit: TransitState | None
wait_turns: int
recent_zones: list[str]
```

| フィールド | 表すもの |
| --- | --- |
| `drone_id` | ドローン番号。出力では `D<ID>` になる |
| `current_zone` | 現在いるゾーン名 |
| `previous_zone` | 直前にいたゾーン名。戻り移動のペナルティに使う |
| `delivered` | goal に到着済みかどうか |
| `in_transit` | `restricted` 移動中の状態。移動中でなければ `None` |
| `wait_turns` | 連続で待機しているターン数 |
| `recent_zones` | 直近に訪問したゾーン履歴。next-hop のループ防止に使う |

`TransitState`:

```txt
from_zone: str
to_zone: str
remaining_turns: int
connection_key: frozenset[str]
```

| フィールド | 表すもの |
| --- | --- |
| `from_zone` | restricted 移動を開始したゾーン名 |
| `to_zone` | 到着予定の restricted ゾーン名 |
| `remaining_turns` | 到着までに残っているターン数 |
| `connection_key` | 移動中に使用している接続の key |

`Route`:

```txt
zones: list[str]
cost: float
score: float
bottleneck_score: float
```

| フィールド | 表すもの |
| --- | --- |
| `zones` | start から goal までの候補経路のゾーン名リスト |
| `cost` | zone type を元にした経路コスト |
| `score` | priority、restricted、capacity などを含めた評価スコア |
| `bottleneck_score` | その経路がボトルネックにどれくらい関係するかの評価 |

`Move`:

```txt
drone_id: int
destination: str
is_transit: bool
```

| フィールド | 表すもの |
| --- | --- |
| `drone_id` | 移動したドローン番号 |
| `destination` | 出力先。ゾーン名または restricted 移動中の connection 名 |
| `is_transit` | connection 上を移動中のログかどうか |

`TurnState`:

```txt
entering: dict[str, set[int]]
leaving: dict[str, set[int]]
link_usage: dict[frozenset[str], int]
moves: list[Move]
```

| フィールド | 表すもの |
| --- | --- |
| `entering` | このターンに各ゾーンへ入る予定のドローンID集合 |
| `leaving` | このターンに各ゾーンから出る予定のドローンID集合 |
| `link_usage` | このターンに各connectionを何機が使うか |
| `moves` | このターンに出力する移動ログ一覧 |

### 5.4 到着済みドローンの扱い

ドローンが `end_hub` に到着したら `delivered=True` にする。

- delivered ドローンは以降のシミュレーション対象から外す。
- delivered ドローンは出力にも表示しない。
- goal の capacity 判定には含めない。
- visualモードでは必要に応じて到着済み数を表示する。

## 6. 経路探索方針

本実装では、固定ルート方式ではなく、next-hop 方式を採用する。

ただし、next-hop 判断の質を高めるために、事前計算として以下を行う。

### 6.1 BFSベースの候補経路探索

`PathFinder` は、start から goal までの候補経路を複数収集する。

- connection でつながっているゾーンだけを探索する。
- `blocked` ゾーンは探索しない。
- 同じ経路内で同じゾーンを再訪しない。
- goal に到達した経路のみ候補として保存する。
- 探索爆発を避けるため、候補経路数には上限を設ける。

候補経路数は、マップ規模に応じて決定する。

- zone数が少ない場合は少数の候補に抑える。
- connection数が多く分岐が多い場合は候補を増やす。
- drone数が多い場合は候補を増やす。
- 絶対上限を設ける。

初期式:

```txt
max_routes = min(100, max(10, nb_drones * 2, zone_count, connection_count))
```

`--max-routes` が指定された場合は、その値を使用する。

### 6.2 Dijkstraによる goal 距離スコア

`PathFinder` は、Dijkstra法を用いて各ゾーンから goal までの推定コストを計算する。

この距離スコアは、シミュレーション中に next-hop を選ぶために使う。

スコア用の移動評価は以下を基本とする。

| zone type | スコア用コスト | 実際の移動ターン |
| --- | --- | --- |
| `normal` | `1.0` | 1 |
| `priority` | `0.8` など低め | 1 |
| `restricted` | `2.0` | 2 |
| `blocked` | 探索対象外 | 移動不可 |

`priority` のスコアは、実際に0.8ターンで移動できるという意味ではない。同じ条件なら priority を選びやすくするための評価値である。

### 6.3 ボトルネック検出

特定のゾーン名に依存せず、候補経路とグラフ構造からボトルネックを検出する。

ボトルネック候補:

- 多くの候補経路に含まれるゾーン。
- 出口 connection が少ないゾーン。
- `max_drones` が小さいゾーン。
- 周辺 connection の `max_link_capacity` が小さいゾーン。
- goal 付近の細い通路。

シミュレーションでは、ボトルネック区間を空け続けないように供給しつつ、手前で過剰に詰まらないようにする。

### 6.4 スコア係数の初期値

next-hop のスコアは、Dijkstra の `distance_to_goal` を主軸にする。その他の係数は最初から強くしすぎず、Easy / Medium / Hard の結果を見ながら調整する。

初期値の目安:

| 項目 | 初期値 | 意味 |
| --- | --- | --- |
| `normal_cost` | `1.0` | normal zone への評価コスト |
| `priority_cost` | `0.8` | priority zone への評価コスト |
| `restricted_cost` | `2.0` | restricted zone への評価コスト |
| `priority_bonus` | `0.3` | priority を少し選びやすくする |
| `congestion_penalty` | `1.0` | 混雑している候補を避ける |
| `full_zone_penalty` | 除外 | capacity超過候補はスコア化せず除外 |
| `full_link_penalty` | 除外 | link capacity超過候補はスコア化せず除外 |
| `backtrack_penalty` | `3.0` | 直前ゾーンへ戻る動きを強めに抑える |
| `recent_visit_penalty` | `1.5` | 直近訪問ゾーンへの再訪を抑える |
| `capacity_bonus` | `0.2` | 容量が大きいゾーンを少し優遇 |
| `bottleneck_penalty` | `0.5` | ボトルネック手前の過剰流入を抑える |
| `waiting_priority_bonus` | `0.5` | 長く待っているドローンを優先する |

実際の移動ターンは仕様に従う。スコア係数は経路選択の評価値であり、移動ターンそのものではない。

## 7. 固定ルート方式とnext-hop方式

### 7.1 固定ルート方式

固定ルート方式では、最初に各ドローンへ1本のルートを割り当てる。

```txt
D1: start -> a -> b -> goal
```

ドローンはそのルート上の次ゾーンへ進めるなら進み、進めないなら待機する。

メリット:

- 実装が簡単。
- 説明しやすい。
- 出力が安定しやすい。

デメリット:

- 途中で詰まると待機が増える。
- 別ルートへ逃げにくい。
- Hard / Challenger で最適化しにくい。

### 7.2 next-hop方式

next-hop方式では、ドローンを単一ルートに固定しない。

各ターンで、現在ゾーンから connection でつながっている隣接ゾーンを評価し、最も良い次ゾーンへ移動する。

評価に使う情報:

- goal までの Dijkstra 距離スコア。
- 移動先の zone type。
- zone capacity。
- link capacity。
- 現在の混雑。
- ボトルネック情報。
- 直前ゾーンへ戻るペナルティ。

候補がない場合、ドローンは待機する。

### 7.3 ループ防止

next-hop方式では、毎ターン最良手を選ぶため、何も対策しないと `A -> B -> A -> B` のような往復が起きる可能性がある。

そのため、以下のルールでループを抑制する。

- 直前ゾーンへ戻る移動には `backtrack_penalty` を加える。
- 各ドローンは直近3〜5ターンの訪問履歴を持つ。
- 直近訪問ゾーンへ戻る移動には `recent_visit_penalty` を加える。
- ただし行き止まりから戻る場合や、他に有効候補がない場合は戻りを許可する。
- goal への Dijkstra 距離が悪化する移動には追加ペナルティを与える。

## 8. シミュレーション仕様

### 8.1 基本ルール

- シミュレーションはターン制で進行する。
- 1ターンに複数ドローンを同時に動かせる。
- 各ドローンは1ターンに1回だけ行動する。
- 行動は「隣接ゾーンへ移動」「restricted 移動中の継続」「待機」のいずれか。
- connection がないゾーンへは移動できない。
- `blocked` ゾーンへは移動できない。
- `normal` と `priority` への移動は1ターン。
- `restricted` への移動は2ターン。
- `start_hub` は初期状態で全ドローンを収容できる。
- `end_hub` は到着した全ドローンを収容できる。
- 全ドローンが goal に到着したら終了する。

### 8.2 1ターンの流れ

1. `restricted` 移動中ドローンの到着処理を行う。
2. 現在の occupancy を確認する。
3. ドローン評価順を決める。
4. そのターンで出ていく予定のドローンを考慮する。
5. 各ドローンについて next-hop 候補を評価する。
6. zone capacity と link capacity を満たす移動だけ採用する。
7. 採用した移動を同時に反映する。
8. そのターンの move ログを保存する。
9. 全員 goal なら終了する。

### 8.3 ドローン評価順

毎ターン D1 から順番に評価すると、若いIDのドローンが常に有利になる。そのため、各ターンで評価順を決め直す。

優先順位:

1. `restricted` 移動中で到着処理が必要なドローン。
2. goal に近く、ボトルネック区間内またはその直前にいるドローン。
3. 待機ターン数が長いドローン。
4. Dijkstra 距離が小さいドローン。
5. drone ID が小さいドローン。

この順番により、下流の狭い区間を先に流し、上流から過剰に詰める動きを抑える。

### 8.4 capacity 判定

同一ターン内では、ゾーンから出るドローンによって空いた容量を、同じターンに入るドローンが利用できる。

そのため、capacity は以下の考え方で判定する。

```txt
ターン終了後の人数 = 現在人数 - 出る人数 + 入る人数
```

この値が `max_drones` を超えてはいけない。

connection については、そのターンに同じ connection を通るドローン数が `max_link_capacity` を超えてはいけない。

`start_hub` と `end_hub` は capacity 例外として扱う。start は初期状態で全ドローンを収容でき、goal は到着した全ドローンを収容できる。

### 8.5 同一connectionの逆方向移動

`A -> B` と `B -> A` の同時移動は、同じ connection の `max_link_capacity` を共有する。

例:

```txt
connection: A-B [max_link_capacity=1]
```

この場合、同じターンに `A -> B` と `B -> A` を同時に行うことはできない。同じ connection を2機が使うため、capacity を超える。

```txt
connection: A-B [max_link_capacity=2]
```

この場合、同じターンに `A -> B` と `B -> A` を同時に行える。connection 使用数が2で capacity 以内だからである。

ただし、ターン終了後の zone capacity も同時に満たす必要がある。ゾーンから出るドローンが空けた容量は、同じターンに入るドローンが利用できる。

### 8.6 restricted 移動

移動先が `restricted` の場合、その移動は2ターンかかる。

- 開始ターンではドローンは connection 上にいる。
- 次ターンで必ず restricted zone に到着する。
- connection 上で追加待機はできない。
- restricted 移動中のドローンは他の移動を選べない。

restricted 移動を開始する時点で、次ターンの到着先を予約できるか確認する。到着先に空きが作れない場合、その移動は開始しない。

restricted 移動中の connection 名は、入力と同じ `A-B` 形式で出力する。移動方向がある場合は、出発ゾーンを先にして `from-to` とする。

### 8.7 next-hop選択

各ドローンは、現在ゾーンに隣接するゾーンを候補として評価する。

候補から除外するもの:

- `blocked` ゾーン。
- connection capacity が埋まっている接続。
- zone capacity を超える移動先。
- goal へ到達不能なゾーン。
- 直前ゾーンへ戻るだけの無駄移動。ただし行き止まり回避など必要な場合は許可する。

スコア例:

```txt
score =
    distance_to_goal
  + movement_cost
  + congestion_penalty
  + bottleneck_penalty
  + backtrack_penalty
  - priority_bonus
  - capacity_bonus
```

最もスコアが低い候補へ移動する。候補が存在しない場合は待機する。

### 8.8 安全停止

next-hop方式では、スコア設定やマップ構造によってループや長時間待機が発生する可能性がある。そのため、シミュレーションには安全停止ターン数を設ける。

デフォルト:

```txt
max_turns = max(1000, nb_drones * zone_count * 10)
```

`--max-turns` が指定された場合は、その値を使用する。

`max_turns` を超えても全ドローンが goal に到着しない場合、`SimulationError` を raise する。

## 9. 出力仕様

### 9.1 通常モード

通常モードでは、課題指定の形式のみを出力する。

- 初期状態は出力しない。
- 最初の出力行は turn 1 の移動ログである。
- 1行が1ターン。
- そのターンに移動したドローンのみ表示する。
- 形式は `D<ID>-<destination>`。
- 複数移動はスペース区切り。
- 待機したドローンは出力しない。
- goal 到着後のドローンは出力しない。

例:

```txt
D1-junction
D1-path_a D2-junction
D1-goal D2-path_b
D2-goal
```

restricted 移動中は connection 名を destination として出力できる。

```txt
D1-start-danger
D1-danger
```

### 9.2 visualモード

`--visual` オプションで visual 表示を有効にする。

visualモードでは、各ターンのゾーン状態、ドローン位置、移動ログを色付きターミナル表示する。

例:

```txt
Turn 2
start       : D3
junction    : D2
path_a      : D1
path_b      :
goal        :
Moves       : D1-path_a D2-junction
```

色は metadata の `color` を優先する。未指定の場合は zone type に応じたデフォルト色を使う。

### 9.3 出力先

採点用の通常出力を壊さないため、出力先を分離する。

| 種類 | 出力先 |
| --- | --- |
| 通常モードの移動ログ | stdout |
| visualモードの補助表示 | stderr |
| エラーメッセージ | stderr |

内部では `ParseError` や `SimulationError` を raise する。CLI 層で捕捉し、stderr に表示して非0終了する。

## 10. 開発環境とMakefile

### 10.1 依存関係

本体実装は標準ライブラリを中心にする。

開発用依存関係:

- `flake8`
- `mypy`
- `pytest`

グラフ処理ライブラリは使用しない。

### 10.2 Makefile

以下のターゲットを用意する。

- `install`: `.venv` を作成し、依存関係をインストールする。
- `run`: 指定したマップファイルで実行する。
- `debug`: `pdb` で実行する。
- `clean`: キャッシュを削除する。
- `lint`: `flake8` と `mypy` を実行する。

想定コマンド:

```bash
make install
make run MAP=easy/01_linear_path.txt
make debug MAP=easy/01_linear_path.txt
make lint
make clean
```

## 11. パフォーマンス目標

### 11.1 必須目標

Easy:

- Linear path, 2 drones: 6 turns 以下。
- Simple fork, 3 drones: 6 turns 以下。
- Basic capacity, 4 drones: 8 turns 以下。

Medium:

- Dead end trap, 5 drones: 15 turns 以下。
- Circular loop, 6 drones: 20 turns 以下。
- Priority puzzle, 4 drones: 12 turns 以下。

Hard:

- Maze nightmare, 8 drones: 45 turns 以下。
- Capacity hell, 12 drones: 60 turns 以下。
- Ultimate challenge, 15 drones: 35 turns 以下。

### 11.2 Bonus目標

- Challenger map `The Impossible Dream` を解く。
- 参考記録 41 turns 未満を目指す。

41 turns 未満は bonus / stretch goal として扱う。必須実装では Easy / Medium / Hard の目標達成を優先する。

### 11.3 MVP目標

最初の実装目標は、Easy 3件を正しい形式で完了させることとする。

MVPで満たすもの:

- 正常な入力ファイルを読み込める。
- Easy map 3件で全ドローンが goal に到着する。
- 通常出力が仕様形式になっている。
- zone capacity と link capacity を守る。
- `restricted` の2ターン移動を扱える。

MVP後に、Medium / Hard の性能調整、ボトルネック検出、visualモードを強化する。

## 12. テスト方針

### 12.1 パーサテスト

- 正常な map を読み込める。
- `nb_drones` 不正でエラー。
- start/end 不足でエラー。
- start/end 重複でエラー。
- 未定義 zone への connection でエラー。
- duplicate connection でエラー。
- 不正 metadata でエラー。
- `max_drones=0` でエラー。
- `max_link_capacity=0` でエラー。
- `zone=blocked` の start/end でエラー。
- 行中コメントを無視できる。
- エラーに行番号と原因が含まれる。

### 12.2 経路探索テスト

- `blocked` を通らない。
- dead end を候補にしない。
- loop で無限探索しない。
- priority を含む経路が優先される。
- restricted を高コストとして扱う。
- goal までの Dijkstra 距離が計算される。
- `max_routes` が自動決定される。
- `--max-routes` 指定で候補数を上書きできる。

### 12.3 シミュレーションテスト

- Easy map が完了する。
- zone capacity を超えない。
- link capacity を超えない。
- 同じターンで出た分の zone capacity を同ターンで使える。
- restricted 移動が2ターンになる。
- 待機ドローンは出力されない。
- 全ドローンが goal 到着で終了する。
- start/end が全ドローンを収容できる。
- next-hop が単純往復ループを避ける。
- 長く待機しているドローンが優先される。
- `max_turns` 超過で `SimulationError` になる。
- `A -> B` と `B -> A` が同じ link capacity を共有する。
- goal 到着後のドローンが追跡対象から外れる。

### 12.4 出力テスト

- 通常出力が `D<ID>-<destination>` 形式になる。
- 1ターン1行で出力される。
- visualモードが通常出力と分離される。
- エラーが stderr に表示される。
- turn 0 は出力されない。
- restricted 移動中の connection 名が `from-to` 形式になる。

## 13. 実装優先順位

1. プロジェクト土台を作る。
2. `Zone`、`Connection`、`Graph` などの内部モデルを作る。
3. パーサを作る。
4. Dijkstra 距離スコアを作る。
5. BFS候補経路探索を作る。
6. next-hop シミュレーションを作る。
7. 通常出力を作る。
8. Easy map で検証する。
9. capacity / restricted / blocked のテストを追加する。
10. visualモードを追加する。
11. Medium / Hard の性能調整を行う。
12. README と提出要件を整える。

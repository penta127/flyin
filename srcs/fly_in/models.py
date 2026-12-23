"""Domain models for the Fly-in project."""

from dataclasses import dataclass, field
from enum import Enum


class ZoneType(Enum):
    """ゾーンの種類を表す。

    normal, restricted, priority, blocked の4種類を安全に扱うために使う。

    Values:
        NORMAL: 通常ゾーン。移動コストは1ターン。
        RESTRICTED: 制限ゾーン。入るのに2ターンかかる。
        PRIORITY: 優先ゾーン。移動コストは1ターンだが経路選択で優遇する。
        BLOCKED: 立入禁止ゾーン。ドローンは入れない。
    """

    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"


@dataclass
class Zone:
    """1つのゾーンを表す。

    入力ファイルの start_hub, end_hub, hub で定義される場所を保持する。
    座標は主に visual 表示用で、移動可否は connection によって決まる。

    Attributes:
        name: ゾーン名。connection から参照される識別子。
        x: visual表示用のx座標。移動可否や移動コストには直接使わない。
        y: visual表示用のy座標。移動可否や移動コストには直接使わない。
        zone_type: normal, restricted, priority, blocked の種別。
        color: visual表示用の色。指定がなければ None。
        max_drones: そのゾーンに同時に入れるドローン数。
    """

    name: str
    x: int
    y: int
    zone_type: ZoneType
    color: str | None
    max_drones: int


@dataclass
class Connection:
    """2つのゾーンをつなぐ双方向の接続を表す。

    入力ファイルの connection: A-B に対応する。
    max_link_capacity は同じターンにこの接続を通れるドローン数を表す。

    Attributes:
        zone_a: 接続の片側のゾーン名。
        zone_b: 接続のもう片側のゾーン名。
        max_link_capacity: 同じターンにこの接続を通れるドローン数。
    """

    zone_a: str
    zone_b: str
    max_link_capacity: int


@dataclass
class Graph:
    """マップ全体を表す。

    すべての Zone と Connection をまとめ、start/goal と隣接リストを保持する。
    pathfinder と simulator はこの Graph を参照して移動可能なゾーンを判断する。

    Attributes:
        zones: ゾーン名から Zone を引く辞書。
        connections: connection key から Connection を引く辞書。
        adjacency: 各ゾーンから直接行ける隣接ゾーン名の一覧。
        start_name: start_hub のゾーン名。
        goal_name: end_hub のゾーン名。
    """

    zones: dict[str, Zone]
    connections: dict[frozenset[str], Connection]
    adjacency: dict[str, list[str]]
    start_name: str
    goal_name: str


@dataclass
class Drone:
    """シミュレーション中の1機のドローン状態を表す。

    現在位置、直前位置、goal 到着済みかどうか、restricted 移動中かどうか、
    待機ターン数、直近訪問履歴を保持する。

    Attributes:
        drone_id: ドローン番号。出力では D<ID> になる。
        current_zone: 現在いるゾーン名。
        previous_zone: 直前にいたゾーン名。戻り移動のペナルティに使う。
        delivered: goal に到着済みかどうか。
        in_transit: restricted 移動中の状態。移動中でなければ None。
        wait_turns: 連続で待機しているターン数。
        recent_zones: 直近に訪問したゾーン履歴。next-hop のループ防止に使う。
    """

    drone_id: int
    current_zone: str
    previous_zone: str | None
    delivered: bool
    in_transit: "TransitState | None"
    wait_turns: int
    recent_zones: list[str] = field(default_factory=list)


@dataclass
class TransitState:
    """restricted zone へ移動中の状態を表す。

    restricted zone に入る移動は2ターンかかるため、
    出発地、到着予定地、残りターン数、使用中 connection を保持する。

    Attributes:
        from_zone: restricted 移動を開始したゾーン名。
        to_zone: 到着予定の restricted ゾーン名。
        remaining_turns: 到着までに残っているターン数。
        connection_key: 移動中に使用している接続の key。
    """

    from_zone: str
    to_zone: str
    remaining_turns: int
    connection_key: frozenset[str]


@dataclass
class Route:
    """start から goal までの候補経路を表す。

    BFS で収集した候補ルートと、そのルートのコスト、総合スコア、
    ボトルネックへの関係度を保持する。

    Attributes:
        zones: start から goal までの候補経路のゾーン名リスト。
        cost: zone type を元にした経路コスト。
        score: priority, restricted, capacity などを含めた評価スコア。
        bottleneck_score: その経路がボトルネックにどれくらい関係するかの評価。
    """

    zones: list[str]
    cost: float
    score: float
    bottleneck_score: float


@dataclass
class Move:
    """1ターン内で出力される1つの移動を表す。

    通常移動では destination にゾーン名を入れる。
    restricted 移動中のログでは destination に connection 名を入れる。

    Attributes:
        drone_id: 移動したドローン番号。
        destination: 出力先。ゾーン名または restricted 移動中の connection 名。
        is_transit: connection 上を移動中のログかどうか。
    """

    drone_id: int
    destination: str
    is_transit: bool


@dataclass
class TurnState:
    """1ターン内の移動予定と使用容量を表す。

    entering/leaving でゾーン容量を判定し、link_usage で connection 容量を判定する。
    moves はそのターンに通常出力へ出す移動ログを保持する。

    Attributes:
        entering: このターンに各ゾーンへ入る予定のドローンID集合。
        leaving: このターンに各ゾーンから出る予定のドローンID集合。
        link_usage: このターンに各connectionを何機が使うか。
        moves: このターンに出力する移動ログ一覧。
    """

    entering: dict[str, set[int]]
    leaving: dict[str, set[int]]
    link_usage: dict[frozenset[str], int]
    moves: list[Move]


@dataclass
class TurnReport:
    """Observable result for one completed simulation turn."""

    turn_number: int
    moves: list[Move]
    zone_occupancy: dict[str, int]
    link_usage: dict[frozenset[str], int]
    drone_positions: dict[int, str]

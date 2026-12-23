from dataclasses import dataclass


@dataclass
class Config:
    """実行時設定と next-hop のスコア係数を保持する。

    CLI から受け取った設定値と、経路探索・シミュレーションで使う
    評価用の係数をまとめるためのクラス。

    Attributes:
        visual: visualモードを有効にするかどうか。
        max_routes: BFSで保存する候補経路数の上限。None の場合は自動計算する。
        max_turns: シミュレーションの安全停止ターン数。None の場合は自動計算する。
        normal_cost: normal zone へ入るときの評価コスト。
        priority_cost: priority zone へ入るときの評価コスト。
        restricted_cost: restricted zone へ入るときの評価コスト。
        priority_bonus: priority zone を選びやすくするためのボーナス。
        congestion_penalty: 混雑している候補を避けるためのペナルティ。
        backtrack_penalty: 直前ゾーンへ戻る動きを抑えるためのペナルティ。
        recent_visit_penalty: 直近訪問ゾーンへの再訪を抑えるためのペナルティ。
        capacity_bonus: 容量が大きいゾーンを少し優遇するためのボーナス。
        bottleneck_penalty: ボトルネック手前の過剰流入を抑えるためのペナルティ。
        waiting_priority_bonus: 長く待っているドローンを優先するためのボーナス。
    """

    visual: bool = False
    capacity_info: bool = False
    max_routes: int | None = None
    max_turns: int | None = None

    normal_cost: float = 1.0
    priority_cost: float = 0.8
    restricted_cost: float = 2.0

    priority_bonus: float = 0.3
    congestion_penalty: float = 1.0
    backtrack_penalty: float = 3.0
    recent_visit_penalty: float = 1.5
    capacity_bonus: float = 0.2
    bottleneck_penalty: float = 0.5
    waiting_priority_bonus: float = 0.5

    def resolve_max_routes(
        self,
        drones: int,
        zones: int,
        connections: int,
    ) -> int:
        """経路数の上限を返す。

        CLIで max_routes が指定されていればその値を使う。
        指定がない場合は、ドローン数、ゾーン数、接続数から自動計算する。
        """
        if self.max_routes is not None:
            return self.max_routes
        return min(100, max(10, drones * 2, zones, connections))

    def resolve_max_turns(
        self,
        drones: int,
        zones: int,
        connections: int,
    ) -> int:
        """ターン数の安全上限を返す。

        CLIで max_turns が指定されていればその値を使う。
        指定がない場合は、マップ規模から自動計算する。
        """
        if self.max_turns is not None:
            return self.max_turns
        return max(500, drones * zones * connections * 5)

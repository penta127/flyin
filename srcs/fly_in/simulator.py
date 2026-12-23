"""Capacity-aware, turn-based drone simulation."""

from collections import Counter

from .config import Config
from .errors import SimulationError
from .models import (
    Connection,
    Drone,
    Graph,
    Move,
    TransitState,
    TurnReport,
    ZoneType,
)
from .pathfinder import PathFinder


class Simulator:
    """Move a fleet through a graph while respecting zone and link capacity."""

    def __init__(self, graph: Graph, drone_count: int, config: Config) -> None:
        """Create a simulation for a validated graph."""
        if drone_count <= 0:
            raise ValueError("drone_count must be positive")
        self.graph = graph
        self.drone_count = drone_count
        self.config = config
        self.pathfinder = PathFinder(graph, config)
        route_limit = config.resolve_max_routes(
            drone_count,
            len(graph.zones),
            len(graph.connections),
        )
        self.routes = self.pathfinder.find_routes(route_limit)
        self.drones = [
            Drone(index, graph.start_name, None, False, None, 0)
            for index in range(1, drone_count + 1)
        ]
        self._reservations: Counter[str] = Counter()
        self._connection_names = {
            key: f"{connection.zone_a}-{connection.zone_b}"
            for key, connection in graph.connections.items()
        }

    def run(self) -> list[TurnReport]:
        """Run until every drone is delivered or the safety limit is reached."""
        max_turns = self.config.resolve_max_turns(
            self.drone_count,
            len(self.graph.zones),
            len(self.graph.connections),
        )
        reports: list[TurnReport] = []
        for turn_number in range(1, max_turns + 1):
            report = self._run_turn(turn_number)
            reports.append(report)
            if all(drone.delivered for drone in self.drones):
                return reports
        raise SimulationError(
            f"simulation exceeded the {max_turns}-turn safety limit; "
            f"{sum(not drone.delivered for drone in self.drones)} drone(s) remain"
        )

    def _run_turn(self, turn_number: int) -> TurnReport:
        """Plan and apply one turn, including mandatory restricted arrivals."""
        moves: list[Move] = []
        link_usage: Counter[frozenset[str]] = Counter()
        arrivals: list[Drone] = []

        for drone in self.drones:
            transit = drone.in_transit
            if transit is None:
                continue
            arrivals.append(drone)
            link_usage[transit.connection_key] += 1

        projected = Counter(self._occupancy())
        arrival_ids = {drone.drone_id for drone in arrivals}
        for drone in arrivals:
            transit = drone.in_transit
            if transit is None:
                raise SimulationError("restricted arrival has no transit state")
            projected[transit.to_zone] += 1
            self._reservations[transit.to_zone] -= 1
            drone.current_zone = transit.to_zone
            drone.previous_zone = transit.from_zone
            drone.in_transit = None
            moves.append(
                Move(
                    drone.drone_id,
                    transit.to_zone,
                    False,
                )
            )

        candidates = [
            drone
            for drone in self.drones
            if not drone.delivered
            and drone.in_transit is None
            and drone.drone_id not in arrival_ids
        ]
        candidates.sort(
            key=lambda drone: (
                self.pathfinder.distances[drone.current_zone],
                -drone.wait_turns,
                drone.drone_id,
            )
        )

        next_reservations: Counter[str] = Counter()
        moved_ids: set[int] = set()
        for drone in candidates:
            for next_zone in self.pathfinder.next_zones(drone.current_zone):
                key = frozenset((drone.current_zone, next_zone))
                connection = self.graph.connections.get(key)
                if connection is None:
                    continue
                if link_usage[key] >= connection.max_link_capacity:
                    continue
                zone = self.graph.zones[next_zone]
                if zone.zone_type is ZoneType.RESTRICTED:
                    if next_zone != self.graph.goal_name and (
                        projected[next_zone] + next_reservations[next_zone]
                        >= zone.max_drones
                    ):
                        continue
                    projected[drone.current_zone] -= 1
                    next_reservations[next_zone] += 1
                    drone.in_transit = TransitState(
                        drone.current_zone,
                        next_zone,
                        1,
                        key,
                    )
                    moves.append(
                        Move(
                            drone.drone_id,
                            self._connection_names[key],
                            True,
                        )
                    )
                else:
                    if next_zone != self.graph.goal_name and (
                        projected[next_zone] >= zone.max_drones
                    ):
                        continue
                    projected[drone.current_zone] -= 1
                    if next_zone != self.graph.goal_name:
                        projected[next_zone] += 1
                    drone.previous_zone = drone.current_zone
                    drone.current_zone = next_zone
                    moves.append(Move(drone.drone_id, next_zone, False))
                link_usage[key] += 1
                moved_ids.add(drone.drone_id)
                break

        for zone_name, count in next_reservations.items():
            self._reservations[zone_name] += count
        for drone in self.drones:
            if drone.drone_id in moved_ids or drone.drone_id in arrival_ids:
                drone.wait_turns = 0
            elif not drone.delivered and drone.in_transit is None:
                drone.wait_turns += 1
            if drone.current_zone == self.graph.goal_name and drone.in_transit is None:
                drone.delivered = True

        self._validate_capacities(projected, next_reservations)
        positions = {
            drone.drone_id: (
                self._connection_names[drone.in_transit.connection_key]
                if drone.in_transit is not None
                else drone.current_zone
            )
            for drone in self.drones
            if not drone.delivered
        }
        return TurnReport(
            turn_number=turn_number,
            moves=moves,
            zone_occupancy=dict(self._occupancy()),
            link_usage=dict(link_usage),
            drone_positions=positions,
        )

    def _occupancy(self) -> Counter[str]:
        """Count drones physically inside zones, excluding in-flight drones."""
        return Counter(
            drone.current_zone
            for drone in self.drones
            if not drone.delivered and drone.in_transit is None
        )

    def _validate_capacities(
        self,
        projected: Counter[str],
        new_reservations: Counter[str],
    ) -> None:
        """Reject an invalid state rather than emitting a misleading result."""
        for zone_name, zone in self.graph.zones.items():
            if zone_name == self.graph.start_name or zone_name == self.graph.goal_name:
                continue
            if projected[zone_name] > zone.max_drones:
                raise SimulationError(f"zone capacity exceeded at '{zone_name}'")
            if projected[zone_name] + new_reservations[zone_name] > zone.max_drones:
                raise SimulationError(f"reserved capacity exceeded at '{zone_name}'")
        for key, count in Counter(
            drone.in_transit.connection_key
            for drone in self.drones
            if drone.in_transit is not None
        ).items():
            connection: Connection = self.graph.connections[key]
            if count > connection.max_link_capacity:
                raise SimulationError(
                    f"connection capacity exceeded at "
                    f"'{self._connection_names[key]}'"
                )

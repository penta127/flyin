"""Pathfinding helpers for the custom zone graph."""

from collections import deque
from heapq import heappop, heappush

from .config import Config
from .errors import PathfindingError
from .models import Graph, Route, ZoneType


class PathFinder:
    """Precompute shortest weighted distances and useful candidate routes."""

    def __init__(self, graph: Graph, config: Config) -> None:
        """Create a pathfinder for one map."""
        self.graph = graph
        self.config = config
        self.distances = self._distances_to_goal()
        if graph.start_name not in self.distances:
            raise PathfindingError(
                f"no usable path from '{graph.start_name}' to '{graph.goal_name}'"
            )

    def _entry_cost(self, zone_name: str) -> float:
        """Return the planning cost for entering a zone."""
        zone_type = self.graph.zones[zone_name].zone_type
        if zone_type is ZoneType.RESTRICTED:
            return self.config.restricted_cost
        if zone_type is ZoneType.PRIORITY:
            return self.config.priority_cost
        return self.config.normal_cost

    def _distances_to_goal(self) -> dict[str, float]:
        """Run Dijkstra from the goal over reversed destination costs."""
        distances = {self.graph.goal_name: 0.0}
        queue: list[tuple[float, str]] = [(0.0, self.graph.goal_name)]
        while queue:
            distance, zone_name = heappop(queue)
            if distance != distances[zone_name]:
                continue
            for neighbor in self.graph.adjacency[zone_name]:
                if self.graph.zones[neighbor].zone_type is ZoneType.BLOCKED:
                    continue
                candidate = distance + self._entry_cost(zone_name)
                if candidate < distances.get(neighbor, float("inf")):
                    distances[neighbor] = candidate
                    heappush(queue, (candidate, neighbor))
        return distances

    def find_routes(self, max_routes: int) -> list[Route]:
        """Collect up to ``max_routes`` simple routes in shortest-first order."""
        if max_routes <= 0:
            raise ValueError("max_routes must be positive")
        routes: list[Route] = []
        queue: deque[list[str]] = deque([[self.graph.start_name]])
        while queue and len(routes) < max_routes:
            route = queue.popleft()
            last_zone = route[-1]
            if last_zone == self.graph.goal_name:
                cost = sum(self._entry_cost(name) for name in route[1:])
                routes.append(Route(route, cost, cost, 0.0))
                continue
            neighbors = sorted(
                self.graph.adjacency[last_zone],
                key=lambda name: self.distances.get(name, float("inf")),
            )
            for neighbor in neighbors:
                if neighbor in route or neighbor not in self.distances:
                    continue
                if self.graph.zones[neighbor].zone_type is ZoneType.BLOCKED:
                    continue
                queue.append(route + [neighbor])
        routes.sort(key=lambda route: route.cost)
        return routes

    def next_zones(self, current_zone: str) -> list[str]:
        """Return neighbors that make progress along a shortest route."""
        current_distance = self.distances.get(current_zone)
        if current_distance is None:
            return []
        options = [
            neighbor
            for neighbor in self.graph.adjacency[current_zone]
            if neighbor in self.distances
            and self.distances[neighbor] < current_distance
            and self.graph.zones[neighbor].zone_type is not ZoneType.BLOCKED
        ]
        return sorted(
            options,
            key=lambda name: (
                self.distances[name],
                self._entry_cost(name),
                -self.graph.zones[name].max_drones,
                name,
            ),
        )

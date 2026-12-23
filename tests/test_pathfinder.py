"""Tests for custom graph pathfinding."""

import unittest

from fly_in.config import Config
from fly_in.errors import PathfindingError
from fly_in.models import ZoneType
from fly_in.parser import MapParser
from fly_in.pathfinder import PathFinder


class PathFinderTests(unittest.TestCase):
    """Check shortest-distance planning and blocked-zone handling."""

    def test_avoids_blocked_zones_and_prefers_priority(self) -> None:
        """Choose the lower-cost branch and exclude blocked nodes."""
        map_text = """\
nb_drones: 1
start_hub: start 0 0
hub: ordinary 1 0
hub: preferred 1 1 [zone=priority]
hub: closed 2 0 [zone=blocked]
end_hub: goal 3 0
connection: start-ordinary
connection: ordinary-goal
connection: start-preferred
connection: preferred-goal
connection: ordinary-closed
connection: closed-goal
"""
        graph, _ = MapParser().parse_text(map_text)
        pathfinder = PathFinder(graph, Config())
        self.assertEqual(pathfinder.next_zones("start"), ["preferred", "ordinary"])
        routes = pathfinder.find_routes(10)
        self.assertTrue(all("closed" not in route.zones for route in routes))
        self.assertEqual(routes[0].zones, ["start", "preferred", "goal"])

    def test_reports_disconnected_goal(self) -> None:
        """Raise a pathfinding error when no valid route exists."""
        graph, _ = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\nend_hub: goal 1 0"
        )
        with self.assertRaises(PathfindingError):
            PathFinder(graph, Config())

    def test_restricted_zone_has_higher_planning_cost(self) -> None:
        """Include restricted travel cost in the shortest-distance estimate."""
        graph, _ = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: slow 1 0 [zone=restricted]\nend_hub: goal 2 0\n"
            "connection: start-slow\nconnection: slow-goal"
        )
        pathfinder = PathFinder(graph, Config())
        self.assertEqual(graph.zones["slow"].zone_type, ZoneType.RESTRICTED)
        self.assertEqual(pathfinder.distances["start"], 3.0)


if __name__ == "__main__":
    unittest.main()

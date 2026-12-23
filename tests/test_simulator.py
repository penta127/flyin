"""Tests for turn scheduling and capacity rules."""

import unittest

from fly_in.config import Config
from fly_in.errors import SimulationError
from fly_in.parser import MapParser
from fly_in.simulator import Simulator


class SimulatorTests(unittest.TestCase):
    """Exercise capacities, multi-turn zones, and completion behavior."""

    def test_linear_path_moves_one_drone_per_turn_through_default_zones(self) -> None:
        """Run a simple route and stop as soon as the drone arrives."""
        graph, count = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: middle 1 0\nend_hub: goal 2 0\n"
            "connection: start-middle\nconnection: middle-goal"
        )
        reports = Simulator(graph, count, Config()).run()
        self.assertEqual(
            [[move.destination for move in report.moves] for report in reports],
            [["middle"], ["goal"]],
        )
        self.assertEqual(reports[-1].drone_positions, {})

    def test_zone_and_connection_capacity_limit_simultaneous_moves(self) -> None:
        """Enforce default and explicit capacity for a multi-drone route."""
        graph, count = MapParser().parse_text(
            "nb_drones: 3\nstart_hub: start 0 0\n"
            "hub: narrow 1 0 [max_drones=1]\nend_hub: goal 2 0\n"
            "connection: start-narrow [max_link_capacity=2]\n"
            "connection: narrow-goal [max_link_capacity=2]"
        )
        reports = Simulator(graph, count, Config()).run()
        self.assertEqual(len(reports), 4)
        self.assertLessEqual(
            max(report.zone_occupancy.get("narrow", 0) for report in reports),
            1,
        )
        self.assertTrue(
            all(
                report.link_usage.get(frozenset(("start", "narrow")), 0) <= 2
                for report in reports
            )
        )

    def test_parallel_routes_are_used(self) -> None:
        """Let the fleet use separate branches when both are available."""
        graph, count = MapParser().parse_text(
            "nb_drones: 2\nstart_hub: start 0 0\n"
            "hub: left 1 1\nhub: right 1 -1\nend_hub: goal 2 0\n"
            "connection: start-left [max_link_capacity=2]\n"
            "connection: start-right [max_link_capacity=2]\n"
            "connection: left-goal\nconnection: right-goal"
        )
        reports = Simulator(graph, count, Config()).run()
        first_destinations = {move.destination for move in reports[0].moves}
        self.assertEqual(first_destinations, {"left", "right"})

    def test_explicit_capacity_allows_multiple_drones_on_one_link(self) -> None:
        """Use a high-capacity link and the end zone's unlimited capacity."""
        graph, count = MapParser().parse_text(
            "nb_drones: 3\nstart_hub: start 0 0\nend_hub: goal 1 0\n"
            "connection: start-goal [max_link_capacity=2]"
        )
        reports = Simulator(graph, count, Config()).run()
        self.assertEqual(len(reports), 2)
        self.assertEqual(len(reports[0].moves), 2)
        self.assertEqual(len(reports[1].moves), 1)

    def test_default_link_capacity_is_one(self) -> None:
        """Limit a default-capacity connection to one drone per turn."""
        graph, count = MapParser().parse_text(
            "nb_drones: 2\nstart_hub: start 0 0\n"
            "hub: room 1 0 [max_drones=2]\nend_hub: goal 2 0\n"
            "connection: start-room\nconnection: room-goal"
        )
        reports = Simulator(graph, count, Config()).run()
        self.assertEqual(
            [report.link_usage.get(frozenset(("start", "room")), 0)
             for report in reports],
            [1, 1, 0],
        )

    def test_restricted_movement_takes_two_turns(self) -> None:
        """Log transit first and the zone arrival on the following turn."""
        graph, count = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: slow 1 0 [zone=restricted]\nend_hub: goal 2 0\n"
            "connection: start-slow\nconnection: slow-goal"
        )
        reports = Simulator(graph, count, Config()).run()
        self.assertEqual(reports[0].moves[0].destination, "start-slow")
        self.assertTrue(reports[0].moves[0].is_transit)
        self.assertEqual(reports[1].moves[0].destination, "slow")
        self.assertEqual(reports[2].moves[0].destination, "goal")

    def test_safety_limit_raises_a_clear_simulation_error(self) -> None:
        """Stop with an explicit error when the turn budget is too short."""
        graph, count = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: middle 1 0\nend_hub: goal 2 0\n"
            "connection: start-middle\nconnection: middle-goal"
        )
        with self.assertRaisesRegex(SimulationError, "safety limit"):
            Simulator(graph, count, Config(max_turns=1)).run()


if __name__ == "__main__":
    unittest.main()

"""Tests for map parsing and validation."""

import unittest

from fly_in.errors import ParseError
from fly_in.models import ZoneType
from fly_in.parser import MapParser


VALID_MAP = """\
nb_drones: 3
start_hub: start 0 0 [color=green max_drones=20]
hub: north 1 1 [zone=priority]
hub: south 1 -1
end_hub: goal 2 0
connection: start-north [max_link_capacity=2]
connection: start-south
connection: north-goal
connection: south-goal
"""


class MapParserTests(unittest.TestCase):
    """Check valid map syntax, defaults, and useful errors."""

    def setUp(self) -> None:
        """Create a parser for each test."""
        self.parser = MapParser()

    def test_parses_metadata_defaults_and_comments(self) -> None:
        """Parse the supported map format and apply documented defaults."""
        graph, drone_count = self.parser.parse_text(
            VALID_MAP.replace("nb_drones: 3", "nb_drones: 3 # fleet size")
        )
        self.assertEqual(drone_count, 3)
        self.assertEqual(graph.zones["north"].zone_type, ZoneType.PRIORITY)
        self.assertEqual(graph.zones["south"].max_drones, 1)
        self.assertEqual(
            graph.connections[frozenset(("north", "goal"))].max_link_capacity,
            1,
        )
        self.assertEqual(graph.zones["start"].color, "green")

    def test_rejects_missing_or_malformed_drone_count(self) -> None:
        """Require a positive integer on the first meaningful line."""
        for header in ("start_hub: start 0 0", "nb_drones: many", "nb_drones: 0"):
            with self.subTest(header=header):
                with self.assertRaises(ParseError):
                    self.parser.parse_text(f"{header}\nend_hub: goal 1 0")

    def test_rejects_invalid_zone_type_and_capacity(self) -> None:
        """Reject unknown types and non-positive capacity values."""
        for definition in (
            "hub: a 1 0 [zone=fast]",
            "hub: a 1 0 [max_drones=0]",
            "hub: a 1 0 [max_drones=-1]",
        ):
            with self.subTest(definition=definition):
                with self.assertRaisesRegex(ParseError, "line 3"):
                    self.parser.parse_text(
                        f"nb_drones: 1\nstart_hub: start 0 0\n"
                        f"{definition}\nend_hub: goal 2 0"
                    )

    def test_rejects_missing_start_or_end(self) -> None:
        """Require exactly one start and one goal zone."""
        for text in (
            "nb_drones: 1\nend_hub: goal 1 0",
            "nb_drones: 1\nstart_hub: start 0 0",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ParseError):
                    self.parser.parse_text(text)

    def test_rejects_duplicate_zones_and_connections(self) -> None:
        """Reject duplicate names and duplicate undirected edges."""
        duplicate_zone = (
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: x 1 0\nhub: x 2 0\nend_hub: goal 3 0"
        )
        duplicate_edge = (
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: x 1 0\nend_hub: goal 2 0\n"
            "connection: start-x\nconnection: x-start"
        )
        for text in (duplicate_zone, duplicate_edge):
            with self.subTest(text=text):
                with self.assertRaises(ParseError):
                    self.parser.parse_text(text)

    def test_rejects_undefined_connection_endpoint(self) -> None:
        """Reject connections whose endpoints have not been defined."""
        text = "nb_drones: 1\nstart_hub: start 0 0\nconnection: start-nowhere\n"
        with self.assertRaisesRegex(ParseError, "undefined zone"):
            self.parser.parse_text(text)

    def test_rejects_blocked_start_and_bad_metadata(self) -> None:
        """Reject invalid endpoint types and malformed metadata."""
        for definition in (
            "start_hub: start 0 0 [zone=blocked]",
            "hub: a 1 0 [color]",
            "hub: a 1 0 [zone=normal zone=priority]",
            "hub: a 1 0 [unknown=value]",
        ):
            with self.subTest(definition=definition):
                with self.assertRaises(ParseError):
                    self.parser.parse_text(
                        f"nb_drones: 1\n{definition}\nend_hub: goal 2 0"
                    )


if __name__ == "__main__":
    unittest.main()

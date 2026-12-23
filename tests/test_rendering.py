"""Tests for output formatting and optional turn diagnostics."""

import io
import unittest

from fly_in.config import Config
from fly_in.parser import MapParser
from fly_in.rendering import Renderer
from fly_in.simulator import Simulator


class RenderingTests(unittest.TestCase):
    """Check judge output and human-facing capacity details."""

    def setUp(self) -> None:
        """Build a tiny map and run its simulation."""
        self.graph, drone_count = MapParser().parse_text(
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: middle 1 0 [color=cyan max_drones=2]\n"
            "end_hub: goal 2 0\nconnection: start-middle [max_link_capacity=2]\n"
            "connection: middle-goal"
        )
        self.reports = Simulator(self.graph, drone_count, Config()).run()
        self.renderer = Renderer(self.graph)

    def test_normal_output_contains_only_moves(self) -> None:
        """Keep movement output in the required one-line-per-turn format."""
        output = io.StringIO()
        self.renderer.render(self.reports, output)
        self.assertEqual(output.getvalue(), "D1-middle\nD1-goal\n")

    def test_capacity_info_reports_zone_and_link_usage(self) -> None:
        """Show capacity numbers for every zone and connection."""
        output = io.StringIO()
        self.renderer.render_capacity(self.reports[0], output)
        rendered = output.getvalue()
        self.assertIn("Zone middle: 1/2 drones", rendered)
        self.assertIn("Connection start-middle: 1/2 capacity used", rendered)

    def test_visual_output_shows_positions_and_metadata_color(self) -> None:
        """Show each occupied zone and honor a recognized map color."""
        output = io.StringIO()
        self.renderer.render_visual(self.reports[0], output, use_color=True)
        rendered = output.getvalue()
        self.assertIn("Turn 1", rendered)
        self.assertIn("D1", rendered)
        self.assertIn("\033[36m", rendered)


if __name__ == "__main__":
    unittest.main()

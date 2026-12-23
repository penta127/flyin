"""Tests for command-line behavior."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from fly_in.cli import main


class CliTests(unittest.TestCase):
    """Verify CLI flags preserve machine-readable output."""

    def test_capacity_info_goes_to_stderr_without_changing_moves(self) -> None:
        """Print diagnostics separately from the normal simulation log."""
        map_text = (
            "nb_drones: 1\nstart_hub: start 0 0\n"
            "hub: middle 1 0 [max_drones=2]\nend_hub: goal 2 0\n"
            "connection: start-middle [max_link_capacity=2]\n"
            "connection: middle-goal"
        )
        with tempfile.TemporaryDirectory() as directory:
            map_path = Path(directory) / "map.txt"
            map_path.write_text(map_text, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = main([str(map_path), "--capacity-info"])
        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "D1-middle\nD1-goal\n")
        self.assertIn("Zone middle: 1/2 drones", stderr.getvalue())

    def test_invalid_map_returns_nonzero_with_an_error(self) -> None:
        """Show parser errors on stderr and return a failing status."""
        with tempfile.TemporaryDirectory() as directory:
            map_path = Path(directory) / "invalid.txt"
            map_path.write_text("nb_drones: 0\n", encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = main([str(map_path)])
        self.assertEqual(result, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("drone count must be positive", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

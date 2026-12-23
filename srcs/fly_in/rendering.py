"""Render simulation output and optional terminal feedback."""

import sys
from typing import TextIO

from .models import Graph, TurnReport, ZoneType

_ANSI_COLORS = {
    "black": "30",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "gray": "90",
    "grey": "90",
    "orange": "38;5;208",
    "gold": "38;5;220",
    "brown": "38;5;130",
    "crimson": "38;5;160",
    "darkred": "38;5;88",
    "maroon": "38;5;1",
    "violet": "38;5;177",
    "purple": "38;5;129",
    "lime": "38;5;118",
    "rainbow": "38;5;201",
}


class Renderer:
    """Format turn logs and human-readable simulation state."""

    def __init__(self, graph: Graph) -> None:
        """Create a renderer for the map being simulated."""
        self.graph = graph

    def render(
        self,
        reports: list[TurnReport],
        output: TextIO | None = None,
    ) -> None:
        """Write the judge-friendly one-line-per-turn movement log."""
        target = output if output is not None else sys.stdout
        for report in reports:
            line = " ".join(
                f"D{move.drone_id}-{move.destination}" for move in report.moves
            )
            print(line, file=target)

    def render_visual(
        self,
        report: TurnReport,
        output: TextIO | None = None,
        use_color: bool = True,
    ) -> None:
        """Show zone occupancy and drone positions for one turn."""
        target = output if output is not None else sys.stderr
        print(f"Turn {report.turn_number}", file=target)
        for name, zone in self.graph.zones.items():
            occupants = [
                f"D{drone_id}"
                for drone_id, position in report.drone_positions.items()
                if position == name
            ]
            color = zone.color or self._default_color(zone.zone_type)
            label = f"{name}: {', '.join(occupants) if occupants else '-'}"
            if use_color and color in _ANSI_COLORS:
                label = f"\033[{_ANSI_COLORS[color]}m{label}\033[0m"
            print(label, file=target)
        for drone_id, position in report.drone_positions.items():
            if "-" in position:
                print(f"D{drone_id} in transit: {position}", file=target)
        move_line = " ".join(
               f"D{move.drone_id}-{move.destination}" for move in report.moves
        ) or "none"
        print(
               f"Moves: {move_line}",
               file=target,
        )

    def render_capacity(
        self,
        report: TurnReport,
        output: TextIO | None = None,
    ) -> None:
        """Show occupied zone capacity and used connection capacity."""
        target = output if output is not None else sys.stderr
        print(f"Capacity after turn {report.turn_number}:", file=target)
        for name, zone in self.graph.zones.items():
            if name in {self.graph.start_name, self.graph.goal_name}:
                continue
            used = report.zone_occupancy.get(name, 0)
            print(f"  Zone {name}: {used}/{zone.max_drones} drones", file=target)
        for key, connection in self.graph.connections.items():
            used = report.link_usage.get(key, 0)
            name = f"{connection.zone_a}-{connection.zone_b}"
            print(
                f"  Connection {name}: {used}/{connection.max_link_capacity} "
                "capacity used",
                file=target,
            )

    def _default_color(self, zone_type: ZoneType) -> str:
        """Choose a readable color when a map does not provide one."""
        return {
            ZoneType.NORMAL: "blue",
            ZoneType.RESTRICTED: "magenta",
            ZoneType.PRIORITY: "cyan",
            ZoneType.BLOCKED: "red",
        }[zone_type]

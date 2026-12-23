"""Command-line entry point for the Fly-in simulator."""

import argparse
import sys
from collections.abc import Sequence

from .config import Config
from .errors import FlyInError
from .parser import MapParser
from .rendering import Renderer
from .simulator import Simulator


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="fly_in",
        description="Simulate capacity-aware drone movement across a zone map.",
    )
    parser.add_argument("map", help="path to the map definition")
    parser.add_argument("--visual", action="store_true", help="show colored turn details")
    parser.add_argument(
        "--capacity-info",
        action="store_true",
        help="show zone and connection capacity use after each turn",
    )
    parser.add_argument(
        "--max-routes",
        type=_positive_argument,
        help="maximum number of candidate routes to consider",
    )
    parser.add_argument(
        "--max-turns",
        type=_positive_argument,
        help="simulation safety limit in turns",
    )
    return parser


def _positive_argument(value: str) -> int:
    """Parse a positive integer command-line option."""
    try:
        parsed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def main(argv: Sequence[str] | None = None) -> int:
    """Run the map parser, simulator, and requested renderers."""
    args = build_parser().parse_args(argv)
    config = Config(
        visual=args.visual,
        capacity_info=args.capacity_info,
        max_routes=args.max_routes,
        max_turns=args.max_turns,
    )
    try:
        graph, drone_count = MapParser().parse(args.map)
        reports = Simulator(graph, drone_count, config).run()
    except FlyInError as error:
        print(f"fly_in: {error}", file=sys.stderr)
        return 1

    renderer = Renderer(graph)
    renderer.render(reports)
    for report in reports:
        if config.visual:
            renderer.render_visual(report)
        if config.capacity_info:
            renderer.render_capacity(report)
    return 0

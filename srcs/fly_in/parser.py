"""Read and validate Fly-in map files."""

import re
from pathlib import Path

from .errors import ParseError
from .models import Connection, Graph, Zone, ZoneType

_ZONE_LINE = re.compile(
    r"^(start_hub|end_hub|hub):\s+(\S+)\s+(-?\d+)\s+(-?\d+)"
    r"(?:\s+\[(.*?)\])?$"
)
_CONNECTION_LINE = re.compile(
    r"^connection:\s+(\S+?)-(\S+?)(?:\s+\[(.*?)\])?$"
)
_NAME = re.compile(r"^[^\s-]+$")
_ZONE_TYPES = {zone_type.value: zone_type for zone_type in ZoneType}


class MapParser:
    """Parse map definitions into a validated graph."""

    def parse(self, path: str | Path) -> tuple[Graph, int]:
        """Read a map file and return its graph and drone count."""
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as error:
            raise ParseError(f"cannot read map file: {error}") from error

        return self.parse_text(text)

    def parse_text(self, text: str) -> tuple[Graph, int]:
        """Parse map text and report invalid input with its line number."""
        lines = [
            (number, raw.split("#", 1)[0].strip())
            for number, raw in enumerate(text.splitlines(), start=1)
            if raw.split("#", 1)[0].strip()
        ]
        if not lines:
            raise ParseError("line 1: map is empty")

        first_number, first_line = lines[0]
        drone_match = re.fullmatch(r"nb_drones:\s*(\S+)", first_line)
        if drone_match is None:
            raise ParseError(f"line {first_number}: expected 'nb_drones: <positive integer>'")
        try:
            drone_count = int(drone_match.group(1))
        except ValueError as error:
            raise ParseError(f"line {first_number}: drone count must be an integer") from error
        if drone_count <= 0:
            raise ParseError(f"line {first_number}: drone count must be positive")

        zones: dict[str, Zone] = {}
        connections: dict[frozenset[str], Connection] = {}
        adjacency: dict[str, list[str]] = {}
        start_name: str | None = None
        goal_name: str | None = None

        for line_number, line in lines[1:]:
            zone_match = _ZONE_LINE.fullmatch(line)
            if zone_match is not None:
                prefix, name, x_text, y_text, metadata_text = zone_match.groups()
                if not _NAME.fullmatch(name):
                    raise ParseError(f"line {line_number}: zone names cannot contain spaces or '-'")
                if name in zones:
                    raise ParseError(f"line {line_number}: duplicate zone name '{name}'")
                metadata = self._metadata(
                    metadata_text,
                    {"zone", "color", "max_drones"},
                    line_number,
                )
                zone_value = metadata.get("zone", "normal")
                if zone_value not in _ZONE_TYPES:
                    raise ParseError(
                        f"line {line_number}: invalid zone type '{zone_value}'"
                    )
                if "max_link_capacity" in metadata:
                    raise ParseError(
                        f"line {line_number}: max_link_capacity is only valid on connections"
                    )
                capacity = self._positive_integer(
                    metadata.get("max_drones", "1"), "max_drones", line_number
                )
                zone_type = _ZONE_TYPES[zone_value]
                if prefix in {"start_hub", "end_hub"} and zone_type is ZoneType.BLOCKED:
                    raise ParseError(f"line {line_number}: start and end zones cannot be blocked")
                zones[name] = Zone(
                    name=name,
                    x=int(x_text),
                    y=int(y_text),
                    zone_type=zone_type,
                    color=metadata.get("color"),
                    max_drones=capacity,
                )
                adjacency[name] = []
                if prefix == "start_hub":
                    if start_name is not None:
                        raise ParseError(f"line {line_number}: more than one start_hub")
                    start_name = name
                elif prefix == "end_hub":
                    if goal_name is not None:
                        raise ParseError(f"line {line_number}: more than one end_hub")
                    goal_name = name
                continue

            connection_match = _CONNECTION_LINE.fullmatch(line)
            if connection_match is not None:
                zone_a, zone_b, metadata_text = connection_match.groups()
                if zone_a == zone_b:
                    raise ParseError(f"line {line_number}: self-connections are not allowed")
                if zone_a not in zones or zone_b not in zones:
                    missing = zone_a if zone_a not in zones else zone_b
                    raise ParseError(
                        f"line {line_number}: connection references undefined zone '{missing}'"
                    )
                key = frozenset((zone_a, zone_b))
                if key in connections:
                    raise ParseError(
                        f"line {line_number}: duplicate connection "
                        f"'{zone_a}-{zone_b}'"
                    )
                metadata = self._metadata(
                    metadata_text, {"max_link_capacity"}, line_number
                )
                capacity = self._positive_integer(
                    metadata.get("max_link_capacity", "1"),
                    "max_link_capacity",
                    line_number,
                )
                connections[key] = Connection(zone_a, zone_b, capacity)
                adjacency[zone_a].append(zone_b)
                adjacency[zone_b].append(zone_a)
                continue

            raise ParseError(f"line {line_number}: unrecognized or malformed definition")

        if start_name is None:
            raise ParseError("map is missing a start_hub definition")
        if goal_name is None:
            raise ParseError("map is missing an end_hub definition")

        graph = Graph(zones, connections, adjacency, start_name, goal_name)
        return graph, drone_count

    def _metadata(
        self,
        metadata_text: str | None,
        allowed_keys: set[str],
        line_number: int,
    ) -> dict[str, str]:
        """Parse a bracketed list of unique, supported key-value pairs."""
        if metadata_text is None:
            return {}
        metadata: dict[str, str] = {}
        for item in metadata_text.split():
            if "=" not in item:
                raise ParseError(f"line {line_number}: metadata must use key=value")
            key, value = item.split("=", 1)
            if not key or not value:
                raise ParseError(f"line {line_number}: metadata key and value cannot be empty")
            if key not in allowed_keys:
                raise ParseError(f"line {line_number}: unsupported metadata key '{key}'")
            if key in metadata:
                raise ParseError(f"line {line_number}: duplicate metadata key '{key}'")
            metadata[key] = value
        return metadata

    def _positive_integer(self, value: str, name: str, line_number: int) -> int:
        """Parse a positive integer metadata value."""
        try:
            parsed = int(value)
        except ValueError as error:
            raise ParseError(f"line {line_number}: {name} must be a positive integer") from error
        if parsed <= 0:
            raise ParseError(f"line {line_number}: {name} must be a positive integer")
        return parsed

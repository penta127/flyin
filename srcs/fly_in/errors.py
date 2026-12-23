class FlyInError(Exception):
    """Base class for expected Fly-in failures."""

    pass


class ParseError(FlyInError):
    """Raised when a map file is invalid."""

    pass


class PathfindingError(FlyInError):
    """Raised when no valid route to the goal exists."""

    pass


class SimulationError(FlyInError):
    """Raised when the simulation cannot safely complete."""

    pass

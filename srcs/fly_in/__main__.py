"""Support running the package with ``python -m fly_in``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())

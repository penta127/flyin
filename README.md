*This project has been created as part of the 42 curriculum by penta127.*

# Fly-in

## Description

Fly-in is a turn-based drone routing simulator. It reads a text map, then moves
every drone from the start hub to the end hub while respecting zone and
connection capacities. Normal and priority zones take one turn to enter;
restricted zones take two turns; blocked zones cannot be entered.

The project uses Python's standard library for graph operations. It does not
depend on `networkx`, `graphlib`, or another graph-processing package.

## Instructions

Python 3.10 or later is required. Install the development tools and run a map
from the repository root:

```bash
make install
make run MAP=easy/01_linear_path.txt
```

The module can also be run directly:

```bash
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt --visual
PYTHONPATH=srcs python3 -m fly_in easy/01_linear_path.txt --capacity-info
```

`--max-routes N` limits the candidate routes collected by the pathfinder.
`--max-turns N` changes the simulation safety limit. Run `make test` for the
automated tests and `make lint` for flake8 and mypy.

## Algorithm explanation

The parser validates each definition and builds a custom undirected graph:
zones are stored by name, connections by an unordered pair of endpoint names,
and adjacency lists make neighbor lookup straightforward.

The pathfinder runs Dijkstra's algorithm from the goal to estimate the remaining
cost from every reachable zone. Entering a restricted zone costs two in the
estimate, entering a priority zone costs less than entering a normal zone, and
blocked zones are omitted. It also collects a bounded set of simple candidate
routes with breadth-first search. No graph library is used.

During each turn, the simulator considers drones closer to the goal first, then
gives longer-waiting drones priority. A drone may choose only a neighbor that
reduces its remaining path cost. Before accepting a move, the simulator checks
the current turn's link usage and projected zone occupancy, including drones
leaving a zone during that turn. This gives a simple, deterministic way to
resolve contention without allowing drones to exceed capacity. A restricted
move reserves space at its destination and occupies its connection until the
following turn, when arrival is mandatory.

This is a greedy next-hop strategy, not a proof of globally minimal turn count.
It favors valid progress and throughput while remaining small enough to inspect
and explain. In particular, complex maps can require better scheduling than
this local strategy provides.

## Output and visualization

Normal output uses one line per simulation turn. Each moving drone is written
as `D<ID>-<destination>`; a restricted-zone departure is shown with its
connection name. A drone that waits is omitted. Visual and capacity details go
to standard error so the movement log on standard output stays usable by an
evaluator.

`--visual` prints the turn number, zone occupancy, drone positions, and moves.
Known color names from map metadata are displayed with terminal colors; zone
types supply a default color when no color was specified. `--capacity-info`
prints each zone's occupancy and each connection's capacity use after every
turn.

## Example

Input:

```text
nb_drones: 1
start_hub: start 0 0
hub: middle 1 0
end_hub: goal 2 0
connection: start-middle
connection: middle-goal
```

Expected output:

```text
D1-middle
D1-goal
```

## Project structure

```text
srcs/fly_in/   Parser, graph models, pathfinder, simulator, CLI, and renderers
tests/         Parser, pathfinder, simulator, and rendering tests
easy/          Easy reference maps
medium/        Medium reference maps
hard/          Hard reference maps
challenger/    Optional challenge map
```

## Japanese review notes

- [Review preparation sheet](./REVIEW_PREP_JP.md)
- [Code guide](./CODE_GUIDE_JP.md)

## Resources

- The project subject and map format are included in `fly_in.txt`.
- Python documentation: <https://docs.python.org/3/>
- Dijkstra's algorithm: <https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm>

AI assistance was used to help implement and test the parser, pathfinding,
simulation, and documentation. The learner should review the code, run the
tests, and be able to explain and take responsibility for every part during
peer review.

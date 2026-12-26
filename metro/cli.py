"""Command line: plan a route, list the stations, check the network.

Exit codes: 0 when the command did what it said, 1 when a station is not on the
network or there is no route, 2 for a usage mistake.
"""

from __future__ import annotations

import argparse
import sys

from .graph import MetroError, Network
from .network import LINES, SOURCE, interchanges


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_metro.py",
        description="Plan a Cairo metro route: fewest stops, or fewest changes.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    route = sub.add_parser("route", help="plan a route between two stations")
    route.add_argument("origin")
    route.add_argument("destination")
    route.add_argument(
        "--fewest-changes",
        action="store_true",
        help="prefer the route with the fewest line changes, even if it is a stop or two longer",
    )
    route.add_argument("--quiet", action="store_true", help="print the route only, no summary")

    stations = sub.add_parser("stations", help="list the stations, all of them or one line")
    stations.add_argument("--line", type=int, default=None)
    stations.add_argument("--search", default=None, help="only stations whose name contains this")

    sub.add_parser("lines", help="list the lines, their ends and their interchanges")
    sub.add_parser("check", help="check the network: every station reachable, every interchange shared")
    return parser


def _do_route(args: argparse.Namespace) -> int:
    network = Network()
    origin = network.resolve(args.origin)
    destination = network.resolve(args.destination)
    if origin == destination:
        print(f"You are already at {origin}.")
        return 0
    route = network.fewest_changes(origin, destination) if args.fewest_changes else network.fewest_stops(origin, destination)
    for line in route.describe():
        print(line)
    if not args.quiet:
        seen = route.visited
        print(f"(the search looked at {seen} of {len(network.stations)} stations)")
    return 0


def _do_stations(args: argparse.Namespace) -> int:
    network = Network()
    if args.line is not None:
        line = next((entry for entry in LINES if entry.number == args.line), None)
        if line is None:
            raise MetroError(f"there is no line {args.line}; the network has lines {[l.number for l in LINES]}")
        names = list(line.stations)
    else:
        names = network.stations
    if args.search:
        needle = args.search.lower()
        names = [name for name in names if needle in name.lower()]
        if not names:
            raise MetroError(f"no station contains {args.search!r}")
    for name in names:
        lines = network.lines_at[name]
        mark = "  (change: lines " + ", ".join(str(number) for number in lines) + ")" if len(lines) > 1 else ""
        print(f"{name}{mark}")
    print(f"{len(names)} stations")
    return 0


def _do_lines() -> int:
    network = Network()
    for line in LINES:
        ends = f"{line.stations[0]} - {line.stations[-1]}"
        print(f"Line {line.number}: {ends}, {len(line.stations)} stations")
    print("")
    print("Interchanges:")
    for name, numbers in network.interchanges().items():
        print(f"  {name}: lines {', '.join(str(number) for number in numbers)}")
    print(f"Source: {SOURCE}")
    return 0


def _do_check(network: Network | None = None) -> int:
    network = Network() if network is None else network
    reachable = network.reachable()
    total = len(network.stations)
    print(f"{total} stations, {len(LINES)} lines")
    print(f"reachable from {network.stations[0]}: {reachable} of {total}")
    problems = 0
    if reachable != total:
        seen = network.reachable_set()
        missing = [name for name in network.stations if name not in seen]
        print(f"not reachable: {', '.join(missing)}")
        problems += 1
    shared = interchanges()
    for name, numbers in network.interchanges().items():
        if len(numbers) < 2:
            print(f"{name} is listed as an interchange with {len(numbers)} line")
            problems += 1
    for name, numbers in shared.items():
        for number in numbers:
            line = next(entry for entry in LINES if entry.number == number)
            if name not in line.stations:
                print(f"{name} is claimed on line {number} and is not on it")
                problems += 1
    print("the network holds together" if problems == 0 else f"{problems} problem(s)")
    return 0 if problems == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "route":
            return _do_route(args)
        if args.command == "stations":
            return _do_stations(args)
        if args.command == "lines":
            return _do_lines()
        return _do_check()
    except MetroError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

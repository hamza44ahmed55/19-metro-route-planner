"""The graph, and the two questions people ask it.

Fewest stops is a breadth-first search: it looks at every station one stop away,
then every station two stops away, so the first time it reaches the destination it
has reached it by the shortest number of stops. That is the whole reason BFS
answers this question and a depth-first search does not.

Fewest changes is a different question, and a plain BFS answers it badly: the
route with the fewest stops can still make three changes. That search runs over
(station, line) pairs, where staying on the line is free and changing costs one,
so the answer is the route with the fewest changes and, among those, the fewest
stops.
"""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from .names import fold, loose
from .network import LINES, Line, station_names


class MetroError(ValueError):
    """Something the planner cannot do, said in a way a person can act on."""


class UnknownStation(MetroError):
    """A name that is not a station, with the closest names it could have meant."""

    def __init__(self, name: str, suggestions: Sequence[str] = ()) -> None:
        self.name = name
        self.suggestions = list(suggestions)
        message = f"there is no station called {name!r}"
        if self.suggestions:
            message += "; did you mean " + ", ".join(repr(s) for s in self.suggestions[:3]) + "?"
        super().__init__(message)


class NoRoute(MetroError):
    pass


@dataclass(frozen=True)
class Leg:
    """One ride: board this line here, ride this many stops, get off there."""

    line: int
    board: str
    alight: str
    stops: int


@dataclass
class Route:
    """A way to get from one station to another."""

    origin: str
    destination: str
    legs: list[Leg] = field(default_factory=list)
    stations: list[str] = field(default_factory=list)
    visited: int = 0

    @property
    def stops(self) -> int:
        return sum(leg.stops for leg in self.legs)

    @property
    def changes(self) -> int:
        return max(0, len(self.legs) - 1)

    @property
    def minutes(self) -> int:
        """A rough ride: two minutes a stop and four for each change."""
        return self.stops * 2 + self.changes * 4

    @property
    def lines(self) -> list[int]:
        return [leg.line for leg in self.legs]

    def describe(self) -> list[str]:
        if not self.legs:
            return [f"You are already at {self.origin}."]
        stops = "stop" if self.stops == 1 else "stops"
        changes = "change" if self.changes == 1 else "changes"
        lines = [f"{self.stops} {stops}, {self.changes} {changes}, about {self.minutes} minutes."]
        for index, leg in enumerate(self.legs, 1):
            verb = "Board" if index == 1 else "Change to"
            lines.append(
                f"{verb} line {leg.line} at {leg.board}, ride {leg.stops} "
                f"{'stop' if leg.stops == 1 else 'stops'} to {leg.alight}."
            )
        return lines


class Network:
    """The stations, the lines through them, and the searches over them."""

    def __init__(self, lines: Iterable[Line] = LINES) -> None:
        self.lines: tuple[Line, ...] = tuple(lines)
        if not self.lines:
            raise MetroError("a network needs at least one line")
        numbers = [line.number for line in self.lines]
        if len(set(numbers)) != len(numbers):
            raise MetroError(f"two lines share a number: {numbers}")
        self.stations: list[str] = []
        self.lines_at: dict[str, tuple[int, ...]] = {}
        self.adjacent: dict[str, list[str]] = {}
        self.line_order: dict[int, dict[str, int]] = {}
        self.line_stations: dict[int, tuple[str, ...]] = {}
        for line in self.lines:
            if len(set(line.stations)) != len(line.stations):
                raise MetroError(f"line {line.number} lists the same station twice")
            self.line_order[line.number] = {name: index for index, name in enumerate(line.stations)}
            self.line_stations[line.number] = line.stations
            for index, name in enumerate(line.stations):
                if name not in self.adjacent:
                    self.stations.append(name)
                    self.adjacent[name] = []
                    self.lines_at[name] = ()
                for neighbour in (line.stations[index - 1] if index else None,
                                  line.stations[index + 1] if index + 1 < len(line.stations) else None):
                    if neighbour is not None and neighbour not in self.adjacent[name]:
                        self.adjacent[name].append(neighbour)
                if line.number not in self.lines_at[name]:
                    self.lines_at[name] = self.lines_at[name] + (line.number,)
        # Two stations that fold to one key would silently become one station, so
        # the network refuses to exist in that state instead.
        self._folded: dict[str, str] = {}
        self._loose: dict[str, str] = {}
        for name in self.stations:
            for table, key in ((self._folded, fold(name)), (self._loose, loose(name))):
                other = table.get(key)
                if other is not None and other != name:
                    raise MetroError(
                        f"{other!r} and {name!r} are the same name once folded ({key!r}); "
                        "the planner could not tell them apart"
                    )
                table[key] = name

    # -- names -------------------------------------------------------------
    def resolve(self, name: str) -> str:
        """The station a person meant, or an error with the nearest names."""
        if not isinstance(name, str) or not name.strip():
            raise UnknownStation(str(name))
        lowered = name.strip().lower()
        for station in self.stations:
            if station.lower() == lowered:
                return station
        key = fold(name)
        if key in self._folded:
            return self._folded[key]
        keyed = loose(name)
        if keyed in self._loose:
            return self._loose[keyed]
        # A couple of letters out is a typo, not a different station, but only
        # when the name is long enough to have those letters to spare and the
        # runner-up is clearly further away.
        scored = sorted((_distance(keyed, loose(station)), station) for station in self.stations)
        allowed = 0 if len(keyed) < 4 else (1 if len(keyed) < 6 else 2)
        if allowed and scored[0][0] <= allowed and (len(scored) == 1 or scored[1][0] > scored[0][0]):
            return scored[0][1]
        raise UnknownStation(name, self.suggest(name))

    def suggest(self, name: str, limit: int = 3) -> list[str]:
        """The stations whose folded name is closest to what was typed."""
        key = loose(name)
        scored = []
        for station in self.stations:
            other = loose(station)
            distance = _distance(key, other)
            if key and (key in other or other in key):
                distance = min(distance, abs(len(other) - len(key)))
            scored.append((distance, station))
        scored.sort()
        return [station for _, station in scored[:limit]]

    def interchanges(self) -> dict[str, tuple[int, ...]]:
        return {name: lines for name, lines in self.lines_at.items() if len(lines) > 1}

    # -- searches ----------------------------------------------------------
    def fewest_stops(self, origin: str, destination: str) -> Route:
        start = self.resolve(origin)
        end = self.resolve(destination)
        if start == end:
            return Route(origin=start, destination=end, stations=[start])
        parents: dict[str, str] = {start: ""}
        queue = deque([start])
        visited = 0
        while queue:
            station = queue.popleft()
            visited += 1
            for neighbour in self.adjacent[station]:
                if neighbour in parents:
                    continue
                parents[neighbour] = station
                if neighbour == end:
                    return self._route(start, end, self._path(parents, end), visited + 1)
                queue.append(neighbour)
        raise NoRoute(f"there is no route from {start} to {end}")

    def fewest_changes(self, origin: str, destination: str) -> Route:
        start = self.resolve(origin)
        end = self.resolve(destination)
        if start == end:
            return Route(origin=start, destination=end, stations=[start])
        # (station, line) states: riding is free, changing costs one, and among
        # equal changes the fewest stops wins.
        best: dict[tuple[str, int], tuple[int, int]] = {}
        parents: dict[tuple[str, int], tuple[tuple[str, int], str]] = {}
        queue: list[tuple[int, int, str, int]] = []
        for line in self.lines_at[start]:
            best[(start, line)] = (0, 0)
            heapq.heappush(queue, (0, 0, start, line))
        visited = 0
        while queue:
            changes, stops, station, line = heapq.heappop(queue)
            if best.get((station, line)) != (changes, stops):
                continue
            visited += 1
            if station == end:
                return self._route_from_states(start, end, self._state_path(parents, (station, line)), visited)
            for other in self.lines_at[station]:
                if other == line:
                    continue
                state = (station, other)
                cost = (changes + 1, stops)
                if cost < best.get(state, (10 ** 9, 10 ** 9)):
                    best[state] = cost
                    parents[state] = ((station, line), "change")
                    heapq.heappush(queue, (cost[0], cost[1], station, other))
            position = self.line_order[line][station]
            stations_on_line = self.line_stations[line]
            for step in (-1, 1):
                target = position + step
                if 0 <= target < len(stations_on_line):
                    neighbour = stations_on_line[target]
                    state = (neighbour, line)
                    cost = (changes, stops + 1)
                    if cost < best.get(state, (10 ** 9, 10 ** 9)):
                        best[state] = cost
                        parents[state] = ((station, line), "ride")
                        heapq.heappush(queue, (cost[0], cost[1], neighbour, line))
        raise NoRoute(f"there is no route from {start} to {end}")

    def reachable_set(self, start: str | None = None) -> set[str]:
        """Every station a search can get to from the first one, or from a given one."""
        origin = self.stations[0] if start is None else self.resolve(start)
        seen = {origin}
        queue = deque([origin])
        while queue:
            station = queue.popleft()
            for neighbour in self.adjacent[station]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append(neighbour)
        return seen

    def reachable(self) -> int:
        """How many stations a search can reach from the first one."""
        return len(self.reachable_set())

    # -- building the answer ----------------------------------------------
    def _path(self, parents: dict[str, str], end: str) -> list[str]:
        path = [end]
        while parents[path[-1]]:
            path.append(parents[path[-1]])
        return list(reversed(path))

    def _state_path(self, parents: dict, end: tuple[str, int]) -> list[tuple[str, int]]:
        path = [end]
        while end in parents:
            end = parents[end][0]
            path.append(end)
        return list(reversed(path))

    def _line_between(self, first: str, second: str, prefer: int | None = None) -> int:
        shared = [number for number in self.lines_at[first] if number in self.lines_at[second]]
        if not shared:
            raise NoRoute(f"{first} and {second} are not next to each other on any line")
        if prefer in shared:
            return prefer
        return shared[0]

    def _route_from_states(self, start: str, end: str, states: list[tuple[str, int]], visited: int) -> Route:
        """Turn a walk over (station, line) pairs into legs, closing a leg at each change."""
        legs: list[Leg] = []
        current: list | None = None
        for station, line in states:
            if current is None or line != current[0]:
                if current is not None and current[3] > 0:
                    legs.append(Leg(line=current[0], board=current[1], alight=current[2], stops=current[3]))
                current = [line, station, station, 0]
            else:
                current[2] = station
                current[3] += 1
        if current is not None and current[3] > 0:
            legs.append(Leg(line=current[0], board=current[1], alight=current[2], stops=current[3]))
        stations: list[str] = []
        for station, _ in states:
            if not stations or stations[-1] != station:
                stations.append(station)
        return Route(origin=start, destination=end, legs=legs, stations=stations, visited=visited)

    def _route(self, start: str, end: str, path: list[str], visited: int) -> Route:
        legs: list[Leg] = []
        for first, second in zip(path, path[1:]):
            line = self._line_between(first, second, legs[-1].line if legs else None)
            if legs and legs[-1].line == line:
                legs[-1] = Leg(line=line, board=legs[-1].board, alight=second, stops=legs[-1].stops + 1)
            else:
                legs.append(Leg(line=line, board=first, alight=second, stops=1))
        return Route(origin=start, destination=end, legs=legs, stations=path, visited=visited)


def _distance(first: str, second: str) -> int:
    """Levenshtein distance, small and iterative, for the 'did you mean' list."""
    if first == second:
        return 0
    if not first:
        return len(second)
    if not second:
        return len(first)
    previous = list(range(len(second) + 1))
    for row, letter in enumerate(first, 1):
        current = [row]
        for column, other in enumerate(second, 1):
            current.append(min(
                previous[column] + 1,
                current[column - 1] + 1,
                previous[column - 1] + (letter != other),
            ))
        previous = current
    return previous[-1]

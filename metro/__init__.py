"""A Cairo metro route planner.

Two questions, two searches: fewest stops is a breadth-first search over stations,
fewest changes is a search over (station, line) pairs where changing costs one and
staying on the line is free. The station lists are in metro/network.py with the
source they were read from.
"""

from .graph import Leg, MetroError, Network, NoRoute, Route, UnknownStation
from .names import fold, loose
from .network import LINES, SOURCE, Line, interchanges, lines_through, station_names

__all__ = [
    "Leg",
    "MetroError",
    "Network",
    "NoRoute",
    "Route",
    "UnknownStation",
    "fold",
    "loose",
    "LINES",
    "SOURCE",
    "Line",
    "interchanges",
    "lines_through",
    "station_names",
]

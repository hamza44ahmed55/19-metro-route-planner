"""The network, and where it came from.

Every list below is the station order of one line as it is drawn on that line's
route diagram on Wikipedia (en.wikipedia.org, the "Line 1 / Line 2 / Line 3
(Cairo Metro)" pages, read on 2026-12-26). Two things were deliberately left out:

* the Heliopolis Square to Cairo International Airport branch of Line 3, because
  it is proposed (phase 4C) and not built, and a planner that routes people onto
  a line that does not exist is worse than one that says there is no route;
* the depots, which appear on the diagram but are not stations.

A station that appears on two lines is an interchange: the planner finds them by
name, so nothing here has to be marked twice. If a line is extended, the list in
this file is the one thing that has to change.
"""

from __future__ import annotations

from dataclasses import dataclass

SOURCE = "Wikipedia route diagrams for Cairo Metro lines 1, 2 and 3, read on 2026-12-26"

LINE_1 = [
    "New El Marg",
    "El-Marg",
    "Ezbet El-Nakhl",
    "Ain Shams",
    "El-Matareyya",
    "Helmeyet El-Zaitoun",
    "Hadayeq El-Zaitoun",
    "Saray El-Qobba",
    "Hammamat El-Qobba",
    "Kobri El-Qobba",
    "Manshiet El-Sadr",
    "El-Demerdash",
    "Ghamra",
    "Al-Shohadaa",
    "Orabi",
    "Nasser",
    "Sadat",
    "Saad Zaghloul",
    "Al-Sayeda Zeinab",
    "El-Malek El-Saleh",
    "Mar Girgis",
    "El-Zahraa",
    "Dar El-Salam",
    "Hadayek El-Maadi",
    "Maadi",
    "Sakanat El-Maadi",
    "Tora El-Balad",
    "Kozzika",
    "Tura El-Esmant",
    "Elmasraa",
    "Hadayek Helwan",
    "Wadi Hof",
    "Helwan University",
    "Ain Helwan",
    "Helwan",
]

LINE_2 = [
    "Shubra Al Khaimah",
    "Koliet El-Zeraa",
    "Mezallat",
    "Khalafawy",
    "St. Teresa",
    "Rod El-Farag",
    "Masarra",
    "Al-Shohadaa",
    "Attaba",
    "Mohamed Naguib",
    "Sadat",
    "Opera",
    "Dokki",
    "El Behoos",
    "Cairo University",
    "Faisal",
    "Giza",
    "Omm El-Masryeen",
    "Sakiat Mekky",
    "El Monib",
]

LINE_3 = [
    "Rod El Farag Corridor",
    "Ring Road",
    "El-Qawmia",
    "El-Bohy",
    "Imbaba",
    "Sudan",
    "Cairo University",
    "Boulak El Dakrour",
    "Gamat El Dowal",
    "Wadi El Nile",
    "Tawfikia",
    "Kit-Kat",
    "Safaa Hegazy",
    "Maspero",
    "Nasser",
    "Attaba",
    "Bab El Shaariya",
    "El-Geish",
    "Abdou Pasha",
    "Abbassiya",
    "Fair Zone",
    "Stadium",
    "Koleyet El-Banat",
    "Al-Ahram",
    "Haroun",
    "Heliopolis",
    "Al-Hegaz Square",
    "Al-Hegaz",
    "Alf Masken",
    "El Shams Club",
    "El Nozha",
    "Hesham Barakat",
    "Qubaa",
    "Omar Ibn El Khattab",
    "Haykestep",
    "Adly Mansour",
]


@dataclass(frozen=True)
class Line:
    """One line: a number, a colour for the page, and its stations in order."""

    number: int
    colour: str
    stations: tuple[str, ...]

    @property
    def name(self) -> str:
        return f"Line {self.number}"


LINES: tuple[Line, ...] = (
    Line(number=1, colour="#c8102e", stations=tuple(LINE_1)),
    Line(number=2, colour="#f0a202", stations=tuple(LINE_2)),
    Line(number=3, colour="#1f6f5c", stations=tuple(LINE_3)),
)


def station_names() -> list[str]:
    """Every station once, in the order they first appear."""
    seen: dict[str, None] = {}
    for line in LINES:
        for station in line.stations:
            seen.setdefault(station, None)
    return list(seen)


def lines_through(station: str) -> list[int]:
    """Which lines serve a station. More than one means it is an interchange."""
    return [line.number for line in LINES if station in line.stations]


def interchanges() -> dict[str, tuple[int, ...]]:
    """Every station served by more than one line, with the lines that serve it."""
    return {
        station: tuple(lines_through(station))
        for station in station_names()
        if len(lines_through(station)) > 1
    }

# مترو القاهرة · Cairo metro routes

You are at Helwan and you want Adly Mansour. There are three lines, five places
where they meet, and no sign anywhere that tells you the way. So you do what
everybody does: look at the map, trace a line with a finger, and hope the route you
picked is not two changes when one would do.

**The idea:** a metro network is a graph, and "fewest stops" is a breadth-first
search over it. Start at your station, look at everything one stop away, then
everything two stops away; the first time the search reaches your destination it
has reached it by the fewest stops there are. The same search is behind a game's
pathfinding, a network router, and the order a build system works out what to
compile first.

Live page: https://hamza44ahmed55.github.io/19-metro-route-planner/

## What it does

```bash
python3 run_metro.py route "Helwan" "Adly Mansour"
python3 run_metro.py route Giza Heliopolis --fewest-changes
python3 run_metro.py stations --line 3
python3 run_metro.py lines
python3 run_metro.py check
```

`route` plans the trip and says how many stops, how many changes and about how
long. `--fewest-changes` answers the other question: the route with the fewest
line changes, even when a different route has the same number of stops.
`stations` lists them, `lines` lists the lines and their interchanges, and `check`
proves the network holds together.

## The network, and where it comes from

The station lists are the real ones, in order, for lines 1, 2 and 3. They were read
from the route diagrams on the Wikipedia pages for each line on **2026-12-26**, and
the source is written at the top of `metro/network.py` and printed by
`run_metro.py lines`. 86 stations, five interchanges, three lines.

Two things are deliberately not in the network:

- **The airport branch of line 3.** It is proposed, not built. A planner that
  routes somebody onto a line that does not exist is worse than one that says
  there is no route, so it is left out and the README says why.
- **Depots.** They are drawn on the diagram and they are not stations.

An interchange is not marked anywhere: the planner finds the stations that appear
on more than one line, so Al-Shohadaa, Sadat, Nasser, Attaba and Cairo University
come out of the data rather than out of a list somebody has to keep in step.

## Why breadth-first gives the fewest stops

Breadth-first visits stations in rings: everything one stop away, then everything
two stops away, and so on. When it first reaches the destination, every shorter
route would have had to be found in an earlier ring, and those rings were already
searched. That is the whole argument, and it is why a depth-first search does not
answer this question: it commits to one path and can arrive by a long way round.

The search also says how much of the network it had to look at. Helwan to Adly
Mansour looks at all 86 stations, because the destination is at the far end of the
last line. Maadi to Sadat looks at 15, and Maadi to Cairo University at 31. That
number is the honest cost of the answer, and the page prints it.

The other half of the lesson is that fewest stops is not fewest changes. Giza to
Heliopolis is 18 stops either way:

```
fewest stops     18 stops, 2 changes   (line 2 to line 1 at Sadat, line 1 to line 3 at Nasser)
fewest changes   18 stops, 1 change    (line 2 to line 3 at Attaba)
```

A breadth-first search promises the fewest stops and nothing about changes. The
second search runs over (station, line) pairs instead of stations, where riding one
stop is free and changing line costs one, so it minimises changes first and stops
second.

## What it does with what you type

- **A misspelling still routes.** `shohadaa`, `El Shohadaa`, `attbaa` and
  `cairo universty` all find their station: the name is folded (case, hyphens,
  doubled spaces, the Arabic letter variants), then a looser key is tried, then the
  closest name is accepted when it is close enough that nothing else could be meant.
- **A name that is nothing like a station is refused with suggestions**, not
  silently matched to the nearest thing.
- **The same station twice** is a message, not a zero-stop route.
- **Errors are sentences.** An unknown station, a line that does not exist, a
  search with no hits: each says what is wrong and exits 1.

## Errors and exit codes

`0` when the command did what it said, `1` when a station is not on the network or
there is no route, `2` for a usage mistake. `check` exits 1 if the network stops
holding together.

## Tests

```bash
python3 -m unittest discover -s tests -t .     # 64 tests
node tests/test_route_js.js                    # the page's copy, 14 checks
```

The Python tests check the data (the ends of each line, no station twice on a
line, the airport branch absent, the five interchanges), the graph (neighbours, an
interchange's extra neighbours, every station reachable), the searches (fewest
stops against an independent ring count, fewest changes never worse than the stops
route, the Giza example where they differ), the names (a typo, a misspelling, a
name that is not a station), the small networks (one line, two lines that do not
meet, a line listing a station twice) and the CLI. The node test holds the page's
copy of the planner to the same answers.

## What this is not

- **The minutes are a rough ride, not a timetable.** Two minutes a stop and four
  for a change. Real times depend on the line, the hour and how long you wait.
- **No fares, no service hours, no live status.** It plans the shape of the trip.
- **Station names are in English**, as they are written on the signs and in the
  source the lists came from. The interface is in Arabic, and the names are shown
  as they are.
- **No accessibility routing.** Lifts and step-free access are a different graph.

## Layout

```
metro/network.py  the three lines in order, and the source they came from
metro/names.py    folding what somebody typed into a station name
metro/graph.py    the graph, breadth-first for stops, states for changes
metro/cli.py      route, stations, lines, check
docs/             the page: the same planner in JavaScript
tests/            the Python tests and the node test
```

## License

MIT.

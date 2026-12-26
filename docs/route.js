/* The page's copy of the planner, written to follow the same rules as the Python
   one: the same breadth-first search for fewest stops, the same search over
   (station, line) pairs for fewest changes, and the same folding of what people
   type. The node test checks it against the Python answers. */

import { LINES } from "./data.js";

export class MetroError extends Error {}

const ARABIC = { "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي", "ء": "" };

export function fold(text) {
  if (typeof text !== "string") throw new TypeError("fold takes text");
  let out = "";
  for (const character of text.normalize("NFKD")) {
    const code = character.codePointAt(0);
    if ((code >= 0x064b && code <= 0x0652) || code === 0x0670 || code === 0x0640) continue;
    if (/\p{M}/u.test(character)) continue;
    out += ARABIC[character] ?? (/[-–—_.]/.test(character) ? " " : character);
  }
  const words = out.toLowerCase().split(/\s+/).filter(Boolean).map((word) => (word === "el" ? "al" : word));
  return words.join(" ");
}

export function loose(text) {
  let joined = fold(text).replace(/y/g, "i").replace(/e/g, "i").replace(/o/g, "u")
    .replace(/c/g, "k").replace(/q/g, "k").replace(/\s+/g, "");
  for (const prefix of ["al", "el"]) {
    if (joined.startsWith(prefix) && joined.length > prefix.length + 2) joined = joined.slice(prefix.length);
  }
  return joined;
}

function distance(first, second) {
  if (first === second) return 0;
  if (!first.length) return second.length;
  if (!second.length) return first.length;
  let previous = Array.from({ length: second.length + 1 }, (_, index) => index);
  for (let row = 1; row <= first.length; row += 1) {
    const current = [row];
    for (let column = 1; column <= second.length; column += 1) {
      current.push(Math.min(
        previous[column] + 1,
        current[column - 1] + 1,
        previous[column - 1] + (first[row - 1] === second[column - 1] ? 0 : 1),
      ));
    }
    previous = current;
  }
  return previous[second.length];
}

export class Network {
  constructor(lines = LINES) {
    if (!lines.length) throw new MetroError("a network needs at least one line");
    this.lines = lines;
    this.stations = [];
    this.linesAt = new Map();
    this.adjacent = new Map();
    this.order = new Map();
    for (const line of lines) {
      this.order.set(line.number, new Map(line.stations.map((name, index) => [name, index])));
      line.stations.forEach((name, index) => {
        if (!this.adjacent.has(name)) {
          this.stations.push(name);
          this.adjacent.set(name, []);
          this.linesAt.set(name, []);
        }
        const before = index ? line.stations[index - 1] : null;
        const after = index + 1 < line.stations.length ? line.stations[index + 1] : null;
        for (const neighbour of [before, after]) {
          if (neighbour && !this.adjacent.get(name).includes(neighbour)) this.adjacent.get(name).push(neighbour);
        }
        if (!this.linesAt.get(name).includes(line.number)) this.linesAt.get(name).push(line.number);
      });
    }
  }

  resolve(name) {
    if (typeof name !== "string" || !name.trim()) throw new MetroError(`there is no station called ${name}`);
    const exact = this.stations.find((station) => station.toLowerCase() === name.trim().toLowerCase());
    if (exact) return exact;
    const folded = this.stations.find((station) => fold(station) === fold(name));
    if (folded) return folded;
    const keyed = loose(name);
    const looseMatch = this.stations.find((station) => loose(station) === keyed);
    if (looseMatch) return looseMatch;
    const scored = this.stations.map((station) => [distance(keyed, loose(station)), station]).sort((a, b) => a[0] - b[0]);
    const allowed = Math.max(1, Math.floor(keyed.length / 3));
    if (keyed && scored[0][0] <= allowed && (scored.length === 1 || scored[1][0] > scored[0][0])) return scored[0][1];
    throw new MetroError(`there is no station called ${name}; did you mean ${scored.slice(0, 3).map((s) => s[1]).join(", ")}?`);
  }

  interchanges() {
    return [...this.linesAt.entries()].filter(([, numbers]) => numbers.length > 1);
  }

  fewestStops(origin, destination) {
    const start = this.resolve(origin);
    const end = this.resolve(destination);
    if (start === end) return { origin: start, destination: end, legs: [], stations: [start], visited: 0 };
    const parents = new Map([[start, null]]);
    const queue = [start];
    let visited = 0;
    while (queue.length) {
      const station = queue.shift();
      visited += 1;
      for (const neighbour of this.adjacent.get(station)) {
        if (parents.has(neighbour)) continue;
        parents.set(neighbour, station);
        if (neighbour === end) {
          return this.buildRoute(start, end, this.path(parents, end), visited + 1);
        }
        queue.push(neighbour);
      }
    }
    throw new MetroError(`there is no route from ${start} to ${end}`);
  }

  fewestChanges(origin, destination) {
    const start = this.resolve(origin);
    const end = this.resolve(destination);
    if (start === end) return { origin: start, destination: end, legs: [], stations: [start], visited: 0 };
    const best = new Map();
    const parents = new Map();
    const queue = [];
    const key = (station, line) => `${station}|${line}`;
    for (const line of this.linesAt.get(start)) {
      best.set(key(start, line), [0, 0]);
      queue.push([0, 0, start, line]);
    }
    let visited = 0;
    while (queue.length) {
      queue.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const [changes, stops, station, line] = queue.shift();
      const here = best.get(key(station, line));
      if (!here || here[0] !== changes || here[1] !== stops) continue;
      visited += 1;
      if (station === end) {
        return this.buildRouteFromStates(start, end, this.statePath(parents, key(station, line)), visited);
      }
      for (const other of this.linesAt.get(station)) {
        if (other === line) continue;
        const state = key(station, other);
        const cost = [changes + 1, stops];
        const known = best.get(state);
        if (!known || cost[0] < known[0] || (cost[0] === known[0] && cost[1] < known[1])) {
          best.set(state, cost);
          parents.set(state, key(station, line));
          queue.push([cost[0], cost[1], station, other]);
        }
      }
      const stationsOnLine = this.lines.find((entry) => entry.number === line).stations;
      const position = this.order.get(line).get(station);
      for (const step of [-1, 1]) {
        const target = position + step;
        if (target < 0 || target >= stationsOnLine.length) continue;
        const neighbour = stationsOnLine[target];
        const state = key(neighbour, line);
        const cost = [changes, stops + 1];
        const known = best.get(state);
        if (!known || cost[0] < known[0] || (cost[0] === known[0] && cost[1] < known[1])) {
          best.set(state, cost);
          parents.set(state, key(station, line));
          queue.push([cost[0], cost[1], neighbour, line]);
        }
      }
    }
    throw new MetroError(`there is no route from ${start} to ${end}`);
  }

  path(parents, end) {
    const path = [end];
    let current = end;
    while (parents.get(current)) {
      current = parents.get(current);
      path.push(current);
    }
    return path.reverse();
  }

  statePath(parents, endKey) {
    const path = [endKey];
    let current = endKey;
    while (parents.has(current)) {
      current = parents.get(current);
      path.push(current);
    }
    return path.reverse();
  }

  buildRoute(start, end, stationPath, visited) {
    const legs = [];
    for (let index = 0; index + 1 < stationPath.length; index += 1) {
      const first = stationPath[index];
      const second = stationPath[index + 1];
      const shared = this.linesAt.get(first).filter((number) => this.linesAt.get(second).includes(number));
      const line = legs.length && shared.includes(legs[legs.length - 1].line) ? legs[legs.length - 1].line : shared[0];
      if (legs.length && legs[legs.length - 1].line === line) {
        const last = legs[legs.length - 1];
        legs[legs.length - 1] = { line, board: last.board, alight: second, stops: last.stops + 1 };
      } else {
        legs.push({ line, board: first, alight: second, stops: 1 });
      }
    }
    return { origin: start, destination: end, legs, stations: stationPath, visited };
  }

  buildRouteFromStates(start, end, statePath, visited) {
    const legs = [];
    let current = null;
    for (const state of statePath) {
      const [station, line] = [state.slice(0, state.lastIndexOf("|")), Number(state.slice(state.lastIndexOf("|") + 1))];
      if (!current || line !== current.line) {
        if (current && current.stops > 0) legs.push(current);
        current = { line, board: station, alight: station, stops: 0 };
      } else {
        current.alight = station;
        current.stops += 1;
      }
    }
    if (current && current.stops > 0) legs.push(current);
    const stations = [];
    for (const state of statePath) {
      const station = state.slice(0, state.lastIndexOf("|"));
      if (!stations.length || stations[stations.length - 1] !== station) stations.push(station);
    }
    return { origin: start, destination: end, legs, stations, visited };
  }
}

export function summarise(route) {
  const stops = route.legs.reduce((total, leg) => total + leg.stops, 0);
  const changes = Math.max(0, route.legs.length - 1);
  return { stops, changes, minutes: stops * 2 + changes * 4 };
}

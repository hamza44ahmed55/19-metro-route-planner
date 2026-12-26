/* The page's planner has to give the same answers as the Python one. */

import assert from "node:assert/strict";
import { Network, MetroError, fold, loose, summarise } from "../docs/route.js";

let passed = 0;
function check(name, fn) {
  try {
    fn();
    passed += 1;
  } catch (error) {
    console.error(`FAIL ${name}: ${error.message}`);
    process.exitCode = 1;
  }
}

const network = new Network();
const tiny = (names, number = 1) => ({ number, colour: "#000", stations: names });

check("the network holds every station once", () => {
  assert.equal(network.stations.length, 86);
  assert.equal(new Set(network.stations).size, 86);
});

check("the five interchanges are found by name", () => {
  assert.deepEqual(network.interchanges().map(([name]) => name).sort(), [
    "Al-Shohadaa", "Attaba", "Cairo University", "Nasser", "Sadat",
  ]);
});

check("eight stops along line one", () => {
  const route = network.fewestStops("Maadi", "Sadat");
  assert.equal(summarise(route).stops, 8);
  assert.equal(summarise(route).changes, 0);
});

check("the same station twice is no ride", () => {
  assert.equal(network.fewestStops("Sadat", "Sadat").legs.length, 0);
});

check("one change gets you across two lines", () => {
  const route = network.fewestStops("Helwan", "Adly Mansour");
  assert.equal(summarise(route).stops, 40);
  assert.equal(summarise(route).changes, 1);
  assert.equal(route.legs[0].alight, "Nasser");
});

check("fewest changes finds the one-change route the stops search misses", () => {
  const stops = summarise(network.fewestStops("Giza", "Heliopolis"));
  const changes = summarise(network.fewestChanges("Giza", "Heliopolis"));
  assert.equal(stops.stops, changes.stops);
  assert.ok(changes.changes < stops.changes);
});

check("a misspelling still finds the station", () => {
  assert.equal(network.resolve("shohadaa"), "Al-Shohadaa");
  assert.equal(network.resolve("attbaa"), "Attaba");
  assert.equal(network.resolve("cairo universty"), "Cairo University");
});

check("a name that is nothing like a station is refused", () => {
  assert.throws(() => network.resolve("Zzzzzzz"), MetroError);
});

check("the legs join up", () => {
  const route = network.fewestStops("New El Marg", "El Monib");
  for (let index = 0; index + 1 < route.legs.length; index += 1) {
    assert.equal(route.legs[index].alight, route.legs[index + 1].board);
  }
});

check("the minutes are stops and changes", () => {
  const summary = summarise(network.fewestStops("Helwan", "Adly Mansour"));
  assert.equal(summary.minutes, summary.stops * 2 + summary.changes * 4);
});

check("the search says how much it looked at", () => {
  const route = network.fewestStops("Maadi", "Sadat");
  assert.ok(route.visited > 0 && route.visited <= network.stations.length);
});

check("a one-line network works", () => {
  const small = new Network([tiny(["A", "B", "C"])]);
  assert.equal(summarise(small.fewestStops("A", "C")).stops, 2);
});

check("two lines that do not meet have no route", () => {
  const split = new Network([tiny(["A", "B"]), tiny(["X", "Y"], 2)]);
  assert.throws(() => split.fewestStops("A", "Y"), MetroError);
});

check("folding treats the alef forms as one letter", () => {
  assert.equal(fold("أحمد"), fold("احمد"));
  assert.equal(loose("Al Shohadaa"), loose("shohadaa"));
});

console.log(`browser engine: ${passed} checks passed`);
if (process.exitCode) console.error("some checks failed");

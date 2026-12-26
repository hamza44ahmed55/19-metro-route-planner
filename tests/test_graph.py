import unittest

from metro.graph import Network, NoRoute, UnknownStation
from metro.network import Line


def tiny(*stations, number=1):
    return Line(number=number, colour="#000", stations=tuple(stations))


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.network = Network()

    def test_every_station_is_next_to_its_neighbours(self):
        self.assertIn("Maadi", self.network.adjacent["Hadayek El-Maadi"])
        self.assertIn("Hadayek El-Maadi", self.network.adjacent["Maadi"])

    def test_the_ends_have_one_neighbour(self):
        self.assertEqual(len(self.network.adjacent["Helwan"]), 1)
        self.assertEqual(len(self.network.adjacent["Adly Mansour"]), 1)

    def test_an_interchange_has_more_neighbours(self):
        self.assertGreaterEqual(len(self.network.adjacent["Sadat"]), 3)

    def test_every_station_can_be_reached(self):
        self.assertEqual(self.network.reachable(), len(self.network.stations))

    def test_a_station_is_not_its_own_neighbour(self):
        for name, neighbours in self.network.adjacent.items():
            self.assertNotIn(name, neighbours)


class FewestStopsTest(unittest.TestCase):
    def setUp(self):
        self.network = Network()

    def test_two_stations_on_one_line(self):
        route = self.network.fewest_stops("Maadi", "Sadat")
        self.assertEqual(route.stops, 8)
        self.assertEqual(route.changes, 0)
        self.assertEqual(route.lines, [1])

    def test_one_stop(self):
        route = self.network.fewest_stops("Maadi", "Hadayek El-Maadi")
        self.assertEqual(route.stops, 1)
        self.assertEqual(route.legs[0].board, "Maadi")

    def test_the_same_station_twice_is_no_ride(self):
        route = self.network.fewest_stops("Sadat", "Sadat")
        self.assertEqual(route.stops, 0)
        self.assertEqual(route.legs, [])

    def test_a_route_across_two_lines_changes_once(self):
        route = self.network.fewest_stops("Helwan", "Adly Mansour")
        self.assertEqual(route.changes, 1)
        self.assertEqual(route.legs[0].alight, "Nasser")

    def test_the_stops_add_up_to_the_legs(self):
        route = self.network.fewest_stops("New El Marg", "El Monib")
        self.assertEqual(route.stops, sum(leg.stops for leg in route.legs))
        self.assertEqual(route.stations[0], "New El Marg")
        self.assertEqual(route.stations[-1], "El Monib")

    def test_no_shorter_route_exists(self):
        # The whole point of BFS: check the answer against every other route by
        # walking the graph one ring at a time and comparing.
        route = self.network.fewest_stops("Giza", "Heliopolis")
        distances = {name: None for name in self.network.stations}
        distances["Giza"] = 0
        frontier = ["Giza"]
        while frontier:
            following = []
            for station in frontier:
                for neighbour in self.network.adjacent[station]:
                    if distances[neighbour] is None:
                        distances[neighbour] = distances[station] + 1
                        following.append(neighbour)
            frontier = following
        self.assertEqual(route.stops, distances["Heliopolis"])

    def test_a_station_that_does_not_exist_is_refused(self):
        with self.assertRaises(UnknownStation):
            self.network.fewest_stops("Helwan", "Atlantis")

    def test_the_error_suggests_the_nearest_names(self):
        with self.assertRaises(UnknownStation) as caught:
            self.network.fewest_stops("Helwan", "Qasr El Nil")
        self.assertTrue(caught.exception.suggestions)

    def test_a_one_letter_typo_still_finds_the_station(self):
        self.assertEqual(self.network.fewest_stops("Helwan", "Sadatt").destination, "Sadat")

    def test_a_name_that_is_nothing_like_a_station_is_still_refused(self):
        with self.assertRaises(UnknownStation):
            self.network.fewest_stops("Helwan", "Zzzzzzz")

    def test_the_search_says_how_much_it_looked_at(self):
        route = self.network.fewest_stops("Maadi", "Sadat")
        self.assertGreater(route.visited, 0)
        self.assertLessEqual(route.visited, len(self.network.stations))


class FewestChangesTest(unittest.TestCase):
    def setUp(self):
        self.network = Network()

    def test_it_never_uses_more_changes_than_the_stops_route(self):
        for origin, destination in [("Giza", "Heliopolis"), ("Helwan", "Adly Mansour"), ("Maadi", "Cairo University")]:
            fewest = self.network.fewest_changes(origin, destination)
            stops = self.network.fewest_stops(origin, destination)
            self.assertLessEqual(fewest.changes, stops.changes, f"{origin} to {destination}")

    def test_it_finds_the_one_change_route_the_stops_search_misses(self):
        # Giza to Heliopolis is 18 stops either way, but line 2 to line 3 at
        # Attaba changes once, and the stops-first route changes twice.
        stops_first = self.network.fewest_stops("Giza", "Heliopolis")
        changes_first = self.network.fewest_changes("Giza", "Heliopolis")
        self.assertEqual(changes_first.stops, stops_first.stops)
        self.assertLess(changes_first.changes, stops_first.changes)

    def test_a_single_line_route_changes_nothing(self):
        route = self.network.fewest_changes("Maadi", "Sadat")
        self.assertEqual(route.changes, 0)

    def test_the_same_station_twice_is_no_ride(self):
        self.assertEqual(self.network.fewest_changes("Sadat", "Sadat").stops, 0)


class LegTest(unittest.TestCase):
    def setUp(self):
        self.network = Network()

    def test_each_leg_names_a_line_that_serves_both_its_ends(self):
        route = self.network.fewest_stops("Helwan", "Adly Mansour")
        for leg in route.legs:
            self.assertIn(leg.line, self.network.lines_at[leg.board])
            self.assertIn(leg.line, self.network.lines_at[leg.alight])

    def test_the_legs_join_up(self):
        route = self.network.fewest_stops("New El Marg", "El Monib")
        for first, second in zip(route.legs, route.legs[1:]):
            self.assertEqual(first.alight, second.board)

    def test_the_minutes_are_stops_and_changes(self):
        route = self.network.fewest_stops("Helwan", "Adly Mansour")
        self.assertEqual(route.minutes, route.stops * 2 + route.changes * 4)

    def test_the_description_reads_like_directions(self):
        lines = self.network.fewest_stops("Helwan", "Adly Mansour").describe()
        self.assertIn("Board line 1 at Helwan", lines[1])
        self.assertIn("Change to line 3 at Nasser", lines[2])


class SmallNetworkTest(unittest.TestCase):
    def test_a_network_of_one_line_works(self):
        network = Network([tiny("A", "B", "C")])
        self.assertEqual(network.fewest_stops("A", "C").stops, 2)

    def test_two_lines_that_do_not_meet_have_no_route(self):
        network = Network([tiny("A", "B"), tiny("X", "Y", number=2)])
        with self.assertRaises(NoRoute):
            network.fewest_stops("A", "Y")

    def test_a_line_that_lists_a_station_twice_is_refused(self):
        with self.assertRaises(Exception):
            Network([tiny("A", "B", "A")])

    def test_two_stations_that_fold_to_one_name_are_refused(self):
        # Otherwise one of them would silently answer for the other.
        with self.assertRaises(Exception) as caught:
            Network([tiny("El-Marg", "Al Marg"), tiny("X", "Y", number=2)])
        self.assertIn("folded", str(caught.exception))

    def test_two_lines_with_the_same_number_are_refused(self):
        with self.assertRaises(Exception) as caught:
            Network([tiny("A", "B"), tiny("X", "Y")])
        self.assertIn("number", str(caught.exception))

    def test_the_reachable_set_takes_a_name_the_way_a_person_types_it(self):
        network = Network()
        self.assertEqual(len(network.reachable_set("sadatt")), len(network.stations))

    def test_the_reachable_set_refuses_a_name_that_is_not_a_station(self):
        with self.assertRaises(UnknownStation):
            Network().reachable_set("Zzzzzzz")

    def test_a_network_with_no_lines_is_refused(self):
        with self.assertRaises(Exception):
            Network([])


if __name__ == "__main__":
    unittest.main()

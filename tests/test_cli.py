import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from metro.cli import _do_check, main
from metro.graph import Network
from metro.network import Line


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class RouteTest(unittest.TestCase):
    def test_a_route_prints_the_legs(self):
        code, out, _ = run("route", "Helwan", "Adly Mansour")
        self.assertEqual(code, 0)
        self.assertIn("Board line 1 at Helwan", out)
        self.assertIn("Change to line 3 at Nasser", out)

    def test_the_summary_counts_stops_and_changes(self):
        _, out, _ = run("route", "Helwan", "Adly Mansour")
        self.assertIn("40 stops, 1 change", out)

    def test_fewest_changes_can_change_the_answer(self):
        _, stops_first, _ = run("route", "Giza", "Heliopolis")
        _, changes_first, _ = run("route", "Giza", "Heliopolis", "--fewest-changes")
        self.assertIn("2 changes", stops_first)
        self.assertIn("1 change", changes_first)

    def test_quiet_leaves_out_the_search_note(self):
        _, out, _ = run("route", "Maadi", "Sadat", "--quiet")
        self.assertNotIn("the search looked at", out)

    def test_the_search_note_names_the_stations_looked_at(self):
        _, out, _ = run("route", "Maadi", "Sadat")
        self.assertIn("of 86 stations", out)

    def test_the_same_station_twice_says_so(self):
        code, out, _ = run("route", "Sadat", "Sadat")
        self.assertEqual(code, 0)
        self.assertIn("already at Sadat", out)

    def test_a_misspelt_station_is_planned_anyway(self):
        code, out, _ = run("route", "Helwan", "Sadatt")
        self.assertEqual(code, 0)
        self.assertIn("Sadat", out)

    def test_a_station_that_does_not_exist_is_an_error(self):
        code, _, err = run("route", "Helwan", "Zzzzzzz")
        self.assertEqual(code, 1)
        self.assertIn("error:", err)


class StationsTest(unittest.TestCase):
    def test_it_lists_every_station(self):
        code, out, _ = run("stations")
        self.assertEqual(code, 0)
        self.assertIn("86 stations", out)

    def test_one_line_only(self):
        _, out, _ = run("stations", "--line", "2")
        self.assertIn("20 stations", out)
        self.assertNotIn("Helwan\n", out)

    def test_an_interchange_is_marked(self):
        _, out, _ = run("stations", "--search", "Sadat")
        self.assertIn("change: lines 1, 2", out)

    def test_a_search_with_no_hits_is_an_error(self):
        code, _, err = run("stations", "--search", "zzz")
        self.assertEqual(code, 1)
        self.assertIn("no station contains", err)

    def test_a_line_that_does_not_exist_is_an_error(self):
        code, _, err = run("stations", "--line", "9")
        self.assertEqual(code, 1)
        self.assertIn("no line 9", err)


class LinesTest(unittest.TestCase):
    def test_it_names_the_ends_of_each_line(self):
        code, out, _ = run("lines")
        self.assertEqual(code, 0)
        self.assertIn("Line 1: New El Marg - Helwan", out)
        self.assertIn("Line 3: Rod El Farag Corridor - Adly Mansour", out)

    def test_it_lists_the_interchanges(self):
        _, out, _ = run("lines")
        self.assertIn("Nasser: lines 1, 3", out)


class CheckTest(unittest.TestCase):
    def test_the_network_holds_together(self):
        code, out, _ = run("check")
        self.assertEqual(code, 0)
        self.assertIn("the network holds together", out)

    def test_it_counts_the_stations(self):
        _, out, _ = run("check")
        self.assertIn("86 stations, 3 lines", out)
        self.assertIn("reachable from", out)


class BrokenNetworkTest(unittest.TestCase):
    def test_check_catches_a_network_in_two_pieces(self):
        split = Network([
            Line(number=1, colour="#000", stations=("A", "B", "C")),
            Line(number=2, colour="#111", stations=("X", "Y")),
        ])
        out = io.StringIO()
        with redirect_stdout(out):
            code = _do_check(split)
        self.assertEqual(code, 1)
        self.assertIn("not reachable", out.getvalue())

    def test_check_passes_the_real_network(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(_do_check(), 0)
        self.assertIn("holds together", out.getvalue())


class UsageTest(unittest.TestCase):
    def test_no_command_is_a_usage_mistake(self):
        with self.assertRaises(SystemExit) as caught:
            run()
        self.assertEqual(caught.exception.code, 2)

    def test_route_needs_two_stations(self):
        with self.assertRaises(SystemExit) as caught:
            run("route", "Helwan")
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

import unittest

from metro.network import LINES, LINE_1, LINE_2, LINE_3, interchanges, lines_through, station_names


class DataTest(unittest.TestCase):
    def test_the_three_lines_are_there_in_order(self):
        self.assertEqual([line.number for line in LINES], [1, 2, 3])

    def test_line_one_runs_from_new_el_marg_to_helwan(self):
        self.assertEqual((LINE_1[0], LINE_1[-1]), ("New El Marg", "Helwan"))
        self.assertEqual(len(LINE_1), 35)

    def test_line_two_runs_from_shubra_to_el_monib(self):
        self.assertEqual((LINE_2[0], LINE_2[-1]), ("Shubra Al Khaimah", "El Monib"))
        self.assertEqual(len(LINE_2), 20)

    def test_line_three_runs_from_rod_el_farag_to_adly_mansour(self):
        self.assertEqual((LINE_3[0], LINE_3[-1]), ("Rod El Farag Corridor", "Adly Mansour"))
        self.assertEqual(len(LINE_3), 36)

    def test_no_line_lists_a_station_twice(self):
        for line in LINES:
            self.assertEqual(len(set(line.stations)), len(line.stations), line.number)

    def test_the_airport_branch_is_not_in_the_network(self):
        # It is proposed, not built, and routing people onto it would be a lie.
        self.assertNotIn("Airport", station_names())


class StationTest(unittest.TestCase):
    def test_a_shared_station_is_counted_once(self):
        names = station_names()
        self.assertEqual(len(names), len(set(names)))

    def test_the_five_interchanges_are_the_shared_stations(self):
        self.assertEqual(
            set(interchanges()),
            {"Al-Shohadaa", "Nasser", "Sadat", "Attaba", "Cairo University"},
        )

    def test_each_interchange_names_the_lines_through_it(self):
        self.assertEqual(lines_through("Sadat"), [1, 2])
        self.assertEqual(lines_through("Nasser"), [1, 3])
        self.assertEqual(lines_through("Attaba"), [2, 3])
        self.assertEqual(lines_through("Cairo University"), [2, 3])
        self.assertEqual(lines_through("Al-Shohadaa"), [1, 2])

    def test_a_station_on_one_line_names_one_line(self):
        self.assertEqual(lines_through("Helwan"), [1])

    def test_the_network_has_eighty_six_stations(self):
        self.assertEqual(len(station_names()), 86)


if __name__ == "__main__":
    unittest.main()

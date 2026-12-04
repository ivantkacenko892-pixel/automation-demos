import unittest
from datetime import date, datetime

from booking.config import load_config
from booking.slots import free_starts, overlaps

CONFIG = load_config()
HAIRCUT = CONFIG.service("haircut")  # 45 minutes
COLORING = CONFIG.service("coloring")  # 120 minutes
BEARD = CONFIG.service("beard")  # 30 minutes

MONDAY = date(2025, 1, 13)
TUESDAY = date(2025, 1, 14)
SATURDAY = date(2025, 1, 18)
EARLY = datetime(2025, 1, 10, 8, 0)  # long before any of those days


def clocks(starts):
    return [start.strftime("%H:%M") for start in starts]


def at(day, hour, minute=0):
    return datetime(day.year, day.month, day.day, hour, minute)


class FreeStartsTests(unittest.TestCase):
    def test_closed_day_has_no_times(self):
        self.assertEqual(free_starts(CONFIG, MONDAY, HAIRCUT, [], EARLY), [])

    def test_service_must_end_before_closing(self):
        haircut = clocks(free_starts(CONFIG, TUESDAY, HAIRCUT, [], EARLY))
        self.assertEqual((haircut[0], haircut[-1], len(haircut)), ("10:00", "17:00", 15))  # 17:00-17:45 fits, 17:30 does not
        coloring = clocks(free_starts(CONFIG, TUESDAY, COLORING, [], EARLY))
        self.assertEqual(coloring[-1], "16:00")  # two hours must end at 18:00 at the latest

    def test_shorter_saturday(self):
        starts = clocks(free_starts(CONFIG, SATURDAY, HAIRCUT, [], EARLY))
        self.assertEqual(starts[-1], "15:00")

    def test_lead_time_hides_times_that_start_too_soon(self):
        now = at(TUESDAY, 9, 0)  # the salon needs 2 hours of notice
        self.assertEqual(clocks(free_starts(CONFIG, TUESDAY, HAIRCUT, [], now))[0], "11:00")

    def test_nothing_left_late_in_the_day(self):
        self.assertEqual(free_starts(CONFIG, TUESDAY, BEARD, [], at(TUESDAY, 17, 0)), [])

    def test_busy_intervals_remove_overlapping_starts(self):
        busy = [(at(TUESDAY, 10, 0), at(TUESDAY, 10, 45))]
        starts = clocks(free_starts(CONFIG, TUESDAY, HAIRCUT, busy, EARLY))
        self.assertEqual(starts[0], "11:00")  # 10:00 and 10:30 overlap the existing visit

    def test_a_long_service_cannot_start_just_before_another_visit(self):
        busy = [(at(TUESDAY, 12, 0), at(TUESDAY, 13, 0))]
        starts = clocks(free_starts(CONFIG, TUESDAY, COLORING, busy, EARLY))
        self.assertNotIn("10:30", starts)  # would run until 12:30
        self.assertIn("10:00", starts)  # ends exactly when the next visit starts - fine
        self.assertIn("13:00", starts)

    def test_back_to_back_is_not_an_overlap(self):
        busy = [(at(TUESDAY, 10, 0), at(TUESDAY, 10, 30))]
        starts = clocks(free_starts(CONFIG, TUESDAY, BEARD, busy, EARLY))
        self.assertNotIn("10:00", starts)
        self.assertIn("10:30", starts)


class OverlapTests(unittest.TestCase):
    def test_overlaps(self):
        busy = [(at(TUESDAY, 10), at(TUESDAY, 11))]
        self.assertTrue(overlaps(at(TUESDAY, 10, 30), at(TUESDAY, 11, 30), busy))
        self.assertTrue(overlaps(at(TUESDAY, 9, 30), at(TUESDAY, 10, 30), busy))
        self.assertTrue(overlaps(at(TUESDAY, 10, 15), at(TUESDAY, 10, 45), busy))
        self.assertFalse(overlaps(at(TUESDAY, 11), at(TUESDAY, 12), busy))
        self.assertFalse(overlaps(at(TUESDAY, 9), at(TUESDAY, 10), busy))
        self.assertFalse(overlaps(at(TUESDAY, 9), at(TUESDAY, 10), []))


if __name__ == "__main__":
    unittest.main()

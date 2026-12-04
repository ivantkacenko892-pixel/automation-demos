import os
import tempfile
import unittest
from datetime import date, datetime

from booking.store import SlotTaken, Store

NOW = datetime(2025, 1, 13, 9, 0)


def at(day, hour, minute=0):
    return datetime(2025, 1, day, hour, minute)


def book(store, chat_id=1, name="Anna", start=at(14, 10), end=at(14, 11), service="haircut"):
    return store.add_booking(chat_id, name, service, start, end, NOW)


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)

    def test_add_and_get(self):
        saved = book(self.store)
        self.assertEqual(self.store.get(saved.id), saved)
        self.assertEqual((saved.client_name, saved.starts_at, saved.ends_at), ("Anna", at(14, 10), at(14, 11)))
        self.assertIsNone(self.store.get(999))

    def test_overlap_is_refused_and_not_saved(self):
        book(self.store)
        with self.assertRaises(SlotTaken):
            book(self.store, chat_id=2, start=at(14, 10, 30), end=at(14, 11, 30))
        self.assertEqual(self.store.counts(), (1, 0))

    def test_store_stays_usable_after_a_refused_booking(self):
        book(self.store)
        with self.assertRaises(SlotTaken):
            book(self.store, chat_id=2)
        later = book(self.store, chat_id=2, start=at(14, 12), end=at(14, 13))  # no transaction is left open
        self.assertEqual(later.chat_id, 2)

    def test_back_to_back_bookings_are_fine(self):
        book(self.store)
        book(self.store, chat_id=2, start=at(14, 11), end=at(14, 12))
        book(self.store, chat_id=3, start=at(14, 9), end=at(14, 10))
        self.assertEqual(self.store.counts(), (3, 0))

    def test_cancelled_time_can_be_booked_again(self):
        first = book(self.store)
        self.assertTrue(self.store.cancel(first.id, 1))
        book(self.store, chat_id=2)
        self.assertEqual(self.store.counts(), (1, 1))


class CancelTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)

    def test_only_the_owner_of_a_booking_can_cancel_it(self):
        saved = book(self.store, chat_id=1)
        self.assertFalse(self.store.cancel(saved.id, 2))
        self.assertTrue(self.store.cancel(saved.id, 1))
        self.assertFalse(self.store.cancel(saved.id, 1))  # already cancelled
        self.assertFalse(self.store.cancel(12345, 1))


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)

    def test_upcoming_is_sorted_future_active_and_own(self):
        late = book(self.store, start=at(16, 10), end=at(16, 11))
        soon = book(self.store, start=at(14, 10), end=at(14, 11))
        book(self.store, start=at(12, 10), end=at(12, 11))  # already over
        cancelled = book(self.store, start=at(15, 10), end=at(15, 11))
        self.store.cancel(cancelled.id, 1)
        book(self.store, chat_id=2, start=at(17, 10), end=at(17, 11))  # somebody else's
        self.assertEqual([item.id for item in self.store.upcoming(1, NOW)], [soon.id, late.id])

    def test_busy_intervals_cover_one_day_and_skip_cancelled(self):
        book(self.store, start=at(14, 10), end=at(14, 11))
        gone = book(self.store, start=at(14, 12), end=at(14, 13))
        self.store.cancel(gone.id, 1)
        book(self.store, start=at(15, 10), end=at(15, 11))
        self.assertEqual(self.store.busy_intervals(date(2025, 1, 14)), [(at(14, 10), at(14, 11))])

    def test_due_reminders_window(self):
        inside = book(self.store, start=at(14, 8), end=at(14, 9))  # 23 hours away
        book(self.store, chat_id=2, start=at(14, 12), end=at(14, 13))  # 27 hours away
        book(self.store, chat_id=3, start=at(13, 8), end=at(13, 9))  # already started
        cancelled = book(self.store, chat_id=4, start=at(14, 9), end=at(14, 10))
        self.store.cancel(cancelled.id, 4)
        self.assertEqual([item.id for item in self.store.due_reminders(NOW, 24)], [inside.id])

    def test_a_reminded_booking_is_not_due_again(self):
        saved = book(self.store, start=at(14, 8), end=at(14, 9))
        self.store.mark_reminded(saved.id)
        self.assertEqual(self.store.due_reminders(NOW, 24), [])


class PersistenceTests(unittest.TestCase):
    def test_bookings_survive_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bookings.db")
            with Store(path) as store:
                saved = book(store)
            with Store(path) as store:
                self.assertEqual(store.get(saved.id), saved)


if __name__ == "__main__":
    unittest.main()

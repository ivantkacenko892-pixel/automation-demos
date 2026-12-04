import unittest
from datetime import datetime

from booking.config import load_config
from booking.reminders import send_due_reminders
from booking.simulator import DEMO_NOW, DEMO_REMIND_AT, DEMO_STEPS, play, seed_demo_store
from booking.store import Store

BOTH_DUE = datetime(2025, 1, 13, 12, 30)  # Monday 12:30: both Tuesday visits (10:00 and 12:00) start within 24 hours


class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.store = Store()
        self.addCleanup(self.store.close)
        seed_demo_store(self.store)  # Marcus 10:00 and Julia 12:00 on Tuesday 14 January
        self.sent = []

    def send(self, chat_id, reply):
        self.sent.append((chat_id, reply.text))

    def remind(self, now, locale="en"):
        return send_due_reminders(self.store, self.config, locale, self.send, now)

    def test_reminders_go_out_once(self):
        self.assertEqual(self.remind(DEMO_REMIND_AT), 1)  # Monday 11:30: Marcus (Tue 10:00) is within 24 hours, Julia (12:00) is not
        self.assertEqual(self.remind(DEMO_REMIND_AT), 0)
        self.assertEqual([chat_id for chat_id, _ in self.sent], [101])

    def test_nothing_is_sent_before_the_window_opens(self):
        self.assertEqual(self.remind(datetime(2025, 1, 13, 9, 0)), 0)  # 25 hours before Marcus's visit

    def test_the_window_opens_for_each_visit_on_its_own(self):
        self.assertEqual(self.remind(datetime(2025, 1, 13, 10, 30)), 1)  # Marcus (10:00) is within 24 hours, Julia is not
        self.assertEqual(self.remind(datetime(2025, 1, 13, 12, 30)), 1)  # now Julia's turn
        self.assertEqual([chat_id for chat_id, _ in self.sent], [101, 102])

    def test_no_reminder_after_the_visit_started(self):
        self.assertEqual(self.remind(datetime(2025, 1, 14, 10, 30)), 1)  # only Julia is still ahead

    def test_cancelled_visits_get_no_reminder(self):
        self.store.cancel(self.store.upcoming(101, DEMO_NOW)[0].id, 101)
        self.assertEqual(self.remind(BOTH_DUE), 1)
        self.assertEqual(self.sent[0][0], 102)

    def test_failed_send_is_retried_next_time(self):
        calls = []

        def flaky(chat_id, reply):
            calls.append(chat_id)
            if len(calls) == 1:
                raise RuntimeError("network down")

        with self.assertRaises(RuntimeError):
            send_due_reminders(self.store, self.config, "en", flaky, BOTH_DUE)
        self.assertEqual(send_due_reminders(self.store, self.config, "en", flaky, BOTH_DUE), 2)  # nobody was lost
        self.assertEqual(calls, [101, 101, 102])

    def test_text_names_service_salon_and_time(self):
        self.remind(DEMO_REMIND_AT)
        self.assertEqual(
            self.sent[0][1], "Reminder: Haircut at Salon Lumen, Tue 14 Jan, 10:00.\nTo cancel, send /my."
        )

    def test_reminder_in_german(self):
        self.remind(DEMO_REMIND_AT, locale="de")
        self.assertTrue(self.sent[0][1].startswith("Erinnerung: Haircut bei Salon Lumen, Di 14. Jan, 10:00."))

    def test_the_demo_transcript_only_contains_the_clients_own_reminder(self):
        events = play(self.config, self.store, "en", DEMO_NOW, DEMO_STEPS, remind_at=DEMO_REMIND_AT)
        reminders = [event.text for event in events if event.kind == "reminder"]
        self.assertEqual(len(reminders), 1)
        self.assertIn("Tue 14 Jan, 11:00", reminders[0])  # Anna's visit, not Marcus's 10:00


if __name__ == "__main__":
    unittest.main()

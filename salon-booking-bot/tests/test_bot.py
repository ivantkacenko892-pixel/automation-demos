import unittest
from datetime import datetime

from booking.bot import run
from booking.config import load_config
from booking.flow import BookingFlow
from booking.simulator import DEMO_NOW, seed_demo_store
from booking.store import Store
from booking.telegram import TelegramError

NOW = DEMO_NOW


def message(update_id, chat_id, text, name="Anna"):
    return {"update_id": update_id, "message": {"chat": {"id": chat_id, "type": "private"}, "from": {"first_name": name}, "text": text}}


def press(update_id, chat_id, data, callback_id="cb"):
    return {
        "update_id": update_id,
        "callback_query": {"id": callback_id, "data": data, "from": {"first_name": "Anna"}, "message": {"chat": {"id": chat_id, "type": "private"}}},
    }


class FakeClient:
    """Plays back one answer per poll: a list of updates, or an exception to raise."""

    def __init__(self, polls, fail_sending_to=()):
        self.polls = list(polls)
        self.offsets = []
        self.sent = []
        self.answered = []
        self.fail_sending_to = set(fail_sending_to)

    def get_updates(self, offset, poll_seconds=25):
        self.offsets.append(offset)
        item = self.polls.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def send(self, chat_id, reply):
        if chat_id in self.fail_sending_to:
            raise TelegramError("Forbidden: bot was blocked by the user")
        self.sent.append((chat_id, reply))

    def answer_callback(self, callback_id):
        self.answered.append(callback_id)


class BotTestCase(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.store = Store()
        self.addCleanup(self.store.close)
        self.log = []
        self.slept = []

    def serve(self, client, flow=None, polls=None, now=NOW, remind_every=60.0):
        flow = flow or BookingFlow(self.config, self.store, "en")
        run(
            client,
            flow,
            self.store,
            self.config,
            "en",
            now_fn=lambda: now,
            sleep=self.slept.append,
            log=self.log.append,
            max_polls=polls if polls is not None else len(client.polls),
            remind_every=remind_every,
        )


class ConversationTests(BotTestCase):
    def test_answers_messages_and_button_presses(self):
        client = FakeClient([[message(10, 7, "/start")], [press(11, 7, "book", "cb1")]])
        self.serve(client)
        self.assertEqual([chat_id for chat_id, _ in client.sent], [7, 7])
        self.assertIn("Hello, Anna!", client.sent[0][1].text)
        self.assertEqual(client.sent[1][1].text, "What would you like to book?")
        self.assertEqual(client.answered, ["cb1"])  # the button spinner is stopped

    def test_updates_are_confirmed_by_advancing_the_offset(self):
        client = FakeClient([[message(10, 7, "/start"), message(11, 7, "/help")], []])
        self.serve(client)
        self.assertEqual(client.offsets, [None, 12])

    def test_unsupported_updates_are_skipped_but_confirmed(self):
        photo = {"update_id": 20, "message": {"chat": {"id": 7, "type": "private"}, "photo": [{}]}}
        client = FakeClient([[photo], []])
        self.serve(client)
        self.assertEqual(client.sent, [])
        self.assertEqual(client.offsets, [None, 21])

    def test_a_full_booking_through_the_bot(self):
        updates = [
            [message(1, 7, "/book")],
            [press(2, 7, "svc:haircut")],
            [press(3, 7, "day:2025-01-14")],
            [press(4, 7, "time:11:00")],
            [press(5, 7, "yes")],
        ]
        client = FakeClient(updates)
        self.serve(client)
        self.assertIn("Done!", client.sent[-1][1].text)
        self.assertEqual(len(self.store.upcoming(7, NOW)), 1)


class FailureTests(BotTestCase):
    def test_network_errors_are_retried_with_backoff(self):
        down = TelegramError("Network error: unreachable")
        client = FakeClient([down, down, [message(1, 7, "/start")]])
        self.serve(client)
        self.assertEqual(self.slept, [2.0, 4.0])  # waits longer each time
        self.assertEqual(len(client.sent), 1)  # and recovers
        self.assertEqual(sum("warning" in line for line in self.log), 2)

    def test_backoff_is_capped(self):
        down = TelegramError("down")
        client = FakeClient([down] * 8)
        self.serve(client)
        self.assertEqual(max(self.slept), 30.0)

    def test_a_blocked_client_does_not_stop_the_others(self):
        client = FakeClient([[message(1, 6, "/start"), message(2, 7, "/start")]], fail_sending_to={6})
        self.serve(client)
        self.assertEqual([chat_id for chat_id, _ in client.sent], [7])
        self.assertTrue(any("could not answer chat 6" in line for line in self.log))

    def test_a_bug_in_one_conversation_does_not_stop_the_bot(self):
        class Buggy(BookingFlow):
            def handle(self, incoming, now):
                if incoming.chat_id == 6:
                    raise RuntimeError("boom")
                return super().handle(incoming, now)

        client = FakeClient([[message(1, 6, "/start"), message(2, 7, "/start")]])
        self.serve(client, flow=Buggy(self.config, self.store, "en"))
        self.assertEqual([chat_id for chat_id, _ in client.sent], [7])
        self.assertTrue(any("error: update 1 failed" in line for line in self.log))


class ReminderTests(BotTestCase):
    def setUp(self):
        super().setUp()
        seed_demo_store(self.store)  # Marcus: Tuesday 10:00

    def test_reminders_are_sent_by_the_loop(self):
        client = FakeClient([[]])
        self.serve(client, now=datetime(2025, 1, 13, 11, 30))
        self.assertEqual([chat_id for chat_id, _ in client.sent], [101])
        self.assertIn("Reminder: Haircut at Salon Lumen", client.sent[0][1].text)

    def test_reminders_are_checked_on_their_own_schedule_and_never_repeated(self):
        client = FakeClient([[], [], []])
        self.serve(client, now=datetime(2025, 1, 13, 11, 30))
        self.assertEqual(len(client.sent), 1)

    def test_a_failed_reminder_is_logged_and_retried_on_the_next_check(self):
        client = FakeClient([[], []], fail_sending_to={101})
        self.serve(client, now=datetime(2025, 1, 13, 11, 30), remind_every=0)  # check after every poll
        self.assertEqual(sum("reminders will be retried" in line for line in self.log), 2)
        self.assertEqual(len(self.store.due_reminders(datetime(2025, 1, 13, 11, 30), 24)), 1)  # still pending


if __name__ == "__main__":
    unittest.main()

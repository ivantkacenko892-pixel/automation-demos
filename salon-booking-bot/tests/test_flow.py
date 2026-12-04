import unittest
from datetime import datetime
from unittest import mock

from booking.config import config_from_dict, load_config
from booking.flow import BookingFlow, Button, Incoming
from booking.simulator import DEMO_NOW, DEMO_STEPS, Chat, play, seed_demo_store
from booking.store import SlotTaken, Store

NOW = DEMO_NOW  # Monday 13 January 2025, 09:00 - the salon is closed on Mondays


def labels(replies):
    return [button.label for row in replies[-1].buttons for button in row]


class FlowTestCase(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.store = Store()
        self.addCleanup(self.store.close)
        self.owner_messages = []
        self.flow = BookingFlow(self.config, self.store, "en", notify_owner=self.owner_messages.append)

    def chat(self, chat_id=1, name="Anna", now=NOW):
        return Chat(self.flow, chat_id, name, now)

    def book_haircut(self, chat, day="Tue 14", time="11:00"):
        chat.say("/book")
        chat.tap("Haircut")
        chat.tap(day)
        chat.tap(time)
        return chat.tap("Yes")


class BookingTests(FlowTestCase):
    def test_welcome_greets_by_name_and_shows_the_menu(self):
        replies = self.chat().say("/start")
        self.assertIn("Hello, Anna!", replies[0].text)
        self.assertEqual(labels(replies), ["Book a visit", "My bookings"])

    def test_welcome_without_a_name(self):
        replies = self.chat(name="").say("/start")
        self.assertIn("Hello! I'm", replies[0].text)

    def test_the_demo_script_books_the_visit_and_tells_the_owner(self):
        events = play(self.config, self.store, "en", NOW, DEMO_STEPS)
        booking = self.store.upcoming(1, NOW)[0]
        self.assertEqual((booking.starts_at, booking.ends_at), (datetime(2025, 1, 14, 11, 0), datetime(2025, 1, 14, 11, 45)))
        self.assertEqual([event.text for event in events if event.kind == "owner"], ["New booking: Anna, Haircut, Tue 14 Jan, 11:00"])

    def test_services_are_listed_with_duration_and_price(self):
        replies = self.chat().say("/book")
        self.assertEqual(labels(replies)[0], "Haircut · 45 min · 35 €")
        self.assertEqual(len(labels(replies)), 4)

    def test_closed_days_are_not_offered(self):
        chat = self.chat()
        chat.say("/book")
        days = labels(chat.tap("Haircut"))
        self.assertNotIn("Mon 13 Jan", days)  # closed today
        self.assertNotIn("Sun 19 Jan", days)
        self.assertEqual(days[0], "Tue 14 Jan")

    def test_times_that_start_too_soon_are_not_offered(self):
        chat = self.chat(now=datetime(2025, 1, 14, 10, 0))  # Tuesday 10:00, two hours of notice are needed
        chat.say("/book")
        chat.tap("Haircut")
        times = labels(chat.tap("Tue 14"))
        self.assertEqual(times[0], "12:00")

    def test_taken_times_are_not_offered(self):
        seed_demo_store(self.store)  # Marcus 10:00-10:45, Julia 12:00-13:00
        chat = self.chat()
        chat.say("/book")
        chat.tap("Haircut")
        times = labels(chat.tap("Tue 14"))
        self.assertEqual(times[:-1], ["11:00", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30", "17:00"])

    def test_declining_the_confirmation_saves_nothing(self):
        chat = self.chat()
        chat.say("/book")
        chat.tap("Haircut")
        chat.tap("Tue 14")
        chat.tap("11:00")
        replies = chat.tap("No")
        self.assertEqual(replies[0].text, "Okay, nothing was booked.")
        self.assertEqual(self.store.counts(), (0, 0))
        self.assertEqual(self.owner_messages, [])

    def test_a_booked_time_disappears_for_the_next_client(self):
        self.book_haircut(self.chat(1, "Anna"))
        other = self.chat(2, "Leo")
        other.say("/book")
        other.tap("Haircut")
        times = labels(other.tap("Tue 14"))
        self.assertNotIn("11:00", times)
        self.assertNotIn("10:30", times)  # a 45-minute haircut would run into Anna's visit

    def test_two_clients_cannot_double_book_a_slot(self):
        leo, mia = self.chat(2, "Leo"), self.chat(3, "Mia")
        for chat in (leo, mia):
            chat.say("/book")
            chat.tap("Haircut")
            chat.tap("Tue 14")
            chat.tap("13:00")
        self.assertIn("Done!", mia.tap("Yes")[0].text)
        replies = leo.tap("Yes")  # Leo's screen is out of date
        self.assertIn("has just been taken", replies[0].text)
        self.assertNotIn("13:00", labels(replies))
        self.assertEqual(self.store.upcoming(2, NOW), [])
        self.assertEqual(len(self.store.upcoming(3, NOW)), 1)

    def test_losing_the_race_at_the_database_is_handled_too(self):
        chat = self.chat()
        chat.say("/book")
        chat.tap("Haircut")
        chat.tap("Tue 14")
        chat.tap("11:00")
        # somebody else saves the slot between the availability check and the insert
        with mock.patch.object(self.store, "add_booking", side_effect=SlotTaken):
            replies = chat.tap("Yes")
        self.assertIn("has just been taken", replies[0].text)
        self.assertEqual(self.owner_messages, [])

    def test_a_day_that_fills_up_is_removed_from_the_list(self):
        config = config_from_dict(
            {
                "name": "Tiny",
                "days_ahead": 1,
                "opening_hours": {"tue": ["10:00", "10:30"]},
                "services": [{"id": "beard", "name": "Beard trim", "minutes": 30, "price": 15}],
            }
        )
        flow = BookingFlow(config, self.store, "en")
        first = Chat(flow, 1, "Anna", NOW)
        first.say("/book")
        first.tap("Beard")
        first.tap("Tue 14")
        first.tap("10:00")
        first.tap("Yes")
        second = Chat(flow, 2, "Leo", NOW)
        second.say("/book")
        replies = second.tap("Beard")
        self.assertIn("no free times", replies[0].text)

    def test_no_free_days_at_all(self):
        config = config_from_dict(
            {
                "name": "Tiny",
                "days_ahead": 1,
                "opening_hours": {"tue": ["10:00", "18:00"]},
                "services": [{"id": "beard", "name": "Beard trim", "minutes": 30, "price": 15}],
            }
        )
        chat = Chat(BookingFlow(config, self.store, "en"), 1, "Anna", datetime(2025, 1, 15, 9, 0))  # Wednesday
        chat.say("/book")
        self.assertIn("no free times for Beard trim in the next 1 days", chat.tap("Beard")[0].text)


class RobustnessTests(FlowTestCase):
    def press(self, data, chat_id=9):
        return self.flow.handle(Incoming(chat_id, data=data, name="X"), NOW)

    def test_stale_buttons_restart_the_conversation(self):
        for data in ("time:11:00", "day:2025-01-14", "yes", "svc:nope"):
            with self.subTest(data):
                self.assertEqual(self.press(data)[0].text, "Let's start again.")
        self.assertEqual(self.store.counts(), (0, 0))

    def test_tampered_button_data_is_harmless(self):
        for data in ("", "zzz", "cancel:abc", "cancel:999", "day:garbage", "time:25:99", "svc:", "book:extra"):
            with self.subTest(data):
                self.assertTrue(self.press(data)[0].text)  # always answers, never crashes
        self.assertEqual(self.store.counts(), (0, 0))

    def test_a_day_that_is_not_offered_shows_the_day_list_again(self):
        chat = self.chat()
        chat.say("/book")
        chat.tap("Haircut")
        replies = self.press("day:2025-01-13", chat_id=1)  # Monday, closed
        self.assertEqual(replies[0].text, "Haircut: pick a day.")

    def test_a_time_that_is_not_offered_is_refused_with_the_time_list(self):
        chat = self.chat()
        chat.say("/book")
        chat.tap("Haircut")
        chat.tap("Tue 14")
        replies = self.press("time:03:00", chat_id=1)
        self.assertIn("has just been taken", replies[0].text)
        self.assertEqual(self.store.counts(), (0, 0))

    def test_unknown_text_gets_a_hint_and_the_menu(self):
        replies = self.chat().say("what's up?")
        self.assertIn("did not understand", replies[0].text)
        self.assertEqual(labels(replies), ["Book a visit", "My bookings"])

    def test_commands_with_the_bot_name_work(self):
        self.assertEqual(self.chat().say("/book@SalonLumenBot")[0].text, "What would you like to book?")

    def test_help(self):
        self.assertIn("/book", self.chat().say("/help")[0].text)

    def test_unknown_language_fails_early(self):
        with self.assertRaises(ValueError):
            BookingFlow(self.config, self.store, "xx")

    def test_button_data_must_fit_telegram_limits(self):
        with self.assertRaises(ValueError):
            Button("too long", "x" * 65)
        Button("fits", "x" * 64)


class MyBookingsTests(FlowTestCase):
    def test_no_bookings(self):
        self.assertEqual(self.chat().say("/my")[0].text, "You have no upcoming bookings.")

    def test_list_and_cancel(self):
        anna = self.chat()
        self.book_haircut(anna)
        replies = anna.say("/my")
        self.assertIn("- Haircut, Tue 14 Jan, 11:00", replies[0].text)
        cancelled = anna.tap("Cancel")
        self.assertIn("Cancelled: Haircut, Tue 14 Jan, 11:00", cancelled[0].text)
        self.assertEqual(self.store.upcoming(1, NOW), [])
        self.assertEqual(self.owner_messages[-1], "Cancelled: Anna, Haircut, Tue 14 Jan, 11:00")
        # the time is free again
        leo = self.chat(2, "Leo")
        leo.say("/book")
        leo.tap("Haircut")
        self.assertIn("11:00", labels(leo.tap("Tue 14")))

    def test_cancelling_twice(self):
        anna = self.chat()
        self.book_haircut(anna)
        booking_id = self.store.upcoming(1, NOW)[0].id
        anna.say("/my")
        anna.tap("Cancel")
        # the old "Cancel" button is still in the chat history, so it can be pressed again
        replies = self.flow.handle(Incoming(1, data=f"cancel:{booking_id}", name="Anna"), NOW)
        self.assertIn("could not find", replies[0].text)
        self.assertEqual(len(self.owner_messages), 2)  # one booking, one cancellation - not two cancellations

    def test_nobody_can_cancel_somebody_elses_booking(self):
        self.book_haircut(self.chat(1, "Anna"))
        booking_id = self.store.upcoming(1, NOW)[0].id
        replies = self.flow.handle(Incoming(2, data=f"cancel:{booking_id}", name="Leo"), NOW)
        self.assertIn("could not find", replies[0].text)
        self.assertEqual(len(self.store.upcoming(1, NOW)), 1)


class LanguageTests(FlowTestCase):
    def test_german_and_ukrainian_booking_by_button_data(self):
        expected = {"de": ("Hallo, Anna!", "Erledigt!"), "uk": ("Привіт, Anna!", "Готово!")}
        for index, (locale, (greeting, done)) in enumerate(expected.items(), start=10):
            with self.subTest(locale):
                flow = BookingFlow(self.config, self.store, locale)
                self.assertIn(greeting, flow.handle(Incoming(index, text="/start", name="Anna"), NOW)[0].text)
                # book a different time per language: they share one store
                path = ["book", "svc:haircut", "day:2025-01-14", f"time:1{index - 10 + 4}:00", "yes"]
                for data in path:
                    replies = flow.handle(Incoming(index, data=data, name="Anna"), NOW)
                self.assertIn(done, replies[0].text)
        self.assertEqual(self.store.counts(), (2, 0))


if __name__ == "__main__":
    unittest.main()

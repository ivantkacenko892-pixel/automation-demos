import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from booking.cli import main
from booking.config import load_config
from booking.console import run_console
from booking.flow import BookingFlow
from booking.simulator import DEMO_NOW
from booking.store import Store
from booking.telegram import TelegramClient


def run_main(argv, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv, **kwargs)
    return code, out.getvalue(), err.getvalue()


def typed(*lines):
    queue = list(lines)

    def input_fn(prompt):
        if not queue:
            raise EOFError
        return queue.pop(0)

    return input_fn


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        self.flow = BookingFlow(load_config(), self.store, "en")
        self.output = []

    def chat(self, *lines):
        run_console(self.flow, now_fn=lambda: DEMO_NOW, input_fn=typed(*lines), output=self.output.append)
        return "\n".join(self.output)

    def test_book_a_visit_by_typing_numbers(self):
        # 1 Book a visit, 1 Haircut, 1 first day (Tue 14 Jan), 1 first time (10:00), 1 "Yes, book it"
        text = self.chat("1", "1", "1", "1", "1", "q")
        self.assertIn("Done! Haircut, Tue 14 Jan, 10:00.", text)
        self.assertEqual(len(self.store.upcoming(1, DEMO_NOW)), 1)

    def test_buttons_are_numbered(self):
        text = self.chat("q")
        self.assertIn("[1] Book a visit", text)
        self.assertIn("[2] My bookings", text)

    def test_text_and_out_of_range_numbers_go_to_the_bot(self):
        text = self.chat("/help", "99", "")
        self.assertIn("/book - book a visit", text)
        self.assertIn("I did not understand that", text)  # "99" is not a button, so it is treated as text

    def test_end_of_input_stops_the_chat(self):
        self.assertIn("Console chat", self.chat())  # no "q" - the input just ends


class MainTests(unittest.TestCase):
    def test_default_mode_is_the_offline_console(self):
        code, out, err = run_main([], input_fn=typed("q"))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Console chat with the bot", out)
        self.assertIn("Salon Lumen", out)

    def test_language_switch(self):
        code, out, _ = run_main(["--lang", "de"], input_fn=typed("q"))
        self.assertEqual(code, 0)
        self.assertIn("Termin buchen", out)

    def test_unknown_language_is_rejected_by_the_parser(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--lang", "xx"])

    def test_live_mode_needs_a_token(self):
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": ""}):
            code, out, err = run_main(["--live"])
        self.assertEqual(code, 1)
        self.assertIn("TELEGRAM_BOT_TOKEN", err)

    def test_owner_chat_id_must_be_a_number(self):
        client = TelegramClient("1:abc", transport=mock.Mock())
        with mock.patch.dict(os.environ, {"OWNER_CHAT_ID": "me"}):
            code, _, err = run_main(["--live"], client=client)
        self.assertEqual(code, 1)
        self.assertIn("OWNER_CHAT_ID", err)

    def test_live_mode_runs_the_bot_loop(self):
        calls = []

        def transport(url, payload, timeout):
            calls.append(url.rsplit("/", 1)[1])
            return {"ok": True, "result": []}

        client = TelegramClient("1:abc", transport=transport)
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"OWNER_CHAT_ID": "55"}):
            code, out, _ = run_main(["--live", "--db", os.path.join(folder, "b.db")], client=client, max_polls=2)
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["getUpdates", "getUpdates"])
        self.assertIn("bot is running", out)
        self.assertIn("the owner is notified", out)

    def test_missing_config_file_is_a_clean_error(self):
        code, _, err = run_main(["--config", os.path.join(tempfile.gettempdir(), "no-such-salon.json")])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))

    def test_broken_config_is_a_clean_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "salon.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('{"name": "X", "services": [], "opening_hours": {"tue": ["10:00", "18:00"]}}')
            code, _, err = run_main(["--config", path])
        self.assertEqual(code, 1)
        self.assertIn("services", err)


if __name__ == "__main__":
    unittest.main()

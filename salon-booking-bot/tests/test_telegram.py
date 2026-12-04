import io
import os
import unittest
import urllib.error
from unittest import mock

from booking.flow import Button, Reply
from booking.telegram import TelegramClient, TelegramError, parse_update, urllib_transport

TOKEN = "123456:SECRET-TOKEN"


class FakeTransport:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, payload, timeout):
        self.calls.append((url, payload, timeout))
        return self.answers.pop(0)


def ok(result=True):
    return {"ok": True, "result": result}


class ClientTests(unittest.TestCase):
    def test_send_builds_an_inline_keyboard(self):
        transport = FakeTransport(ok())
        reply = Reply("Pick one", [[Button("A", "a"), Button("B", "b")], [Button("Back", "back")]])
        TelegramClient(TOKEN, transport).send(42, reply)
        url, payload, _ = transport.calls[0]
        self.assertTrue(url.endswith("/sendMessage"))
        self.assertEqual(payload["chat_id"], 42)
        self.assertEqual(
            payload["reply_markup"]["inline_keyboard"],
            [[{"text": "A", "callback_data": "a"}, {"text": "B", "callback_data": "b"}], [{"text": "Back", "callback_data": "back"}]],
        )

    def test_send_without_buttons_has_no_keyboard(self):
        transport = FakeTransport(ok())
        TelegramClient(TOKEN, transport).send(42, Reply("Hello"))
        self.assertNotIn("reply_markup", transport.calls[0][1])

    def test_get_updates(self):
        transport = FakeTransport(ok([{"update_id": 5}]), ok([]))
        client = TelegramClient(TOKEN, transport)
        self.assertEqual(client.get_updates(None, poll_seconds=20), [{"update_id": 5}])
        self.assertEqual(client.get_updates(6, poll_seconds=20), [])
        first, second = transport.calls
        self.assertNotIn("offset", first[1])
        self.assertEqual(second[1]["offset"], 6)
        self.assertEqual(second[1]["timeout"], 20)
        self.assertGreater(second[2], 20)  # the HTTP timeout must be longer than the long-poll timeout
        self.assertEqual(second[1]["allowed_updates"], ["message", "callback_query"])

    def test_answer_callback(self):
        transport = FakeTransport(ok())
        TelegramClient(TOKEN, transport).answer_callback("cb1")
        self.assertTrue(transport.calls[0][0].endswith("/answerCallbackQuery"))
        self.assertEqual(transport.calls[0][1], {"callback_query_id": "cb1"})

    def test_api_errors_are_reported_without_the_token(self):
        client = TelegramClient(TOKEN, FakeTransport({"ok": False, "description": "Forbidden: bot was blocked"}))
        with self.assertRaises(TelegramError) as caught:
            client.send(1, Reply("hi"))
        self.assertIn("bot was blocked", str(caught.exception))
        self.assertNotIn("SECRET", str(caught.exception))

    def test_token_is_required(self):
        with self.assertRaises(TelegramError):
            TelegramClient("")

    def test_from_env(self):
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": ""}):
            with self.assertRaises(TelegramError) as caught:
                TelegramClient.from_env()
            self.assertIn("TELEGRAM_BOT_TOKEN", str(caught.exception))
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": TOKEN}):
            self.assertIsInstance(TelegramClient.from_env(), TelegramClient)


class TransportTests(unittest.TestCase):
    URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    def test_network_errors_do_not_leak_the_token(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("connection refused")):
            with self.assertRaises(TelegramError) as caught:
                urllib_transport(self.URL, {}, 1.0)
        self.assertIn("connection refused", str(caught.exception))
        self.assertNotIn("SECRET", str(caught.exception))

    def test_http_errors_do_not_leak_the_token(self):
        error = urllib.error.HTTPError(self.URL, 403, "Forbidden", {}, io.BytesIO(b'{"description": "blocked"}'))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(TelegramError) as caught:
                urllib_transport(self.URL, {}, 1.0)
        self.assertIn("403", str(caught.exception))
        self.assertNotIn("SECRET", str(caught.exception))

    def test_a_timeout_is_a_telegram_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            with self.assertRaises(TelegramError):
                urllib_transport(self.URL, {}, 1.0)


def private_message(text="/start", name="Anna"):
    return {"update_id": 1, "message": {"chat": {"id": 7, "type": "private"}, "from": {"first_name": name}, "text": text}}


class ParseUpdateTests(unittest.TestCase):
    def test_text_message(self):
        incoming, callback_id = parse_update(private_message("/book"))
        self.assertEqual((incoming.chat_id, incoming.text, incoming.data, incoming.name), (7, "/book", None, "Anna"))
        self.assertIsNone(callback_id)

    def test_button_press(self):
        update = {
            "update_id": 2,
            "callback_query": {"id": "cb9", "data": "svc:haircut", "from": {"first_name": "Leo"}, "message": {"chat": {"id": 8, "type": "private"}}},
        }
        incoming, callback_id = parse_update(update)
        self.assertEqual((incoming.chat_id, incoming.data, incoming.name, callback_id), (8, "svc:haircut", "Leo", "cb9"))

    def test_missing_first_name(self):
        update = private_message()
        del update["message"]["from"]
        self.assertEqual(parse_update(update)[0].name, "")

    def test_groups_are_ignored(self):
        update = private_message()
        update["message"]["chat"]["type"] = "group"
        self.assertIsNone(parse_update(update))

    def test_unsupported_updates_are_ignored(self):
        photo = {"update_id": 3, "message": {"chat": {"id": 7, "type": "private"}, "photo": [{}]}}
        for update in ({"update_id": 4}, photo, {"update_id": 5, "message": "oops"}, {"callback_query": {"data": "x"}}):
            with self.subTest(update=update):
                self.assertIsNone(parse_update(update))


if __name__ == "__main__":
    unittest.main()

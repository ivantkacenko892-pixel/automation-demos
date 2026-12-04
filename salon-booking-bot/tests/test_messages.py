import re
import unittest
from datetime import date, datetime

from booking.messages import LOCALES, format_day, format_when, message

PLACEHOLDER = re.compile(r"\{(\w+)\}")
EVERYTHING = dict(
    greeting_name=", Anna",
    salon="Salon",
    service="Haircut",
    day="14",
    weekday="Tue",
    month="Jan",
    days=14,
    price="35 €",
    when="Tue 14 Jan, 11:00",
    client="Anna",
)


class LocaleTests(unittest.TestCase):
    def test_every_language_has_the_same_texts(self):
        english = set(LOCALES["en"])
        for code, texts in LOCALES.items():
            with self.subTest(code):
                self.assertEqual(set(texts), english)

    def test_every_language_uses_the_same_placeholders(self):
        for key, template in LOCALES["en"].items():
            if not isinstance(template, str):
                continue
            expected = set(PLACEHOLDER.findall(template))
            for code, texts in LOCALES.items():
                with self.subTest(key=key, language=code):
                    self.assertEqual(set(PLACEHOLDER.findall(texts[key])), expected)

    def test_every_text_can_be_formatted(self):
        for code, texts in LOCALES.items():
            for key, template in texts.items():
                if isinstance(template, str):
                    with self.subTest(key=key, language=code):
                        self.assertTrue(message(code, key, **EVERYTHING))

    def test_unknown_language(self):
        with self.assertRaises(ValueError):
            message("xx", "welcome", greeting_name="", salon="")


class DateTests(unittest.TestCase):
    def test_day_format(self):
        tuesday = date(2025, 1, 14)
        self.assertEqual(format_day("en", tuesday), "Tue 14 Jan")
        self.assertEqual(format_day("de", tuesday), "Di 14. Jan")
        self.assertEqual(format_day("uk", tuesday), "Вт 14 січ")

    def test_when(self):
        self.assertEqual(format_when("en", datetime(2025, 3, 7, 9, 5)), "Fri 7 Mar, 09:05")


if __name__ == "__main__":
    unittest.main()

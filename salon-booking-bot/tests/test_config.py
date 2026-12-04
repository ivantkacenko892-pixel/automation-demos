import copy
import json
import os
import tempfile
import unittest

from booking.config import DEFAULT_CONFIG_DATA, config_from_dict, load_config

EXAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "salon.example.json")


def changed(**changes):
    data = copy.deepcopy(DEFAULT_CONFIG_DATA)
    data.update(changes)
    return data


class LoadTests(unittest.TestCase):
    def test_built_in_salon(self):
        config = load_config()
        self.assertEqual(config.name, "Salon Lumen")
        self.assertEqual([service.id for service in config.services], ["haircut", "coloring", "manicure", "beard"])
        self.assertEqual(sorted(config.opening_hours), [1, 2, 3, 4, 5])  # Tuesday to Saturday, closed Sunday/Monday

    def test_example_file_matches_the_built_in_salon(self):
        with open(EXAMPLE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle), DEFAULT_CONFIG_DATA)
        self.assertEqual(load_config(EXAMPLE), load_config())

    def test_money(self):
        config = load_config()
        self.assertEqual(config.money(35), "35 €")
        self.assertEqual(config.money(12.5), "12.5 €")

    def test_service_lookup(self):
        config = load_config()
        self.assertEqual(config.service("beard").minutes, 30)
        self.assertIsNone(config.service("nope"))

    def test_invalid_json_file_names_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "salon.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{oops")
            with self.assertRaises(ValueError) as caught:
                load_config(path)
            self.assertIn("salon.json", str(caught.exception))


class ValidationTests(unittest.TestCase):
    def test_rejects_bad_configurations(self):
        bad = {
            "no name": changed(name=" "),
            "not an object": [],
            "unknown weekday": changed(opening_hours={"funday": ["10:00", "18:00"]}),
            "closes before opening": changed(opening_hours={"tue": ["18:00", "10:00"]}),
            "bad time": changed(opening_hours={"tue": ["10:00", "late"]}),
            "never open": changed(opening_hours={}),
            "no services": changed(services=[]),
            "duplicate id": changed(services=[{"id": "a", "name": "A", "minutes": 30, "price": 1}] * 2),
            "id with spaces": changed(services=[{"id": "hair cut", "name": "A", "minutes": 30, "price": 1}]),
            "zero minutes": changed(services=[{"id": "a", "name": "A", "minutes": 0, "price": 1}]),
            "negative price": changed(services=[{"id": "a", "name": "A", "minutes": 30, "price": -1}]),
            "step too small": changed(step_minutes=3),
            "days ahead is a string": changed(days_ahead="14"),
        }
        for label, data in bad.items():
            with self.subTest(label):
                with self.assertRaises(ValueError):
                    config_from_dict(data)

    def test_defaults_are_filled_in(self):
        data = {k: v for k, v in DEFAULT_CONFIG_DATA.items() if k in ("name", "opening_hours", "services")}
        config = config_from_dict(data)
        self.assertEqual((config.step_minutes, config.lead_minutes, config.days_ahead), (30, 120, 14))


if __name__ == "__main__":
    unittest.main()

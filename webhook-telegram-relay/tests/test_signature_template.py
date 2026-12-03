import unittest

from relay.signature import sign, verify
from relay.template import has_content, lookup, render


class SignatureTests(unittest.TestCase):
    def test_roundtrip(self):
        body = b'{"title": "Hi"}'
        self.assertTrue(verify("secret", body, sign("secret", body)))

    def test_known_value(self):
        # HMAC-SHA256("key", "The quick brown fox jumps over the lazy dog")
        self.assertEqual(
            sign("key", b"The quick brown fox jumps over the lazy dog"),
            "sha256=f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8",
        )

    def test_wrong_secret_body_or_header(self):
        body = b"payload"
        self.assertFalse(verify("other", body, sign("secret", body)))
        self.assertFalse(verify("secret", b"changed", sign("secret", body)))
        self.assertFalse(verify("secret", body, ""))
        self.assertFalse(verify("secret", body, "sha256=deadbeef"))

    def test_header_whitespace_is_tolerated(self):
        body = b"x"
        self.assertTrue(verify("s", body, "  " + sign("s", body) + "\n"))


class TemplateTests(unittest.TestCase):
    PAYLOAD = {"title": "Deploy", "user": {"name": "Ivan"}, "items": [{"id": 7}], "empty": None}

    def test_lookup_paths(self):
        self.assertEqual(lookup(self.PAYLOAD, "title"), "Deploy")
        self.assertEqual(lookup(self.PAYLOAD, "user.name"), "Ivan")
        self.assertEqual(lookup(self.PAYLOAD, "items.0.id"), "7")

    def test_lookup_missing_values_are_empty(self):
        self.assertEqual(lookup(self.PAYLOAD, "nope"), "")
        self.assertEqual(lookup(self.PAYLOAD, "items.5.id"), "")
        self.assertEqual(lookup(self.PAYLOAD, "empty"), "")
        self.assertEqual(lookup(self.PAYLOAD, "title.deeper"), "")

    def test_render(self):
        self.assertEqual(render("<b>{{ title }}</b> by {{user.name}}", self.PAYLOAD), "<b>Deploy</b> by Ivan")

    def test_values_are_escaped_but_the_template_is_not(self):
        payload = {"message": "<script>alert(1)</script> & more"}
        self.assertEqual(render("<i>{{ message }}</i>", payload), "<i>&lt;script&gt;alert(1)&lt;/script&gt; &amp; more</i>")

    def test_has_content(self):
        self.assertTrue(has_content("{{ title }} {{ missing }}", self.PAYLOAD))
        self.assertFalse(has_content("<b>{{ missing }}</b>", self.PAYLOAD))
        self.assertTrue(has_content("static text only", self.PAYLOAD))

    def test_nested_objects_are_serialized(self):
        self.assertIn('"id": 7', render("{{ items.0 }}", self.PAYLOAD).replace("&quot;", '"'))


if __name__ == "__main__":
    unittest.main()

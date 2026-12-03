import unittest

from tgformat import extract_hashtags, format_post, markdown_to_telegram_html, split_text


class MarkdownTests(unittest.TestCase):
    def test_bold_italic_code(self):
        self.assertEqual(markdown_to_telegram_html("**bold** and *italic* and `code`"), "<b>bold</b> and <i>italic</i> and <code>code</code>")

    def test_underscore_italic_but_not_snake_case(self):
        self.assertEqual(markdown_to_telegram_html("_nice_ word"), "<i>nice</i> word")
        self.assertEqual(markdown_to_telegram_html("use snake_case_name here"), "use snake_case_name here")

    def test_math_stars_are_left_alone(self):
        self.assertEqual(markdown_to_telegram_html("2 * 3 * 4"), "2 * 3 * 4")

    def test_link(self):
        self.assertEqual(
            markdown_to_telegram_html("[site](https://example.com/?a=1&b=2)"),
            '<a href="https://example.com/?a=1&amp;b=2">site</a>',
        )

    def test_quotes_in_links_are_percent_encoded(self):
        self.assertEqual(
            markdown_to_telegram_html("[wiki](https://en.wikipedia.org/wiki/Cat's_Cradle)"),
            '<a href="https://en.wikipedia.org/wiki/Cat%27s_Cradle">wiki</a>',
        )

    def test_apostrophes_in_text_stay_readable(self):
        self.assertEqual(markdown_to_telegram_html("It's \"fine\""), "It's \"fine\"")

    def test_unsafe_links_are_not_converted(self):
        result = markdown_to_telegram_html("[x](javascript:alert(1))")
        self.assertNotIn("<a ", result)

    def test_html_is_escaped(self):
        self.assertEqual(markdown_to_telegram_html("1 < 2 & <b>x</b>"), "1 &lt; 2 &amp; &lt;b&gt;x&lt;/b&gt;")

    def test_code_is_not_formatted_inside(self):
        self.assertEqual(markdown_to_telegram_html("`**not bold** <tag>`"), "<code>**not bold** &lt;tag&gt;</code>")

    def test_headings_and_bullets(self):
        text = "# Title\n- one\n* two\nregular -5 degrees"
        self.assertEqual(markdown_to_telegram_html(text), "<b>Title</b>\n• one\n• two\nregular -5 degrees")

    def test_control_characters_do_not_break_placeholders(self):
        self.assertEqual(markdown_to_telegram_html("a\x00b `c`"), "ab <code>c</code>")

    def test_cyrillic(self):
        self.assertEqual(markdown_to_telegram_html("**Важно:** _сегодня_"), "<b>Важно:</b> <i>сегодня</i>")


class HashtagTests(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(extract_hashtags("Hello #News and #новини, again #news #2025 #Tech!"), ["#News", "#новини", "#Tech"])

    def test_not_inside_words_or_entities(self):
        self.assertEqual(extract_hashtags("a#b and &#39; and C#"), [])


class SplitTests(unittest.TestCase):
    def test_short_text_is_one_piece(self):
        self.assertEqual(split_text("Hello\n\nWorld", 100), ["Hello\n\nWorld"])

    def test_empty(self):
        self.assertEqual(split_text("   \n  "), [])

    def test_splits_on_paragraphs(self):
        text = "\n\n".join(["a" * 40, "b" * 40, "c" * 40])
        pieces = split_text(text, 90)
        self.assertEqual(len(pieces), 2)
        self.assertTrue(all(len(piece) <= 90 for piece in pieces))

    def test_long_paragraph_splits_on_sentences(self):
        paragraph = " ".join(["This is sentence number %d." % n for n in range(30)])
        pieces = split_text(paragraph, 100)
        self.assertGreater(len(pieces), 1)
        self.assertTrue(all(len(piece) <= 100 for piece in pieces))
        self.assertTrue(all(piece.endswith(".") for piece in pieces))

    def test_unbroken_text_is_cut_by_force(self):
        pieces = split_text("x" * 250, 100)
        self.assertEqual([len(piece) for piece in pieces], [100, 100, 50])

    def test_no_text_is_lost(self):
        text = "\n\n".join(f"Paragraph {n} " + "word " * 30 for n in range(10))
        pieces = split_text(text, 200)
        self.assertEqual("".join(piece.replace("\n", "").replace(" ", "") for piece in pieces), text.replace("\n", "").replace(" ", ""))

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            split_text("x", 0)


class FormatPostTests(unittest.TestCase):
    def test_every_message_fits_even_after_escaping(self):
        text = "&" * 300  # every '&' becomes '&amp;', five times longer
        messages = format_post(text, limit=200)
        self.assertTrue(all(len(message) <= 200 for message in messages))
        self.assertEqual("".join(messages).replace("&amp;", "&"), text)

    def test_extra_hashtags_are_appended_once(self):
        messages = format_post("Hello #news", extra_hashtags=["news", "#tech", "Python"])
        self.assertEqual(messages, ["Hello #news\n\n#tech #Python"])

    def test_empty_text(self):
        self.assertEqual(format_post("  "), [])


if __name__ == "__main__":
    unittest.main()

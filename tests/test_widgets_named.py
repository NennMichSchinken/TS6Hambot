"""widgets.named: the title of an entry as aria-label of its only field."""

import unittest

from hambot.web.widgets import named


class Named(unittest.TestCase):
    def test_entities_in_the_title_are_not_escaped_twice(self):
        out = named("Rock &amp; <b>Roll</b>", "<input name=x>")
        self.assertIn("aria-label='Rock &amp; Roll'", out)

    def test_hidden_and_already_named_fields_stay(self):
        self.assertEqual(named("A", "<input type=hidden name=x>"), "<input type=hidden name=x>")
        self.assertEqual(named("A", "<input aria-label=B>"), "<input aria-label=B>")


if __name__ == "__main__":
    unittest.main()

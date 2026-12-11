"""Notice about new versions: what it shows from the release notes, important ones come back after a day."""

import json
import time
import unittest
from unittest import mock

from hambot import update

NOTES = """## Thanks
- **Kim** for testing

Important: closes a hole in the **sign-in**. Please update.

## New
- [Ladder](https://example.org/x) like on Discord
* Messages with `icons`
"""


class Answer:
    def __init__(self, data):
        self.data = json.dumps(data).encode()

    def read(self, _limit):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def release(tag, body="", **more):
    return dict({"tag_name": tag, "body": body, "html_url": f"https://github.com/{update.REPO}/releases/tag/{tag}"}, **more)


class Notice(unittest.TestCase):
    def setUp(self):
        saved = dict(update.STATE)
        self.addCleanup(update.STATE.update, saved)

    def look(self, data):
        with mock.patch("urllib.request.urlopen", return_value=Answer(data)), mock.patch.object(update, "log"):
            return dict(update.look_up())

    def test_bullets_without_the_thanks(self):
        self.assertEqual(update.dots_off(NOTES), ["Ladder like on Discord", "Messages with icons"])
        self.assertEqual(update.dots_off("**Danke**\n- Kim\n**Neu**\n- Leiter"), ["Leiter"])

    def test_important_line(self):
        self.assertEqual(update.important(NOTES), "closes a hole in the sign-in. Please update.")
        self.assertEqual(update.important("> **Important:** now"), "now")
        self.assertEqual(update.important("Nothing is important here: really"), "")

    def test_newest_release_counts_and_a_skipped_important_one_too(self):
        st = self.look([release("v98.0.0", NOTES), release("v99.0.0", "- Colors"), release("v100.0.0", "- Beta", prerelease=True),
                        release("v0.1.0", "Important: old")])
        self.assertEqual((st["new"], st["dots"]), ("99.0.0", ["Colors"]))
        self.assertIn("sign-in", st["important"])

    def test_nothing_new(self):
        for data in ([], [release("v0.1.0", "Important: old")]):
            st = self.look(data)
            self.assertEqual((st["new"], st["dots"], st["important"], st["error"]), ("", [], "", ""))
        for data in ({"message": "?"}, ["x", None]):
            self.assertTrue(self.look(data)["error"])

    def test_answer_that_breaks_off(self):
        import http.client
        with mock.patch("urllib.request.urlopen", side_effect=http.client.IncompleteRead(b"x")):
            self.assertTrue(update.look_up()["error"])

    def test_later_counts_a_day_for_an_important_version(self):
        update.STATE.update(new="99.0.0", important="")
        now = time.time()
        self.assertFalse(update.band_hidden({"later": ""}))
        self.assertTrue(update.band_hidden({"later": "99.0.0", "later_time": now - 9 * update.GAP}))
        update.STATE["important"] = "hole"
        self.assertTrue(update.band_hidden({"later": "99.0.0", "later_time": now - 60}))
        self.assertFalse(update.band_hidden({"later": "99.0.0", "later_time": now - update.GAP - 1}))
        self.assertFalse(update.band_hidden({"later": "99.0.0"}))


if __name__ == "__main__":
    unittest.main()

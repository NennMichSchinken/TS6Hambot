"""“Check now” for new versions: at most once a minute, several clicks at once ask GitHub only once."""

import threading
import time
import unittest
from unittest import mock

from hambot import update


class CheckNow(unittest.TestCase):
    def setUp(self):
        self.saved = dict(update.STATE)

    def tearDown(self):
        update.STATE.clear()
        update.STATE.update(self.saved)

    def test_asks_at_most_once_a_minute(self):
        update.STATE["time"] = 0
        asked = []

        def fake_look_up():
            asked.append(1)
            update.STATE["time"] = time.time()

        with mock.patch.object(update, "look_up", fake_look_up):
            self.assertTrue(update.check_now())
            self.assertFalse(update.check_now())
            update.STATE["time"] = time.time() - update.MANUAL_GAP - 1
            self.assertTrue(update.check_now())
        self.assertEqual(len(asked), 2)

    def test_clicks_at_the_same_time_ask_once(self):
        update.STATE["time"] = 0
        asked = []

        def slow_look_up():
            asked.append(1)
            time.sleep(0.2)
            update.STATE["time"] = time.time()

        with mock.patch.object(update, "look_up", slow_look_up):
            threads = [threading.Thread(target=update.check_now) for _ in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(len(asked), 1)


if __name__ == "__main__":
    unittest.main()

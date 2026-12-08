"""Day values for the comparison in the overview tiles (Bot.day_values and Bot.average)."""

import time
import types
import unittest

from hambot.bot import Bot, DAY_PARTS, DAYS_KEPT


def fake(tag, data=None, today=None):
    return types.SimpleNamespace(tag=tag, data=data if data is not None else {}, today=today or {})


def at(hour, minute):
    return time.mktime((2026, 12, 8, hour, minute, 0, 0, 0, -1))


class Days(unittest.TestCase):
    def test_stores_highest_value_per_ten_minutes(self):
        bot = fake("2026-12-08", today={"1": {}, "2": {}})
        Bot.day_values(bot, at(21, 41), 5)
        Bot.day_values(bot, at(21, 45), 3)
        row = bot.data["days"]["2026-12-08"]
        self.assertEqual(row["online"][21 * 6 + 4], 5)
        self.assertEqual(row["here"][21 * 6 + 4], 2)
        self.assertEqual(len(row["online"]), DAY_PARTS)

    def test_keeps_only_today_and_seven_days_before(self):
        days = {f"2026-11-{d:02d}": {"online": [1] * DAY_PARTS} for d in range(1, 20)}
        bot = fake("2026-12-08", {"days": days})
        Bot.day_values(bot, at(10, 0), 1)
        self.assertEqual(len(bot.data["days"]), DAYS_KEPT)
        self.assertIn("2026-12-08", bot.data["days"])

    def test_average_of_days_before_at_this_time(self):
        row = lambda n: [n] * DAY_PARTS
        bot = fake("2026-12-08", {"days": {"2026-12-06": {"online": row(4)}, "2026-12-07": {"online": row(8)},
                                           "2026-12-08": {"online": row(100)}}})
        self.assertEqual(Bot.average(bot, "online", at(12, 0)), (6, 2))

    def test_here_takes_the_last_value_up_to_now(self):
        here = [None] * DAY_PARTS
        here[6 * 6] = 3                  # 6:00, then the bot was off
        bot = fake("2026-12-08", {"days": {"2026-12-07": {"here": here}}})
        self.assertEqual(Bot.average(bot, "here", at(21, 0)), (3, 1))
        self.assertIsNone(Bot.average(bot, "here", at(5, 0)))

    def test_broken_values_are_ignored(self):
        bot = fake("2026-12-08", {"days": {"2026-12-07": {"online": "x"}, "2026-12-06": [1, 2],
                                           "2026-12-05": {"online": [True] * DAY_PARTS}}})
        self.assertIsNone(Bot.average(bot, "online", at(12, 0)))
        bot = fake("2026-12-08", {"days": "broken"})
        Bot.day_values(bot, at(12, 0), 2)
        self.assertEqual(bot.data["days"]["2026-12-08"]["online"][72], 2)


if __name__ == "__main__":
    unittest.main()

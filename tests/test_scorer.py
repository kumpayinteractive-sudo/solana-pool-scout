"""Scorer tests — 5 cases: pass, low liquidity, dead pool, duplicate is
handled by store.py (not here), too-new pool, and missing numbers."""
import unittest
from datetime import datetime, timedelta, timezone

from scout.scorer import score_pool

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def pool(**overrides):
    base = {
        "name": "EXAMPLE / SOL",
        "address": "9xTestPoolAddress",
        "reserve_in_usd": "80000",
        "volume_usd": {"h24": "120000"},
        "transactions": {"h24": {"buys": "600", "sells": "200"}},
        "price_change_percentage": {"h24": "12.5"},
        "pool_created_at": (NOW - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fdv_usd": "1200000",
    }
    base.update(overrides)
    return base


class TestScorer(unittest.TestCase):
    def test_passes_strong_pool(self):
        result = score_pool(pool(), now=NOW)
        self.assertTrue(result["pass"])
        self.assertEqual(result["score"], 30 + 25 + 20 + 15 + 10)

    def test_fails_low_liquidity(self):
        result = score_pool(pool(reserve_in_usd="800"), now=NOW)
        self.assertFalse(result["pass"])
        self.assertTrue(any("liquidity" in f for f in result["red_flags"]))

    def test_fails_dead_pool(self):
        result = score_pool(
            pool(volume_usd={"h24": "100"}, transactions={"h24": {"buys": "2", "sells": "1"}}),
            now=NOW,
        )
        self.assertFalse(result["pass"])
        self.assertTrue(any("dead pool" in f for f in result["red_flags"]))

    def test_too_new_pool_loses_age_points(self):
        fresh = pool(pool_created_at=(NOW - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        result = score_pool(fresh, now=NOW)
        self.assertEqual(result["breakdown"]["age"], 5)

    def test_missing_numbers_do_not_crash(self):
        result = score_pool({"name": "X / SOL", "address": "abc"}, now=NOW)
        self.assertFalse(result["pass"])
        self.assertEqual(result["score"], 0)


if __name__ == "__main__":
    unittest.main()

import pandas as pd
import pytest

from Arbitrage.detector import allocate_stakes, detect_arbitrage, implied_sum
from Scrapers.common import COLUMNS


def quotes(*rows, sport="football"):
    """Rows are (bookmaker, home, draw, away) odds for one single match."""
    df = pd.DataFrame(
        [[b, sport, "league", "A", "B", h, d, a] for b, h, d, a in rows], columns=COLUMNS
    )
    return df.assign(match_id="m1")


def test_arbitrage_uses_best_odd_of_each_outcome():
    [arb] = detect_arbitrage(quotes(
        ("betclic", 2.10, 3.30, 3.60),
        ("unibet", 2.00, 3.80, 3.50),
        ("winamax", 1.95, 3.40, 4.20),
    ), total_stake=100)
    s = 1 / 2.10 + 1 / 3.80 + 1 / 4.20
    assert arb["bookmakers"] == {"team1": "betclic", "draw": "unibet", "team2": "winamax"}
    assert arb["implied_sum"] == pytest.approx(s)
    assert arb["profit_pct"] == pytest.approx((1 / s - 1) * 100)


def test_stakes_sum_to_total_and_pay_the_same_on_every_outcome():
    odds = {"team1": 2.10, "draw": 3.80, "team2": 4.20}
    stakes = allocate_stakes(odds, 100)
    assert sum(stakes.values()) == pytest.approx(100)
    for outcome, odd in odds.items():
        assert stakes[outcome] * odd == pytest.approx(100 / implied_sum(odds))


def test_no_arbitrage_when_implied_sum_is_above_or_equal_to_one():
    assert detect_arbitrage(quotes(("betclic", 2.0, 3.3, 3.5), ("unibet", 2.05, 3.2, 3.6))) == []
    assert detect_arbitrage(quotes(("betclic", 2.0, None, 2.0), sport="basketball")) == []


@pytest.mark.parametrize("bad", [None, float("nan"), float("inf"), 0, 1.0, -2.5, "n/a"])
def test_missing_or_invalid_odd_is_never_used(bad):
    # Only source for the draw: the match must be skipped, not treated as 2-way.
    assert detect_arbitrage(quotes(("betclic", 3.0, bad, 3.0))) == []
    # Another bookmaker has a valid draw: use that one.
    [arb] = detect_arbitrage(quotes(("betclic", 3.0, bad, 3.0), ("unibet", 2.0, 4.0, 2.0)))
    assert arb["odds"]["draw"] == 4.0


def test_basketball_is_two_way():
    [arb] = detect_arbitrage(quotes(
        ("betclic", 2.10, None, 1.75), ("unibet", 1.80, None, 2.05), sport="basketball"
    ))
    assert set(arb["stakes"]) == {"team1", "team2"}

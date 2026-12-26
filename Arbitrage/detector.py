"""Arbitrage maths.

With best odds o_i on each mutually exclusive outcome, S = sum(1 / o_i).
If S < 1, staking T * (1 / o_i) / S on each outcome returns T / S whatever
happens, i.e. a profit of 1 / S - 1 on the total stake T.
"""

import math

import pandas as pd

OUTCOME_COLUMNS = {
    "football": {"team1": "odd_team1_win", "draw": "odd_draw", "team2": "odd_team2_win"},
    "basketball": {"team1": "odd_team1_win", "team2": "odd_team2_win"},
}


def is_valid_odd(odd) -> bool:
    """Decimal odds must be finite numbers strictly above 1."""
    try:
        return math.isfinite(odd) and odd > 1
    except TypeError:
        return False


def implied_sum(odds: dict[str, float]) -> float:
    return sum(1 / odd for odd in odds.values())


def allocate_stakes(odds: dict[str, float], total_stake: float) -> dict[str, float]:
    """Split ``total_stake`` so that every outcome pays the same amount."""
    s = implied_sum(odds)
    return {outcome: total_stake / odd / s for outcome, odd in odds.items()}


def detect_arbitrage(quotes: pd.DataFrame, total_stake: float = 100.0) -> list[dict]:
    """Return the arbitrages in ``quotes`` (one row per bookmaker and match).

    A match is skipped when any of its outcomes has no valid odd.
    """
    found = []
    for match_id, rows in quotes.groupby("match_id"):
        first = rows.iloc[0]
        odds, bookmakers = {}, {}
        columns = OUTCOME_COLUMNS[first["sport"]]
        for outcome, column in columns.items():
            valid = rows[rows[column].map(is_valid_odd)]
            if valid.empty:
                break
            best = valid.loc[valid[column].astype(float).idxmax()]
            odds[outcome] = float(best[column])
            bookmakers[outcome] = best["bookmaker"]
        if len(odds) < len(columns):
            continue

        s = implied_sum(odds)
        if s >= 1:
            continue
        found.append({
            "match_id": match_id,
            "sport": first["sport"],
            "competition": first["competition"],
            "team1": first["team1"],
            "team2": first["team2"],
            "implied_sum": s,
            "profit_pct": (1 / s - 1) * 100,
            "odds": odds,
            "bookmakers": bookmakers,
            "stakes": allocate_stakes(odds, total_stake),
        })
    return sorted(found, key=lambda a: a["profit_pct"], reverse=True)

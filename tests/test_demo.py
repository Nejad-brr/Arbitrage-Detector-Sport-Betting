import json
import re
from datetime import datetime

import pandas as pd

from Arbitrage.detector import implied_sum
from demo.build import OUTPUT, snapshot


def frame(bookmaker, odds, sport="football", competition="ligue-1"):
    return pd.DataFrame([{
        "bookmaker": bookmaker, "sport": sport, "competition": competition,
        "team1": "Lyon", "team2": "Nice",
        "odd_team1_win": odds[0], "odd_draw": odds[1], "odd_team2_win": odds[2],
    }])


def test_snapshot_keeps_matches_quoted_twice():
    data = snapshot([frame("betclic", (2.1, 3.4, 3.5)), frame("winamax", (2.0, 3.5, 3.6))], datetime(2026, 1, 1))
    assert len(data["matches"]) == 1
    assert data["matches"][0]["odds"] == {"betclic": [2.1, 3.4, 3.5], "winamax": [2.0, 3.5, 3.6]}


def test_snapshot_drops_matches_quoted_once():
    assert snapshot([frame("betclic", (2.1, 3.4, 3.5))], datetime(2026, 1, 1))["matches"] == []


def test_published_page_is_self_contained_and_valid():
    page = OUTPUT.read_text(encoding="utf-8")
    assert not re.search(r"""(src=|<link|@import|fetch\(|url\()""", page)
    data = json.loads(re.search(r"const DATA = (.*);\n", page).group(1))
    assert data["matches"]
    for match in data["matches"]:
        best = {str(i): max(o) for i, o in enumerate(zip(*match["odds"].values()))}
        assert implied_sum(best) > 0.9, match["teams"]  # lower would mean mismatched events

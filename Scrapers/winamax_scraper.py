"""Winamax: odds are read from the JSON state embedded in the page.

The CSS class names are regenerated on every site release, the JSON is not.
"""

import json

import pandas as pd

from Scrapers.common import collect_with_browser, make_row

BASE = "https://www.winamax.fr/paris-sportifs/sports"
# URL scheme: /sports/<sport>/<category>/<tournament>
COMPETITIONS = {
    "football": {
        "ligue-1": f"{BASE}/1/7/4",
        "premier-league": f"{BASE}/1/1/1",
        "laliga": f"{BASE}/1/32/36",
        "bundesliga": f"{BASE}/1/30/42",
        "serie-a": f"{BASE}/1/31/33",
        "liga-portugal": f"{BASE}/1/44/52",
        "belgium-d1": f"{BASE}/1/33/38",
        "a-league": f"{BASE}/1/34/144",
    },
    "basketball": {
        "nba": f"{BASE}/2/800000076/177",
        "euroleague": f"{BASE}/2/800000034/153",
    },
}
CARD = "div[data-testid^='match-card-']"


def parse(html: str, sport: str, url: str) -> list[dict]:
    marker = html.find("PRELOADED_STATE")
    if marker < 0:
        return []
    state, _ = json.JSONDecoder().raw_decode(html, html.index("{", marker))
    tournament_id = int(url.rsplit("/", 1)[1])
    codes = ["1", "x", "2"] if sport == "football" else ["1", "2"]

    rows = []
    for match in state["matches"].values():
        if match.get("tournamentId") != tournament_id or match.get("status") != "PREMATCH":
            continue
        bet = state["bets"].get(str(match.get("mainBetId")), {})
        odds = {
            state["outcomes"].get(str(i), {}).get("code"): state["odds"].get(str(i))
            for i in bet.get("outcomes", [])
        }
        if set(odds) == set(codes):
            rows.append(make_row(
                match["competitor1Name"], match["competitor2Name"],
                [odds[c] for c in codes],
            ))
    return rows


def get_winamax_df() -> pd.DataFrame:
    return collect_with_browser("winamax", COMPETITIONS, CARD, parse)

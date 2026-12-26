"""Betclic: odds are read from the rendered match cards."""

import pandas as pd
from bs4 import BeautifulSoup

from Scrapers.common import collect_with_browser, make_row, parse_odd

BASE = "https://www.betclic.fr"
COMPETITIONS = {
    "football": {
        "ligue-1": f"{BASE}/football-s1/ligue-1-uber-eats-c4",
        "premier-league": f"{BASE}/football-s1/angl-premier-league-c3",
        "laliga": f"{BASE}/football-s1/espagne-liga-primera-c7",
        "bundesliga": f"{BASE}/football-s1/allemagne-bundesliga-c5",
        "serie-a": f"{BASE}/football-s1/italie-serie-a-c6",
        "liga-portugal": f"{BASE}/football-s1/portugal-primeira-liga-c32",
        "belgium-d1": f"{BASE}/football-s1/belgique-division-1a-c26",
        "a-league": f"{BASE}/football-s1/australie-a-league-c1874",
    },
    "basketball": {
        "nba": f"{BASE}/basket-ball-s4/nba-c13",
        "euroleague": f"{BASE}/basket-ball-s4/euroligue-c14",
    },
}
CARD = ".groupEvents_card"


def parse(html: str, sport: str, url: str = "") -> list[dict]:
    n_outcomes = 3 if sport == "football" else 2
    rows = []
    for card in BeautifulSoup(html, "html.parser").select(CARD):
        teams = [t.get_text(strip=True) for t in card.select(".scoreboard_contestantLabel")]
        odds = [
            parse_odd(o.get_text(strip=True))
            for o in card.select("button.is-odd [data-qa='odds-value']")
        ]
        if len(teams) == 2 and len(odds) == n_outcomes:
            rows.append(make_row(*teams, odds))
    return rows


def get_betclic_df() -> pd.DataFrame:
    return collect_with_browser("betclic", COMPETITIONS, CARD, parse)

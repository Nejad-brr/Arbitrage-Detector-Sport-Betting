"""Unibet: odds are read from the rendered match cards."""

from urllib.parse import urlparse

import pandas as pd
from bs4 import BeautifulSoup

from Scrapers.common import collect_with_browser, make_row, parse_odd

BASE = "https://www.unibet.fr"
COMPETITIONS = {
    "football": {
        "ligue-1": f"{BASE}/paris-football/france/ligue-1-mcdonalds",
        "premier-league": f"{BASE}/paris-football/angleterre/premier-league",
        "laliga": f"{BASE}/paris-football/espagne/laliga",
        "bundesliga": f"{BASE}/paris-football/allemagne/bundesliga-1",
        "serie-a": f"{BASE}/paris-football/italie/serie-a",
        "liga-portugal": f"{BASE}/paris-football/portugal/liga-portugal",
        "belgium-d1": f"{BASE}/paris-football/belgique/d1-belgique",
        "a-league": f"{BASE}/paris-football/australie/d1-australie",
    },
    "basketball": {
        "nba": f"{BASE}/paris-basketball/usa/nba",
        "euroleague": f"{BASE}/paris-basketball/international/euroleague-h",
    },
}
CARD = "psel-event-main.psel-event"


def parse(html: str, sport: str, url: str) -> list[dict]:
    n_outcomes = 3 if sport == "football" else 2
    path = urlparse(url).path + "/"
    rows = []
    for card in BeautifulSoup(html, "html.parser").select(CARD):
        # Unknown leagues redirect to a page listing everything: keep ours only.
        link = card.select_one("a.psel-event__link")
        if link is None or not link["href"].startswith(path):
            continue
        teams = [t.get_text(strip=True) for t in card.select(".psel-opponent__name")]
        outcomes = [
            (label.get_text(strip=True), parse_odd(odd.get_text(strip=True)))
            for button in card.select("td.psel-market__outcome button")
            if (label := button.select_one(".psel-outcome__label"))
            and (odd := button.select_one(".psel-outcome__data"))
        ]
        if len(teams) != 2 or len(outcomes) != n_outcomes:
            continue
        if sport == "football" and outcomes[1][0] != "N":
            continue
        rows.append(make_row(*teams, [odd for _, odd in outcomes]))
    return rows


def get_unibet_df() -> pd.DataFrame:
    return collect_with_browser("unibet", COMPETITIONS, CARD, parse)

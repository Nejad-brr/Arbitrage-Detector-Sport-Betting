"""ParionsSport Point de Vente (FDJ): odds are read from JSON embedded in the page.

These are the odds offered in FDJ shops, not on the ParionsSport website.
No browser needed. Football only: basketball is quoted on regulation time with
a draw, which cannot be hedged against the overtime-included odds of the others.
"""

import json

import pandas as pd
import requests

from Scrapers.common import collect, make_row

BASE = "https://www.pointdevente.parionssport.fdj.fr/paris-ouverts"
COMPETITIONS = {
    "football": {
        "ligue-1": f"{BASE}/football/ligue-1-mcdonalds/45452",
        "premier-league": f"{BASE}/football/premier-league/45457",
        "laliga": f"{BASE}/football/laliga/45456",
        "bundesliga": f"{BASE}/football/bundesliga-1/45399",
        "serie-a": f"{BASE}/football/serie-a-italie/45402",
        "liga-portugal": f"{BASE}/football/liga-portugal/45432",
        "belgium-d1": f"{BASE}/football/d1-belgique/45413",
        "a-league": f"{BASE}/football/d1-australie/45351",
    },
}
# Angular escapes its embedded JSON with these markers ("&a;" must come last).
ESCAPES = (("&q;", '"'), ("&s;", "'"), ("&l;", "<"), ("&g;", ">"), ("&a;", "&"))
HEADERS = {"User-Agent": "sports-arbitrage-detector (educational project)"}


def parse(html: str) -> list[dict]:
    for escaped, char in ESCAPES:
        html = html.replace(escaped, char)

    rows, seen = [], set()
    position = html.find('"outcomes":[')
    while position >= 0:
        outcomes, _ = json.JSONDecoder().raw_decode(html, html.index("[", position))
        position = html.find('"outcomes":[', position + 1)
        if [o.get("label") for o in outcomes] != ["1", "N", "2"]:
            continue
        teams = (outcomes[0]["opponent"]["label"], outcomes[-1]["opponent"]["label"])
        if teams not in seen:  # the main market comes first
            seen.add(teams)
            rows.append(make_row(*teams, [o.get("price") for o in outcomes]))
    return rows


def fetch(_sport: str, url: str) -> list[dict]:
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()
    return parse(response.text)


def get_parionssport_df() -> pd.DataFrame:
    return collect("parionssport", COMPETITIONS, fetch)

"""Build docs/index.html: a self-contained page with one snapshot of real odds.

    python -m demo.build        scrape now and rebuild the page

The page needs no server and no network once loaded.
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from Arbitrage.detector import is_valid_odd
from Arbitrage.main import scrape_all
from Arbitrage.matching import ODD_COLUMNS, assign_match_ids

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "demo" / "template.html"
OUTPUT = ROOT / "docs" / "index.html"


def snapshot(frames: list[pd.DataFrame], taken_at: datetime) -> dict:
    """Matches quoted by at least two bookmakers, with every bookmaker's odds."""
    quotes = assign_match_ids(pd.concat(frames, ignore_index=True))
    matches = []
    for _, rows in quotes.groupby("match_id"):
        first = rows.iloc[0]
        columns = [c for c in ODD_COLUMNS if first["sport"] == "football" or c != "odd_draw"]
        odds = {
            row["bookmaker"]: [float(row[c]) for c in columns]
            for _, row in rows.iterrows()
            if all(is_valid_odd(row[c]) for c in columns)
        }
        if len(odds) >= 2:
            matches.append({
                "competition": first["competition"],
                "teams": [first["team1"], first["team2"]],
                "odds": odds,
            })
    return {"taken_at": taken_at.strftime("%d %B %Y, %H:%M Paris time"), "matches": matches}


def build(frames: list[pd.DataFrame], taken_at: datetime) -> None:
    data = json.dumps(snapshot(frames, taken_at), ensure_ascii=False, separators=(",", ":"))
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*SNAPSHOT*/null", data.replace("<", "\\u003c"))
    OUTPUT.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build(scrape_all(), datetime.now(ZoneInfo("Europe/Paris")))
    print(f"Wrote {OUTPUT}")

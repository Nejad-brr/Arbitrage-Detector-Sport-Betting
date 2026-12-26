"""Single entry point: scrape the four bookmakers, match, detect, export.

    python -m Arbitrage.main --stake 100
"""

import argparse
import logging
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from Arbitrage.detector import detect_arbitrage
from Arbitrage.matching import assign_match_ids
from Scrapers.betclic_scraper import get_betclic_df
from Scrapers.parionssport_scraper import get_parionssport_df
from Scrapers.unibet_scraper import get_unibet_df
from Scrapers.winamax_scraper import get_winamax_df

log = logging.getLogger(__name__)

SCRAPERS = {
    "betclic": get_betclic_df,
    "unibet": get_unibet_df,
    "winamax": get_winamax_df,
    "parionssport": get_parionssport_df,
}
OUTPUT = "arbitrage_opportunities.csv"


def scrape_all() -> list[pd.DataFrame]:
    """Run the scrapers in parallel, so that the odds are close in time."""
    frames = []
    with ThreadPoolExecutor(len(SCRAPERS)) as pool:
        futures = {name: pool.submit(scraper) for name, scraper in SCRAPERS.items()}
        for name, future in futures.items():
            try:
                frames.append(future.result())
            except Exception as exc:
                log.error("%s FAILED: %s", name, exc)
    return frames


def find_arbitrages(frames: list[pd.DataFrame], total_stake: float = 100.0) -> list[dict]:
    """Match the odds of at least two bookmakers and detect arbitrages."""
    frames = [f for f in frames if not f.empty]
    if len(frames) < 2:
        raise RuntimeError(f"Need odds from at least 2 bookmakers, got {len(frames)}")
    quotes = assign_match_ids(pd.concat(frames, ignore_index=True))
    per_match = quotes.groupby("match_id")["bookmaker"].nunique()
    log.info(
        "%d bookmakers, %d odds rows, %d matches, %d quoted by 2+ bookmakers",
        len(frames), len(quotes), len(per_match), (per_match >= 2).sum(),
    )
    return detect_arbitrage(quotes, total_stake)


def export(arbitrages: list[dict], path: str = OUTPUT) -> None:
    """Write one CSV line per bet to place."""
    columns = ["competition", "team1", "team2", "profit_pct", "outcome", "bookmaker", "odd", "stake"]
    lines = [
        [a["competition"], a["team1"], a["team2"], round(a["profit_pct"], 2),
         outcome, a["bookmakers"][outcome], odd, round(a["stakes"][outcome], 2)]
        for a in arbitrages for outcome, odd in a["odds"].items()
    ]
    table = pd.DataFrame(lines, columns=columns)
    table.to_csv(path, index=False)
    log.info("%d arbitrage(s) found, saved to %s", len(arbitrages), path)
    if lines:
        print(table.to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stake", type=float, default=100.0, help="total stake per arbitrage")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    export(find_arbitrages(scrape_all(), args.stake))


if __name__ == "__main__":
    main()

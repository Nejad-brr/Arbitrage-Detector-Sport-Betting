"""Recognise the same match across bookmakers that spell team names differently."""

import re

import pandas as pd
from rapidfuzz import fuzz
from unidecode import unidecode

# Both teams must reach this score (0-100).
THRESHOLD = 85
# Bookmakers rarely disagree by more than ~6 points of implied probability on
# the same match. A larger gap means we are comparing two different matches.
MAX_PROBABILITY_GAP = 0.08

ODD_COLUMNS = ["odd_team1_win", "odd_draw", "odd_team2_win"]

# Short forms that fuzzy matching gets wrong.
WORDS = {"man": "manchester", "utd": "united", "st": "saint"}
NAMES = {
    "psg": "paris saint germain", "paris sg": "paris saint germain",
    "inter": "inter milan", "milan": "ac milan", "milan ac": "ac milan",
    # No word in common with "sydney fc", or they would be merged.
    "western sydney": "wsw", "west sydney": "wsw", "ws wanderers": "wsw",
    "western sydney wanderers": "wsw", "western sydney wanderers fc": "wsw",
}


def normalize(name: str) -> str:
    """'Man. Utd' -> 'manchester united'."""
    text = re.sub(r"[^a-z0-9 ]", " ", unidecode(name).lower())
    text = " ".join(WORDS.get(word, word) for word in text.split())
    return NAMES.get(text, text)


def similarity(a: tuple[str, str], b: tuple[str, str]) -> float:
    """Score of the *worse* of the two team pairs, home vs home, away vs away."""
    return min(fuzz.WRatio(a[0], b[0]), fuzz.WRatio(a[1], b[1]))


def probability_gap(a: pd.Series, b: pd.Series) -> float:
    """Largest difference in implied probability between two rows of odds."""
    a, b = (pd.to_numeric(row[ODD_COLUMNS], errors="coerce") for row in (a, b))
    gap = (1 / a - 1 / b).abs().max()
    return 0.0 if pd.isna(gap) else gap


def assign_match_ids(quotes: pd.DataFrame) -> pd.DataFrame:
    """Add a ``match_id`` shared by all rows that describe the same match.

    Within a competition, each bookmaker's matches are paired one-to-one with
    the matches already known, best score first. One bookmaker can therefore
    never appear twice in the same match.
    """
    quotes = quotes.reset_index(drop=True)
    ids = pd.Series(index=quotes.index, dtype="object")

    for (sport, competition), group in quotes.groupby(["sport", "competition"]):
        known: list[dict] = []  # match i: its spellings and its first row of odds
        for _, rows in group.groupby("bookmaker", sort=False):
            names = {i: (normalize(r.team1), normalize(r.team2)) for i, r in rows.iterrows()}
            candidates = sorted(
                (
                    (max(similarity(pair, other) for other in match["names"]), i, k)
                    for i, pair in names.items()
                    for k, match in enumerate(known)
                ),
                reverse=True,
            )
            row_to_match: dict[int, int] = {}
            for score, i, k in candidates:
                if score < THRESHOLD:
                    break
                if i in row_to_match or k in row_to_match.values():
                    continue
                if probability_gap(rows.loc[i], known[k]["odds"]) <= MAX_PROBABILITY_GAP:
                    row_to_match[i] = k
            for i, pair in names.items():
                if i in row_to_match:
                    known[row_to_match[i]]["names"].append(pair)
                else:
                    row_to_match[i] = len(known)
                    known.append({"names": [pair], "odds": rows.loc[i]})
                ids[i] = f"{sport}/{competition}/{row_to_match[i]}"

    return quotes.assign(match_id=ids)

import pandas as pd

from Arbitrage.matching import assign_match_ids
from Scrapers.common import COLUMNS


def ids(*rows):
    """Rows are (bookmaker, home, away), all in the same competition."""
    df = pd.DataFrame(
        [[b, "football", "premier-league", h, a, 2.0, 3.0, 4.0] for b, h, a in rows],
        columns=COLUMNS,
    )
    return assign_match_ids(df)["match_id"].tolist()


def test_same_match_with_different_spellings():
    a, b, c = ids(
        ("betclic", "Manchester Utd", "Nottingham Forest"),
        ("winamax", "Manchester United", "Nottingham Forest"),
        ("parionssport", "Man. United", "Nottingham F."),
    )
    assert a == b == c


def test_similar_teams_are_not_merged():
    a, b = ids(("betclic", "Manchester City", "Arsenal"), ("unibet", "Manchester United", "Arsenal"))
    assert a != b
    a, b = ids(("betclic", "Real Madrid", "Getafe"), ("unibet", "Atletico Madrid", "Getafe"))
    assert a != b
    a, b = ids(("betclic", "Milan", "Roma"), ("unibet", "Inter", "Roma"))
    assert a != b
    a, b = ids(("betclic", "Western Sydney", "Macarthur FC"), ("unibet", "Sydney FC", "Macarthur FC"))
    assert a != b


def test_incompatible_odds_are_not_the_same_match():
    df = pd.DataFrame(
        [["betclic", "football", "l", "Lyon", "Lille", 1.5, 4.0, 6.0],
         ["unibet", "football", "l", "Lyon", "Lille", 3.0, 3.2, 2.3]], columns=COLUMNS)
    assert assign_match_ids(df)["match_id"].nunique() == 2


def test_reverse_fixture_is_a_different_match():
    a, b = ids(("betclic", "Lyon", "Lille"), ("unibet", "Lille", "Lyon"))
    assert a != b

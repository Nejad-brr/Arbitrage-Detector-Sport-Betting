"""Parser tests on minimal copies of each site's markup. No network."""

import json

import pytest

from Scrapers import betclic_scraper, parionssport_scraper, unibet_scraper, winamax_scraper
from Scrapers.common import collect

EXPECTED = {
    "team1": "Lyon", "team2": "Lille",
    "odd_team1_win": 2.1, "odd_draw": 3.5, "odd_team2_win": 3.4,
}


def test_betclic():
    button = '<button class="btn is-odd"><i>x</i><b data-qa="odds-value"> {} </b></button>'
    html = (
        '<div class="groupEvents_card"><p class="scoreboard_contestantLabel">Lyon</p>'
        '<p class="scoreboard_contestantLabel">Lille</p>'
        + "".join(button.format(o) for o in ("2,10", "3,50", "3,40")) + "</div>"
    )
    assert betclic_scraper.parse(html, "football") == [EXPECTED]
    assert betclic_scraper.parse(html, "basketball") == []  # wrong number of outcomes


def test_unibet_keeps_only_the_requested_league():
    cell = ('<td class="psel-market__outcome"><button><i class="psel-outcome__label">{}</i>'
            '<i class="psel-outcome__data">{}</i></button></td>')
    html = (
        '<psel-event-main class="psel-event"><a class="psel-event__link" href="/foot/l1/9/x">'
        '<i class="psel-opponent__name">Lyon</i><i class="psel-opponent__name">Lille</i></a>'
        "<table><tr>" + cell.format("Lyon", "2,10") + cell.format("N", "3,50")
        + cell.format("Lille", "3,40") + "</tr></table></psel-event-main>"
    )
    assert unibet_scraper.parse(html, "football", "https://x.fr/foot/l1") == [EXPECTED]
    assert unibet_scraper.parse(html, "football", "https://x.fr/foot/l2") == []


def test_winamax_ignores_live_matches_and_other_leagues():
    match = {"tournamentId": 4, "status": "PREMATCH", "mainBetId": 1,
             "competitor1Name": "Lyon", "competitor2Name": "Lille"}
    state = {
        "matches": {"1": match, "2": {**match, "status": "LIVE"}, "3": {**match, "tournamentId": 5}},
        "bets": {"1": {"outcomes": [10, 11, 12]}},
        "outcomes": {"10": {"code": "1"}, "11": {"code": "x"}, "12": {"code": "2"}},
        "odds": {"10": 2.1, "11": 3.5, "12": 3.4},
    }
    html = f"<script>var PRELOADED_STATE = {json.dumps(state)};</script>"
    assert winamax_scraper.parse(html, "football", "https://x.fr/sports/1/7/4") == [EXPECTED]


def test_parionssport():
    outcomes = [
        {"label": label, "opponent": {"label": team}, "price": price}
        for label, team, price in (("1", "Lyon", 2.1), ("N", "N", 3.5), ("2", "Lille", 3.4))
    ]
    html = f'<script>{{"outcomes":{json.dumps(outcomes)}}}</script>'.replace('"', "&q;")
    assert parionssport_scraper.parse(html) == [EXPECTED]


def test_a_scraper_that_returns_nothing_raises():
    with pytest.raises(RuntimeError, match="no odds"):
        collect("x", {"football": {"l1": "url"}}, lambda sport, url: [])

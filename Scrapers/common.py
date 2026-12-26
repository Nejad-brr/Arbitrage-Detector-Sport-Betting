"""Shared helpers for the bookmaker scrapers.

Every scraper returns the same columns, one row per match:
    bookmaker, sport, competition, team1, team2,
    odd_team1_win, odd_draw, odd_team2_win
Basketball has no draw, so ``odd_draw`` is None there.
"""

import logging
import os
import time

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger(__name__)

COLUMNS = [
    "bookmaker", "sport", "competition", "team1", "team2",
    "odd_team1_win", "odd_draw", "odd_team2_win",
]

# An outdated chromedriver on PATH breaks Selenium; let Selenium Manager
# download the one that matches the installed Chrome.
os.environ.setdefault("SE_SKIP_DRIVER_IN_PATH", "true")


class BlockedError(RuntimeError):
    """The site served an anti-bot challenge. We stop; we never try to pass it."""


def make_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver


def load_page(driver, url: str, ready_selector: str, timeout: int = 10) -> str:
    """Open ``url`` and return its HTML once ``ready_selector`` is present.

    A missing selector is not an error: a league can simply have no matches.
    """
    driver.get(url)
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ready_selector))
        )
    except TimeoutException:
        if "captcha-delivery.com" in driver.page_source:
            raise BlockedError(f"anti-bot challenge at {url}") from None
        log.warning("Nothing to read at %s", url)
        return driver.page_source

    # Some sites load more matches on scroll: stop once the count is stable.
    count, stable = 0, 0
    for _ in range(20):
        new_count = len(driver.find_elements(By.CSS_SELECTOR, ready_selector))
        stable = stable + 1 if new_count == count else 0
        if stable == 2:
            break
        count = new_count
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(0.7)
    return driver.page_source


def parse_odd(text) -> float | None:
    try:
        return float(str(text).strip().replace(",", "."))
    except ValueError:
        return None


def make_row(team1: str, team2: str, odds: list) -> dict:
    """Build a row from [home, draw, away] or [home, away] odds."""
    home, draw, away = odds if len(odds) == 3 else (odds[0], None, odds[1])
    return {
        "team1": team1, "team2": team2,
        "odd_team1_win": home, "odd_draw": draw, "odd_team2_win": away,
    }


def collect(bookmaker: str, competitions: dict, fetch) -> pd.DataFrame:
    """Call ``fetch(sport, url)`` for each competition and stack the rows.

    One failing page does not stop the others; an anti-bot challenge does.
    Raises if nothing at all was scraped, so a broken scraper is never silent.
    """
    rows = []
    for sport, urls in competitions.items():
        for competition, url in urls.items():
            try:
                matches = fetch(sport, url)
            except BlockedError as exc:
                log.error("%s blocked us, stopping there: %s", bookmaker, exc)
                break
            except Exception as exc:
                log.warning("%s %s failed: %s", bookmaker, competition, exc)
                continue
            log.info("%s %s: %d matches", bookmaker, competition, len(matches))
            for match in matches:
                rows.append({
                    "bookmaker": bookmaker, "sport": sport,
                    "competition": competition, **match,
                })
        else:
            continue
        break
    if not rows:
        raise RuntimeError(f"{bookmaker}: no odds scraped")
    return pd.DataFrame(rows, columns=COLUMNS)


def collect_with_browser(bookmaker: str, competitions: dict, ready_selector: str, parse) -> pd.DataFrame:
    """Same as ``collect``, for sites that need a browser. ``parse(html, sport, url)``."""
    driver = make_driver()
    try:
        return collect(
            bookmaker, competitions,
            lambda sport, url: parse(load_page(driver, url, ready_selector), sport, url),
        )
    finally:
        driver.quit()

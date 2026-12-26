# Sports Betting Arbitrage Detector

Scrapes live pre-match odds from four French bookmakers, matches the same event across them, and checks whether backing every outcome at the best available price locks in a profit. If so, it computes the stake to place on each outcome.

Markets covered: match result (1X2) for 8 football leagues, match winner for NBA and EuroLeague.

**[Try it in your browser](https://nejad-brr.github.io/Arbitrage-Detector-Sport-Betting/)**: one snapshot of real odds with an interactive stake calculator. Nothing to install.

## Bookmakers

Status checked on 26 December 2026.

| Bookmaker | How odds are read | Status |
|---|---|---|
| Betclic | Selenium, rendered page | Working |
| Winamax | Selenium, JSON embedded in the page | Working |
| Unibet | Selenium, rendered page | Working, but an anti-bot page was served once during testing |
| ParionsSport Point de Vente (FDJ shops) | HTTP request, JSON embedded in the page | Working, football only |
| Zebet | – | **Closed**: zebet.fr now redirects to Unibet. The old scraper is kept but disabled. |

Unibet and ParionsSport showed identical prices on almost every match they had in common (66 of 67 in the demo snapshot), so the four bookmakers currently amount to **three independent price sources**.

## Method

For mutually exclusive outcomes with best decimal odds `o_i` across bookmakers:

```
S = Σ 1/o_i                  arbitrage if S < 1
stake_i = T × (1/o_i) / S    T = total stake
payout = T / S               the same for every outcome
profit = 1/S − 1
```

Example with T = €100 (made-up odds):

| Outcome | Best odds | 1/odds | Stake | Payout |
|---|---|---|---|---|
| Home | 2.10 | 0.4762 | €48.72 | €102.31 |
| Draw | 3.80 | 0.2632 | €26.92 | €102.31 |
| Away | 4.20 | 0.2381 | €24.36 | €102.31 |
| **Total** | | **0.9774** | **€100.00** | **+2.31%** |

Team names differ between sites ("Man. United", "Manchester Utd"), so matches are paired with fuzzy matching (RapidFuzz). Both teams must match, home and away in the same order, and the implied probabilities must be close.

## Install

Requires Python 3.12+ and Google Chrome.

```bash
git clone https://github.com/Nejad-brr/Arbitrage-Detector-Sport-Betting.git
cd Arbitrage-Detector-Sport-Betting
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python -m Arbitrage.main --stake 100   # one run, about 30 seconds
./run_arbitrage.sh                     # same, usable from cron
dagster dev -f pipeline.py             # Dagster UI on http://localhost:3000
```

`python -m demo.build` scrapes once and rebuilds the browser demo.

In Dagster, launch `arbitrage_job` by hand or switch on `hourly_arbitrage_schedule` (off by default). Results go to `arbitrage_opportunities.csv`, one line per bet. An empty file is the usual result: arbitrages are rare.

A bookmaker that fails is logged as `FAILED` and the run continues with the others, as long as two remain.

## Test

```bash
pytest
```

The tests run offline with fixed odds. They cover the maths, team matching, the page parsers, the Dagster job and the demo data.

## Layout

```
Arbitrage/main.py       entry point: scrape, match, detect, export
Arbitrage/matching.py   same event across bookmakers
Arbitrage/detector.py   arbitrage test and stake allocation
Scrapers/               one module per bookmaker
pipeline.py             Dagster job and hourly schedule
demo/                   builds the browser demo
docs/index.html         the browser demo (self-contained)
tests/                  offline tests
```

## Limits

- **Execution risk.** Odds can move or be withdrawn before every bet is placed. The profit is only locked in once all legs are accepted at the quoted prices. ParionsSport odds here are for bets placed in shops, which makes this worse.
- **Stake limits.** Bookmakers cap stakes and may restrict winning accounts. Neither is modelled, nor are stakes rounded to realistic amounts.
- **Matching errors.** Kick-off times are not compared. Check that every leg is the same match before trusting a result.
- **Fragile scrapers.** Any site redesign can break one. The code stops at anti-bot pages and does not try to get past them.
- **Terms of use.** Bookmakers may prohibit automated access. This is an educational project: read each site's terms before running it.

import pandas as pd

import pipeline
from Scrapers.common import COLUMNS


def test_job_runs_and_survives_one_broken_scraper(monkeypatch, tmp_path):
    def fake(bookmaker, *odds):
        return lambda: pd.DataFrame(
            [[bookmaker, "football", "ligue-1", "Lyon", "Lille", *odds]], columns=COLUMNS
        )

    def broken():
        raise RuntimeError("site changed")

    monkeypatch.setitem(pipeline.SCRAPERS, "betclic", fake("betclic", 2.30, 3.30, 3.30))
    monkeypatch.setitem(pipeline.SCRAPERS, "unibet", fake("unibet", 2.10, 3.90, 3.40))
    monkeypatch.setitem(pipeline.SCRAPERS, "winamax", fake("winamax", 2.15, 3.40, 3.80))
    monkeypatch.setitem(pipeline.SCRAPERS, "parionssport", broken)
    monkeypatch.chdir(tmp_path)

    result = pipeline.arbitrage_job.execute_in_process()

    assert result.success
    assert result.output_for_node("detect_op") == 1
    csv = pd.read_csv(tmp_path / "arbitrage_opportunities.csv")
    assert csv["bookmaker"].tolist() == ["betclic", "unibet", "winamax"]


def test_schedule_targets_the_job():
    assert pipeline.hourly_arbitrage_schedule.job_name == "arbitrage_job"
    assert pipeline.hourly_arbitrage_schedule.cron_schedule == "0 * * * *"

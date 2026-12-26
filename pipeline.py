"""Dagster pipeline: one op per bookmaker, then match + detect + export.

    dagster dev -f pipeline.py
"""

import pandas as pd
from dagster import Definitions, OpExecutionContext, ScheduleDefinition, job, op

from Arbitrage.main import SCRAPERS, export, find_arbitrages


def scrape_op(name: str):
    @op(name=f"scrape_{name}")
    def _scrape(context: OpExecutionContext) -> pd.DataFrame:
        try:
            df = SCRAPERS[name]()
        except Exception as exc:
            # One broken bookmaker must not stop the run, but it must be visible.
            context.log.error(f"{name} FAILED: {exc}")
            return pd.DataFrame()
        context.log.info(f"{name}: {len(df)} matches")
        return df

    return _scrape


@op
def detect_op(context: OpExecutionContext, frames: list[pd.DataFrame]) -> int:
    arbitrages = find_arbitrages(frames)
    export(arbitrages)
    context.log.info(f"{len(arbitrages)} arbitrage(s) found")
    return len(arbitrages)


@job
def arbitrage_job():
    detect_op([scrape_op(name)() for name in SCRAPERS])


hourly_arbitrage_schedule = ScheduleDefinition(
    name="hourly_arbitrage_schedule",
    job=arbitrage_job,
    cron_schedule="0 * * * *",
    execution_timezone="Europe/Paris",
)

defs = Definitions(jobs=[arbitrage_job], schedules=[hourly_arbitrage_schedule])

"""APScheduler-based background scheduler (CEO loop).

Runs the CEO Agent every N minutes to refresh daily objectives, and an optional
discovery pass hourly.
"""
from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.agents.ceo import ceo_agent
from app.agents.reporting import reporting_agent
from app.db.session import SessionLocal
from app.utils.logging import log

_scheduler: BackgroundScheduler | None = None


def _ceo_tick() -> None:
    db = SessionLocal()
    try:
        ceo_agent({}, db)
        log.info("scheduler.ceo_tick.ok")
    except Exception as exc:
        log.error("scheduler.ceo_tick.error", error=str(exc))
    finally:
        db.close()


def _report_tick() -> None:
    db = SessionLocal()
    try:
        reporting_agent({}, db)
        log.info("scheduler.report_tick.ok")
    except Exception as exc:
        log.error("scheduler.report_tick.error", error=str(exc))
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(_ceo_tick, IntervalTrigger(minutes=30), id="ceo_tick")
    _scheduler.add_job(_report_tick, IntervalTrigger(minutes=15), id="report_tick")
    _scheduler.start()
    log.info("scheduler.started")
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None

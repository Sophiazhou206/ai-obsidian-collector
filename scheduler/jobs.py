import asyncio
import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)


def _run_async(async_fn, *args):
    """在新事件循环中运行异步函数（APScheduler 回调用）"""
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(async_fn(*args))
    finally:
        loop.close()


def start_scheduler(settings: dict, sources: list, collect_fn):
    """
    启动定时调度器。
    - collect_fn: async def collect_fn(settings, sources) 形式的采集函数
    """
    scheduler = BlockingScheduler()

    rss_hours = settings.get("schedule", {}).get("rss_interval_hours", 2)
    scheduler.add_job(
        _run_async,
        IntervalTrigger(hours=rss_hours),
        args=[collect_fn, settings, sources],
        id="rss_collect",
        name=f"RSS 定时采集 (每 {rss_hours} 小时)",
    )

    digest_time = settings.get("schedule", {}).get("daily_digest_time", "22:00")
    hour, minute = map(int, digest_time.split(":"))
    scheduler.add_job(
        _run_async,
        CronTrigger(hour=hour, minute=minute),
        args=[collect_fn, settings, sources],
        id="daily_digest",
        name=f"每日简报 ({digest_time})",
    )

    logger.info(f"调度器已启动 | RSS: 每 {rss_hours} 小时 | 日报: {digest_time}")
    logger.info("按 Ctrl+C 停止")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("调度器已停止")

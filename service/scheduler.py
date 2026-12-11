#!/usr/bin/env python3
"""定时调度服务。

读取 ``config/config.yaml`` 中的 ``scheduler`` 配置，按 cron 表达式周期性
执行 :func:`testsuites.main.main`。

配置示例::

    scheduler:
      enabled: true
      cron: "0 * * * *"   # 分 时 日 月 周，使用容器本地时区
      run_on_start: false # 启动时是否立即执行一次
"""
from __future__ import annotations

import logging
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from croniter import croniter

# 项目根目录，确保可直接执行 `python service/scheduler.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from testsuites.main import main as run_tests  # noqa: E402
from utils.handle_init import load_config  # noqa: E402

logger = logging.getLogger("scheduler")

DEFAULT_CRON = "0 * * * *"
_stop = threading.Event()


def load_scheduler_config() -> dict[str, Any]:
    """读取并校验 ``config/config.yaml`` 中的调度配置。"""
    raw_config = load_config().get("scheduler") or {}
    if not isinstance(raw_config, dict):
        raise ValueError("'scheduler' must be a mapping in the configuration.")

    enabled = raw_config.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ValueError("'scheduler.enabled' must be a boolean.")

    cron = raw_config.get("cron", DEFAULT_CRON)
    if not isinstance(cron, str):
        raise ValueError("'scheduler.cron' must be a string.")
    cron = cron.strip() or DEFAULT_CRON
    try:
        croniter(cron, datetime.now())
    except (KeyError, ValueError) as error:
        raise ValueError(f"Invalid 'scheduler.cron' expression: {cron!r}") from error

    run_on_start = raw_config.get("run_on_start", False)
    if not isinstance(run_on_start, bool):
        raise ValueError("'scheduler.run_on_start' must be a boolean.")

    return {"enabled": enabled, "cron": cron, "run_on_start": run_on_start}


def run_once() -> None:
    """执行一次测试任务并记录耗时与退出码。"""
    logger.info("Test run started at %s", datetime.now().isoformat(timespec="seconds"))
    started = time.monotonic()
    try:
        exit_code = int(run_tests())
    except Exception:
        logger.exception("Test run failed with an unexpected error")
        return
    logger.info(
        "Test run finished: exit_code=%s, elapsed=%.1fs",
        exit_code,
        time.monotonic() - started,
    )


def _request_stop(signum, _frame) -> None:
    logger.info("Received signal %s, stopping scheduler...", signum)
    _stop.set()


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
    )
    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    try:
        schedule = load_scheduler_config()
    except (OSError, ValueError) as error:
        logger.exception("Invalid scheduler configuration: %s", error)
        return 1

    if not schedule["enabled"]:
        logger.info("Scheduler is disabled in config/config.yaml, waiting for shutdown.")
        _stop.wait()
        return 0

    cron = schedule["cron"]
    logger.info("Scheduler started, cron=%r", cron)

    if schedule["run_on_start"]:
        run_once()

    while not _stop.is_set():
        next_run = croniter(cron, datetime.now()).get_next(datetime)
        delay = max(0.0, (next_run - datetime.now()).total_seconds())
        logger.info("Next test run at %s", next_run.strftime("%Y-%m-%d %H:%M:%S"))
        if _stop.wait(delay):
            break
        run_once()

    logger.info("Scheduler stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

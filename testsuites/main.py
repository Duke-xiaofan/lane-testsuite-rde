import logging
import sys
from datetime import datetime
from pathlib import Path

import httpx
import pytest

# 项目根目录，确保可直接执行 `python testsuites/main.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if __package__:
    from .dingtalk_alert import DingTalkAlertError, alert_failed_cases
else:
    from dingtalk_alert import DingTalkAlertError, alert_failed_cases

# 测试结果根目录
RESULT_ROOT = PROJECT_ROOT / "result"


def current_result_dir() -> Path:
    """按日期时间生成结果目录，例如 ``result/261019-15``（年月日-小时）。"""
    return RESULT_ROOT / datetime.now().strftime("%y%m%d-%H")


def main() -> int:
    # 每次执行的结果保存到独立的时间戳目录中
    result_dir = current_result_dir()
    allure_results_dir = result_dir / "allure-results"
    allure_results_dir.mkdir(parents=True, exist_ok=True)

    exit_code = int(
        pytest.main(
            [
                "-q",
                "-p no:cacheprovider",
                "--tb=short",
                "--alluredir",
                str(allure_results_dir),
                "--clean-alluredir",
                str(PROJECT_ROOT / "testsuites"),
            ]
        )
    )
    try:
        alert_failed_cases(allure_results_dir, result_dir)
    except (
        OSError,
        ValueError,
        httpx.HTTPError,
        DingTalkAlertError,
    ) as error:
        logging.getLogger(__name__).exception(
            "Failed to process or send test failure alert: %s", error
        )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

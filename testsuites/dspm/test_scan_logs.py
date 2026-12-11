import json
from datetime import datetime, timedelta

import allure
import pytest_check as check

from sdk import HaiAPIClient, HaiAPIError
from utils.handle_init import load_config, load_hai_sdk_config

config = load_config()
client = HaiAPIClient(conf=load_hai_sdk_config(config))

# scan_logs 查询参数
SCAN_LOGS_LIMIT = 1000
SCAN_STATUS_FAILED = "failed"
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
LOOKBACK_DAYS = 1


def build_scan_logs_params(**extra):
    """构造 scan_logs 查询参数，start_time_value 取执行时间前 LOOKBACK_DAYS 天。"""
    start_time = datetime.now() - timedelta(days=LOOKBACK_DAYS)
    params = {
        "limit": SCAN_LOGS_LIMIT,
        "offset": 0,
        "start_time_value": start_time.strftime(TIME_FORMAT),
        "start_time_compare": "after",
    }
    params.update(extra)
    return params


def fetch_scan_logs(**extra):
    """从 offset=0 开始分页拉取 scan_logs，返回全部 results。"""
    params = build_scan_logs_params(**extra)
    logs = []
    while True:
        page = client.dspm.get_scan_logs(params=params)
        results = (page.get("results") if isinstance(page, dict) else None) or []
        logs.extend(results)
        if not results or not page.get("next"):
            break
        params["offset"] += params["limit"]
    return logs


def normalize_details(status_details):
    """将 status_details 归一化为可哈希、可比较的字符串。"""
    if status_details is None:
        return ""
    if isinstance(status_details, str):
        return status_details
    return json.dumps(status_details, ensure_ascii=False, sort_keys=True, default=str)


@allure.feature("dspm")
@allure.story("scan_logs")
class TestScanLogs:
    # 用例一：scan_logs 接口可用性 + 失败扫描错误详情去重检查
    @allure.title("扫描日志检查")
    @allure.description(
        "验证近一天的 scan_logs 接口可正常返回数据，并对失败扫描的 status_details "
        "按 subscription_global_id + resource_node_type 去重报错"
    )
    @allure.tag("dspm")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.testcase("dspm-scan-logs-0001")
    def test_scan_logs(self):
        # 第一步：确认接口可用，可正确获取数据
        with allure.step("查询近一天的 scan_logs"):
            try:
                logs = fetch_scan_logs()
            except HaiAPIError as error:
                check.fail(f"[dspm]scan_logs 接口异常:{error}")
                return
            if not logs:
                allure.attach(
                    "近一天内无 scan_logs 数据，跳过后续检查",
                    name="scan_logs",
                    attachment_type=allure.attachment_type.TEXT,
                )
                return

        # 第二步：查询失败扫描数据，按去重后的错误详情报错
        with allure.step("查询 scan_status=failed 的扫描日志"):
            try:
                failed_logs = fetch_scan_logs(scan_status=SCAN_STATUS_FAILED)
            except HaiAPIError as error:
                check.fail(f"[dspm]scan_logs scan_status=failed 接口异常:{error}")
                return
            if not failed_logs:
                return

        with allure.step("核查失败扫描的错误详情（去重）"):
            reported = set()
            for log in failed_logs:
                if not isinstance(log, dict):
                    continue
                subscription_global_id = log.get("subscription_global_id")
                resource_node_type = log.get("resource_node_type")
                resource = log.get("resource") or {}
                resource_name = (
                    resource.get("name") if isinstance(resource, dict) else None
                )
                status_details = log.get("status_details")
                key = (
                    normalize_details(status_details),
                    subscription_global_id,
                    resource_node_type,
                )
                # 相同 status_details + subscription_global_id + resource_node_type 只报错一次
                if key in reported:
                    continue
                reported.add(key)
                check.fail(
                    f"[scanlog] {resource_node_type}-{resource_name}"
                    # f"扫描失败异常，原因：{key[0]}"
                    f"扫描失败异常，请核查"
                )

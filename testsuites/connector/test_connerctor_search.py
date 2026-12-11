import allure
import pytest
import pytest_check as check
from sdk import HaiAPIClient
from utils.handle_init import load_config, load_hai_sdk_config

config = load_config()
client = HaiAPIClient(conf=load_hai_sdk_config(config))

# 单次拉取条数，避免默认分页导致只校验到部分数据
PAGE_LIMIT = 1000

# 支持的云平台、连接器类型与连接器状态
CLOUD_PLATFORMS = ("aws", "kubernetes", "aliyun", "tencentcloud", "azure")
# 多选用例：多选用逗号拼接，httpx 会自动编码为 %2C
MULTI_CLOUD_PLATFORMS = ("aws", "kubernetes")
CONNECTOR_TYPES = ("cloud_connector", "kubernetes_connector")
CONNECTOR_STATES = ("running", "disabled", "deleting")
# 以下状态在测试环境不应存在数据
EMPTY_STATES = ()


def list_connectors(**params):
    """按筛选条件查询 connector 列表，固定取第一页。"""
    query = {"limit": PAGE_LIMIT, "offset": 0}
    query.update(params)
    return client.connector.get_connectors(params=query)


def fetch_results(**params):
    """查询并返回 (原始响应, results 列表)。"""
    resp = list_connectors(**params)
    if not isinstance(resp, dict):
        return {}, []
    return resp, resp.get("results") or []


@allure.feature('connector')
@allure.story('connector')
class TestSearch:

    @allure.title('connector 列表查询与筛选检查')
    @allure.description(
        "校验 GET /connector/connectors/ 能正常返回数据，并依次校验 "
        "name、cloud_platform（含多选）、states、connector_type 筛选是否正确"
    )
    @allure.tag("connector")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.testcase("connector-0001")
    def test_get_connectors(self):
        # 前置：基础查询，未通过则直接中断，不再执行后续筛选校验
        with allure.step("前置：GET /connector/connectors/ 基础查询"):
            resp = list_connectors()
            if not isinstance(resp, dict) or "results" not in resp:
                pytest.fail(
                    "[connector] 前置失败: 响应中缺少 results 字段", pytrace=False
                )
            results = resp.get("results") or []
            if not results:
                pytest.fail(
                    "[connector] 前置失败: 列表接口未返回任何数据", pytrace=False
                )
            total = resp.get("count")
            if isinstance(total, int) and total <= PAGE_LIMIT and total != len(results):
                pytest.fail(
                    f"[connector] 前置失败: count={total} 与实际返回 "
                    f"{len(results)} 条不一致",
                    pytrace=False,
                )
            connector_name = results[0].get("name")
            if not connector_name:
                pytest.fail(
                    "[connector] 前置失败: 第一条数据缺少 name 字段", pytrace=False
                )

        # 2.1 name 筛选：取第一条数据的 name 作为筛选条件
        with allure.step(f"2.1 name 筛选：name={connector_name}"):
            _, items = fetch_results(name=connector_name)
            check.is_true(
                bool(items), f"[connector] name={connector_name} 未查询到数据"
            )
            for item in items:
                check.equal(
                    item.get("name"),
                    connector_name,
                    f"[connector] name 筛选结果异常: 期望 {connector_name}，"
                    f"实际 {item.get('name')}",
                )

        # 2.2 cloud_platform 单选筛选：覆盖全部云平台
        with allure.step("2.2 cloud_platform 单选筛选"):
            for platform in CLOUD_PLATFORMS:
                _, items = fetch_results(cloud_platform=platform)
                if not items:
                    check.fail(
                        f"[connector] cloud_platform={platform} 查询结果为空，异常"
                    )
                    continue
                for item in items:
                    check.equal(
                        item.get("cloud_platform"),
                        platform,
                        f"[connector] cloud_platform 筛选结果异常: 期望 {platform}，"
                        f"实际 {item.get('cloud_platform')}（connector={item.get('name')}）",
                    )

        # 2.2 cloud_platform 多选筛选：任选两个平台，逗号拼接（编码后为 %2C）
        multi_value = ",".join(MULTI_CLOUD_PLATFORMS)
        with allure.step(f"2.2 cloud_platform 多选筛选：cloud_platform={multi_value}"):
            _, items = fetch_results(cloud_platform=multi_value)
            if not items:
                check.fail(
                    f"[connector] cloud_platform={multi_value} 多选查询结果为空，属于异常"
                )
            else:
                found = set()
                for item in items:
                    platform = item.get("cloud_platform")
                    check.is_in(
                        platform,
                        MULTI_CLOUD_PLATFORMS,
                        f"[connector] 多选筛选返回了未指定的 cloud_platform={platform}"
                        f"（connector={item.get('name')}）",
                    )
                    found.add(platform)
                for platform in MULTI_CLOUD_PLATFORMS:
                    check.is_in(
                        platform,
                        found,
                        f"[connector] cloud_platform 多选筛选缺少 {platform} 的数据",
                    )

        # 2.3 states 筛选
        with allure.step("2.3 states 筛选"):
            for state in CONNECTOR_STATES:
                _, items = fetch_results(states=state)
                if state in EMPTY_STATES:
                    unexpected = [
                        f"{item.get('name')}(state={item.get('state')})"
                        for item in items
                    ]
                    check.is_true(
                        len(items) == 0,
                        f"[connector] 异常:存在{state}连接器 :{unexpected} "
                    )
                    continue
                # check.is_true(
                #     bool(items), f"[connector] states={state} 未查询到数据，属于异常"
                # )
                for item in items:
                    check.equal(
                        item.get("state"),
                        state,
                        f"[connector] states 筛选结果异常: 期望 {state}，"
                        f"实际 {item.get('state')}（connector={item.get('name')}）",
                    )

        # 2.4 connector_type 筛选
        with allure.step("2.4 connector_type 筛选"):
            for connector_type in CONNECTOR_TYPES:
                _, items = fetch_results(connector_type=connector_type)
                check.is_true(
                    bool(items),
                    f"[connector] connector_type={connector_type} 未查询到数据，属于异常",
                )
                for item in items:
                    check.equal(
                        item.get("connector_type"),
                        connector_type,
                        f"[connector] connector_type 筛选结果异常: 期望 {connector_type}，"
                        f"实际 {item.get('connector_type')}（connector={item.get('name')}）",
                    )
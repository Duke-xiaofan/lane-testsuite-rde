import allure
import pytest
import pytest_check as check
import yaml
from pathlib import Path

from sdk import HaiAPIClient
from utils.handle_init import load_config, load_hai_sdk_config

config = load_config()
client = HaiAPIClient(conf=load_hai_sdk_config(config))

# 用例在inventory.yaml中定义
INVENTORY_PATH = Path(__file__).with_name("inventory.yaml")

# graph/search_count 的通用查询参数
COUNT_VARIABLES = {"fetch_total_type": "above10000", "quick": True}

# 资产标识字段优先级：external_id > daiding1 > daiding2
ASSET_KEY_FIELDS = ("external_id", "daiding1", "daiding2")

# 资产总数与图顶点总数允许的误差
COUNT_TOLERANCE = 10

# 第一步查询结果缓存，供后续用例复用
_asset_cache = {}


def load_inventory():
    with INVENTORY_PATH.open(encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def asset_key(asset):
    """资产标识：优先 external_id，没有则依次读取 daiding1、daiding2。"""
    for field in ASSET_KEY_FIELDS:
        value = (asset or {}).get(field)
        if value:
            return value
    return None


def main_property_fields(case):
    """main_property 只取字段名，兼容字典和 [{字段: 期望值}] 两种写法。"""
    main_property = case.get("main_property")
    if isinstance(main_property, dict):
        return list(main_property)
    fields = []
    for item in main_property or []:
        if isinstance(item, dict):
            fields.extend(item)
    return fields


def main_relationships(case):
    """main_relationships 解析为 [(目标顶点类型, 关系类型, 是否反向)]。"""
    relationships = []
    for item in case.get("main_relationships") or []:
        if not isinstance(item, dict):
            continue
        for target_type, relation in item.items():
            relation = relation or {}
            relationships.append(
                (target_type, relation.get("type"), relation.get("reverse", True))
            )
    return relationships


def is_empty(value):
    return value is None or value == "" or value == [] or value == {}


def record_label(record):
    return f"{record['asset_name']}[{record['key'] or '-'}]"


def record_problem(record):
    """第一步前置检查不通过的原因，空字符串表示通过。"""
    if record.get("error"):
        return record["error"]
    if record.get("count") != 1:
        return f"查询结果 count={record.get('count')}，期望 1"
    return ""


def fetch_assets():
    """第一步：按资产标识逐条查询 /inventory/{code}s/，结果按模块缓存。"""
    if "assets" not in _asset_cache:
        records = []
        for asset_name, case in load_inventory().items():
            case = case or {}
            asset_type = case.get("code")
            for asset in case.get("assets") or []:
                record = {
                    "asset_name": asset_name,
                    "case": case,
                    "asset_type": asset_type,
                    "key": asset_key(asset),
                    "data": None,
                    "count": None,
                    "error": "",
                }
                if not asset_type:
                    record["error"] = "inventory.yaml 未配置 code"
                elif not record["key"]:
                    record["error"] = "资产未配置 external_id/daiding1/daiding2"
                else:
                    page = client.inventory.list_assets(
                        asset_type,
                        params={"external_id": record["key"], "limit": 1, "offset": 0},
                    )
                    results = page.get("results") or []
                    record["data"] = results[0] if results else None
                    record["count"] = page.get("count")
                records.append(record)
        _asset_cache["assets"] = records
    return _asset_cache["assets"]


def require_assets():
    """前置测试未通过时跳过后续用例。"""
    records = fetch_assets()
    if not records:
        pytest.skip(f"{INVENTORY_PATH} 中未读取到任何资产配置")
    failed = [
        f"{record_label(record)} 异常:{record_problem(record)}"
        for record in records
        if record_problem(record)
    ]
    if failed:
        pytest.skip("前置测试未通过，跳过后续检查: " + "; ".join(failed))
    return records


def build_vertex_query(asset_type, key):
    return {
        "type": [asset_type],
        "where": {"external_id": {"EQUALS": [key]}},
        "variables": dict(COUNT_VARIABLES),
    }


def build_relationship_query(asset_type, key, target_type, relation_type, reverse):
    return {
        "type": [asset_type],
        "where": {"external_id": {"EQUALS": [key]}},
        "relationships": [
            {
                "type": [{"type": relation_type, "reverse": reverse}],
                "with": {"type": [target_type]},
            }
        ],
        "variables": dict(COUNT_VARIABLES),
    }


@allure.feature('inventory')
@allure.story('inventory')
class TestRequestOne:
    # 用例一：核心资产结果检查
    # 所有测试数据维护在 inventory.yaml
    # 第一步按资产标识判断资产是否存在（前置测试，失败则跳过后续用例）
    # 第二步核查关键字段，第三步核查图顶点，第四步核查资产与图数量是否一致
    # 第五步核查资产的核心边关系
    @allure.title('测试资产是否存在检查')
    @allure.description("按 inventory.yaml 逐条查询资产，确认测试数据存在；该用例为后续用例的前置测试")
    @allure.tag("inventory")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.testcase("inventory-0001")
    def test_asset_exist(self):
        records = fetch_assets()
        if not records:
            check.fail(f"{INVENTORY_PATH} 中未读取到任何资产配置")
            return

        for record in records:
            label = record_label(record)
            with allure.step(f"{label}: 核查资产是否存在"):
                problem = record_problem(record)
                if problem:
                    check.fail(f"[inventory]{label} 测试资产异常:{problem}")
                    continue
                check.is_not_none(record["data"], f"[inventory]{label} 未查询到资产数据")

    # @allure.title('资产关键字段检查')
    # @allure.description("核查 inventory.yaml 中 main_property 配置的字段在资产数据中是否存在且不为空")
    # @allure.tag("inventory")
    # @allure.severity(allure.severity_level.NORMAL)
    # @allure.testcase("inventory-0002")
    # def test_asset_main_property(self):
    #     records = require_assets()
    #     for record in records:
    #         label = record_label(record)
    #         data = record["data"] or {}
    #         fields = main_property_fields(record["case"])
    #         with allure.step(f"{label}: 核查关键字段"):
    #             if not fields:
    #                 check.fail(f"[inventory]{label} inventory.yaml 未配置 main_property")
    #                 continue
    #             for field in fields:
    #                 check.is_true(
    #                     field in data, f"[inventory]{label} 关键字段 {field} 不存在"
    #                 )
    #                 check.is_false(
    #                     is_empty(data.get(field)), f"[inventory]{label} 关键字段 {field} 为空"
    #                 )

    @allure.title('资产图顶点检查')
    @allure.description("按资产标识查询 graph/search_count，确认资产在图中的顶点存在")
    @allure.tag("inventory")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.testcase("inventory-0003")
    def test_asset_vertex(self):
        records = require_assets()
        for record in records:
            label = record_label(record)
            with allure.step(f"{label}: 核查图顶点"):
                query = build_vertex_query(record["asset_type"], record["key"])
                total = client.graph.search_count(query).get("total", 0)
                check.is_true(
                    total >= 1,
                    f"[inventory]{label} 图顶点 {record['asset_type']} 异常:不存在",
                )

    @allure.title('资产与图数量一致性检查')
    @allure.description(
        f"对比 inventory 接口的 count 与 graph/search_count 的 total，允许误差 {COUNT_TOLERANCE}"
    )
    @allure.tag("inventory")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.testcase("inventory-0004")
    def test_asset_count_consistency(self):
        records = require_assets()
        asset_types = []
        for record in records:
            if record["asset_type"] not in asset_types:
                asset_types.append(record["asset_type"])

        for asset_type in asset_types:
            with allure.step(f"{asset_type}: 核查资产数量与图顶点数量"):
                count = client.inventory.list_assets(
                    asset_type, params={"limit": 1, "offset": 0}
                ).get("count", 0)
                query = {"type": [asset_type], "variables": dict(COUNT_VARIABLES)}
                total = client.graph.search_count(query).get("total", 0)
                check.less_equal(
                    abs(count - total),
                    COUNT_TOLERANCE,
                    f"[inventory]{asset_type} 数量异常:接口 count={count}，图 total={total}，请核查",
                    # f"超出允许误差 {COUNT_TOLERANCE}",
                )

    # @allure.title('资产核心边关系检查')
    # @allure.description("按 inventory.yaml 中 main_relationships 配置核查资产的核心边是否存在")
    # @allure.tag("inventory")
    # @allure.severity(allure.severity_level.NORMAL)
    # @allure.testcase("inventory-0005")
    # def test_asset_relationships(self):
    #     records = require_assets()
    #     for record in records:
    #         label = record_label(record)
    #         relationships = main_relationships(record["case"])
    #         with allure.step(f"{label}: 核查核心边关系"):
    #             if not relationships:
    #                 # check.fail(f"[inventory]{label} inventory.yaml 未配置 main_relationships")
    #                 continue
    #             for target_type, relation_type, reverse in relationships:
    #                 if not relation_type:
    #                     check.fail(
    #                         f"[inventory]{label} 边 {target_type} 未配置关系类型 type"
    #                     )
    #                     continue
    #                 query = build_relationship_query(
    #                     record["asset_type"],
    #                     record["key"],
    #                     target_type,
    #                     relation_type,
    #                     reverse,
    #                 )
    #                 total = client.graph.search_count(query).get("total", 0)
    #                 check.is_true(
    #                     total > 0,
    #                     f"[inventory]{label} 边 {record['asset_type']} "
    #                     f"-{relation_type}-> {target_type} 异常:不存在",
    #                 )

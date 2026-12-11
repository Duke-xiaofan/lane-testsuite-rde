import allure
import pytest_check as check
import yaml
from pathlib import Path
from sdk import HaiAPIClient
from utils.graph_url import build_graph_explorer_url
from utils.handle_init import load_config, load_hai_sdk_config

config = load_config()
client = HaiAPIClient(conf=load_hai_sdk_config(config))

# 用例在controls.yaml中定义
CONTROLS_PATH = Path(__file__).with_name("controls.yaml")

# graph/search_count 的通用查询参数
COUNT_VARIABLES = {"fetch_total_type": "above10000", "quick": True}

# 屏蔽列表：业务侧产生、不作为测试用例的特殊 control，键为 short_id，值为屏蔽原因
IGNORED_CONTROLS = {
    # "control-0000": "业务定制专项告警，无固定测试资产",
}


def iter_pod_entries(pod_map):
    """pod_map 的值可能是单条记录，也可能是同一 type 的多条记录（列表）。"""
    for pod_type, attributes in (pod_map or {}).items():
        records = attributes if isinstance(attributes, list) else [attributes]
        for record in records:
            yield pod_type, record if isinstance(record, dict) else {}


def pod_attributes(pod_map, pod_type, used=None, index=None):
    """取该 type 的 pod 记录，用于构造边查询。

    同一 type 在 query 中出现多次时，pod_map 中对应多条记录：
    - relationships 中给出 source_pod / with_pod 时，按 1 起的索引精确取用（index 已转成 0 起）；
    - 否则传入 used（记录的已用次数）按顺序依次取第 1、2… 条，超出记录数时沿用最后一条。
    """
    attributes = (pod_map or {}).get(pod_type)
    if not isinstance(attributes, list):
        return attributes
    if not attributes:
        return {}
    if index is not None:
        return attributes[min(max(index, 0), len(attributes) - 1)]
    index = 0
    if used is not None:
        index = used.get(pod_type, 0)
        used[pod_type] = index + 1
    return attributes[min(index, len(attributes) - 1)]


def edge_pod_attributes(pod_map, pod_type, edge, key, used):
    """优先按 relationships 中的 source_pod / with_pod（1 起）取 pod 记录，兼容旧的按顺序取用。"""
    index = edge.get(key)
    if isinstance(index, int):
        return pod_attributes(pod_map, pod_type, index=index - 1)
    return pod_attributes(pod_map, pod_type, used)


def iam_binding_where(external_id):
    """iam_binding 的 external_id 形如 平台#{a}#{b}#{c}，其中 b 会随策略变化。

    截取 a 和 c 做包含匹配，避免 b 变化后查不到原始命中资产。
    """
    parts = str(external_id).split("#")
    if len(parts) != 4 or not all(parts):
        return None
    return {
        "_and": [
            {"external_id": {"CONTAINS": [parts[1]]}},
            {"external_id": {"CONTAINS": [parts[3]]}},
        ]
    }


def vulnerability_finding_where(external_id):
    """vulnerability_finding 的 external_id 形如 {uuid}##{资产与漏洞描述}。

    uuid 前缀会随资产同步变化，截取第一个 ## 之后的 b 部分做包含匹配。
    """
    parts = str(external_id).split("##", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    return {"external_id": {"CONTAINS": [parts[1]]}}


def build_where(attributes, include_params=False, pod_type=None):
    """把 pod_map 属性值转换为 where 条件。

    include_params 为 True 时并入 params（control 原始查询条件）；
    pod_type == "iam_binding" 时 external_id 走 a / c 包含匹配的特殊逻辑；
    pod_type == "vulnerability_finding" 时 external_id 截取 ## 之后的 b 部分做包含匹配。
    """
    if not isinstance(attributes, dict):
        return {}
    where = {}
    for field, value in attributes.items():
        if field == "params" or value is None or value == "":
            continue
        if field == "external_id" and pod_type == "iam_binding":
            special = iam_binding_where(value)
            if special:
                where.setdefault("_and", []).extend(special["_and"])
                continue
        if field == "external_id" and pod_type == "vulnerability_finding":
            special = vulnerability_finding_where(value)
            if special:
                where.update(special)
                continue
        where[field] = {"EQUALS": [value]}
    if include_params:
        for key, value in (attributes.get("params") or {}).items():
            if key == "_and" and isinstance(value, list):
                where.setdefault("_and", []).extend(value)
            else:
                where[key] = value
    return where


@allure.feature('control')
@allure.story('control')
class TestRequestOne:
    # 1.验证整体业务，核心control能否正确的进行出威胁反映了大部分业务运行的正确性
    # 所有测试用例维护在controls.yaml
    # 第一步根据 short_id 判断 control 是否存在
    # 第二步核查测试数据的顶点（属性 + params，失败后去掉 params 仅按属性复查）
    # 第三步核查测试数据的边（source/type/with/reverse）
    # 第四步本 control 无异常时兜底核查 issue_count，确认 control 仍能产出结果
    # 第五步全部用例执行完后仅检查一次，发现未纳入用例（且不在屏蔽列表）的内置 control 发现
    @allure.title('核心control结果检查')
    @allure.description("验证核心control计算所需的顶点和边是否正常，覆盖大量业务")
    @allure.tag("control")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.testcase("control-0001")
    def test_control(self):
        with CONTROLS_PATH.open(encoding="utf-8") as file:
            controls = yaml.safe_load(file) or {}
        if not controls:
            check.fail(f"{CONTROLS_PATH} 中未读取到任何 control 配置")
            return

        for short_id, case in controls.items():
            case = case or {}
            pod_map = case.get("pod_map") or {}
            relationships = case.get("relationships") or {}
            failures_before = check.check_log.get_num_failures()

            # 第一步：根据 short_id 核查是否存在数据
            with allure.step(f"{short_id}: 核查 control 是否存在"):
                page = client.control.get_controls(
                    params={"short_id": short_id, "limit": 1, "offset": 0}
                )
                results = page.get("results", []) if isinstance(page, dict) else []
                if not results:
                    check.fail(f"[control]{short_id} 异常:未查询到数据")
                    continue

            # 第二步：逐条读取 pod_map 核查顶点
            # 2.1 先按属性 + params（control 原始 where）查询
            # 2.2 未查到数据时去掉 params，只按资产属性再查一次：
            #     仍查不到 → 资产不存在；能查到 → 资产存在但已不满足筛选条件
            # 记录不存在的顶点类型，第三步跳过与之相关的边
            missing_vertices = set()
            with allure.step(f"{short_id}: 核查顶点"):
                for pod_type, attributes in iter_pod_entries(pod_map):
                    query = {"type": [pod_type], "variables": dict(COUNT_VARIABLES)}
                    where = build_where(attributes, include_params=True, pod_type=pod_type)
                    if where:
                        query["where"] = where
                    total = client.graph.search_count(query).get("total", 0)
                    if total >= 1:
                        continue

                    identity_query = {"type": [pod_type], "variables": dict(COUNT_VARIABLES)}
                    identity_where = build_where(attributes, pod_type=pod_type)
                    if identity_where:
                        identity_query["where"] = identity_where
                    exists = client.graph.search_count(identity_query).get("total", 0) >= 1
                    if not exists:
                        missing_vertices.add(pod_type)
                        check.fail(
                            f"[control]{short_id} 测试顶点 {pod_type} 异常:不存在"
                        )
                    else:
                        check.fail(
                            f"[control]{short_id} 测试顶点 {pod_type} {attributes} "
                            f"异常:测试资产不符合筛选条件，请核查资产变动"
                        )

            # 第三步：逐条读取 relationships 核查边（顶点不存在的类型跳过）
            # relationships 为有序列表，每条记录包含 source、关系 type、下游顶点 with、方向 reverse
            # 同一 type 有多条 pod 记录时，按边的先后顺序依次取用对应顶点
            pod_usage = {}
            with allure.step(f"{short_id}: 核查边"):
                for edge in relationships:
                    if not isinstance(edge, dict):
                        continue
                    source_type = edge.get("source")
                    relationship = edge.get("type")
                    target_type = edge.get("with")
                    if source_type in missing_vertices or target_type in missing_vertices:
                        continue

                    source_where = build_where(
                        edge_pod_attributes(pod_map, source_type, edge, "source_pod", pod_usage),
                        pod_type=source_type,
                    )
                    target = {"type": [target_type]}
                    target_where = build_where(
                        edge_pod_attributes(pod_map, target_type, edge, "with_pod", pod_usage),
                        pod_type=target_type,
                    )
                    if target_where:
                        target["where"] = target_where

                    query = {"type": [source_type]}
                    if source_where:
                        query["where"] = source_where
                    query["relationships"] = [
                        {
                            "type": [
                                {
                                    "type": relationship,
                                    "reverse": edge.get("reverse", True),
                                }
                            ],
                            "with": target,
                        }
                    ]
                    query["variables"] = dict(COUNT_VARIABLES)

                    total = client.graph.search_count(query).get("total", 0)
                    if total < 1:
                        check.fail(
                            f"[control]{short_id} 边 {source_type} -{relationship}-> "
                            f"{target_type} 异常:不存在\n"
                            f"图查询链接: {build_graph_explorer_url(query)}"
                        )

            # 第四步：该 control 前面各步均无异常时，兜底确认它仍能产出结果
            if check.check_log.get_num_failures() == failures_before:
                with allure.step(f"{short_id}: 核查 control 是否仍有结果"):
                    page = client.control.get_controls(
                        params={"short_id": short_id, "limit": 30, "offset": 0}
                    )
                    results = page.get("results", []) if isinstance(page, dict) else []
                    issue_count = results[0].get("issue_count", 0) if results else 0
                    if not issue_count:
                        check.fail(
                            f"[control]{short_id} 异常:"
                            f"请核查 {short_id} 是否变动，测试用例是否需要更新"
                        )

        # 第五步：所有用例执行完只检查一次，确认没有遗漏可纳入用例的新增 control 发现
        with allure.step("核查是否存在未纳入用例的 control 发现"):
            page = client.control.get_controls(
                params={
                    "is_builtin": True,
                    "exist_issues": True,
                    "limit": 1000,
                    "offset": 0,
                }
            )
            results = page.get("results", []) if isinstance(page, dict) else []
            for item in results:
                short_id = item.get("short_id")
                if not short_id or short_id in controls or short_id in IGNORED_CONTROLS:
                    continue
                check.fail(
                    f"[control]新增 {short_id} 发现，"
                    f"请核查是否需要测试用例"
                )
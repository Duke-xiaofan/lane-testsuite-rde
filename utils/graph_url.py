# coding=utf-8
"""图探索（graph explorer）页面链接构造工具。

图探索页面的 ``controller`` 参数使用一套自定义的 S 表达式序列化格式：

- 字典：``('key~value~'key~value)``，键以 ``'`` 引导，键值之间用 ``~`` 分隔；
- 列表：``(~item~item)``，每个元素前加 ``~``；
- 字符串：以 ``'`` 引导，特殊字符转义为 ``*<两位十六进制>``（如 ``:`` -> ``*3a``）；
  查询字段取值中的空格保持原样（如 ``SSH Authorized Key``），结构部分（键名）的空格仍转义为 ``*20``；
- 布尔值：``true`` / ``false``。

例如 control-357 中 ``bucket`` 到 ``encryption_key`` 的 ``encrypts`` 边：

.. code-block:: text

    ('type~(~'bucket)~'where~('external_id~('EQUALS~(~'acs*3aoss*3acn-zhangjiakou*3a...)))
     ~'relationships~(~('type~(~('type~'encrypts~'reverse~true))
     ~'with~('type~(~'encryption_key)~'where~(...)))))
"""
from __future__ import annotations

from typing import Any

# 图探索页面地址，可用 build_graph_explorer_url 的 base_url 参数覆盖
GRAPH_EXPLORER_BASE_URL = "https://app.lane-rde.gwm.com.cn/explorer/graph"

# 仅用于接口查询、不参与图探索页面的查询参数
URL_EXCLUDED_KEYS = ("variables",)

# 结构部分的转义表（键名等，空格仍需转码）：格式为 *<两位十六进制>
STRUCTURE_ESCAPES = {
    "*": "*2a",
    ":": "*3a",
    " ": "*20",
    "(": "*28",
    ")": "*29",
    "'": "*27",
    "~": "*7e",
    "#": "*23",
    "/": "*2f",
}

# 查询字段取值的转义表：空格保持原样，如 "SSH Authorized Key"
VALUE_ESCAPES = {char: code for char, code in STRUCTURE_ESCAPES.items() if char != " "}


def escape_query_string(value: str) -> str:
    """转义查询字段取值中的特殊字符，例如 ``acs:oss`` -> ``acs*3aoss``，空格保留。"""
    return "".join(VALUE_ESCAPES.get(char, char) for char in value)


def escape_structure_string(value: str) -> str:
    """转义结构部分（如键名）的特殊字符，空格转码为 ``*20``。"""
    return "".join(STRUCTURE_ESCAPES.get(char, char) for char in value)


def encode_graph_query(query: dict[str, Any]) -> str:
    """把查询字典编码为图探索页面 ``controller`` 参数的值。"""
    return _encode(query)


def _encode(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return f"'{escape_query_string(value)}"
    if isinstance(value, (list, tuple)):
        return "(" + "".join(f"~{_encode(item)}" for item in value) + ")"
    if isinstance(value, dict):
        pairs = (
            f"'{escape_structure_string(str(key))}~{_encode(item)}"
            for key, item in value.items()
        )
        return "(" + "~".join(pairs) + ")"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    return f"'{escape_query_string(str(value))}"


def build_graph_explorer_url(
    query: dict[str, Any], base_url: str = GRAPH_EXPLORER_BASE_URL
) -> str:
    """根据查询字典构造图探索页面链接。

    :param query: 与 ``graph/search_count`` 相同的查询字典；``variables``
        等仅用于接口的参数不会输出到链接中。
    :param base_url: 图探索页面地址，默认 ``GRAPH_EXPLORER_BASE_URL``。
    :return: 形如 ``<base_url>?controller=(...)&updateType=select`` 的链接。
    """
    payload = {
        key: value
        for key, value in (query or {}).items()
        if key not in URL_EXCLUDED_KEYS
    }
    return f"{base_url}?controller={encode_graph_query(payload)}&updateType=select"

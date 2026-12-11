import base64
import hashlib
import hmac
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from utils.handle_init import load_config

logger = logging.getLogger(__name__)


class DingTalkAlertError(RuntimeError):
    pass


# 钉钉机器人可配置自定义关键词，消息体必须包含该关键词，默认使用「异常」
DEFAULT_ALERT_KEYWORD = "异常"


def _config_value(name: str, config: dict[str, Any], default: str = "") -> str:
    value = os.environ.get(name) or config.get(name, default)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string in the DingTalk configuration.")
    return value.strip()


def _module(result: dict[str, Any]) -> str:
    """取 allure 的 story 标签作为模块名（如 control、connector），缺失时回退 feature。"""
    labels = result.get("labels") or []
    for label_name in ("story", "feature"):
        for label in labels:
            value = label.get("value")
            if label.get("name") == label_name and value:
                return str(value)
    return "未标记"


# pytest-check 追加的伪 traceback 行，形如
# ``test_control.py:150 in test_control() -> check.fail(``
PSEUDO_TRACE_BACK_RE = re.compile(r"^\S+:\d+ in \S+\(?\)? -> .*$")


def _assertion_messages(result: dict[str, Any]) -> list[str]:
    """提取 pytest-check 记录的全部断言信息，并去掉内部前缀。

    单条断言信息可能包含多行（如 ``check.fail`` 传入带换行的消息），
    FAILURE 行之后、伪 traceback 之前的续行需要一并保留。
    """
    details = result.get("statusDetails") or {}
    message = str(details.get("message") or "").strip()
    if message.startswith("AssertionError:"):
        message = message.removeprefix("AssertionError:").strip()

    messages: list[list[str]] = []
    current: list[str] | None = None
    for line in message.splitlines():
        line = line.strip()
        if line.startswith("FAILURE:"):
            # FAILURE: check 0 >= 1: xxx / FAILURE: xxx -> xxx
            body = re.sub(r"^FAILURE:\s*(?:check [^:]*:\s*)?", "", line, count=1)
            current = [body.strip()]
            messages.append(current)
        elif line.startswith("Failed Checks:") or line.startswith("---"):
            break
        elif current is not None:
            if not line or PSEUDO_TRACE_BACK_RE.match(line):
                current = None
            else:
                current.append(line)
    return ["\n".join(lines) for lines in messages]


def _assertion_message(result: dict[str, Any]) -> str:
    messages = _assertion_messages(result)
    if messages:
        return "\n".join(messages)

    details = result.get("statusDetails") or {}
    message = str(details.get("message") or "").strip()
    first_line = message.splitlines()[0].strip() if message else ""
    if first_line.startswith("AssertionError:"):
        first_line = first_line.removeprefix("AssertionError:").strip()
    return first_line or "未提供断言错误详情"


def _format_failure(result: dict[str, Any]) -> str:
    """格式化单条失败信息；模块名由分组后的消息标题统一展示，此处不再重复。"""
    name = str(result.get("name") or result.get("fullName") or "未命名用例")
    details = result.get("statusDetails") or {}
    message = str(details.get("message") or "")

    if message.lstrip().startswith("AssertionError"):
        messages = _assertion_messages(result)
        if messages:
            return "\n".join(messages)
        return f"模块 {name}，{_assertion_message(result)}"
    return f"模块 {name} 用例执行异常，请检查"


def collect_failure_messages(allure_results_dir: Path) -> dict[str, list[str]]:
    """按模块（allure story 标签）归类失败信息，返回 ``{模块: [失败信息, ...]}``。"""
    grouped: dict[str, list[str]] = {}
    for result_file in sorted(allure_results_dir.glob("*-result.json")):
        with result_file.open(encoding="utf-8") as file:
            result = json.load(file)
        if not isinstance(result, dict):
            raise ValueError(f"Invalid Allure test result format: {result_file}")
        if result.get("status") == "failed":
            grouped.setdefault(_module(result), []).append(_format_failure(result))
    return grouped


def _format_failed_cases(grouped: dict[str, list[str]]) -> str:
    """把按模块归类的失败信息拼成落盘文本，每个模块一段。"""
    if not grouped:
        return ""
    blocks: list[str] = []
    for module, messages in grouped.items():
        blocks.append(f"===== {module}（{len(messages)} 条） =====")
        blocks.extend(messages)
        blocks.append("")
    return "\n".join(blocks).rstrip() + "\n"


# 钉钉 markdown 消息 body 上限 20000 bytes，预留 JSON 结构与续发标题的余量
MAX_BODY_BYTES = 20000
BODY_SAFE_MARGIN = 1000
MAX_CONTENT_BYTES = MAX_BODY_BYTES - BODY_SAFE_MARGIN

# 告警文本中的链接：换行或连续 3 个空格表示链接结束
URL_PATTERN = r"https?://(?:(?! {3})[^\n])*"
LABELED_URL_LINE_RE = re.compile(rf"^(?P<label>[^:：]+)[:：]\s*(?P<url>{URL_PATTERN})$")
WHOLE_LINE_URL_RE = re.compile(rf"^(?P<url>{URL_PATTERN})$")
INLINE_URL_RE = re.compile(URL_PATTERN)
# 链接尾部可能粘上的标点与空白
URL_TRAILING_CHARS_RE = re.compile(r"[\s.,;:]+$")

# 行内链接（无标签）使用的展示文案
DEFAULT_LINK_TEXT = "查看详情"

# 钉钉 markdown 中单个换行会被合并成同一段，用空行分隔才能保持原有换行
MARKDOWN_LINE_SEPARATOR = "\n\n"


def _clean_url(url: str) -> str:
    """去掉链接尾部的空白与标点。"""
    return URL_TRAILING_CHARS_RE.sub("", url)


def _markdown_link(url: str, label: str = DEFAULT_LINK_TEXT) -> str:
    """生成钉钉 markdown 超链接；目标地址中的括号、空格需百分号编码。"""
    target = url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")
    safe_label = label.replace("[", r"\[").replace("]", r"\]")
    return f"[{safe_label}]({target})"


def _linkify_line(line: str) -> str:
    """把整行或行内的链接转成 markdown 超链接。"""
    stripped = line.strip()
    labeled = LABELED_URL_LINE_RE.match(stripped)
    if labeled:
        return _markdown_link(_clean_url(labeled["url"]), labeled["label"].strip())
    bare = WHOLE_LINE_URL_RE.match(stripped)
    if bare:
        return _markdown_link(_clean_url(bare["url"]))
    return INLINE_URL_RE.sub(
        lambda match: _markdown_link(_clean_url(match.group(0))), line
    )


def _linkify_text(text: str) -> str:
    """逐行把告警文本中的链接转成 markdown 超链接。"""
    return "\n".join(_linkify_line(line) for line in text.splitlines())


def _markdown_title(content: str, keyword: str) -> str:
    """钉钉 markdown 消息标题取首行，便于在会话列表区分各分片。"""
    first_line = next(
        (line.strip() for line in content.splitlines() if line.strip()), ""
    )
    return first_line[:64] or f"【{keyword}告警】"


def _content_bytes(content: str, title: str) -> int:
    """计算实际发送的 markdown JSON body 字节数（与 httpx 的序列化方式一致）。"""
    return len(
        json.dumps(
            {"msgtype": "markdown", "markdown": {"title": title, "text": content}},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    )


def _truncate_by_bytes(text: str, max_bytes: int) -> tuple[str, str]:
    """按字节上限截断文本，返回 (截断部分, 剩余部分)，不会切坏多字节字符。"""
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text, ""
    cut = encoded[:max_bytes].decode("utf-8", errors="ignore")
    return cut, text[len(cut) :]


def _split_text(text: str, max_bytes: int) -> list[str]:
    """把单条超长文本切成多段，保证每段单独发送时不超过字节上限。"""
    parts: list[str] = []
    remaining = text
    while remaining:
        part, remaining = _truncate_by_bytes(remaining, max_bytes)
        parts.append(part)
    return parts or [""]


def _chunk_messages(
    messages: list[str],
    max_bytes: int = MAX_CONTENT_BYTES,
    separator: str = "\n",
) -> list[list[str]]:
    """按字节上限把消息分组；超长单条消息先切段，避免超出钉钉 body 限制。"""
    separator_bytes = len(separator.encode("utf-8"))
    chunks: list[list[str]] = []
    current: list[str] = []
    current_bytes = 0
    for message in messages:
        for part in _split_text(message, max_bytes):
            part_bytes = len(part.encode("utf-8"))
            # 分隔符也计入体积
            needed = part_bytes + (separator_bytes if current else 0)
            if current and current_bytes + needed > max_bytes:
                chunks.append(current)
                current = []
                current_bytes = 0
                needed = part_bytes
            current.append(part)
            current_bytes += needed
    if current:
        chunks.append(current)
    return chunks


def _signed_webhook(webhook: str, secret: str | None) -> str:
    if not secret:
        return webhook

    timestamp = str(int(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}".encode("utf-8")
    signature = base64.b64encode(
        hmac.new(secret.encode("utf-8"), string_to_sign, hashlib.sha256).digest()
    ).decode("utf-8")
    separator = "&" if "?" in webhook else "?"
    return f"{webhook}{separator}timestamp={timestamp}&sign={quote(signature)}"


def _ensure_keyword(messages: list[str], keyword: str) -> list[str]:
    """保证消息包含钉钉机器人要求的关键词，缺失时在开头补一行标题。"""
    if not keyword or keyword in "\n".join(messages):
        return messages
    return [f"【{keyword}告警】", *messages]


def _send_dingtalk(
    messages: list[str], webhook: str, secret: str | None, keyword: str
) -> None:
    """发送一条 markdown 消息；入参消息需已由 ``_linkify_text`` 转成超链接。"""
    messages = _ensure_keyword(messages, keyword)
    content = MARKDOWN_LINE_SEPARATOR.join(messages)
    title = _markdown_title(content, keyword)
    if _content_bytes(content, title) > MAX_BODY_BYTES:
        raise DingTalkAlertError(
            f"DingTalk alert body exceeds {MAX_BODY_BYTES} bytes; "
            "split the messages before sending."
        )
    response = httpx.post(
        _signed_webhook(webhook, secret),
        json={"msgtype": "markdown", "markdown": {"title": title, "text": content}},
        timeout=10.0,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise DingTalkAlertError("DingTalk returned an invalid response.")
    if payload.get("errcode") != 0:
        errcode = payload.get("errcode")
        errmsg = payload.get("errmsg", "unknown error")
        hint = ""
        if errcode == 310000:
            hint = (
                f"（消息已自动附带关键词「{keyword}」，"
                "请确认钉钉机器人关键词配置是否与之一致）"
            )
        raise DingTalkAlertError(
            f"DingTalk rejected alert: errcode={errcode}, errmsg={errmsg}{hint}"
        )


# 分片发送失败时的重试次数与间隔（秒）
SEND_RETRIES = 3
SEND_RETRY_DELAY = 1.0


def _send_with_retry(
    messages: list[str], webhook: str, secret: str | None, keyword: str
) -> None:
    """发送单个分片，失败时重试，尽量保证该分片完整送达。"""
    last_error: Exception | None = None
    for attempt in range(1, SEND_RETRIES + 1):
        try:
            _send_dingtalk(messages, webhook, secret, keyword)
            return
        except (httpx.HTTPError, DingTalkAlertError) as error:
            last_error = error
            if attempt < SEND_RETRIES:
                logger.warning(
                    "DingTalk alert send failed (attempt %d/%d): %s",
                    attempt,
                    SEND_RETRIES,
                    error,
                )
                time.sleep(SEND_RETRY_DELAY)
    if last_error is not None:
        raise last_error


def alert_failed_cases(
    allure_results_dir: Path, result_dir: Path
) -> dict[str, list[str]]:
    """汇总失败用例并按模块分别发送告警，返回 ``{模块: [失败信息, ...]}``。

    发送顺序约定：同一模块的分片带连续序号（i/n）严格依次发送，
    其余模块的分片不会插入其中；某个分片重试后仍失败时，
    跳过该模块剩余分片并记录错误，避免出现不完整或乱序的消息序列。
    """
    grouped = collect_failure_messages(allure_results_dir)
    result_dir.mkdir(parents=True, exist_ok=True)
    failed_cases_path = result_dir / "failed-cases.txt"
    failed_cases_path.write_text(_format_failed_cases(grouped), encoding="utf-8")

    if not grouped:
        logger.info("No failed test cases to alert.")
        return grouped

    config = load_config()
    webhook = _config_value("DINGTALK_WEBHOOK", config)
    if not webhook:
        logger.warning(
            "Test failures were saved to %s, "
            "but DINGTALK_WEBHOOK is not configured; DingTalk alert was not sent.",
            failed_cases_path,
        )
        return grouped

    secret = _config_value("DINGTALK_SECRET", config)
    keyword = (
        _config_value("DINGTALK_KEYWORD", config, DEFAULT_ALERT_KEYWORD)
        or DEFAULT_ALERT_KEYWORD
    )
    alert_count = 0
    errors: list[str] = []
    for module, messages in grouped.items():
        # 标题长度一致（含序号位），据此预留字节，避免加标题后超出 body 上限
        reserved_header = (
            f"【{keyword}告警】【{module}】（0000/0000）失败用例 {len(messages)} 条"
        )
        budget = MAX_CONTENT_BYTES - len(reserved_header.encode("utf-8"))
        # 先转成 markdown 超链接，再按转换后的字节数分片，避免超出发送上限
        # 拆成独立行后统一用空行分隔，保持原有换行不被 markdown 合并
        display_lines = [
            line
            for message in messages
            for line in _linkify_text(message).splitlines()
            if line.strip()
        ]
        chunks = _chunk_messages(
            display_lines, max_bytes=budget, separator=MARKDOWN_LINE_SEPARATOR
        )
        total = len(chunks)
        sent = 0
        # 同一模块的分片按序连续发送，中间不插入其他模块的内容
        for index, chunk in enumerate(chunks, start=1):
            header = (
                f"【{keyword}告警】【{module}】（{index}/{total}）"
                f"失败用例 {len(messages)} 条"
            )
            try:
                _send_with_retry([header, *chunk], webhook, secret or None, keyword)
            except (httpx.HTTPError, DingTalkAlertError) as error:
                errors.append(f"{module}（{index}/{total}）: {error}")
                logger.error(
                    "DingTalk alert %s %d/%d was not sent: %s",
                    module,
                    index,
                    total,
                    error,
                )
                # 跳过该模块剩余分片，保证后续模块的序列完整
                break
            alert_count += 1
            sent += 1
        logger.info(
            "Sent %d/%d DingTalk alert(s) for %d failed test case(s) in module %s.",
            sent,
            total,
            len(messages),
            module,
        )
    logger.info(
        "Sent %d DingTalk alert(s) covering %d failed test case(s).",
        alert_count,
        sum(len(messages) for messages in grouped.values()),
    )
    if errors:
        raise DingTalkAlertError(
            "Some DingTalk alerts were not sent: " + "; ".join(errors)
        )
    return grouped

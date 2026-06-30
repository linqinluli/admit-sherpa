"""Token 预算管理 — 使用 tiktoken 估算和管理上下文窗口。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

try:
    import tiktoken

    _encoder: Optional[tiktoken.Encoding] = None

    def _get_encoder() -> tiktoken.Encoding:
        global _encoder
        if _encoder is None:
            try:
                _encoder = tiktoken.encoding_for_model("gpt-4o")
            except KeyError:
                _encoder = tiktoken.get_encoding("cl100k_base")
        return _encoder
except Exception:
    # tiktoken 不可用时的降级方案
    _encoder = None

    def _get_encoder() -> Any:
        return None


def count_tokens(text: str) -> int:
    """估算文本的 token 数。"""
    if not text:
        return 0
    enc = _get_encoder()
    if enc is not None:
        return len(enc.encode(text))
    # 降级：粗略估算 (英文 ~4字符/token, 中文 ~2字符/token)
    return max(len(text) // 3, 1)


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """截断文本到指定 token 数以内。"""
    enc = _get_encoder()
    if enc is not None:
        tokens = enc.encode(text)
        if len(tokens) <= max_tokens:
            return text
        return enc.decode(tokens[:max_tokens])

    # 降级：按字符数粗略截断
    char_limit = max_tokens * 3
    if len(text) <= char_limit:
        return text
    return text[:char_limit] + "\n...(内容已截断)"


def estimate_messages_tokens(messages: List[Dict[str, Any]]) -> int:
    """估算消息列表的总 token 数。"""
    total = 0
    for msg in messages:
        # 每条消息有固定的 overhead (~4 tokens)
        total += 4
        role = msg.get("role", "")
        total += count_tokens(role)
        content = msg.get("content")
        if isinstance(content, str):
            total += count_tokens(content)
        elif isinstance(content, list):
            # 处理多模态内容列表
            for item in content:
                if isinstance(item, dict):
                    total += count_tokens(str(item.get("text", "")))
        if "tool_calls" in msg:
            for tc in msg["tool_calls"]:
                total += count_tokens(str(tc.get("function", {}).get("name", "")))
                total += count_tokens(
                    str(tc.get("function", {}).get("arguments", ""))
                )
    total += 3  # 每轮对话的固定 overhead
    return total


def trim_tool_results(
    messages: List[Dict[str, Any]], target_tokens: int
) -> List[Dict[str, Any]]:
    """当消息历史超过 token 预算时，裁剪旧的 tool 结果。

    保留 system 消息和最近的对话，对旧的 tool 结果做摘要。
    """
    current_tokens = estimate_messages_tokens(messages)
    if current_tokens <= target_tokens:
        return messages

    # 从旧到新遍历，找到 tool 消息并裁剪其 content
    # 保留最新的 tool 结果，裁剪更早的
    tool_indices = [
        i for i, m in enumerate(messages)
        if m.get("role") == "tool"
    ]

    # 从最早的 tool 消息开始裁剪
    for idx in tool_indices:
        if current_tokens <= target_tokens:
            break
        msg = messages[idx]
        content = msg.get("content", "")
        if not isinstance(content, str) or len(content) < 200:
            continue

        # 保留前 200 字符作为摘要
        old_tokens = count_tokens(content)
        new_content = content[:200] + "\n...(历史工具结果已裁剪以节省上下文)"
        new_tokens = count_tokens(new_content)

        msg["content"] = new_content
        current_tokens -= (old_tokens - new_tokens)

    return messages

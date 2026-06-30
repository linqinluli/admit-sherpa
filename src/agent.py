"""Agent 核心循环 — OpenAI function calling 主逻辑。"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional

from openai import OpenAI

from src.config import (
    MAX_CONSECUTIVE_ERRORS,
    MAX_ITERATIONS,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from src.prompts import SYSTEM_PROMPT
from src.sources import SourceRegistry
from src.tools.base import Tool, ToolRegistry


class Agent:
    """留学申请 Agent — 基于 OpenAI function calling。"""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.registry = SourceRegistry()
        self.tool_registry = ToolRegistry()
        self._init_tools()
        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    def _init_tools(self) -> None:
        """注册所有可用工具。"""
        from src.tools.program_db import ProgramDBTool
        from src.tools.web_fetch import WebFetchTool
        from src.tools.web_search import WebSearchTool

        self.tool_registry.register(ProgramDBTool())
        self.tool_registry.register(WebSearchTool())
        self.tool_registry.register(WebFetchTool())

    def reset(self) -> None:
        """重置对话上下文和来源。"""
        self.registry.clear()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def chat(
        self,
        user_input: str,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    ) -> str:
        """处理用户输入，返回 Agent 回复。

        Args:
            user_input: 用户输入文本
            on_tool_call: 工具调用回调，参数为 (工具名, 工具参数)
        """
        self.messages.append({"role": "user", "content": user_input})

        tools_schema = self.tool_registry.to_openai_schemas()
        consecutive_errors = 0

        for iteration in range(MAX_ITERATIONS):
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=self.messages,
                tools=tools_schema,
                tool_choice="auto",
            )

            msg = response.choices[0].message
            self.messages.append(msg.model_dump())

            # 如果没有工具调用，处理最终回答
            if not msg.tool_calls:
                return self._post_process(msg.content or "")

            # 执行工具调用
            tool_results = self._execute_tool_calls(
                msg.tool_calls, on_tool_call
            )

            # 检查是否有工具执行成功
            errors = sum(1 for r in tool_results if r.get("error"))
            if errors == len(tool_results):
                consecutive_errors += 1
                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    return (
                        "抱歉，连续多次工具调用失败，无法获取可靠信息。"
                        "请稍后重试或尝试重新表述问题。"
                    )
            else:
                consecutive_errors = 0

            # 将工具结果添加到消息历史
            for result in tool_results:
                self.messages.append(result)

        return (
            "已达到最大工具调用轮次限制。以下是基于已有信息的回答：\n\n"
            + self._force_final_response()
        )

    def _execute_tool_calls(
        self,
        tool_calls: List[Any],
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], None]],
    ) -> List[Dict[str, Any]]:
        """并行执行工具调用，返回工具结果消息列表。"""
        results: List[Dict[str, Any]] = [None] * len(tool_calls)  # type: ignore

        def _exec_single(idx: int, tool_call: Any) -> tuple:
            tool_name = tool_call.function.name
            try:
                args = json.loads(tool_call.function.arguments)
            except (json.JSONDecodeError, TypeError):
                args = {}

            if on_tool_call:
                on_tool_call(tool_name, args)

            tool = self.tool_registry.get(tool_name)
            if tool is None:
                content = f"错误：未知工具 '{tool_name}'"
                return idx, tool_call.id, content, True
            try:
                content = tool.run(self.registry, **args)
                return idx, tool_call.id, content, False
            except Exception as e:
                content = f"工具执行出错: {type(e).__name__}: {e}"
                return idx, tool_call.id, content, True

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(_exec_single, i, tc): i
                for i, tc in enumerate(tool_calls)
            }
            for future in as_completed(futures):
                idx, call_id, content, is_error = future.result()
                results[idx] = {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": content,
                    "error": is_error,
                }

        return results  # type: ignore

    def _post_process(self, content: str) -> str:
        """后处理：校验来源 ID，附加参考来源列表。"""
        cited_ids = self.registry.extract_cited_ids(content)
        valid_ids = self.registry.cited_valid(cited_ids)

        # 剔除无效来源标记（防幻觉）
        if len(cited_ids) != len(valid_ids):
            invalid = set(cited_ids) - set(valid_ids)
            for bad_id in invalid:
                content = content.replace(f"[^{bad_id}]", "")

        # 附加参考来源
        if valid_ids:
            refs = self.registry.render_references(valid_ids)
            if refs:
                content = content.rstrip() + "\n\n" + refs

        return content

    def _force_final_response(self) -> str:
        """达到最大轮次后强制生成最终回答。"""
        self.messages.append(
            {
                "role": "user",
                "content": "请基于已获取的信息给出最终回答。不要再调用工具。",
            }
        )
        response = self.client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=self.messages,
        )
        content = response.choices[0].message.content or ""
        return self._post_process(content)

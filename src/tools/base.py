"""Tool 基类与注册表 — 所有工具的统一协议。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from src.sources import SourceRegistry


class Tool(ABC):
    """工具基类。每个工具子类需实现 name/description/parameters/run。"""

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称，对应 OpenAI function name。"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述，供 LLM 理解何时调用。"""
        ...

    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]:
        """JSON Schema 格式的参数定义。"""
        ...

    @abstractmethod
    def run(self, registry: SourceRegistry, **kwargs: Any) -> str:
        """执行工具逻辑，返回结果字符串（含 [src:ID] 占位符）。

        Args:
            registry: 来源注册表，工具内部需调用 registry.register() 注册来源
            **kwargs: 工具参数
        """
        ...

    def to_openai_schema(self) -> Dict[str, Any]:
        """转换为 OpenAI tools 数组元素格式。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """工具注册表 — 管理所有可用工具。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def all(self) -> List[Tool]:
        return list(self._tools.values())

    def to_openai_schemas(self) -> List[Dict[str, Any]]:
        """转换为 OpenAI API 的 tools 参数。"""
        return [tool.to_openai_schema() for tool in self._tools.values()]

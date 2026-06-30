"""SourceRegistry — 来源注册、校验与渲染。

核心可靠性机制：所有工具返回的 URL 信息必须先注册获取 ID，
LLM 引用来源时使用 [^ID] 标注，回答后自动校验防幻觉并渲染来源列表。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

# 可靠性等级映射
RELIABILITY_MAP: Dict[str, int] = {
    "edu": 1,        # 大学官网 — 权威
    "ranking": 2,    # 排名网站 — 参考
    "local_db": 3,   # 本地数据库 — 待复核
    "forum": 4,      # 论坛 — 仅线索
}

# 可靠性显示名称
RELIABILITY_LABEL: Dict[int, str] = {
    1: "官方来源",
    2: "排名来源",
    3: "本地数据库(待复核)",
    4: "论坛/社区",
}


@dataclass
class Source:
    """单条参考来源。"""

    id: int
    title: str
    url: str
    snippet: str = ""
    source_type: str = "edu"      # edu / ranking / local_db / forum
    reliability: int = 1
    accessed_at: str = ""

    def __post_init__(self) -> None:
        if not self.accessed_at:
            self.accessed_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if not self.reliability:
            self.reliability = RELIABILITY_MAP.get(self.source_type, 4)


class SourceRegistry:
    """管理一次对话回合中的所有参考来源。"""

    def __init__(self) -> None:
        self._sources: Dict[int, Source] = {}
        self._url_to_id: Dict[str, int] = {}
        self._next_id: int = 1

    def register(
        self,
        title: str,
        url: str,
        snippet: str = "",
        source_type: str = "edu",
    ) -> int:
        """注册一条来源，返回整数 ID。

        如果同一 URL 已注册过，返回已有 ID 而不重复添加。
        """
        if url in self._url_to_id:
            return self._url_to_id[url]

        src_id = self._next_id
        self._next_id += 1
        source = Source(
            id=src_id,
            title=title,
            url=url,
            snippet=snippet,
            source_type=source_type,
        )
        self._sources[src_id] = source
        self._url_to_id[url] = src_id
        return src_id

    def get(self, src_id: int) -> Optional[Source]:
        """根据 ID 获取来源。"""
        return self._sources.get(src_id)

    def all_sources(self) -> List[Source]:
        """返回所有已注册来源。"""
        return list(self._sources.values())

    def cited_valid(self, cited_ids: List[int]) -> List[int]:
        """过滤出真实存在的来源 ID，剔除幻觉 ID。"""
        return [i for i in cited_ids if i in self._sources]

    def extract_cited_ids(self, text: str) -> List[int]:
        """从 LLM 回答中提取 [^ID] 标注的来源 ID。"""
        pattern = r"\[\^(\d+)\]"
        matches = re.findall(pattern, text)
        ids: List[int] = []
        seen: set = set()
        for m in matches:
            try:
                sid = int(m)
                if sid not in seen:
                    ids.append(sid)
                    seen.add(sid)
            except ValueError:
                continue
        return ids

    def render_references(self, cited_ids: List[int]) -> str:
        """渲染参考来源列表，按可靠性等级排序。"""
        valid_ids = self.cited_valid(cited_ids)
        if not valid_ids:
            return ""

        sources = [self._sources[i] for i in valid_ids if i in self._sources]
        # 按可靠性排序（1 最优先）
        sources.sort(key=lambda s: (s.reliability, s.id))

        lines: List[str] = ["## 参考来源", ""]
        for s in sources:
            label = RELIABILITY_LABEL.get(s.reliability, "其他")
            lines.append(
                f"[^{s.id}] {s.title} — {s.url}  \n"
                f"  类型: {label} | 访问日期: {s.accessed_at}"
            )
        return "\n".join(lines)

    def clear(self) -> None:
        """清空所有来源（用于 /reset 指令）。"""
        self._sources.clear()
        self._url_to_id.clear()
        self._next_id = 1

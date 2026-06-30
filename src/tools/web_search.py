"""网络搜索工具 — 使用 DuckDuckGo 搜索，带来源分级与缓存。"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from src.config import SEARCH_CACHE_TTL, WEB_SEARCH_MAX_RESULTS
from src.sources import SourceRegistry
from src.tools.base import Tool

# 域名 → 来源类型映射
EDU_DOMAINS = {".edu"}
RANKING_DOMAINS = {
    "usnews.com", "topuniversities.com", "timeshighereducation.com",
    "qs.com", "shanghairanking.com", "csrankings.org",
}
FORUM_DOMAINS = {
    "1point3acres.com", "reddit.com", "xiaohongshu.com",
    "gradcafe.com", "quora.com", "zhihu.com",
}


def classify_domain(url: str) -> str:
    """根据 URL 域名分类来源类型。"""
    try:
        domain = urlparse(url).netloc.lower()
    except Exception:
        return "other"

    # 去掉 www. 前缀
    if domain.startswith("www."):
        domain = domain[4:]

    # .edu 域名
    if domain.endswith(".edu") or ".edu/" in domain:
        return "edu"

    # 排名网站
    base_domain = ".".join(domain.split(".")[-2:]) if "." in domain else domain
    if base_domain in RANKING_DOMAINS or any(d in domain for d in RANKING_DOMAINS):
        return "ranking"

    # 论坛
    if any(d in domain for d in FORUM_DOMAINS):
        return "forum"

    return "other"


def _filter_by_source_type(
    results: List[Dict[str, str]], source_type: str
) -> List[Dict[str, str]]:
    """按来源类型过滤搜索结果。"""
    if source_type == "all":
        return results

    filtered: List[Dict[str, str]] = []
    for r in results:
        r_type = classify_domain(r.get("url", ""))
        if r_type == source_type:
            filtered.append(r)
    return filtered


class WebSearchTool(Tool):
    """网络搜索工具。"""

    def __init__(self) -> None:
        # 进程内缓存: (query, source_type) → (results, timestamp)
        self._cache: Dict[Tuple[str, str], Tuple[List[Dict[str, str]], float]] = {}

    @property
    def name(self) -> str:
        return "search_web"

    @property
    def description(self) -> str:
        return (
            "搜索互联网获取最新信息。可用于查询项目录取要求、申请截止日期、"
            "排名信息、申请经验等。支持按来源类型过滤："
            "edu(大学官网)、ranking(排名网站)、forum(论坛/社区)、all(全部)。"
            "返回结果包含标题、URL、摘要，以及来源可靠性标注。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索查询词，建议用英文以获得更多结果",
                },
                "source_type": {
                    "type": "string",
                    "enum": ["edu", "ranking", "forum", "all"],
                    "description": "来源类型过滤。edu=大学官网(权威)，ranking=排名网站(参考)，forum=论坛(线索)，all=全部(默认)",
                    "default": "all",
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数，默认8",
                    "default": 8,
                },
            },
            "required": ["query"],
        }

    def run(self, registry: SourceRegistry, **kwargs: Any) -> str:
        query: str = kwargs.get("query", "").strip()
        source_type: str = kwargs.get("source_type", "all")
        max_results: int = kwargs.get("max_results", WEB_SEARCH_MAX_RESULTS)

        if not query:
            return "搜索词不能为空。"

        # 检查缓存
        cache_key = (query, source_type)
        cached = self._cache.get(cache_key)
        if cached:
            results, ts = cached
            if time.time() - ts < SEARCH_CACHE_TTL:
                return self._format_results(results, registry, from_cache=True)

        # 执行搜索（带重试）
        results = self._search_with_retry(query, max_results)
        if not results:
            return f"未找到与 '{query}' 相关的搜索结果。请尝试更换关键词。"

        # 按来源类型过滤
        if source_type != "all":
            filtered = _filter_by_source_type(results, source_type)
            if not filtered:
                type_label = {
                    "edu": "大学官网(.edu)",
                    "ranking": "排名网站",
                    "forum": "论坛",
                }.get(source_type, source_type)
                return (
                    f"搜索到 {len(results)} 条结果，但没有来自{type_label}的来源。"
                    "建议尝试 source_type='all' 或更换关键词。"
                )
            results = filtered

        # 写入缓存
        self._cache[cache_key] = (results, time.time())

        return self._format_results(results, registry)

    def _search_with_retry(
        self, query: str, max_results: int, max_retries: int = 2
    ) -> List[Dict[str, str]]:
        """执行搜索，带重试退避。"""
        for attempt in range(max_retries + 1):
            try:
                return self._do_search(query, max_results)
            except Exception:
                if attempt < max_retries:
                    time.sleep(1.0 * (attempt + 1))  # 退避: 1s, 2s
                continue
        return []

    def _do_search(
        self, query: str, max_results: int
    ) -> List[Dict[str, str]]:
        """实际执行 DuckDuckGo 搜索。"""
        from ddgs import DDGS

        results: List[Dict[str, str]] = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(
                    {
                        "title": r.get("title", ""),
                        "url": r.get("href", r.get("url", "")),
                        "snippet": r.get("body", r.get("snippet", "")),
                    }
                )
        return results

    def _format_results(
        self,
        results: List[Dict[str, str]],
        registry: SourceRegistry,
        from_cache: bool = False,
    ) -> str:
        """格式化搜索结果，注册来源。"""
        cache_tag = " (缓存结果)" if from_cache else ""
        lines: List[str] = [f"搜索完成，共 {len(results)} 条结果{cache_tag}：", ""]

        for i, r in enumerate(results, 1):
            url = r.get("url", "")
            title = r.get("title", "")
            snippet = r.get("snippet", "")
            source_type = classify_domain(url)

            # 注册来源获取 ID
            src_id = registry.register(
                title=title, url=url, snippet=snippet, source_type=source_type
            )

            type_label = {
                "edu": "官网",
                "ranking": "排名",
                "forum": "论坛",
                "other": "其他",
            }.get(source_type, "其他")

            lines.append(f"{i}. [{type_label}] {title}")
            lines.append(f"   URL: [src:{src_id}]")
            lines.append(f"   摘要: {snippet[:200]}")
            lines.append("")

        return "\n".join(lines)

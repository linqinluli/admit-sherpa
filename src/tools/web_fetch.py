"""网页内容提取工具 — trafilatura 抽正文 + focus_query 精炼 + token 截断。"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
import trafilatura

from src.config import FETCH_CACHE_TTL, WEB_FETCH_MAX_TOKENS
from src.sources import SourceRegistry
from src.token_budget import count_tokens, truncate_to_tokens
from src.tools.base import Tool
from src.tools.web_search import classify_domain

# 进程内缓存: url → (text, timestamp)
_FETCH_CACHE: Dict[str, Tuple[str, float]] = {}


class WebFetchTool(Tool):
    """网页内容提取工具。"""

    @property
    def name(self) -> str:
        return "fetch_webpage"

    @property
    def description(self) -> str:
        return (
            "提取指定网页的主要内容。适用于从大学官网、排名网站等获取详细的项目信息、"
            "录取要求等。返回的正文已做精炼和截断处理。"
            "建议先用 search_web 找到相关 URL，再用此工具获取详细内容。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要提取内容的网页 URL",
                },
                "focus_query": {
                    "type": "string",
                    "description": "关注的内容关键词，用于从长文中提取相关段落。如 'TOEFL requirement deadline'",
                    "default": "",
                },
                "max_tokens": {
                    "type": "integer",
                    "description": "返回内容的最大 token 数，默认 4000",
                    "default": WEB_FETCH_MAX_TOKENS,
                },
            },
            "required": ["url"],
        }

    def run(self, registry: SourceRegistry, **kwargs: Any) -> str:
        url: str = kwargs.get("url", "").strip()
        focus_query: str = kwargs.get("focus_query", "").strip()
        max_tokens: int = kwargs.get("max_tokens", WEB_FETCH_MAX_TOKENS)

        if not url:
            return "URL 不能为空。"

        if not url.startswith(("http://", "https://")):
            return f"无效的 URL: {url}（需以 http:// 或 https:// 开头）"

        # 检查缓存
        cached = _FETCH_CACHE.get(url)
        if cached:
            text, ts = cached
            if time.time() - ts < FETCH_CACHE_TTL:
                return self._format_result(
                    url, text, registry, focus_query, max_tokens, from_cache=True
                )

        # 抓取网页
        html_content = self._fetch_html(url)
        if not html_content:
            return (
                f"无法获取网页内容: {url}\n"
                "可能原因：网站不可访问、需要 JavaScript 渲染、或有反爬限制。"
                "建议改用 search_web 搜索相关信息。"
            )

        # 提取正文
        text = trafilatura.extract(
            html_content,
            include_comments=False,
            include_tables=True,
            favor_precision=True,
        )

        if not text:
            # 尝试降级：提取原始文本
            text = trafilatura.extract(html_content, include_comments=False)
        if not text:
            return (
                f"网页内容提取失败: {url}\n"
                "该页面可能需要 JavaScript 渲染或为纯图片页面。"
                "建议改用 search_web 搜索相关信息。"
            )

        # 写入缓存
        _FETCH_CACHE[url] = (text, time.time())

        return self._format_result(
            url, text, registry, focus_query, max_tokens
        )

    def _fetch_html(self, url: str) -> Optional[str]:
        """使用 httpx 获取网页 HTML。"""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        }
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.get(url, headers=headers)
                resp.raise_for_status()
                # 尝试从 headers 推断编码，否则让 trafilatura 处理
                return resp.text
        except Exception:
            return None

    def _format_result(
        self,
        url: str,
        text: str,
        registry: SourceRegistry,
        focus_query: str,
        max_tokens: int,
        from_cache: bool = False,
    ) -> str:
        """格式化提取结果，注册来源，做精炼和截断。"""
        source_type = classify_domain(url)
        title = self._extract_title_from_url(url)

        # 注册来源
        src_id = registry.register(
            title=title, url=url, snippet=text[:200], source_type=source_type
        )

        # 按 focus_query 精炼
        if focus_query:
            text = self._extract_relevant(text, focus_query, max_tokens)
        else:
            text = truncate_to_tokens(text, max_tokens)

        cache_tag = " (缓存)" if from_cache else ""
        type_label = {
            "edu": "官方来源",
            "ranking": "排名来源",
            "forum": "论坛",
            "other": "其他",
        }.get(source_type, "其他")

        lines: List[str] = [
            f"网页内容提取完成{cache_tag} — [{type_label}]",
            f"标题: {title}",
            f"来源: [src:{src_id}]",
            "",
            "正文内容:",
            text,
        ]
        return "\n".join(lines)

    def _extract_relevant(
        self, text: str, focus_query: str, max_tokens: int
    ) -> str:
        """从长文中提取与 focus_query 相关的段落，截断到 token 预算。"""
        # 按句子/段落切分
        paragraphs = text.split("\n\n")
        focus_words = set(focus_query.lower().split())

        scored: List[Tuple[int, str]] = []
        for para in paragraphs:
            para = para.strip()
            if not para or len(para) < 10:
                continue
            para_lower = para.lower()
            score = sum(1 for w in focus_words if w in para_lower)
            scored.append((score, para))

        # 按相关度排序，取前 N 段直到达到 token 预算
        scored.sort(key=lambda x: x[0], reverse=True)

        result_parts: List[str] = []
        used_tokens = 0
        for score, para in scored:
            if used_tokens >= max_tokens:
                break
            para_tokens = count_tokens(para)
            if used_tokens + para_tokens > max_tokens:
                remaining = max_tokens - used_tokens
                if remaining > 100:
                    result_parts.append(
                        truncate_to_tokens(para, remaining)
                    )
                break
            result_parts.append(para)
            used_tokens += para_tokens

        # 如果没有匹配到相关段落，返回截断的全文
        if not result_parts:
            return truncate_to_tokens(text, max_tokens)

        return "\n\n".join(result_parts)

    def _extract_title_from_url(self, url: str) -> str:
        """从 URL 提取一个简短标题。"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.replace("www.", "")
            path = parsed.path.strip("/").split("/")[0] if parsed.path.strip("/") else ""
            return f"{domain}/{path}" if path else domain
        except Exception:
            return url

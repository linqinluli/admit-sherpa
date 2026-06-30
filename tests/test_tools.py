"""admit-sherpa 工具测试。"""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.sources import SourceRegistry, RELIABILITY_MAP


# ── SourceRegistry 测试 ──────────────────────────────────────────


class TestSourceRegistry:
    def setup_method(self):
        self.registry = SourceRegistry()

    def test_register_returns_id(self):
        sid = self.registry.register("Test", "https://example.edu", "snippet", "edu")
        assert isinstance(sid, int)
        assert sid == 1

    def test_register_same_url_returns_same_id(self):
        sid1 = self.registry.register("A", "https://example.edu", "s1", "edu")
        sid2 = self.registry.register("B", "https://example.edu", "s2", "edu")
        assert sid1 == sid2

    def test_get_returns_source(self):
        sid = self.registry.register("Test", "https://example.edu", "snippet", "edu")
        src = self.registry.get(sid)
        assert src is not None
        assert src.title == "Test"
        assert src.url == "https://example.edu"
        assert src.source_type == "edu"
        assert src.reliability == RELIABILITY_MAP["edu"]

    def test_get_nonexistent_returns_none(self):
        assert self.registry.get(999) is None

    def test_cited_valid_filters_hallucinated_ids(self):
        sid = self.registry.register("Test", "https://example.edu", "", "edu")
        valid = self.registry.cited_valid([sid, 999])
        assert valid == [sid]

    def test_extract_cited_ids(self):
        text = "Some claim [^1] and another [^2] and again [^1]"
        ids = self.registry.extract_cited_ids(text)
        assert ids == [1, 2]

    def test_extract_cited_ids_empty(self):
        assert self.registry.extract_cited_ids("no citations here") == []

    def test_render_references(self):
        self.registry.register("Edu Source", "https://example.edu", "s1", "edu")
        self.registry.register("Forum Source", "https://reddit.com", "s2", "forum")
        refs = self.registry.render_references([1, 2])
        assert "## 参考来源" in refs
        assert "https://example.edu" in refs
        assert "https://reddit.com" in refs
        # edu (reliability=1) 应排在 forum (reliability=4) 前面
        assert refs.index("https://example.edu") < refs.index("https://reddit.com")

    def test_render_references_empty(self):
        assert self.registry.render_references([1, 2]) == ""

    def test_clear(self):
        self.registry.register("A", "https://a.edu", "", "edu")
        self.registry.clear()
        assert self.registry.all_sources() == []
        assert self.registry.get(1) is None


# ── classify_domain 测试 ─────────────────────────────────────────


class TestClassifyDomain:
    def test_edu_domain(self):
        from src.tools.web_search import classify_domain
        assert classify_domain("https://cs.cmu.edu/academics") == "edu"
        assert classify_domain("https://www.stanford.edu/") == "edu"

    def test_ranking_domain(self):
        from src.tools.web_search import classify_domain
        assert classify_domain("https://www.usnews.com/rankings") == "ranking"
        assert classify_domain("https://www.topuniversities.com/qs") == "ranking"

    def test_forum_domain(self):
        from src.tools.web_search import classify_domain
        assert classify_domain("https://www.1point3acres.com/") == "forum"
        assert classify_domain("https://www.reddit.com/r/cs") == "forum"

    def test_other_domain(self):
        from src.tools.web_search import classify_domain
        assert classify_domain("https://example.com/") == "other"


# ── ProgramDBTool 测试 ──────────────────────────────────────────


class TestProgramDBTool:
    def test_search_by_university(self):
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        result = tool.run(registry, university="Carnegie")
        assert "Carnegie Mellon" in result
        assert "[src:" in result  # 应包含来源标记

    def test_search_by_program_name(self):
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        result = tool.run(registry, program_name="Data Science")
        assert "Data Science" in result

    def test_search_no_results(self):
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        result = tool.run(registry, university="Nonexistent University")
        assert "未找到" in result

    def test_search_with_toefl_filter(self):
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        result = tool.run(registry, min_toefl=85)
        # 应该返回 toefl_min <= 85 的项目
        assert "找到" in result

    def test_tool_schema(self):
        from src.tools.program_db import ProgramDBTool
        tool = ProgramDBTool()
        schema = tool.to_openai_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "search_programs"
        assert "properties" in schema["function"]["parameters"]


# ── Token Budget 测试 ───────────────────────────────────────────


class TestTokenBudget:
    def test_count_tokens_nonempty(self):
        from src.token_budget import count_tokens
        tokens = count_tokens("Hello, world!")
        assert tokens > 0

    def test_count_tokens_empty(self):
        from src.token_budget import count_tokens
        assert count_tokens("") == 0

    def test_truncate_to_tokens(self):
        from src.token_budget import truncate_to_tokens
        long_text = "word " * 1000
        truncated = truncate_to_tokens(long_text, 10)
        from src.token_budget import count_tokens
        assert count_tokens(truncated) <= 10

    def test_truncate_short_text_unchanged(self):
        from src.token_budget import truncate_to_tokens
        short = "Hello"
        assert truncate_to_tokens(short, 100) == short


# ── Tool Registry 测试 ──────────────────────────────────────────


class TestToolRegistry:
    def test_register_and_get(self):
        from src.tools.base import ToolRegistry
        from src.tools.program_db import ProgramDBTool
        reg = ToolRegistry()
        tool = ProgramDBTool()
        reg.register(tool)
        assert reg.get("search_programs") is tool
        assert reg.get("nonexistent") is None

    def test_to_openai_schemas(self):
        from src.tools.base import ToolRegistry
        from src.tools.program_db import ProgramDBTool
        from src.tools.web_search import WebSearchTool
        reg = ToolRegistry()
        reg.register(ProgramDBTool())
        reg.register(WebSearchTool())
        schemas = reg.to_openai_schemas()
        assert len(schemas) == 2
        names = [s["function"]["name"] for s in schemas]
        assert "search_programs" in names
        assert "search_web" in names


# ── 集成测试: SourceRegistry + ProgramDB ────────────────────────


class TestIntegration:
    def test_program_db_registers_sources(self):
        """搜索项目库后，registry 中应有对应的来源记录。"""
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        tool.run(registry, university="Stanford")
        sources = registry.all_sources()
        assert len(sources) > 0
        assert any("stanford" in s.url.lower() for s in sources)

    def test_full_source_workflow(self):
        """完整来源工作流：搜索 → 提取 ID → 校验 → 渲染。"""
        from src.tools.program_db import ProgramDBTool
        registry = SourceRegistry()
        tool = ProgramDBTool()
        result = tool.run(registry, university="Columbia")

        # 工具输出中包含 [src:ID] 标记
        import re
        src_ids = re.findall(r'\[src:(\d+)\]', result)
        assert len(src_ids) > 0

        # 模拟 LLM 回答中用 [^ID] 引用来源
        cited_ids = [int(i) for i in src_ids]
        valid = registry.cited_valid(cited_ids)
        assert valid == cited_ids  # 全部应有效

        refs = registry.render_references(valid)
        assert "## 参考来源" in refs

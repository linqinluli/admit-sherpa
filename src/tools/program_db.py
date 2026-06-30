"""本地项目数据库工具 — SQLite + FTS5 模糊搜索。"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.config import DB_PATH, SEED_SQL_PATH, STALE_MONTHS_THRESHOLD
from src.sources import SourceRegistry
from src.tools.base import Tool

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university TEXT NOT NULL,
    program_name TEXT NOT NULL,
    degree TEXT NOT NULL,
    department TEXT,
    deadline TEXT,
    deadline_year INTEGER,
    toefl_min INTEGER,
    ielts_min REAL,
    gre_required TEXT,
    gre_notes TEXT,
    tuition TEXT,
    program_url TEXT,
    source_url TEXT,
    last_verified TEXT,
    notes TEXT
);
"""

CREATE_FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS programs_fts
USING fts5(
    university,
    program_name,
    department,
    notes,
    content='programs',
    content_rowid='id'
);
"""

CREATE_FTS_TRIGGERS_SQL = """
CREATE TRIGGER IF NOT EXISTS programs_ai AFTER INSERT ON programs BEGIN
    INSERT INTO programs_fts(rowid, university, program_name, department, notes)
    VALUES (new.id, new.university, new.program_name, new.department, new.notes);
END;
CREATE TRIGGER IF NOT EXISTS programs_ad AFTER DELETE ON programs BEGIN
    INSERT INTO programs_fts(programs_fts, rowid, university, program_name, department, notes)
    VALUES('delete', old.id, old.university, old.program_name, old.department, old.notes);
END;
CREATE TRIGGER IF NOT EXISTS programs_au AFTER UPDATE ON programs BEGIN
    INSERT INTO programs_fts(programs_fts, rowid, university, program_name, department, notes)
    VALUES('delete', old.id, old.university, old.program_name, old.department, old.notes);
    INSERT INTO programs_fts(rowid, university, program_name, department, notes)
    VALUES (new.id, new.university, new.program_name, new.department, new.notes);
END;
"""


def _get_connection() -> sqlite3.Connection:
    """获取 SQLite 连接。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """初始化数据库：建表 + FTS5 + 触发器 + 预填充数据。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = _get_connection()
    try:
        conn.execute(CREATE_TABLE_SQL)
        conn.execute(CREATE_FTS_SQL)
        conn.executescript(CREATE_FTS_TRIGGERS_SQL)

        # 检查是否已有数据
        count = conn.execute("SELECT COUNT(*) FROM programs").fetchone()[0]
        if count == 0 and SEED_SQL_PATH.exists():
            conn.executescript(SEED_SQL_PATH.read_text(encoding="utf-8"))
            conn.commit()
    finally:
        conn.close()


def _is_stale(last_verified: Optional[str]) -> bool:
    """检查 last_verified 是否过期（超过阈值月数）。"""
    if not last_verified:
        return True
    try:
        verified_date = datetime.strptime(last_verified, "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )
    except (ValueError, TypeError):
        return True
    now = datetime.now(timezone.utc)
    months_diff = (now - verified_date).days / 30
    return months_diff > STALE_MONTHS_THRESHOLD


def _format_program(row: sqlite3.Row, registry: SourceRegistry) -> Dict[str, Any]:
    """将数据库行格式化为输出字典，并注册来源。"""
    program_url = row["program_url"] or ""
    src_id = None
    if program_url:
        src_id = registry.register(
            title=f"{row['university']} - {row['program_name']}",
            url=program_url,
            snippet=row["notes"] or "",
            source_type="local_db",
        )

    return {
        "university": row["university"],
        "program_name": row["program_name"],
        "degree": row["degree"],
        "department": row["department"],
        "deadline": row["deadline"],
        "deadline_year": row["deadline_year"],
        "toefl_min": row["toefl_min"],
        "ielts_min": row["ielts_min"],
        "gre_required": row["gre_required"],
        "gre_notes": row["gre_notes"],
        "tuition": row["tuition"],
        "program_url": f"[src:{src_id}]" if src_id else "",
        "last_verified": row["last_verified"],
        "stale": _is_stale(row["last_verified"]),
        "notes": row["notes"],
    }


class ProgramDBTool(Tool):
    """本地项目数据库查询工具。"""

    @property
    def name(self) -> str:
        return "search_programs"

    @property
    def description(self) -> str:
        return (
            "搜索本地项目数据库中的研究生项目信息。"
            "包含大学名称、项目名称、学位类型、申请截止日期、"
            "TOEFL/IELTS最低分、GRE要求、学费、项目官网链接等。"
            "当 stale=true 时，表示信息可能已过期，需联网核实。"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "university": {
                    "type": "string",
                    "description": "大学名称（模糊匹配），如 'Carnegie Mellon'",
                },
                "program_name": {
                    "type": "string",
                    "description": "项目名称关键词，如 'Computer Science', 'Data Science'",
                },
                "degree": {
                    "type": "string",
                    "description": "学位类型，如 'MS', 'MEng', 'MCS'",
                },
                "min_toefl": {
                    "type": "integer",
                    "description": "用户 TOEFL 成绩，筛选 toefl_min <= 该值的项目",
                },
            },
            "required": [],
        }

    def run(self, registry: SourceRegistry, **kwargs: Any) -> str:
        university: str = kwargs.get("university", "")
        program_name: str = kwargs.get("program_name", "")
        degree: str = kwargs.get("degree", "")
        min_toefl: Optional[int] = kwargs.get("min_toefl")

        init_db()
        conn = _get_connection()
        try:
            # 构建 FTS 搜索条件
            fts_terms: List[str] = []
            if university:
                fts_terms.append(university)
            if program_name:
                fts_terms.append(program_name)

            if fts_terms:
                # 使用 FTS5 模糊搜索
                fts_query = " AND ".join(f'"{t}"' for t in fts_terms)
                sql = (
                    "SELECT p.* FROM programs p "
                    "JOIN programs_fts f ON p.id = f.rowid "
                    f"WHERE programs_fts MATCH ? "
                )
                params: List[Any] = [fts_query]
            else:
                sql = "SELECT p.* FROM programs p WHERE 1=1 "
                params = []

            # 精确字段过滤
            if degree:
                sql += " AND p.degree = ?"
                params.append(degree)
            if min_toefl is not None:
                sql += " AND (p.toefl_min IS NULL OR p.toefl_min <= ?)"
                params.append(min_toefl)

            sql += " ORDER BY p.university LIMIT 20"
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()

        if not rows:
            return "未找到匹配的项目。请尝试调整搜索条件。"

        results = [_format_program(row, registry) for row in rows]
        has_stale = any(r["stale"] for r in results)

        lines: List[str] = [f"找到 {len(results)} 个匹配项目：", ""]
        for r in results:
            stale_tag = " [⚠信息可能过期，请联网核实]" if r["stale"] else ""
            lines.append(f"### {r['university']} - {r['program_name']}{stale_tag}")
            lines.append(f"  学位: {r['degree']} | 院系: {r['department']}")
            lines.append(f"  截止日期: {r['deadline']} ({r['deadline_year']}秋)")
            lines.append(
                f"  TOEFL最低: {r['toefl_min']} | IELTS最低: {r['ielts_min']}"
            )
            lines.append(f"  GRE: {r['gre_required']} ({r['gre_notes']})")
            lines.append(f"  学费: {r['tuition']}")
            lines.append(f"  官网: {r['program_url']}")
            lines.append(f"  备注: {r['notes']}")
            lines.append("")

        if has_stale:
            lines.append("⚠ 注意: 部分项目信息标记为过期(stale)，建议使用 search_web 或 fetch_webpage 联网核实最新信息。")

        return "\n".join(lines)

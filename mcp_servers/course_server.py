"""课程助手 MCP Server — 提供 SQLite 数据库查询与 schema 查看工具。"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("course-server")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "courses.db"

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)


def _get_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"数据库不存在：{DB_PATH}。请先运行：python scripts/init_db.py"
        )
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _validate_readonly_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")
    if not cleaned:
        raise ValueError("SQL 不能为空")
    if FORBIDDEN_SQL.search(cleaned):
        raise ValueError("仅允许 SELECT 只读查询，禁止 INSERT/UPDATE/DELETE/DROP 等操作")
    if not cleaned.upper().startswith("SELECT"):
        raise ValueError("仅允许以 SELECT 开头的查询语句")
    return cleaned


@mcp.tool()
def query_database(sql: str, limit: int = 50) -> str:
    """执行只读 SQL 查询课程数据库（SQLite）。仅支持 SELECT 语句。

    可用表：students, courses, enrollments, grades

    Args:
        sql: SELECT 查询语句
        limit: 最大返回行数，默认 50
    """
    safe_sql = _validate_readonly_sql(sql)
    max_rows = max(1, min(limit, 200))

    conn = _get_connection()
    try:
        cursor = conn.execute(safe_sql)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchmany(max_rows + 1)
    finally:
        conn.close()

    truncated = len(rows) > max_rows
    if truncated:
        rows = rows[:max_rows]

    result = {
        "sql": safe_sql,
        "columns": columns,
        "row_count": len(rows),
        "truncated": truncated,
        "rows": [dict(row) for row in rows],
    }
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


@mcp.tool()
def get_database_schema() -> str:
    """获取课程数据库的表结构与字段说明，帮助生成正确的 SQL 查询。"""
    conn = _get_connection()
    try:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()

        schema: dict[str, object] = {"database": str(DB_PATH.name), "tables": {}}
        for (table_name,) in tables:
            columns = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
            schema["tables"][table_name] = [
                {
                    "cid": col["cid"],
                    "name": col["name"],
                    "type": col["type"],
                    "notnull": bool(col["notnull"]),
                    "pk": bool(col["pk"]),
                }
                for col in columns
            ]

        schema["relationships"] = [
            "enrollments.student_id -> students.id",
            "enrollments.course_id -> courses.id",
            "grades.enrollment_id -> enrollments.id",
        ]
        schema["sample_queries"] = [
            "SELECT s.name, c.title, g.score FROM students s JOIN enrollments e ON s.id=e.student_id JOIN courses c ON c.id=e.course_id JOIN grades g ON g.enrollment_id=e.id;",
            "SELECT c.title, AVG(g.score) AS avg_score FROM courses c JOIN enrollments e ON c.id=e.course_id JOIN grades g ON g.enrollment_id=e.id GROUP BY c.id;",
        ]
    finally:
        conn.close()

    return json.dumps(schema, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")

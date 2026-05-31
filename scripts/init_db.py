"""初始化 SQLite 课程数据库并生成示例 PDF。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "courses.db"
PDF_PATH = DATA_DIR / "sample.pdf"


def init_database() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    cursor.executescript(
        """
        CREATE TABLE students (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            student_no TEXT UNIQUE NOT NULL,
            major TEXT NOT NULL
        );

        CREATE TABLE courses (
            id INTEGER PRIMARY KEY,
            code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            credits REAL NOT NULL,
            instructor TEXT NOT NULL
        );

        CREATE TABLE enrollments (
            id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            semester TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (course_id) REFERENCES courses(id)
        );

        CREATE TABLE grades (
            id INTEGER PRIMARY KEY,
            enrollment_id INTEGER NOT NULL,
            score REAL NOT NULL,
            grade_letter TEXT NOT NULL,
            FOREIGN KEY (enrollment_id) REFERENCES enrollments(id)
        );

        INSERT INTO students (id, name, student_no, major) VALUES
            (1, '张三', '2023001001', '软件工程'),
            (2, '李四', '2023001002', '计算机科学'),
            (3, '王五', '2023001003', '软件工程');

        INSERT INTO courses (id, code, title, credits, instructor) VALUES
            (1, 'SE101', '软件产品导论', 3.0, '陈老师'),
            (2, 'SE102', '软件工程', 3.5, '刘老师'),
            (3, 'CS201', '数据结构', 4.0, '赵老师'),
            (4, 'CS301', '数据库系统', 3.0, '周老师');

        INSERT INTO enrollments (id, student_id, course_id, semester) VALUES
            (1, 1, 1, '2024-秋'),
            (2, 1, 2, '2024-秋'),
            (3, 1, 3, '2025-春'),
            (4, 2, 1, '2024-秋'),
            (5, 2, 3, '2025-春'),
            (6, 3, 1, '2024-秋'),
            (7, 3, 4, '2025-春');

        INSERT INTO grades (id, enrollment_id, score, grade_letter) VALUES
            (1, 1, 88.5, 'B+'),
            (2, 2, 92.0, 'A-'),
            (3, 3, 85.0, 'B'),
            (4, 4, 78.0, 'C+'),
            (5, 5, 95.5, 'A'),
            (6, 6, 90.0, 'A-'),
            (7, 7, 87.0, 'B+');
        """
    )

    conn.commit()
    conn.close()
    print(f"[OK] 数据库已创建：{DB_PATH}")


def create_sample_pdf() -> None:
    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    pdf.cell(0, 10, "Software Product Course Notes", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=11)
    pdf.ln(2)

    content = (
        "Chapter 1: Introduction to Software Products\n\n"
        "A software product is delivered as a packaged solution to end users.\n"
        "Key topics include requirements, architecture, and AI agents.\n\n"
        "Experiment 2 - Bring Your Own Agent (BYOA):\n"
        "Students build a single-purpose AI agent with at least two MCP tools.\n"
        "The agent must integrate external context via MCP or function calling.\n\n"
        "Chapter 2: Model Context Protocol (MCP)\n\n"
        "MCP connects LLMs to tools and local resources through a standard protocol.\n"
        "Tools expose callable functions; the orchestration loop decides when to invoke them."
    )
    pdf.multi_cell(pdf.epw, 7, content)

    pdf.output(str(PDF_PATH))
    print(f"[OK] 示例 PDF 已创建：{PDF_PATH}")


if __name__ == "__main__":
    init_database()
    create_sample_pdf()
    print("初始化完成。")

#!/usr/bin/env python3
"""BYOA 三 Agent 统一 CLI 入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Windows 终端默认 GBK，避免打印 emoji/中文时报错
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from agents.course_agent import ask as course_ask
from agents.document_agent import ask as document_ask
from agents.weather_agent import ask as weather_ask

AGENTS = {
    "weather": ("天气出行助手", weather_ask),
    "document": ("文档助手", document_ask),
    "course": ("课程助手", course_ask),
}

DEFAULT_QUESTIONS = {
    "weather": "上海明天适合出门吗？从浦东到虹桥驾车大概多久？",
    "document": "请总结 data/sample.pdf 里关于 MCP 的要点",
    "course": "软件工程专业学生的平均成绩是多少？",
}

EXIT_COMMANDS = {"q", "quit", "exit", "退出"}
BACK_COMMANDS = {"b", "back", "返回", "菜单"}


def print_menu() -> None:
    print("\n" + "=" * 40)
    print("  BYOA MCP Agent 交互模式")
    print("=" * 40)
    for i, (key, (name, _)) in enumerate(AGENTS.items(), start=1):
        print(f"  {i}. {name} ({key})")
    print("  q. 退出")
    print("-" * 40)


def resolve_agent(choice: str) -> str | None:
    """将用户输入解析为 agent key，无效则返回 None。"""
    choice = choice.strip().lower()
    if choice in AGENTS:
        return choice
    if choice.isdigit():
        idx = int(choice) - 1
        keys = list(AGENTS.keys())
        if 0 <= idx < len(keys):
            return keys[idx]
    return None


def run_once(agent_key: str, question: str) -> None:
    name, ask_fn = AGENTS[agent_key]
    print(f"\n=== {name} ===")
    print(f"问题：{question}\n")
    try:
        print(ask_fn(question))
    except KeyboardInterrupt:
        print("\n[已取消]")
    except Exception as exc:
        print(f"[错误] {exc}")


def interactive_loop(initial_agent: str | None = None) -> None:
    current_agent = initial_agent

    while True:
        if current_agent is None:
            print_menu()
            choice = input("请选择助手 [1-3 / weather|document|course / q 退出]: ").strip()
            if choice.lower() in EXIT_COMMANDS or choice.lower() == "q":
                print("再见！")
                break
            resolved = resolve_agent(choice)
            if resolved is None:
                print("无效选择，请重试。")
                continue
            current_agent = resolved

        name, _ = AGENTS[current_agent]
        print(f"\n=== {name} ===")
        print("输入问题后回车；输入 back 返回菜单，quit 退出。")
        print(f"示例：{DEFAULT_QUESTIONS[current_agent]}")

        while True:
            try:
                question = input("\n你> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                return

            if not question:
                continue
            lower = question.lower()
            if lower in EXIT_COMMANDS:
                print("再见！")
                return
            if lower in BACK_COMMANDS:
                current_agent = None
                break

            print(f"\n{name} 思考中...\n")
            try:
                print(AGENTS[current_agent][1](question))
            except KeyboardInterrupt:
                print("\n[已取消，可继续提问]")
            except Exception as exc:
                print(f"[错误] {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="BYOA MCP Agent 演示")
    parser.add_argument(
        "agent",
        nargs="?",
        choices=AGENTS.keys(),
        help="选择 Agent：weather / document / course",
    )
    parser.add_argument("question", nargs="*", help="用户问题（省略则进入交互模式）")
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="强制进入交互模式",
    )
    args = parser.parse_args()

    question = " ".join(args.question).strip() if args.question else ""

    # 无问题参数或显式 -i：进入交互循环
    if args.interactive or not question:
        interactive_loop(initial_agent=args.agent)
        return

    # 单次调用（兼容原有 CLI）
    agent_key = args.agent or "weather"
    run_once(agent_key, question)


if __name__ == "__main__":
    main()

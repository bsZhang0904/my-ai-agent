"""一次性初始化 config.json（若已存在则跳过）。"""

from __future__ import annotations

import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
CONFIG_EXAMPLE_PATH = PROJECT_ROOT / "config.example.json"


def main() -> None:
    if CONFIG_PATH.exists():
        print(f"配置文件已存在：{CONFIG_PATH}")
        print("如需修改 API，直接编辑 config.json 中的 llm.api_key 即可。")
        return

    if not CONFIG_EXAMPLE_PATH.exists():
        raise SystemExit(f"缺少模板文件：{CONFIG_EXAMPLE_PATH}")

    shutil.copy(CONFIG_EXAMPLE_PATH, CONFIG_PATH)
    print(f"已创建：{CONFIG_PATH}")
    print("请打开 config.json，填写 llm.api_key，保存后无需再次配置。")


if __name__ == "__main__":
    main()

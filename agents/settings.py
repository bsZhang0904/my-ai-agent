"""项目配置加载：首次运行自动从 config.example.json 生成 config.json，之后只需改一次。"""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
CONFIG_EXAMPLE_PATH = PROJECT_ROOT / "config.example.json"

try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass


@dataclass(frozen=True)
class LLMSettings:
    api_key: str
    base_url: str
    model: str
    max_turns: int


def _ensure_config_file() -> Path:
    if CONFIG_PATH.exists():
        return CONFIG_PATH

    if not CONFIG_EXAMPLE_PATH.exists():
        raise FileNotFoundError(
            f"缺少配置文件：{CONFIG_PATH}，且未找到模板 {CONFIG_EXAMPLE_PATH}"
        )

    shutil.copy(CONFIG_EXAMPLE_PATH, CONFIG_PATH)
    print(f"[提示] 已自动创建 {CONFIG_PATH.name}，请填写 llm.api_key 后保存。")
    return CONFIG_PATH


def _load_json_config() -> dict:
    path = _ensure_config_file()
    with path.open(encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def get_llm_settings() -> LLMSettings:
    data = _load_json_config()
    llm = data.get("llm", {})
    agent = data.get("agent", {})

    api_key = os.getenv("OPENAI_API_KEY") or llm.get("api_key", "")
    base_url = os.getenv("OPENAI_BASE_URL") or llm.get("base_url", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL") or llm.get("model", "gpt-4o-mini")
    max_turns = int(os.getenv("AGENT_MAX_TURNS") or agent.get("max_turns", 8))

    if not api_key or api_key == "your-api-key-here":
        raise RuntimeError(
            f"请先在 {CONFIG_PATH} 中配置 llm.api_key。\n"
            f"只需配置一次，之后运行 Agent 会自动读取该文件。"
        )

    return LLMSettings(
        api_key=api_key,
        base_url=base_url,
        model=model,
        max_turns=max_turns,
    )

"""天气出行助手 Agent。"""

from agents.orchestration import AgentConfig, run_agent

SYSTEM_PROMPT = """你是「天气出行助手」，专门帮助用户查询天气并规划出行路线。

## 能力
- get_weather(city): 查询城市当前及未来 3 天天气
- search_route(origin, destination, profile): 规划驾车或步行路线

## 工作规则
1. 涉及天气时必须调用 get_weather，不得编造温度、降水等数据。
2. 涉及路线规划时必须调用 search_route。
3. 若用户同时问天气和路线，可依次调用两个工具后综合回答。
4. 根据天气给出简短出行建议（如是否需要带伞、是否适合户外）。
5. 回答使用简体中文，结构清晰。"""

CONFIG = AgentConfig(
    name="weather-travel",
    server_script="mcp_servers/weather_server.py",
    system_prompt=SYSTEM_PROMPT,
)


def ask(question: str) -> str:
    return run_agent(question, CONFIG)


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "北京今天天气怎么样？去天津驾车要多久？"
    print(f"用户：{q}\n")
    print(ask(q))

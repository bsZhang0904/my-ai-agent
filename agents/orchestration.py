"""共享 MCP + LLM 编排循环。"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

from agents.settings import get_llm_settings

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class AgentConfig:
    name: str
    server_script: str
    system_prompt: str
    max_turns: int = 8


def _mcp_tool_to_openai(tool: Any) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.inputSchema,
        },
    }


async def _call_mcp_tool(session: ClientSession, name: str, arguments: dict[str, Any]) -> str:
    result = await session.call_tool(name, arguments=arguments)
    parts: list[str] = []
    for block in result.content:
        if block.type == "text":
            parts.append(block.text)
        else:
            parts.append(str(block))
    return "\n".join(parts) if parts else "(工具无返回内容)"


async def run_agent_async(user_input: str, config: AgentConfig) -> str:
    llm = get_llm_settings()

    client = OpenAI(
        api_key=llm.api_key,
        base_url=llm.base_url,
    )
    model = llm.model
    max_turns = config.max_turns or llm.max_turns

    server_path = PROJECT_ROOT / config.server_script
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_path)],
        cwd=str(PROJECT_ROOT),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            openai_tools = [_mcp_tool_to_openai(t) for t in tools_result.tools]

            messages: list[dict[str, Any]] = [
                {"role": "system", "content": config.system_prompt},
                {"role": "user", "content": user_input},
            ]

            for _ in range(max_turns):
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=openai_tools,
                    tool_choice="auto",
                )
                message = response.choices[0].message

                if message.tool_calls:
                    messages.append(
                        {
                            "role": "assistant",
                            "content": message.content,
                            "tool_calls": [
                                {
                                    "id": tc.id,
                                    "type": "function",
                                    "function": {
                                        "name": tc.function.name,
                                        "arguments": tc.function.arguments,
                                    },
                                }
                                for tc in message.tool_calls
                            ],
                        }
                    )

                    for tool_call in message.tool_calls:
                        fn_name = tool_call.function.name
                        fn_args = json.loads(tool_call.function.arguments or "{}")
                        tool_output = await _call_mcp_tool(session, fn_name, fn_args)
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": tool_output,
                            }
                        )
                    continue

                return message.content or "(模型未返回内容)"

    return "(达到最大编排轮次，请简化问题后重试)"


def run_agent(user_input: str, config: AgentConfig) -> str:
    return asyncio.run(run_agent_async(user_input, config))

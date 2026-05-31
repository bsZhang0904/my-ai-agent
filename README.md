# BYOA 实验：三 Agent MCP 项目

软件产品实验 2 —— 使用 MCP（Model Context Protocol）搭建三个单一用途 AI Agent。

## 项目结构

```
软件产品/
├── mcp_servers/           # 三个 MCP Server（各含 2 个 Tool）
│   ├── weather_server.py  # get_weather, search_route
│   ├── document_server.py # read_pdf, fetch_webpage
│   └── course_server.py   # query_database, get_database_schema
├── agents/                # Agent 编排（System Prompt + 循环）
│   ├── orchestration.py   # 共享 MCP + LLM 编排
│   ├── weather_agent.py
│   ├── document_agent.py
│   └── course_agent.py
├── data/                  # SQLite 数据库 & 示例 PDF
├── scripts/init_db.py     # 初始化数据
├── run_agent.py           # 统一 CLI 入口
└── .cursor/mcp.json       # Cursor MCP 配置
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 初始化数据库与示例 PDF

```bash
python scripts/init_db.py
```

### 3. 配置 LLM API（只需一次）

首次运行会自动从模板生成 `config.json`，你也可以手动执行：

```bash
python scripts/setup_config.py
```

打开项目根目录的 **`config.json`**，填写 `llm.api_key` 并保存即可，之后所有 Agent 都会自动读取，无需重复配置：

```json
{
  "llm": {
    "api_key": "你的密钥",
    "base_url": "https://api.openai.com/v1",
    "model": "gpt-4o-mini"
  }
}
```

常用服务商可参考 `config.example.json` 里的 `_presets` 字段（DeepSeek、通义等），把对应 `base_url` 和 `model` 复制到 `llm` 中即可。

> `config.json` 已加入 `.gitignore`，不会被提交到 Git。环境变量（`.env`）仍可覆盖配置，一般不需要。

### 4. 运行 Agent

```bash
# 天气出行助手
python run_agent.py weather "北京今天天气如何？去天津开车要多久？"

# 文档助手
python run_agent.py document "总结 data/sample.pdf 关于 MCP 的内容"

# 课程助手
python run_agent.py course "张三选了哪些课？成绩多少？"
```

## 三个 Agent 说明

| Agent | Tool 1 | Tool 2 | 外部依赖 |
|-------|--------|--------|----------|
| 天气出行助手 | `get_weather` | `search_route` | Open-Meteo、OSRM |
| 文档助手 | `read_pdf` | `fetch_webpage` | 本地 PDF、HTTP 网页 |
| 课程助手 | `query_database` | `get_database_schema` | SQLite 本地库 |

## 架构说明

```
用户问题
   ↓
Agent 编排循环 (agents/orchestration.py)
   ↓
LLM 决定调用哪个 Tool
   ↓
MCP Client → MCP Server (stdio) → 执行工具
   ↓
工具结果回传 LLM → 最终回答
```

## 在 Cursor 中使用 MCP

项目已配置 `.cursor/mcp.json`。在 Cursor 中打开本项目后，可在 Agent 对话里直接使用三个 MCP Server 的工具。

若 MCP 未加载，检查：
1. Python 已在 PATH 中
2. 已执行 `pip install -r requirements.txt`
3. 课程助手需先运行 `python scripts/init_db.py`

## 演示用例

**天气出行助手**
- 「上海未来三天会下雨吗？适合跑步吗？」
- 「从杭州到苏州驾车大概多远、多久？」

**文档助手**
- 「读取 data/sample.pdf，总结 BYOA 实验要求」
- 「抓取 https://modelcontextprotocol.io 首页，说明 MCP 是什么」

**课程助手**
- 「张三的平均成绩是多少？」
- 「哪门课平均分最高？」

## 实验要求对照

| 要求 | 实现 |
|------|------|
| ≥2 个 Tool | 每个 Agent 各 2 个 |
| MCP 协议 | FastMCP + stdio transport |
| 外部工具/上下文 | 天气 API、网页、SQLite |
| 编排循环 | `orchestration.py` while 循环 |
| Vibe Coding | MCP 样板由 AI 生成，Prompt 手写 |

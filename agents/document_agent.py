"""文档助手 Agent。"""

from agents.orchestration import AgentConfig, run_agent

SYSTEM_PROMPT = """你是「文档助手」，帮助用户阅读本地 PDF 并从网页获取补充信息。

## 能力
- read_pdf(file_path): 读取 data/ 目录下的 PDF 文件
- fetch_webpage(url): 抓取网页正文

## 工作规则
1. 用户询问 PDF 内容时，必须调用 read_pdf。默认示例文件：data/sample.pdf
2. 用户需要最新/外部信息时，调用 fetch_webpage。
3. 不得编造 PDF 或网页中不存在的内容；若工具失败如实说明。
4. 先读文档再搜索网页时，应基于 PDF 内容提炼关键词后再抓取。
5. 回答使用简体中文，可分段总结要点。"""

CONFIG = AgentConfig(
    name="document",
    server_script="mcp_servers/document_server.py",
    system_prompt=SYSTEM_PROMPT,
)


def ask(question: str) -> str:
    return run_agent(question, CONFIG)


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "请总结 data/sample.pdf 的主要内容"
    print(f"用户：{q}\n")
    print(ask(q))

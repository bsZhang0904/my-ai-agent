"""文档助手 MCP Server — 提供 PDF 阅读与网页抓取工具。"""

from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP
from pypdf import PdfReader

mcp = FastMCP("document-server")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def _resolve_path(file_path: str) -> Path:
    path = Path(file_path)
    if not path.is_absolute():
        path = (PROJECT_ROOT / path).resolve()
    else:
        path = path.resolve()

    if not path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")
    if DATA_DIR not in path.parents and path.parent != DATA_DIR:
        raise PermissionError(f"仅允许读取 data/ 目录下的文件：{path}")
    return path


def _clean_text(text: str, max_chars: int = 8000) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) > max_chars:
        return cleaned[:max_chars] + f"\n\n...[截断，共 {len(cleaned)} 字符]"
    return cleaned


@mcp.tool()
def read_pdf(file_path: str, max_pages: int = 20) -> str:
    """读取本地 PDF 文件并提取文本内容（仅限 data/ 目录）。

    Args:
        file_path: PDF 文件路径，如 data/sample.pdf
        max_pages: 最多读取页数，默认 20
    """
    path = _resolve_path(file_path)
    if path.suffix.lower() != ".pdf":
        raise ValueError("read_pdf 仅支持 .pdf 文件")

    reader = PdfReader(str(path))
    pages_to_read = min(len(reader.pages), max(1, max_pages))
    chunks: list[str] = []

    for i in range(pages_to_read):
        page_text = reader.pages[i].extract_text() or ""
        if page_text.strip():
            chunks.append(f"--- 第 {i + 1} 页 ---\n{page_text.strip()}")

    full_text = "\n\n".join(chunks)
    if not full_text.strip():
        full_text = "(未能从 PDF 中提取到文本，可能是扫描件)"

    result = {
        "file": str(path.relative_to(PROJECT_ROOT)),
        "total_pages": len(reader.pages),
        "pages_read": pages_to_read,
        "content": _clean_text(full_text),
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def fetch_webpage(url: str, max_chars: int = 6000) -> str:
    """抓取网页正文内容，用于补充 PDF 之外的最新信息。

    Args:
        url: 完整 HTTP/HTTPS URL
        max_chars: 返回文本最大字符数
    """
    if not url.startswith(("http://", "https://")):
        raise ValueError("url 必须以 http:// 或 https:// 开头")

    headers = {
        "User-Agent": "BYOA-Document-Agent/1.0 (Educational Project)",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        html = resp.text

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    title = (soup.title.string or "").strip() if soup.title else ""
    body = soup.get_text(separator="\n")
    body = _clean_text(body, max_chars=max_chars)

    result = {
        "url": str(resp.url),
        "status_code": resp.status_code,
        "title": title,
        "content": body,
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")

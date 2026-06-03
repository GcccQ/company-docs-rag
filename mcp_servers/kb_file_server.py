"""只读知识库文件 MCP Server。

通过 stdio JSON-RPC 提供以下工具：
- list_documents: 列出 data/documents 下的知识库文件
- read_text_document: 读取文本类知识库文件
- get_tracker_summary: 查看文件追踪摘要
- project_status: 查看项目基础状态
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = (ROOT_DIR / "data" / "documents").resolve()
TRACKER_FILE = (ROOT_DIR / "db" / "file_tracker.json").resolve()
VECTOR_DB_DIR = (ROOT_DIR / "db" / "chroma").resolve()
MCP_CONFIG_FILE = (ROOT_DIR / "mcp_servers.json").resolve()

SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md", ".markdown", ".csv", ".xlsx", ".xls"}
READABLE_TEXT_EXTS = {".txt", ".md", ".markdown", ".csv"}

TOOLS = [
    {
        "name": "list_documents",
        "description": "列出知识库文档目录中的文件，可按扩展名过滤",
        "inputSchema": {
            "type": "object",
            "properties": {
                "extension": {
                    "type": "string",
                    "description": "可选文件扩展名，例如 .pdf、.md、.txt",
                }
            },
            "required": [],
        },
    },
    {
        "name": "read_text_document",
        "description": "读取知识库目录中的文本类文件内容，仅支持 txt、md、markdown、csv",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "相对项目根目录或 data/documents 的文件路径",
                },
                "max_chars": {
                    "type": "integer",
                    "description": "最大返回字符数，默认 2000，最大 10000",
                },
            },
            "required": ["path"],
        },
    },
    {
        "name": "get_tracker_summary",
        "description": "读取文件追踪记录，返回已入库文件数量和 chunk 总数",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "project_status",
        "description": "返回知识库项目基础运行状态",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def send(message: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def ok(request_id: Any, result: Dict[str, Any]) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def error(request_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _resolve_document_path(raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        resolved = candidate.resolve()
    else:
        normalized = raw_path.replace("\\", "/")
        if normalized.startswith("data/documents/"):
            resolved = (ROOT_DIR / candidate).resolve()
        else:
            resolved = (DOCS_DIR / candidate).resolve()

    if not resolved.is_relative_to(DOCS_DIR):
        raise ValueError("只能读取 data/documents 目录内的文件")
    if not resolved.exists() or not resolved.is_file():
        raise FileNotFoundError(f"文件不存在: {raw_path}")
    if resolved.suffix.lower() not in READABLE_TEXT_EXTS:
        raise ValueError("只支持读取 txt、md、markdown、csv 文本类文件")
    return resolved


def list_documents(arguments: Dict[str, Any]) -> Dict[str, Any]:
    extension = str(arguments.get("extension") or "").strip().lower()
    if extension and not extension.startswith("."):
        extension = f".{extension}"

    files = []
    if DOCS_DIR.exists():
        for path in sorted(DOCS_DIR.rglob("*")):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix not in SUPPORTED_EXTS:
                continue
            if extension and suffix != extension:
                continue
            stat = path.stat()
            files.append(
                {
                    "name": path.name,
                    "path": str(path.relative_to(ROOT_DIR)),
                    "size": stat.st_size,
                    "extension": suffix,
                    "modified_at": stat.st_mtime,
                }
            )

    return {"count": len(files), "files": files}


def read_text_document(arguments: Dict[str, Any]) -> Dict[str, Any]:
    raw_path = str(arguments.get("path") or "").strip()
    if not raw_path:
        raise ValueError("path 不能为空")

    max_chars = int(arguments.get("max_chars") or 2000)
    max_chars = max(1, min(max_chars, 10000))
    path = _resolve_document_path(raw_path)
    content = path.read_text(encoding="utf-8", errors="replace")

    return {
        "path": str(path.relative_to(ROOT_DIR)),
        "content": content[:max_chars],
        "truncated": len(content) > max_chars,
        "total_chars": len(content),
    }


def get_tracker_summary(_: Dict[str, Any]) -> Dict[str, Any]:
    if not TRACKER_FILE.exists():
        return {"tracker_exists": False, "tracked_files": 0, "total_chunks": 0, "files": []}

    with TRACKER_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = list(data.values()) if isinstance(data, dict) else []
    files = [
        {
            "file_name": record.get("file_name"),
            "file_path": record.get("file_path"),
            "chunk_count": record.get("chunk_count", 0),
            "ingested_at": record.get("ingested_at"),
        }
        for record in records
        if isinstance(record, dict)
    ]

    return {
        "tracker_exists": True,
        "tracked_files": len(files),
        "total_chunks": sum(int(item.get("chunk_count") or 0) for item in files),
        "files": files,
    }


def project_status(_: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "root_dir": str(ROOT_DIR),
        "documents_dir": str(DOCS_DIR),
        "documents_dir_exists": DOCS_DIR.exists(),
        "vector_db_exists": VECTOR_DB_DIR.exists(),
        "tracker_file_exists": TRACKER_FILE.exists(),
        "mcp_config_exists": MCP_CONFIG_FILE.exists(),
    }


def call_tool(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    if name == "list_documents":
        data = list_documents(arguments)
    elif name == "read_text_document":
        data = read_text_document(arguments)
    elif name == "get_tracker_summary":
        data = get_tracker_summary(arguments)
    elif name == "project_status":
        data = project_status(arguments)
    else:
        raise ValueError(f"未知工具: {name}")

    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}


def handle(request: Dict[str, Any]) -> Dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")

    if method == "initialize":
        return ok(
            request_id,
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "kb-file-mcp-server", "version": "1.0.0"},
            },
        )

    if method == "notifications/initialized":
        return None

    if method == "tools/list":
        return ok(request_id, {"tools": TOOLS})

    if method == "tools/call":
        params = request.get("params", {})
        try:
            return ok(request_id, call_tool(params.get("name", ""), params.get("arguments", {}) or {}))
        except Exception as exc:
            return error(request_id, -32000, str(exc))

    return error(request_id, -32601, f"不支持的方法: {method}")


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            response = handle(json.loads(line))
            if response is not None:
                send(response)
        except Exception as exc:
            send(error(None, -32700, f"请求解析失败: {exc}"))


if __name__ == "__main__":
    main()

"""命令行入库脚本。

用法:
    python scripts/ingest.py                    # 从 .env 中 DOCS_DIR 入库
    python scripts/ingest.py path/to/docs       # 指定目录
    python scripts/ingest.py file1.pdf file2.docx
    python scripts/ingest.py --reset path/      # 清空向量库后重建
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 允许从项目根目录直接 python scripts/ingest.py
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import SETTINGS  # noqa: E402
from rag.embedder import build_embeddings  # noqa: E402
from rag.file_tracker import FileTracker  # noqa: E402
from rag.loader import load_documents  # noqa: E402
from rag.splitter import split_documents  # noqa: E402
from rag.vectorstore import build_vectorstore, delete_documents_by_sources  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="RAG 知识库入库工具")
    parser.add_argument(
        "paths",
        nargs="*",
        help="要入库的文件或目录;不传则使用 DOCS_DIR",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="入库前清空已有向量库",
    )
    parser.add_argument(
        "--chunk-size", type=int, default=SETTINGS.chunk_size, help="切分长度"
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=SETTINGS.chunk_overlap,
        help="切分重叠",
    )
    args = parser.parse_args()

    paths = [Path(p) for p in args.paths] if args.paths else [SETTINGS.docs_dir]
    print(f"[INFO] 入库路径: {[str(p) for p in paths]}")

    tracker = FileTracker(SETTINGS.tracker_file)
    if args.reset:
        tracker.clear()

    docs = load_documents(paths)
    if not docs:
        print("[WARN] 未加载到任何文档,退出。")
        return
    print(f"[INFO] 共加载 {len(docs)} 个段落,开始切分...")

    chunks = split_documents(
        docs, chunk_size=args.chunk_size, chunk_overlap=args.chunk_overlap
    )
    print(f"[INFO] 切分得到 {len(chunks)} 个 chunk,开始向量化并写入 Chroma...")

    embeddings = build_embeddings()
    sources = {Path(doc.metadata["source"]) for doc in docs if doc.metadata.get("source")}
    if not args.reset:
        delete_documents_by_sources(sources, embeddings)
    build_vectorstore(chunks, embeddings, reset=args.reset)
    for source in sources:
        chunk_count = sum(1 for chunk in chunks if chunk.metadata.get("source") == str(source))
        tracker.add_file(source, chunk_count)
    print(f"[OK]  向量库已写入: {SETTINGS.vector_db_dir}")


if __name__ == "__main__":
    main()

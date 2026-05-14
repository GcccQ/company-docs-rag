"""文档加载模块:支持 PDF、Word、TXT、Markdown、CSV、Excel。"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

import pandas as pd
from langchain_community.document_loaders import (
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)
from langchain_core.documents import Document

SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md", ".markdown", ".csv", ".xlsx", ".xls"}


def _load_excel_with_pandas(path: Path) -> List[Document]:
    """使用 pandas 加载 Excel，保留中文编码。"""
    df = pd.read_excel(path)
    docs = []

    for idx, row in df.iterrows():
        # 将每行转换为文本
        content_parts = []
        for col in df.columns:
            value = row[col]
            if pd.notna(value):  # 跳过空值
                content_parts.append(f"{col}: {value}")

        content = "\n".join(content_parts)
        doc = Document(
            page_content=content,
            metadata={
                "source": str(path),
                "file_name": path.name,
                "row": int(idx),
            }
        )
        docs.append(doc)

    return docs


def _build_loader(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return PyPDFLoader(str(path))
    if suffix == ".docx":
        return Docx2txtLoader(str(path))
    if suffix in {".md", ".markdown"}:
        return UnstructuredMarkdownLoader(str(path))
    if suffix == ".csv":
        return CSVLoader(file_path=str(path), encoding="utf-8")
    if suffix in {".xlsx", ".xls"}:
        # 使用自定义 pandas 加载器
        return None  # 特殊标记，在 load_documents 中处理
    if suffix == ".txt":
        return TextLoader(str(path), encoding="utf-8", autodetect_encoding=True)
    raise ValueError(f"不支持的文件类型: {suffix}")


def iter_files(directory: Path) -> Iterable[Path]:
    """递归遍历目录,返回所有支持的文件。"""
    if not directory.exists():
        return []
    for p in directory.rglob("*"):
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
            yield p


def load_documents(paths: Iterable[Path] | Path) -> List[Document]:
    """加载一个或多个文件 / 目录,返回 LangChain Document 列表。

    每个 Document 的 metadata 会包含 source(文件路径)与 file_name。
    """
    if isinstance(paths, (str, Path)):
        paths = [Path(paths)]
    files: List[Path] = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files.extend(iter_files(p))
        elif p.is_file():
            if p.suffix.lower() in SUPPORTED_EXTS:
                files.append(p)
        else:
            print(f"[WARN] 跳过不存在的路径: {p}")

    docs: List[Document] = []
    for f in files:
        try:
            # 特殊处理 Excel 文件
            if f.suffix.lower() in {".xlsx", ".xls"}:
                loaded = _load_excel_with_pandas(f)
                docs.extend(loaded)
                print(f"[OK]  加载 {f.name} -> {len(loaded)} 段")
            else:
                loader = _build_loader(f)
                loaded = loader.load()
                for d in loaded:
                    d.metadata.setdefault("source", str(f))
                    d.metadata["file_name"] = f.name
                docs.extend(loaded)
                print(f"[OK]  加载 {f.name} -> {len(loaded)} 段")
        except Exception as e:  # noqa: BLE001
            print(f"[ERR] 加载失败 {f}: {e}")
    return docs

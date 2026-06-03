"""向量库:Chroma 持久化封装。"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from config import SETTINGS


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def build_vectorstore(
    chunks: List[Document],
    embeddings: Embeddings,
    persist_dir: Path | None = None,
    collection_name: str | None = None,
    reset: bool = False,
) -> Chroma:
    """根据 chunks 构建/追加 Chroma 向量库。"""
    persist_dir = Path(persist_dir or SETTINGS.vector_db_dir)
    collection_name = collection_name or SETTINGS.collection_name
    _ensure_dir(persist_dir)

    if reset and persist_dir.exists():
        import shutil

        shutil.rmtree(persist_dir)
        _ensure_dir(persist_dir)

    vs = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )
    if chunks:
        vs.add_documents(chunks)
    return vs


def load_vectorstore(
    embeddings: Embeddings,
    persist_dir: Path | None = None,
    collection_name: str | None = None,
) -> Chroma:
    """加载已有 Chroma 向量库(无写入)。"""
    persist_dir = Path(persist_dir or SETTINGS.vector_db_dir)
    collection_name = collection_name or SETTINGS.collection_name
    _ensure_dir(persist_dir)
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )


def delete_documents_by_sources(
    sources: Iterable[str | Path],
    embeddings: Embeddings,
    persist_dir: Path | None = None,
    collection_name: str | None = None,
) -> None:
    vs = load_vectorstore(
        embeddings=embeddings,
        persist_dir=persist_dir,
        collection_name=collection_name,
    )
    for source in sources:
        source_path = Path(source)
        candidates = {str(source), str(source_path), str(source_path.resolve())}
        for candidate in candidates:
            try:
                vs._collection.delete(where={"source": candidate})
            except Exception:
                continue

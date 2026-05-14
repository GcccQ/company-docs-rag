"""Reranker：对检索结果进行重排序。"""
from __future__ import annotations

from typing import List

from langchain_core.documents import Document


class Reranker:
    """Reranker 基类。"""

    def rerank(
        self, query: str, documents: List[Document], top_k: int = 4
    ) -> List[Document]:
        """对文档进行重排序。"""
        raise NotImplementedError


class BGEReranker(Reranker):
    """基于 BGE Reranker 模型的重排序器。"""

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3", device: str = "cpu"):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError:
            raise ImportError(
                "需要安装 sentence-transformers: pip install sentence-transformers"
            )

        self.model = CrossEncoder(model_name, device=device)
        self.model_name = model_name

    def rerank(
        self, query: str, documents: List[Document], top_k: int = 4
    ) -> List[Document]:
        if not documents:
            return []

        pairs = [[query, doc.page_content] for doc in documents]
        scores = self.model.predict(pairs)

        doc_score_pairs = list(zip(documents, scores))
        doc_score_pairs.sort(key=lambda x: x[1], reverse=True)

        reranked_docs = []
        for doc, score in doc_score_pairs[:top_k]:
            doc.metadata["rerank_score"] = float(score)
            reranked_docs.append(doc)

        return reranked_docs


def build_reranker(
    reranker_type: str = "bge",
    model_name: str = "BAAI/bge-reranker-v2-m3",
    device: str = "cpu",
) -> Reranker:
    if reranker_type == "bge":
        return BGEReranker(model_name=model_name, device=device)
    else:
        raise ValueError(f"不支持的 Reranker 类型: {reranker_type}")

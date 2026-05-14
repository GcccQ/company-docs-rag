"""混合检索：BM25 + 向量检索。"""
from __future__ import annotations

from typing import List

from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from .vectorstore import load_vectorstore


class HybridRetriever:
    """混合检索器：结合 BM25 和向量检索（简化版）。"""

    def __init__(
        self,
        embeddings: Embeddings,
        bm25_weight: float = 0.5,
        vector_weight: float = 0.5,
    ):
        """初始化混合检索器。"""
        self.embeddings = embeddings
        self.bm25_weight = bm25_weight
        self.vector_weight = vector_weight
        self.vectorstore = load_vectorstore(embeddings)
        self.bm25_retriever = None
        self._initialized = False

    def initialize(self, documents: List[Document]) -> None:
        """初始化 BM25 检索器。"""
        if not documents:
            raise ValueError("文档列表为空，无法初始化 BM25 检索器")

        self.bm25_retriever = BM25Retriever.from_documents(documents)
        self.bm25_retriever.k = 10
        self._initialized = True

    def retrieve(self, query: str, top_k: int = 4) -> List[Document]:
        """执行混合检索（简化版：合并两个检索器的结果）。"""
        if not self._initialized:
            raise RuntimeError("混合检索器未初始化，请先调用 initialize()")

        # BM25 检索
        bm25_docs = self.bm25_retriever.get_relevant_documents(query)

        # 向量检索
        vector_docs = self.vectorstore.similarity_search(query, k=10)

        # 简单合并：去重并按权重排序
        doc_scores = {}

        # BM25 结果
        for i, doc in enumerate(bm25_docs):
            doc_id = doc.page_content[:100]  # 使用内容前100字符作为ID
            score = (len(bm25_docs) - i) * self.bm25_weight
            doc_scores[doc_id] = (doc, score)

        # 向量检索结果
        for i, doc in enumerate(vector_docs):
            doc_id = doc.page_content[:100]
            score = (len(vector_docs) - i) * self.vector_weight
            if doc_id in doc_scores:
                doc_scores[doc_id] = (doc, doc_scores[doc_id][1] + score)
            else:
                doc_scores[doc_id] = (doc, score)

        # 按分数排序
        sorted_docs = sorted(doc_scores.values(), key=lambda x: x[1], reverse=True)

        # 返回 top_k 个结果
        return [doc for doc, score in sorted_docs[:top_k]]

    def is_initialized(self) -> bool:
        """检查是否已初始化。"""
        return self._initialized


def build_hybrid_retriever(
    embeddings: Embeddings,
    bm25_weight: float = 0.5,
    vector_weight: float = 0.5,
) -> HybridRetriever:
    """构建混合检索器。"""
    return HybridRetriever(
        embeddings=embeddings,
        bm25_weight=bm25_weight,
        vector_weight=vector_weight,
    )

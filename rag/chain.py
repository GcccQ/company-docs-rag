"""RAG 问答链:检索 -> 生成,支持源溯源。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import SETTINGS

from .embedder import build_embeddings
from .vectorstore import load_vectorstore
from .hybrid_retriever import build_hybrid_retriever
from .reranker import build_reranker


SYSTEM_PROMPT = """你是企业内部知识库的智能问答助手。
请严格根据下面提供的【参考资料】来回答用户的问题。

要求:
1. 仅使用参考资料中的信息作答,不允许编造。
2. 如果参考资料无法回答问题,请明确回复:"根据现有知识库,我无法回答该问题。"。
3. 回答需结构清晰,可使用要点 / 编号。
4. 在回答末尾用 `[1]` `[2]` 等编号引用对应资料片段。
5. 使用中文回答(除非问题本身是英文)。

【参考资料】
{context}
"""

USER_PROMPT = "问题:{question}"


def _format_context(docs: Iterable[Document]) -> str:
    parts: List[str] = []
    for i, d in enumerate(docs, start=1):
        src = d.metadata.get("file_name") or d.metadata.get("source", "unknown")
        page = d.metadata.get("page")
        head = f"[{i}] 来源: {src}" + (f"(第 {page + 1} 页)" if isinstance(page, int) else "")
        parts.append(f"{head}\n{d.page_content.strip()}")
    return "\n\n---\n\n".join(parts)


def _build_llm() -> ChatOpenAI:
    cfg = SETTINGS.llm
    if not cfg.api_key:
        raise ValueError("LLM_API_KEY 未设置,请在 .env 中填入。")
    return ChatOpenAI(
        model=cfg.model,
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        temperature=cfg.temperature,
        max_tokens=cfg.max_tokens,
    )


@dataclass
class RAGAnswer:
    question: str
    answer: str
    sources: List[Document]


class RAGChain:
    def __init__(
        self,
        top_k: int | None = None,
        score_threshold: float | None = None,
        use_hybrid: bool = False,
        use_reranker: bool = False,
        reranker_type: str = "bge",
    ):
        embeddings = build_embeddings()
        self.embeddings = embeddings
        self.vs = load_vectorstore(embeddings)
        self.top_k = top_k or SETTINGS.top_k
        self.score_threshold = (
            score_threshold if score_threshold is not None else SETTINGS.score_threshold
        )
        self.use_hybrid = use_hybrid
        self.use_reranker = use_reranker
        self.llm = _build_llm()
        self.prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("human", USER_PROMPT)]
        )

        # 混合检索器
        self.hybrid_retriever = None
        if use_hybrid:
            self.hybrid_retriever = build_hybrid_retriever(embeddings)

        # Reranker
        self.reranker = None
        if use_reranker:
            try:
                self.reranker = build_reranker(reranker_type=reranker_type)
            except Exception as e:
                print(f"[WARN] Reranker 初始化失败: {e}")
                self.use_reranker = False

    def retrieve(self, question: str) -> List[Document]:
        # 使用混合检索或普通向量检索
        if self.use_hybrid and self.hybrid_retriever:
            # 混合检索需要先初始化
            if not self.hybrid_retriever.is_initialized():
                # 从向量库加载所有文档用于 BM25
                all_docs = self.vs.get()
                raw_docs = all_docs.get("documents", []) if all_docs else []
                if raw_docs:
                    from langchain_core.documents import Document as LCDocument
                    docs_for_bm25 = [
                        LCDocument(page_content=doc, metadata=meta)
                        for doc, meta in zip(
                            raw_docs, all_docs.get("metadatas") or [{}] * len(raw_docs)
                        )
                    ]
                    self.hybrid_retriever.initialize(docs_for_bm25)
                else:
                    return []

            # 混合检索召回更多候选
            try:
                docs = self.hybrid_retriever.retrieve(question, top_k=self.top_k * 2)
            except Exception as e:
                print(f"[WARN] 混合检索失败,回退到向量检索: {e}")
                docs = self._vector_retrieve(question)
        else:
            docs = self._vector_retrieve(question)

        # 使用 Reranker 重排序
        if self.use_reranker and self.reranker and docs:
            docs = self.reranker.rerank(question, docs, top_k=self.top_k)
        else:
            docs = docs[:self.top_k]

        return docs

    def _vector_retrieve(self, question: str) -> List[Document]:
        try:
            results = self.vs.similarity_search_with_relevance_scores(
                question, k=self.top_k * 2 if self.use_reranker else self.top_k
            )
        except Exception as e:
            print(f"[WARN] 向量检索失败: {e}")
            return []

        docs: List[Document] = []
        for doc, score in results:
            if score is None or score >= self.score_threshold:
                doc.metadata["_score"] = float(score) if score is not None else None
                docs.append(doc)
        return docs

    def ask(self, question: str) -> RAGAnswer:
        docs = self.retrieve(question)
        if not docs:
            return RAGAnswer(
                question=question,
                answer="根据现有知识库,我无法回答该问题。(未检索到相关内容)",
                sources=[],
            )
        context = _format_context(docs)
        chain = self.prompt | self.llm
        msg = chain.invoke({"context": context, "question": question})
        return RAGAnswer(question=question, answer=msg.content, sources=docs)

    def stream(self, question: str):
        """流式返回,生成 (token, sources) 二元组。首个 yield 之前先返回 sources。"""
        docs = self.retrieve(question)
        if not docs:
            yield "根据现有知识库,我无法回答该问题。(未检索到相关内容)", []
            return
        context = _format_context(docs)
        chain = self.prompt | self.llm
        for chunk in chain.stream({"context": context, "question": question}):
            yield chunk.content, docs


def build_rag_chain(**kwargs) -> RAGChain:
    return RAGChain(**kwargs)

"""知识库搜索 Skill。"""
from __future__ import annotations

from typing import Any, Dict, List

from skills.base import BaseSkill, SkillMetadata, SkillParameter, SkillResult


class KnowledgeSearchSkill(BaseSkill):
    """知识库搜索 Skill：在向量数据库中搜索相关文档。"""

    def __init__(self):
        metadata = SkillMetadata(
            name="knowledge_search",
            description="在企业知识库中搜索相关文档和信息",
            parameters=[
                SkillParameter(
                    name="query",
                    type="string",
                    description="搜索查询文本",
                    required=True,
                ),
                SkillParameter(
                    name="top_k",
                    type="number",
                    description="返回结果数量",
                    required=False,
                    default=4,
                ),
                SkillParameter(
                    name="score_threshold",
                    type="number",
                    description="相似度阈值（0-1）",
                    required=False,
                    default=0.0,
                ),
            ],
            category="builtin",
            tags=["search", "rag", "knowledge"],
            version="1.0.0",
            author="sanjiaoshi_rag",
        )
        super().__init__(metadata)

    def execute(self, **kwargs) -> SkillResult:
        """执行知识库搜索。"""
        try:
            validated = self.validate_params(kwargs)
            query = validated["query"]
            top_k = validated.get("top_k", 4)
            score_threshold = validated.get("score_threshold", 0.0)

            # 导入 RAG 组件
            from rag.chain import build_rag_chain

            # 构建 RAG 链
            chain = build_rag_chain(top_k=top_k, score_threshold=score_threshold)

            # 执行检索
            docs = chain.retrieve(query)

            # 格式化结果
            results = []
            for doc in docs:
                results.append(
                    {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "score": doc.metadata.get("_score"),
                    }
                )

            return SkillResult(
                success=True,
                data={"query": query, "results": results, "count": len(results)},
                metadata={"top_k": top_k, "score_threshold": score_threshold},
            )

        except Exception as e:
            return SkillResult(success=False, error=str(e))

    async def aexecute(self, **kwargs) -> SkillResult:
        """异步执行（当前实现为同步）。"""
        return self.execute(**kwargs)

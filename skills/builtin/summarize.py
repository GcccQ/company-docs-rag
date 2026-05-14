"""文档摘要 Skill。"""
from __future__ import annotations

from skills.base import BaseSkill, SkillMetadata, SkillParameter, SkillResult


class DocumentSummarizeSkill(BaseSkill):
    """文档摘要 Skill：对检索到的文档生成摘要。"""

    def __init__(self):
        metadata = SkillMetadata(
            name="document_summarize",
            description="对文档或文本内容生成摘要",
            parameters=[
                SkillParameter(
                    name="text",
                    type="string",
                    description="要摘要的文本内容",
                    required=True,
                ),
                SkillParameter(
                    name="max_length",
                    type="number",
                    description="摘要最大长度（字符数）",
                    required=False,
                    default=200,
                ),
            ],
            category="builtin",
            tags=["summarize", "nlp"],
            version="1.0.0",
            author="sanjiaoshi_rag",
        )
        super().__init__(metadata)

    def execute(self, **kwargs) -> SkillResult:
        """执行文档摘要。"""
        try:
            validated = self.validate_params(kwargs)
            text = validated["text"]
            max_length = validated.get("max_length", 200)

            # 导入 LLM
            from config import SETTINGS
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=SETTINGS.llm.model,
                base_url=SETTINGS.llm.base_url,
                api_key=SETTINGS.llm.api_key,
                temperature=0.1,
            )

            # 构建摘要 prompt
            prompt = f"""请对以下文本生成简洁的摘要，不超过 {max_length} 字：

{text}

摘要："""

            # 调用 LLM
            response = llm.invoke(prompt)
            summary = response.content.strip()

            return SkillResult(
                success=True,
                data={"summary": summary, "original_length": len(text)},
                metadata={"max_length": max_length},
            )

        except Exception as e:
            return SkillResult(success=False, error=str(e))

    async def aexecute(self, **kwargs) -> SkillResult:
        """异步执行。"""
        try:
            validated = self.validate_params(kwargs)
            text = validated["text"]
            max_length = validated.get("max_length", 200)

            from config import SETTINGS
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=SETTINGS.llm.model,
                base_url=SETTINGS.llm.base_url,
                api_key=SETTINGS.llm.api_key,
                temperature=0.1,
            )

            prompt = f"""请对以下文本生成简洁的摘要，不超过 {max_length} 字：

{text}

摘要："""

            response = await llm.ainvoke(prompt)
            summary = response.content.strip()

            return SkillResult(
                success=True,
                data={"summary": summary, "original_length": len(text)},
                metadata={"max_length": max_length},
            )

        except Exception as e:
            return SkillResult(success=False, error=str(e))

"""内容分析 Skill。"""
from __future__ import annotations

from skills.base import BaseSkill, SkillMetadata, SkillParameter, SkillResult


class ContentAnalyzeSkill(BaseSkill):
    """内容分析 Skill：分析文档内容并提取关键信息。"""

    def __init__(self):
        metadata = SkillMetadata(
            name="content_analyze",
            description="分析文档内容，提取关键信息、主题和实体",
            parameters=[
                SkillParameter(
                    name="text",
                    type="string",
                    description="要分析的文本内容",
                    required=True,
                ),
                SkillParameter(
                    name="analysis_type",
                    type="string",
                    description="分析类型：keywords（关键词）、topics（主题）、entities（实体）、all（全部）",
                    required=False,
                    default="all",
                ),
            ],
            category="builtin",
            tags=["analyze", "nlp", "extraction"],
            version="1.0.0",
            author="sanjiaoshi_rag",
        )
        super().__init__(metadata)

    def execute(self, **kwargs) -> SkillResult:
        """执行内容分析。"""
        try:
            validated = self.validate_params(kwargs)
            text = validated["text"]
            analysis_type = validated.get("analysis_type", "all")

            from config import SETTINGS
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=SETTINGS.llm.model,
                base_url=SETTINGS.llm.base_url,
                api_key=SETTINGS.llm.api_key,
                temperature=0.1,
            )

            # 构建分析 prompt
            if analysis_type == "keywords":
                prompt = f"""请从以下文本中提取 5-10 个关键词：

{text}

关键词（用逗号分隔）："""
            elif analysis_type == "topics":
                prompt = f"""请分析以下文本的主要主题（2-5 个）：

{text}

主题："""
            elif analysis_type == "entities":
                prompt = f"""请从以下文本中提取重要的实体（人名、地名、组织名、产品名等）：

{text}

实体："""
            else:  # all
                prompt = f"""请分析以下文本，提取：
1. 关键词（5-10 个）
2. 主要主题（2-5 个）
3. 重要实体（人名、地名、组织名等）

文本：
{text}

分析结果："""

            response = llm.invoke(prompt)
            analysis = response.content.strip()

            return SkillResult(
                success=True,
                data={"analysis": analysis, "type": analysis_type},
                metadata={"text_length": len(text)},
            )

        except Exception as e:
            return SkillResult(success=False, error=str(e))

    async def aexecute(self, **kwargs) -> SkillResult:
        """异步执行。"""
        try:
            validated = self.validate_params(kwargs)
            text = validated["text"]
            analysis_type = validated.get("analysis_type", "all")

            from config import SETTINGS
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                model=SETTINGS.llm.model,
                base_url=SETTINGS.llm.base_url,
                api_key=SETTINGS.llm.api_key,
                temperature=0.1,
            )

            if analysis_type == "keywords":
                prompt = f"""请从以下文本中提取 5-10 个关键词：

{text}

关键词（用逗号分隔）："""
            elif analysis_type == "topics":
                prompt = f"""请分析以下文本的主要主题（2-5 个）：

{text}

主题："""
            elif analysis_type == "entities":
                prompt = f"""请从以下文本中提取重要的实体（人名、地名、组织名、产品名等）：

{text}

实体："""
            else:
                prompt = f"""请分析以下文本，提取：
1. 关键词（5-10 个）
2. 主要主题（2-5 个）
3. 重要实体（人名、地名、组织名等）

文本：
{text}

分析结果："""

            response = await llm.ainvoke(prompt)
            analysis = response.content.strip()

            return SkillResult(
                success=True,
                data={"analysis": analysis, "type": analysis_type},
                metadata={"text_length": len(text)},
            )

        except Exception as e:
            return SkillResult(success=False, error=str(e))

"""Skill 基类和参数定义。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SkillParameter(BaseModel):
    """Skill 参数定义。"""

    name: str
    type: str  # string, number, boolean, array, object
    description: str
    required: bool = True
    default: Any = None


class SkillMetadata(BaseModel):
    """Skill 元数据。"""

    name: str
    description: str
    parameters: List[SkillParameter] = Field(default_factory=list)
    category: str = "general"  # builtin, custom, workflow
    tags: List[str] = Field(default_factory=list)
    version: str = "1.0.0"
    author: Optional[str] = None


class SkillResult(BaseModel):
    """Skill 执行结果。"""

    success: bool
    data: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseSkill(ABC):
    """Skill 基类：所有 Skill 的统一接口。

    Skill 是比 Tool 更高层的抽象，可以：
    1. 组合多个 Tool
    2. 包含业务逻辑
    3. 支持多步骤工作流
    """

    def __init__(self, metadata: SkillMetadata):
        self.metadata = metadata

    @abstractmethod
    def execute(self, **kwargs) -> SkillResult:
        """执行 Skill（同步）。"""
        pass

    @abstractmethod
    async def aexecute(self, **kwargs) -> SkillResult:
        """执行 Skill（异步）。"""
        pass

    def validate_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """验证参数。"""
        validated = {}
        for param in self.metadata.parameters:
            value = params.get(param.name)
            if value is None:
                if param.required and param.default is None:
                    raise ValueError(f"缺少必需参数: {param.name}")
                value = param.default
            validated[param.name] = value
        return validated

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.metadata.name}>"


class SkillRegistry:
    """Skill 注册表。"""

    def __init__(self):
        self._skills: Dict[str, BaseSkill] = {}
        self._categories: Dict[str, List[str]] = {}

    def register(self, skill: BaseSkill) -> None:
        """注册 Skill。"""
        name = skill.metadata.name
        if name in self._skills:
            raise ValueError(f"Skill {name} 已存在")

        self._skills[name] = skill
        category = skill.metadata.category
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(name)

    def unregister(self, name: str) -> None:
        """注销 Skill。"""
        if name not in self._skills:
            return

        skill = self._skills[name]
        category = skill.metadata.category
        if category in self._categories:
            self._categories[category].remove(name)
        del self._skills[name]

    def get(self, name: str) -> Optional[BaseSkill]:
        """获取 Skill。"""
        return self._skills.get(name)

    def list_skills(self, category: Optional[str] = None) -> List[BaseSkill]:
        """列出所有 Skill。"""
        if category:
            names = self._categories.get(category, [])
            return [self._skills[name] for name in names]
        return list(self._skills.values())

    def list_categories(self) -> List[str]:
        """列出所有分类。"""
        return list(self._categories.keys())

    def search(self, query: str) -> List[BaseSkill]:
        """搜索 Skill。"""
        query_lower = query.lower()
        results = []
        for skill in self._skills.values():
            if (
                query_lower in skill.metadata.name.lower()
                or query_lower in skill.metadata.description.lower()
                or any(query_lower in tag.lower() for tag in skill.metadata.tags)
            ):
                results.append(skill)
        return results

    def __len__(self) -> int:
        return len(self._skills)

    def __contains__(self, name: str) -> bool:
        return name in self._skills

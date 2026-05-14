"""工具基类和注册表。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """工具参数定义。"""

    name: str
    type: str  # string, number, boolean, array, object
    description: str
    required: bool = True
    default: Any = None


class ToolMetadata(BaseModel):
    """工具元数据。"""

    name: str
    description: str
    parameters: List[ToolParameter] = Field(default_factory=list)
    category: str = "general"  # rag, mcp, skill, custom
    tags: List[str] = Field(default_factory=list)


class BaseTool(ABC):
    """工具基类：所有工具（RAG、MCP、Skills）的统一接口。"""

    def __init__(self, metadata: ToolMetadata):
        self.metadata = metadata

    @abstractmethod
    def run(self, **kwargs) -> Any:
        """执行工具。"""
        pass

    @abstractmethod
    async def arun(self, **kwargs) -> Any:
        """异步执行工具。"""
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


class ToolRegistry:
    """工具注册表：管理所有可用工具。"""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._categories: Dict[str, List[str]] = {}

    def register(self, tool: BaseTool) -> None:
        """注册工具。"""
        name = tool.metadata.name
        if name in self._tools:
            raise ValueError(f"工具 {name} 已存在")

        self._tools[name] = tool
        category = tool.metadata.category
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(name)

    def unregister(self, name: str) -> None:
        """注销工具。"""
        if name not in self._tools:
            return

        tool = self._tools[name]
        category = tool.metadata.category
        if category in self._categories:
            self._categories[category].remove(name)
        del self._tools[name]

    def get(self, name: str) -> Optional[BaseTool]:
        """获取工具。"""
        return self._tools.get(name)

    def list_tools(self, category: Optional[str] = None) -> List[BaseTool]:
        """列出所有工具。"""
        if category:
            names = self._categories.get(category, [])
            return [self._tools[name] for name in names]
        return list(self._tools.values())

    def list_categories(self) -> List[str]:
        """列出所有分类。"""
        return list(self._categories.keys())

    def search(self, query: str) -> List[BaseTool]:
        """搜索工具（按名称、描述、标签）。"""
        query_lower = query.lower()
        results = []
        for tool in self._tools.values():
            if (
                query_lower in tool.metadata.name.lower()
                or query_lower in tool.metadata.description.lower()
                or any(query_lower in tag.lower() for tag in tool.metadata.tags)
            ):
                results.append(tool)
        return results

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools


# 全局工具注册表单例
_global_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """获取全局工具注册表。"""
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry

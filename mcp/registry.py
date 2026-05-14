"""MCP 工具注册表：将 MCP 工具注册到统一工具系统。"""
from __future__ import annotations

from typing import Any, Dict, List

from tools.base import BaseTool, ToolMetadata, ToolParameter, get_tool_registry
from tools.converters import mcp_to_langchain_tool

from .client import MCPClient


class MCPTool(BaseTool):
    """MCP 工具的包装类。"""

    def __init__(self, mcp_client: MCPClient, tool_def: Dict[str, Any]):
        """初始化 MCP 工具。

        Args:
            mcp_client: MCP 客户端实例
            tool_def: MCP 工具定义
        """
        self.mcp_client = mcp_client
        self.tool_def = tool_def

        # 解析工具元数据
        name = tool_def.get("name", "unknown")
        description = tool_def.get("description", "")
        input_schema = tool_def.get("inputSchema", {})

        # 解析参数
        parameters = []
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])

        for param_name, param_def in properties.items():
            param = ToolParameter(
                name=param_name,
                type=param_def.get("type", "string"),
                description=param_def.get("description", ""),
                required=param_name in required,
            )
            parameters.append(param)

        metadata = ToolMetadata(
            name=name,
            description=description,
            parameters=parameters,
            category="mcp",
            tags=["mcp", tool_def.get("category", "general")],
        )

        super().__init__(metadata)

    def run(self, **kwargs) -> Any:
        """同步执行（通过 asyncio 运行异步方法）。"""
        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(self.arun(**kwargs))

    async def arun(self, **kwargs) -> Any:
        """异步执行 MCP 工具。"""
        validated = self.validate_params(kwargs)
        result = await self.mcp_client.call_tool(self.metadata.name, validated)
        return result


class MCPToolRegistry:
    """MCP 工具注册表：管理从 MCP 服务器加载的工具。"""

    def __init__(self):
        self.mcp_tools: Dict[str, MCPTool] = {}

    def register_from_client(self, client: MCPClient, server_name: str) -> int:
        """从 MCP 客户端注册所有工具。

        Args:
            client: MCP 客户端实例
            server_name: 服务器名称（用于工具命名空间）

        Returns:
            注册的工具数量
        """
        tool_registry = get_tool_registry()
        count = 0

        for tool_def in client.get_tools():
            # 创建 MCP 工具包装
            mcp_tool = MCPTool(client, tool_def)

            # 添加服务器前缀避免命名冲突
            namespaced_name = f"{server_name}.{mcp_tool.metadata.name}"
            mcp_tool.metadata.name = namespaced_name

            # 注册到全局工具注册表
            try:
                tool_registry.register(mcp_tool)
                self.mcp_tools[namespaced_name] = mcp_tool
                count += 1
            except ValueError as e:
                print(f"[WARN] 注册 MCP 工具失败: {e}")

        return count

    def unregister_server(self, server_name: str) -> int:
        """注销某个服务器的所有工具。

        Args:
            server_name: 服务器名称

        Returns:
            注销的工具数量
        """
        tool_registry = get_tool_registry()
        count = 0

        # 找到所有属于该服务器的工具
        to_remove = [
            name for name in self.mcp_tools.keys() if name.startswith(f"{server_name}.")
        ]

        for name in to_remove:
            tool_registry.unregister(name)
            del self.mcp_tools[name]
            count += 1

        return count

    def list_mcp_tools(self) -> List[MCPTool]:
        """列出所有 MCP 工具。"""
        return list(self.mcp_tools.values())


# 全局 MCP 工具注册表
_global_mcp_registry: MCPToolRegistry | None = None


def get_mcp_tool_registry() -> MCPToolRegistry:
    """获取全局 MCP 工具注册表。"""
    global _global_mcp_registry
    if _global_mcp_registry is None:
        _global_mcp_registry = MCPToolRegistry()
    return _global_mcp_registry

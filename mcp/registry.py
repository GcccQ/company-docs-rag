"""MCP 工具注册表：将 MCP 工具注册到统一工具系统。"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List

from tools.base import BaseTool, ToolMetadata, ToolParameter, get_tool_registry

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
        self.original_name = tool_def.get("name", "unknown")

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
        import sys
        import threading

        result = [None]  # 使用列表来存储结果
        exception = [None]

        def run_in_thread():
            loop = None
            try:
                # 在 Windows 上设置正确的事件循环策略
                if sys.platform == 'win32':
                    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

                # 在新线程中创建新的事件循环
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result[0] = loop.run_until_complete(self.arun(**kwargs))
            except Exception as e:
                exception[0] = e
            finally:
                if loop is not None:
                    try:
                        loop.run_until_complete(self.mcp_client.disconnect())
                    except Exception:
                        pass
                    loop.close()

        # 在新线程中运行异步代码
        thread = threading.Thread(target=run_in_thread)
        thread.start()
        thread.join(timeout=30)

        if thread.is_alive():
            raise TimeoutError("MCP 工具调用超时（30秒）")

        if exception[0]:
            raise exception[0]

        return result[0]

    async def arun(self, **kwargs) -> Any:
        """异步执行 MCP 工具。"""
        validated = self.validate_params(kwargs)
        result = await self.mcp_client.call_tool(self.original_name, validated)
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
            mcp_tool = MCPTool(client, tool_def)

            namespaced_name = f"{server_name}.{mcp_tool.metadata.name}"
            mcp_tool.metadata.name = namespaced_name

            try:
                if namespaced_name in tool_registry:
                    tool_registry.unregister(namespaced_name)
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


async def initialize_mcp_servers() -> Dict[str, Any]:
    from config import SETTINGS
    from .client import get_mcp_manager
    import traceback

    result = {"enabled": SETTINGS.mcp.enabled, "servers": {}, "errors": {}}
    if not SETTINGS.mcp.enabled:
        return result

    manager = get_mcp_manager()
    registry = get_mcp_tool_registry()

    for name, server_config in SETTINGS.mcp.servers.items():
        try:
            if not server_config.get("enabled", True):
                result["servers"][name] = {"tools": 0, "registered": 0, "disabled": True}
                continue
            if name not in manager.clients:
                await manager.add_server(name, server_config)
            client = manager.get_client(name)
            if client is None:
                raise RuntimeError(f"MCP 服务器 {name} 未连接")
            registered = registry.register_from_client(client, name)
            result["servers"][name] = {
                "tools": len(client.get_tools()),
                "registered": registered,
            }
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            if not str(e):
                error_msg = f"{type(e).__name__}: {traceback.format_exc()}"
            result["errors"][name] = error_msg
            print(f"[MCP ERROR] {name}: {error_msg}")

    return result


def initialize_mcp_servers_sync() -> Dict[str, Any]:
    """同步初始化 MCP 服务器（兼容 Streamlit 环境）。"""
    import threading
    import sys

    result = {}
    exception = None

    def run_in_thread():
        nonlocal result, exception
        loop = None
        try:
            # 在 Windows 上设置正确的事件循环策略
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

            # 在新线程中创建新的事件循环
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(initialize_mcp_servers())
        except Exception as e:
            exception = e
        finally:
            if loop is not None:
                try:
                    from .client import get_mcp_manager

                    loop.run_until_complete(get_mcp_manager().disconnect_all())
                except Exception:
                    pass
                loop.close()

    # 在新线程中运行异步代码
    thread = threading.Thread(target=run_in_thread)
    thread.start()
    thread.join(timeout=30)  # 30 秒超时

    if thread.is_alive():
        return {
            "enabled": True,
            "servers": {},
            "errors": {"timeout": "MCP 初始化超时（30秒）"},
        }

    if exception:
        return {
            "enabled": True,
            "servers": {},
            "errors": {"exception": str(exception)},
        }

    return result

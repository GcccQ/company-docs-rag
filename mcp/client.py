"""MCP 客户端：连接和调用 MCP 服务器。"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import SETTINGS


class MCPClient:
    """MCP 客户端，用于连接和调用 MCP 服务器。

    支持通过 stdio 协议与 MCP 服务器通信。
    """

    def __init__(self, server_config: Dict[str, Any]):
        """初始化 MCP 客户端。

        Args:
            server_config: 服务器配置，格式如：
                {
                    "command": "python",
                    "args": ["-m", "mcp_server_filesystem"],
                    "env": {"PATH": "/usr/bin"}
                }
        """
        self.server_config = server_config
        self.process: Optional[asyncio.subprocess.Process] = None
        self.tools: List[Dict[str, Any]] = []
        self._initialized = False

    async def connect(self) -> None:
        """连接到 MCP 服务器。"""
        if self._initialized:
            return

        command = self.server_config.get("command")
        args = self.server_config.get("args", [])
        env = os.environ.copy()
        env.update(self.server_config.get("env", {}))
        cwd = self.server_config.get("cwd")

        if not command:
            raise ValueError("MCP 服务器配置缺少 command 字段")

        # 启动子进程
        self.process = await asyncio.create_subprocess_exec(
            command,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=cwd,
        )

        # 发送初始化请求
        await self._send_request(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "sanjiaoshi_rag", "version": "1.0.0"},
                },
            }
        )

        # 接收初始化响应
        response = await self._receive_response()
        if "error" in response:
            raise RuntimeError(f"MCP 初始化失败: {response['error']}")

        # 发送 initialized 通知
        await self._send_notification({"jsonrpc": "2.0", "method": "notifications/initialized"})

        # 列出可用工具
        await self._list_tools()
        self._initialized = True

    async def disconnect(self) -> None:
        """断开与 MCP 服务器的连接。"""
        if self.process:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()
            except Exception:
                pass
            finally:
                self.process = None
        self._initialized = False

    async def _list_tools(self) -> None:
        """列出服务器提供的所有工具。"""
        await self._send_request(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        )

        response = await self._receive_response()
        if "error" in response:
            raise RuntimeError(f"获取工具列表失败: {response['error']}")

        self.tools = response.get("result", {}).get("tools", [])

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """调用 MCP 工具。

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        if not self._initialized:
            await self.connect()

        await self._send_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            }
        )

        response = await self._receive_response()
        if "error" in response:
            raise RuntimeError(f"工具调用失败: {response['error']}")

        return response.get("result")

    async def _send_request(self, request: Dict[str, Any]) -> None:
        """发送 JSON-RPC 请求。"""
        if not self.process or not self.process.stdin:
            raise RuntimeError("MCP 服务器未连接")

        message = json.dumps(request) + "\n"
        self.process.stdin.write(message.encode())
        await self.process.stdin.drain()

    async def _send_notification(self, notification: Dict[str, Any]) -> None:
        """发送 JSON-RPC 通知（无需响应）。"""
        await self._send_request(notification)

    async def _receive_response(self) -> Dict[str, Any]:
        """接收 JSON-RPC 响应。"""
        if not self.process or not self.process.stdout:
            raise RuntimeError("MCP 服务器未连接")

        line = await self.process.stdout.readline()
        if not line:
            raise RuntimeError("MCP 服务器连接已关闭")

        return json.loads(line.decode())

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取所有可用工具的定义。"""
        return self.tools

    def __repr__(self) -> str:
        return f"<MCPClient connected={self._initialized} tools={len(self.tools)}>"


class MCPClientManager:
    """MCP 客户端管理器：管理多个 MCP 服务器连接。"""

    def __init__(self):
        self.clients: Dict[str, MCPClient] = {}

    async def add_server(self, name: str, config: Dict[str, Any]) -> None:
        """添加并连接 MCP 服务器。"""
        if name in self.clients:
            raise ValueError(f"MCP 服务器 {name} 已存在")

        client = MCPClient(config)
        await client.connect()
        self.clients[name] = client

    async def remove_server(self, name: str) -> None:
        """移除 MCP 服务器。"""
        if name in self.clients:
            await self.clients[name].disconnect()
            del self.clients[name]

    def get_client(self, name: str) -> Optional[MCPClient]:
        """获取 MCP 客户端。"""
        return self.clients.get(name)

    def list_servers(self) -> List[str]:
        """列出所有已连接的服务器。"""
        return list(self.clients.keys())

    async def disconnect_all(self) -> None:
        """断开所有服务器连接。"""
        for client in self.clients.values():
            await client.disconnect()
        self.clients.clear()


# 全局 MCP 客户端管理器
_global_manager: Optional[MCPClientManager] = None


def get_mcp_manager() -> MCPClientManager:
    """获取全局 MCP 客户端管理器。"""
    global _global_manager
    if _global_manager is None:
        _global_manager = MCPClientManager()
    return _global_manager

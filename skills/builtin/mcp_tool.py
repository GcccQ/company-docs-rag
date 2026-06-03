"""MCP 工具调用 Skill。"""
from __future__ import annotations

from typing import Any, Dict

from skills.base import BaseSkill, SkillMetadata, SkillParameter, SkillResult


class MCPToolCallSkill(BaseSkill):
    """MCP 工具调用 Skill：通过工具名调用已注册的 MCP 工具。"""

    def __init__(self):
        metadata = SkillMetadata(
            name="mcp_tool_call",
            description="调用已注册的 MCP 工具，用于访问外部 MCP Server 能力",
            parameters=[
                SkillParameter(
                    name="tool_name",
                    type="string",
                    description="MCP 工具名称，例如 filesystem.read_file",
                    required=True,
                ),
                SkillParameter(
                    name="arguments",
                    type="object",
                    description="传给 MCP 工具的参数字典",
                    required=False,
                    default={},
                ),
            ],
            category="builtin",
            tags=["mcp", "tool", "integration"],
            version="1.0.0",
            author="sanjiaoshi_rag",
        )
        super().__init__(metadata)

    def execute(self, **kwargs) -> SkillResult:
        try:
            validated = self.validate_params(kwargs)
            tool_name = validated["tool_name"]
            arguments: Dict[str, Any] = validated.get("arguments") or {}

            from config import SETTINGS
            from mcp.registry import initialize_mcp_servers_sync
            from tools.base import get_tool_registry

            if SETTINGS.mcp.enabled:
                initialize_mcp_servers_sync()

            tool = get_tool_registry().get(tool_name)
            if tool is None:
                return SkillResult(
                    success=False,
                    error=f"未找到 MCP 工具: {tool_name}",
                    metadata={"tool_name": tool_name},
                )

            result = tool.run(**arguments)
            return SkillResult(
                success=True,
                data=result,
                metadata={"tool_name": tool_name, "arguments": arguments},
            )
        except Exception as e:
            return SkillResult(success=False, error=str(e))

    async def aexecute(self, **kwargs) -> SkillResult:
        try:
            validated = self.validate_params(kwargs)
            tool_name = validated["tool_name"]
            arguments: Dict[str, Any] = validated.get("arguments") or {}

            from config import SETTINGS
            from mcp.registry import initialize_mcp_servers
            from tools.base import get_tool_registry

            if SETTINGS.mcp.enabled:
                await initialize_mcp_servers()

            tool = get_tool_registry().get(tool_name)
            if tool is None:
                return SkillResult(
                    success=False,
                    error=f"未找到 MCP 工具: {tool_name}",
                    metadata={"tool_name": tool_name},
                )

            result = await tool.arun(**arguments)
            return SkillResult(
                success=True,
                data=result,
                metadata={"tool_name": tool_name, "arguments": arguments},
            )
        except Exception as e:
            return SkillResult(success=False, error=str(e))

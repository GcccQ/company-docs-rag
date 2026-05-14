"""MCP 工具到 LangChain 工具的转换器。"""
from __future__ import annotations

from typing import Any, Dict, Optional

from langchain_core.tools import StructuredTool

from .base import BaseTool, ToolMetadata, ToolParameter


def mcp_to_langchain_tool(mcp_tool: Dict[str, Any]) -> StructuredTool:
    """将 MCP 工具定义转换为 LangChain StructuredTool。

    Args:
        mcp_tool: MCP 工具定义，格式如：
            {
                "name": "read_file",
                "description": "读取文件内容",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "文件路径"}
                    },
                    "required": ["path"]
                }
            }

    Returns:
        LangChain StructuredTool 实例
    """
    name = mcp_tool.get("name", "unknown")
    description = mcp_tool.get("description", "")
    input_schema = mcp_tool.get("inputSchema", {})

    # 解析参数
    properties = input_schema.get("properties", {})
    required = input_schema.get("required", [])

    # 构建 LangChain 工具的参数字典
    args_schema = {}
    for param_name, param_def in properties.items():
        param_type = param_def.get("type", "string")
        param_desc = param_def.get("description", "")
        is_required = param_name in required

        # 简化类型映射
        if param_type == "string":
            args_schema[param_name] = (str, param_desc)
        elif param_type in ["number", "integer"]:
            args_schema[param_name] = (int, param_desc)
        elif param_type == "boolean":
            args_schema[param_name] = (bool, param_desc)
        else:
            args_schema[param_name] = (Any, param_desc)

    # 创建执行函数（占位符，实际调用由 MCP Client 处理）
    def func(**kwargs):
        raise NotImplementedError(
            f"MCP 工具 {name} 需要通过 MCPClient 调用"
        )

    return StructuredTool(
        name=name,
        description=description,
        func=func,
        args_schema=args_schema,
    )


def tool_to_langchain(tool: BaseTool) -> StructuredTool:
    """将 BaseTool 转换为 LangChain StructuredTool。"""

    # 构建参数 schema
    args_schema = {}
    for param in tool.metadata.parameters:
        if param.type == "string":
            param_type = str
        elif param.type in ["number", "integer"]:
            param_type = int
        elif param.type == "boolean":
            param_type = bool
        else:
            param_type = Any

        args_schema[param.name] = (param_type, param.description)

    return StructuredTool(
        name=tool.metadata.name,
        description=tool.metadata.description,
        func=tool.run,
        coroutine=tool.arun,
        args_schema=args_schema,
    )

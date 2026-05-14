# RAG 系统扩展使用指南

本文档介绍如何使用扩展后的 RAG 系统的新功能。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

在 `.env` 文件中添加以下配置：

```env
# MCP 功能（可选）
MCP_ENABLED=false
MCP_TIMEOUT=30

# Agent 功能（可选）
AGENT_ENABLED=false
AGENT_MAX_ITERATIONS=10
AGENT_VERBOSE=false

# 自定义 Skills 目录
SKILLS_DIR=./skills/custom
```

## 功能模块

### 1. Skills 系统

Skills 是可复用的任务单元，比 Tool 更高层。

#### 使用内置 Skills

```python
from skills import get_skill

# 知识库搜索
search_skill = get_skill("knowledge_search")
result = search_skill.execute(query="请假流程", top_k=5)

if result.success:
    print(f"找到 {result.data['count']} 条结果")
    for item in result.data["results"]:
        print(item["content"])
else:
    print(f"错误: {result.error}")
```

#### 内置 Skills 列表

- **knowledge_search**: 在知识库中搜索相关文档
- **document_summarize**: 生成文档摘要
- **content_analyze**: 分析文档内容，提取关键词、主题、实体

#### 创建自定义 Skill

在 `skills/custom/` 目录下创建 Python 文件，系统会自动加载。详见 `skills/custom/README.md`。

### 2. MCP 集成

MCP（Model Context Protocol）允许调用外部工具服务器。

#### 配置 MCP 服务器

```python
import asyncio
from mcp.client import get_mcp_manager
from mcp.registry import get_mcp_tool_registry

async def setup_mcp():
    manager = get_mcp_manager()
    
    # 添加文件系统服务器
    await manager.add_server(
        "filesystem",
        {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/dir"],
        }
    )
    
    # 注册工具到全局注册表
    client = manager.get_client("filesystem")
    tool_registry = get_mcp_tool_registry()
    count = tool_registry.register_from_client(client, "filesystem")
    print(f"注册了 {count} 个工具")

asyncio.run(setup_mcp())
```

### 3. 工具注册表

统一管理所有工具（RAG、MCP、Skills）。

```python
from tools.base import get_tool_registry

registry = get_tool_registry()

# 列出所有工具
tools = registry.list_tools()
for tool in tools:
    print(f"{tool.metadata.name}: {tool.metadata.description}")

# 按分类列出
rag_tools = registry.list_tools(category="rag")
mcp_tools = registry.list_tools(category="mcp")

# 搜索工具
results = registry.search("search")
```

## 运行示例

```bash
python examples.py
```

## 向后兼容

所有原有功能保持不变：

```python
# 原有的 RAG 查询仍然可用
from rag.chain import build_rag_chain

chain = build_rag_chain()
answer = chain.ask("公司的请假流程是什么？")
print(answer.answer)
```

## 下一步

- 查看 [ARCHITECTURE.md](ARCHITECTURE.md) 了解架构设计
- 查看 [examples.py](examples.py) 了解更多使用示例
- 在 `skills/custom/` 目录创建自定义 Skills
- 配置 MCP 服务器扩展系统能力

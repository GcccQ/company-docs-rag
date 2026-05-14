# RAG 系统架构扩展方案

## 目标
将现有的基础 RAG 系统扩展为支持 MCP 和 Skills 的智能检索平台

## 核心扩展

### 1. MCP 集成（作为外部工具调用接口）
- **MCP Client**: 调用外部 MCP 服务器（文件系统、数据库、API 等）
- **工具发现**: 自动发现和注册 MCP 工具
- **统一调用接口**: 将 MCP 工具包装为 LangChain Tools

### 2. Skills 系统
- **预定义 Skills**: 常用检索模板和工作流
- **自定义 Skills**: 用户可编写 Python 函数作为 Skill
- **多步骤工作流**: 支持 Skill 组合和链式调用
- **Agent 能力**: 基于 LangGraph 的智能规划和执行

### 3. 架构层次

```
┌─────────────────────────────────────────────────────────┐
│                    Web UI (Streamlit)                    │
│              + CLI Interface (Typer/Click)               │
└─────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────┐
│                    Agent Orchestrator                    │
│              (LangGraph State Machine)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ Planner  │→ │ Executor │→ │ Reviewer │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ↓                   ↓                   ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Skills Layer │  │  MCP Client  │  │  RAG Engine  │
│              │  │              │  │              │
│ • 预定义     │  │ • 工具发现   │  │ • 向量检索   │
│ • 自定义     │  │ • 协议适配   │  │ • 重排序     │
│ • 工作流     │  │ • 调用管理   │  │ • 生成       │
└──────────────┘  └──────────────┘  └──────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ↓
                  ┌──────────────────┐
                  │  Tool Registry   │
                  │  (统一工具注册)  │
                  └──────────────────┘
```

## 新增目录结构

```
sanjiaoshi_rag/
├── app.py                      # Streamlit 前端（保留）
├── cli.py                      # 新增：CLI 入口
├── config.py                   # 扩展配置
├── agent/                      # 新增：Agent 核心
│   ├── __init__.py
│   ├── graph.py                # LangGraph 状态机
│   ├── planner.py              # 任务规划器
│   ├── executor.py             # 执行器
│   └── state.py                # 状态定义
├── mcp/                        # 新增：MCP 集成
│   ├── __init__.py
│   ├── client.py               # MCP 客户端
│   ├── registry.py             # 工具注册表
│   └── adapters/               # MCP 服务器适配器
│       ├── filesystem.py
│       ├── database.py
│       └── web.py
├── skills/                     # 新增：Skills 系统
│   ├── __init__.py
│   ├── base.py                 # Skill 基类
│   ├── registry.py             # Skill 注册表
│   ├── builtin/                # 内置 Skills
│   │   ├── search.py           # 知识库搜索
│   │   ├── summarize.py        # 文档摘要
│   │   └── analyze.py          # 内容分析
│   └── custom/                 # 用户自定义 Skills
│       └── README.md
├── rag/                        # 现有 RAG 模块（增强）
│   ├── chain.py                # 扩展：支持 Tool 调用
│   ├── reranker.py             # 新增：重排序
│   └── ...
└── tools/                      # 新增：工具层
    ├── __init__.py
    ├── base.py                 # 工具基类
    └── converters.py           # MCP → LangChain Tool 转换
```

## 实现步骤

### Phase 1: 基础架构（1-2天）
1. 创建新的目录结构
2. 实现工具注册表（Tool Registry）
3. 定义 Skill 基类和注册机制
4. 扩展配置系统

### Phase 2: MCP 集成（2-3天）
1. 实现 MCP Client（基于 `mcp` Python SDK）
2. 实现工具发现和动态加载
3. 编写 MCP Tool → LangChain Tool 适配器
4. 实现常用 MCP 服务器适配器（文件系统、SQLite）

### Phase 3: Skills 系统（2-3天）
1. 实现内置 Skills（搜索、摘要、分析）
2. 实现自定义 Skill 加载机制
3. 实现多步骤工作流编排
4. 添加 Skill 参数验证和错误处理

### Phase 4: Agent 能力（3-4天）
1. 基于 LangGraph 构建状态机
2. 实现任务规划器（Planner）
3. 实现执行器（Executor）
4. 实现反思和自我修正机制
5. 集成 RAG + MCP + Skills

### Phase 5: UI/CLI 更新（1-2天）
1. 更新 Streamlit UI 支持 Agent 交互
2. 实现 CLI 接口（Typer）
3. 添加工作流可视化
4. 添加调试和日志界面

### Phase 6: 测试和文档（1-2天）
1. 编写单元测试
2. 编写集成测试
3. 更新 README 和使用文档
4. 编写示例 Skills

## 技术栈

### 新增依赖
```
langgraph>=0.2.0          # Agent 状态机
mcp>=1.0.0                # MCP Python SDK
typer>=0.12.0             # CLI 框架
pydantic>=2.0.0           # 数据验证
tenacity>=8.0.0           # 重试机制
```

### 可选增强
```
sentence-transformers     # 已有（Reranker 可用）
rank-bm25                 # BM25 混合检索
redis                     # 缓存层
```

## 关键设计决策

### 1. 工具统一抽象
所有工具（RAG、MCP、Skills）都实现统一的 `Tool` 接口，便于 Agent 调用

### 2. 状态管理
使用 LangGraph 的状态机管理复杂工作流，支持：
- 条件分支
- 循环执行
- 错误恢复
- 人工介入

### 3. 可扩展性
- Skills 支持热加载
- MCP 服务器可动态添加
- Agent 策略可配置

### 4. 向后兼容
保留原有的简单 RAG 接口，高级功能可选启用

## 示例用法

### 简单 RAG（保持不变）
```python
from rag.chain import build_rag_chain
chain = build_rag_chain()
answer = chain.ask("公司请假流程是什么？")
```

### 使用 Skills
```python
from skills import get_skill
search_skill = get_skill("knowledge_search")
result = search_skill.run(query="请假流程", top_k=5)
```

### Agent 模式
```python
from agent import Agent
agent = Agent()
result = agent.run(
    "分析所有关于请假的文档，生成一份完整的请假指南，并保存为 PDF"
)
```

### CLI
```bash
# 简单查询
python cli.py ask "公司请假流程"

# 执行 Skill
python cli.py skill run knowledge_search --query "请假流程"

# Agent 模式
python cli.py agent "分析请假文档并生成指南"
```

## 下一步

请确认这个方案是否符合你的预期，我将开始实现。你可以选择：
1. 全部实现（预计 10-15 天）
2. 分阶段实现（先做 Phase 1-3）
3. 调整某些设计细节

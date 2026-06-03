# 企业私有知识库 RAG 问答系统

本项目是一个面向企业内部文档的私有知识库问答系统，基于 RAG（Retrieval Augmented Generation，检索增强生成）实现文档上传、解析、向量入库、语义检索、混合检索、重排序、LLM 问答、文件入库追踪、Skills 扩展和 MCP 工具接入。

项目目标是将企业内部 PDF、Word、Markdown、Excel、CSV、TXT 等文档统一整理成可检索、可问答、可扩展的知识库，并通过 Streamlit 前端提供交互式使用体验。

## 项目核心能力

- **企业文档问答**: 将内部文档入库后，用户可以通过自然语言提问，系统基于检索到的文档片段生成回答。
- **多格式文档解析**: 支持 PDF、DOCX、TXT、Markdown、CSV、Excel 等常见企业文档格式。
- **中文友好切分**: 文本切分规则考虑中文标点和语义边界，尽量保持 chunk 内容完整。
- **本地向量库**: 使用 Chroma 持久化存储文档向量，适合私有化知识库场景。
- **混合检索**: 支持向量检索和 BM25 关键词检索结合，兼顾语义召回和关键词精确匹配。
- **Reranker 重排序**: 支持对召回结果进行二次重排序，提高上下文相关性。
- **文件追踪**: 记录文件 hash、大小、修改时间、chunk 数量和入库时间，避免重复入库和脏数据残留。
- **Skills 扩展**: 将知识库搜索、总结、分析、MCP 工具调用等能力封装为可复用 Skill。
- **MCP 工具接入**: 支持通过 MCP Server 暴露外部工具，并注册到项目统一工具系统。
- **Streamlit 前端**: 提供文档上传、入库、文件管理、参数配置、聊天问答、Skills 和 MCP 工具展示。

## 技术栈

- **语言**: Python
- **前端**: Streamlit
- **RAG 框架**: LangChain
- **向量数据库**: Chroma
- **LLM 接入**: OpenAI-compatible API，例如 DeepSeek 兼容接口
- **Embedding**: HuggingFace 本地模型或 OpenAI-compatible Embedding API
- **关键词检索**: BM25
- **重排序**: BGE reranker
- **工具协议**: MCP stdio JSON-RPC
- **配置管理**: `.env` + `config.py`

## 整体工作流程

### 文档入库流程

```text
用户上传/放置文档
    ↓
rag.loader 加载 PDF、Word、TXT、Markdown、CSV、Excel
    ↓
rag.splitter 按中文友好规则切分文档
    ↓
rag.embedder 生成 Embedding 向量
    ↓
rag.vectorstore 写入 Chroma 向量库
    ↓
rag.file_tracker 记录文件入库状态
```

### 问答流程

```text
用户在 Streamlit 输入问题
    ↓
rag.chain 构建 RAG 问答链
    ↓
向量检索 / 混合检索召回相关 chunk
    ↓
可选 reranker 对结果重排序
    ↓
将上下文和问题拼接为 Prompt
    ↓
调用 LLM 生成答案
    ↓
前端展示答案和来源文档
```

### MCP 工具流程

```text
mcp_servers.json 配置 MCP Server
    ↓
mcp.client 启动 MCP Server 子进程
    ↓
通过 stdio JSON-RPC 获取 tools/list
    ↓
mcp.registry 将 MCP 工具注册到统一 Tool Registry
    ↓
Streamlit 侧边栏展示工具
    ↓
Skills 可通过 mcp_tool_call 调用 MCP 工具
```

## 根目录文件说明

- **`app.py`**: Streamlit 前端入口，负责页面布局、文档上传、入库、聊天问答、检索参数配置、文件管理、Skills 展示和 MCP 工具展示。
- **`config.py`**: 全局配置中心，负责从 `.env` 读取 LLM、Embedding、向量库、文档目录、文件追踪、MCP 和 Agent 配置。
- **`requirements.txt`**: 项目 Python 依赖列表。
- **`.env`**: 本地真实环境变量文件，包含 API Key 等敏感信息，不应提交到 Git。
- **`.env.example`**: 环境变量模板，用于说明项目需要的配置项。
- **`.gitignore`**: Git 忽略规则，用于排除 `.env`、虚拟环境、缓存、向量库、模型、日志等运行产物。
- **`mcp_servers.json`**: 本地 MCP Server 配置文件，当前默认启用只读知识库文件 MCP 服务。
- **`mcp_servers.example.json`**: MCP Server 配置模板。
- **`README.md`**: 项目说明文档。

## 目录结构与职责

### `rag/`

RAG 核心模块，负责文档加载、切分、向量化、检索、重排序和问答链。

- **`loader.py`**: 文档加载模块，支持 PDF、DOCX、TXT、Markdown、CSV、Excel。
- **`splitter.py`**: 文档切分模块，使用中文友好的分隔符进行递归切分。
- **`embedder.py`**: Embedding 工厂，支持 HuggingFace 本地模型和 OpenAI-compatible Embedding API。
- **`vectorstore.py`**: Chroma 向量库封装，支持构建、加载、重置和按来源删除向量。
- **`chain.py`**: RAG 问答链，封装检索、Prompt 构造、LLM 调用和答案返回。
- **`hybrid_retriever.py`**: 混合检索模块，将 BM25 关键词检索与向量检索结果融合。
- **`reranker.py`**: 重排序模块，用于提升召回文档的相关性排序。
- **`file_tracker.py`**: 文件追踪模块，记录已入库文件的 hash、大小、修改时间和 chunk 数量。

### `mcp/`

MCP 集成模块，负责连接 MCP Server 并将外部工具注册进项目。

- **`client.py`**: MCP stdio 客户端，负责启动 Server 子进程、发送 JSON-RPC 请求、获取工具列表和调用工具。
- **`registry.py`**: MCP 工具注册器，将 MCP 工具适配为项目统一 Tool，并支持 `server.tool` 命名空间。
- **`adapters/`**: MCP 适配器扩展目录，预留给后续更多协议或工具适配。

### `mcp_servers/`

本地 MCP Server 目录，存放项目自定义 MCP 服务。

- **`kb_file_server.py`**: 只读知识库文件 MCP Server，适合学习 MCP 的最小业务化示例。

当前 `kb_file_server.py` 提供 4 个 MCP 工具:

- **`kb_file.list_documents`**: 列出 `data/documents/` 下的知识库文件，可按扩展名过滤。
- **`kb_file.read_text_document`**: 读取 `txt`、`md`、`markdown`、`csv` 文本类文档。
- **`kb_file.get_tracker_summary`**: 读取 `db/file_tracker.json`，返回已入库文件数量和 chunk 总数。
- **`kb_file.project_status`**: 返回知识库目录、向量库、追踪文件和 MCP 配置状态。

该 MCP 服务是只读设计，不会删除、修改或入库文档，适合作为学习 MCP 请求、响应、工具注册和工具调用链路的示例。

### `skills/`

Skills 扩展系统，用于将业务能力封装成可复用模块。

- **`base.py`**: Skill 基类、参数结构和执行结果结构。
- **`registry.py`**: Skill 注册表，负责加载内置 Skill 和自定义 Skill。
- **`builtin/`**: 内置 Skills，包括知识库搜索、文档总结、内容分析和 MCP 工具调用。
- **`custom/`**: 用户自定义 Skill 目录，后续业务扩展能力优先放在这里。

### `tools/`

统一工具抽象层。

- **`base.py`**: Tool 基类和 Tool Registry。
- **`converters.py`**: Tool 与其他调用格式之间的转换工具，便于后续对接 Agent 或函数调用。

### `scripts/`

命令行维护脚本目录。

- **`ingest.py`**: 命令行文档入库脚本，支持指定文件或目录，支持重置向量库。
- **`reingest.py`**: 清空向量库后重新入库，适合重建知识库。
- **`reingest_simple.py`**: 简化版重新入库脚本，输出更简单，适合调试。
- **`download_model.py`**: 下载本地 Embedding 模型到 `models/`。
- **`fix_embedding.py`**: 辅助切换到 OpenAI-compatible Embedding API 配置。
- **`examples.py`**: RAG 和 Skills 的基础使用示例。

### `agent/`

Agent 能力预留目录。

当前项目已经具备 Agent 配置结构，后续可以扩展为:

- 工具调用 Agent
- 多步推理 Agent
- LangGraph 工作流
- RAG + MCP Tool Use 智能体

### `data/`

原始知识文档目录。

建议将企业内部制度、说明文档、业务资料、FAQ、Excel 表格等放入:

```text
data/documents/
```

### `db/`

运行时数据库目录。

通常包含:

- Chroma 向量库数据
- `file_tracker.json` 文件追踪记录

该目录属于运行产物，一般不提交到 Git。

### `models/`

本地模型目录。

用于存放:

- 本地 Embedding 模型
- reranker 模型
- 其他离线模型文件

### `logs/`

日志目录，用于保存运行日志和调试日志。

## 核心配置说明

项目通过 `.env` 管理运行配置，主要包括:

```env
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=

EMBEDDING_TYPE=
EMBEDDING_MODEL=
EMBEDDING_BASE_URL=
EMBEDDING_API_KEY=

VECTOR_DB_DIR=./db/chroma
DOCS_DIR=./data/documents
TRACKER_FILE=./db/file_tracker.json

MCP_ENABLED=true
MCP_SERVERS_CONFIG=./mcp_servers.json
MCP_TIMEOUT=30
```

如果 MCP 工具在前端显示未启用，需要确认 `.env` 中只有一组 MCP 配置，并且最后生效的是:

```env
MCP_ENABLED=true
```

修改 `.env` 后需要重启 Streamlit。

## 运行方式

### 安装依赖

```powershell
pip install -r requirements.txt
```

### 启动前端

```powershell
streamlit run app.py
```

### 命令行入库

```powershell
python scripts/ingest.py
```

### 重建知识库

```powershell
python scripts/reingest.py
```

## MCP 使用说明

当前项目已经接入一个轻量级 MCP Server:

```text
mcp_servers/kb_file_server.py
```

配置位于:

```text
mcp_servers.json
```

启用后，Streamlit 侧边栏会展示:

```text
kb_file.list_documents
kb_file.read_text_document
kb_file.get_tracker_summary
kb_file.project_status
```

这些工具当前主要在前端侧边栏展示注册结果，也可以通过 Skills 调用。

示例:

```python
from skills import get_skill

skill = get_skill("mcp_tool_call")
result = skill.execute(
    tool_name="kb_file.project_status",
    arguments={}
)

print(result.success)
print(result.data)
```

## 项目亮点

- **完整 RAG Pipeline**: 实现从文档解析、切分、Embedding、向量入库、检索、Prompt 构造到 LLM 生成的完整链路。
- **企业私有化部署思路**: 使用本地 Chroma 向量库和可配置模型服务，适合企业内部知识库场景。
- **中文文档适配**: 针对中文标点和语义边界优化切分策略，提升 chunk 可读性和召回质量。
- **多格式文档支持**: 覆盖 PDF、Word、TXT、Markdown、CSV、Excel 等企业常见文档。
- **混合检索增强**: 支持 BM25 与向量检索融合，改善专有名词、制度编号、关键词类问题的召回效果。
- **Reranker 提升相关性**: 支持对初召回结果进行二次排序，提升最终上下文质量。
- **文件追踪与一致性维护**: 通过 FileTracker 记录文件状态，减少重复入库，并支持文件删除与向量库同步。
- **模块化工程结构**: RAG、MCP、Skills、Tools、Scripts 等模块职责清晰，便于维护和扩展。
- **MCP 工具协议实践**: 实现本地知识库 MCP Server，并将 MCP 工具注册到统一工具系统和 Skills 调用链路。
- **可扩展 Skills 系统**: 支持内置 Skill 和自定义 Skill，便于继续扩展总结、分析、工具调用等能力。

## 简历表述参考

```text
企业私有知识库 RAG 问答系统
技术栈: Python, LangChain, Chroma, Streamlit, HuggingFace, OpenAI-compatible API, BM25, MCP

- 基于 LangChain 构建企业文档 RAG 问答系统，实现文档解析、文本切分、Embedding、向量入库、相似度检索和 LLM 生成完整链路。
- 使用 Chroma 搭建本地向量数据库，支持企业知识私有化存储和检索。
- 支持 PDF、Word、Markdown、CSV、Excel 等多格式文档解析，并针对中文语义优化文本切分策略。
- 实现 BM25 + 向量检索的混合检索机制，并引入 reranker 对召回结果进行重排序，提升问答相关性。
- 设计 FileTracker 文件追踪机制，记录文件 hash、修改时间和 chunk 数量，解决重复入库和向量库脏数据问题。
- 基于 Streamlit 实现可视化知识库管理界面，支持文档上传、入库、删除、检索参数配置和问答交互。
- 设计 Skills 扩展系统和统一 Tool Registry，支持知识库搜索、文档总结、内容分析等能力插件化扩展。
- 集成轻量级知识库 MCP Server，将文档列表、文本读取、入库追踪摘要和项目健康检查封装为标准 MCP 工具。
```

## 目录维护规则

- **RAG 核心能力**: 放在 `rag/`。
- **MCP 客户端和注册逻辑**: 放在 `mcp/`。
- **本地 MCP Server**: 放在 `mcp_servers/`。
- **业务扩展能力**: 优先放在 `skills/custom/`。
- **命令行维护任务**: 放在 `scripts/`。
- **运行期数据**: 放在 `data/`、`db/`、`logs/` 或 `models/`。
- **敏感配置**: 放在 `.env`，不要提交到 Git。

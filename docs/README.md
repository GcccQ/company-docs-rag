# 📚 企业私有知识库 RAG 问答系统

基于 **RAG(检索增强生成)** 技术搭建的企业内部知识库问答系统,支持上传公司文档,通过自然语言进行精准问答,所有回答都**严格基于已入库内容**并附带引用来源。

## ✨ 核心特性

- 🔌 **LLM 灵活切换**:OpenAI 兼容协议,支持 DeepSeek / 通义千问 / OpenAI / 本地 Ollama,只改 `.env` 即可切换。
- 🇨🇳 **中文友好**:默认使用本地 `BAAI/bge-small-zh-v1.5` 中文向量模型,数据不出本地;可一键换 OpenAI Embedding。
- 📂 **多格式入库**:PDF、Word(.docx)、TXT、Markdown、CSV、Excel(.xlsx)。
- 🔎 **可溯源回答**:每次回答附带引用文档片段、文件名、页码、相似度分数。
- 💾 **本地持久化**:Chroma 向量库本地存储,知识不丢失。
- 🌊 **流式输出**:Streamlit 前端支持打字机效果。
- 🛠️ **CLI + Web 双入口**:既可命令行批量入库,也可 Web 上传管理。

## 🏗️ 项目结构

```
sanjiaoshi_rag/
├── app.py                  # Streamlit 前端
├── config.py               # 全局配置(读取 .env)
├── requirements.txt
├── .env.example            # 环境变量模板(复制为 .env 后填入)
├── rag/                    # RAG 核心包
│   ├── loader.py           # 多格式文档加载
│   ├── splitter.py         # 中文友好递归切分
│   ├── embedder.py         # Embedding 工厂
│   ├── vectorstore.py      # Chroma 封装
│   └── chain.py            # 检索 + 生成问答链
├── scripts/
│   └── ingest.py           # CLI 入库工具
├── data/documents/         # 原始文档存放
└── db/chroma/              # 向量库(自动生成)
```

## 🚀 快速开始

### 1. 准备环境(Python 3.10+)

```powershell
# 在项目根目录
python -m venv .venv
.\.venv\Scripts\activate

pip install -r requirements.txt
```

> 💡 首次安装较慢,因为会下载 PyTorch / sentence-transformers。
> 如果只想用 OpenAI Embedding(不下本地模型),可在 `.env` 中把 `EMBEDDING_TYPE=openai`,但仍需 `pip install` 全部依赖。

### 2. 配置环境变量

```powershell
copy .env.example .env
# 然后编辑 .env,至少填入 LLM_API_KEY
```

最小化配置示例(使用 DeepSeek):

```env
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-你的key
LLM_MODEL=deepseek-chat
```

### 3. 入库:把文档喂给知识库

**方式一:命令行(适合批量)**

把文档放进 `data/documents/` 目录(或子目录),然后:

```powershell
python scripts/ingest.py
```

也可以指定路径,或清空重建:

```powershell
python scripts/ingest.py D:\公司制度
python scripts/ingest.py --reset data\documents
```

**方式二:Web 界面上传**

在第 4 步启动后,从侧边栏拖入文件即可。

### 4. 启动 Web 问答界面

```powershell
streamlit run app.py
```

浏览器自动打开 `http://localhost:8501`,即可开始提问。

## 🔧 关键参数

在 `.env` 中可调:

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `CHUNK_SIZE` | 500 | 文本切分块大小(字符数) |
| `CHUNK_OVERLAP` | 50 | 块之间重叠字符数,防止语义断裂 |
| `RETRIEVAL_TOP_K` | 4 | 每次检索召回的片段数 |
| `SCORE_THRESHOLD` | 0.0 | 相似度阈值,低于则丢弃 |
| `EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 可换 `bge-large-zh-v1.5` 提升精度,或 `bge-m3` 多语言 |

## 🧠 切换不同的 LLM

只需替换 `.env` 中 LLM 三件套(`LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`):

| 服务 | base_url | model 示例 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` |
| 本地 Ollama | `http://localhost:11434/v1` | `qwen2.5:7b` |

## 🔒 数据隐私

- 默认 Embedding 模型是**本地运行**的,文档内容不会经过任何第三方。
- 只有最终 Prompt(检索到的片段 + 用户问题)会发送到 LLM API。
- 如需**完全离线**,可把 LLM 也指向本地 Ollama。

## ❓ 常见问题

**Q1: 启动时卡在 "正在加载 Embedding 模型"?**
首次运行需从 HuggingFace 下载模型(约 100MB)。国内网络慢可设置镜像:

```powershell
$env:HF_ENDPOINT="https://hf-mirror.com"
streamlit run app.py
```

**Q2: 提示 `LLM_API_KEY 未设置`?**
请检查 `.env` 是否在项目根目录,变量是否填好。

**Q3: 想清空知识库重新入库?**
- Web 端:侧边栏点 "🗑️ 清空向量库"。
- 命令行:`python scripts/ingest.py --reset`。

**Q4: 检索结果不相关怎么办?**
- 增大 `CHUNK_SIZE`(如 800)或减小(如 300)以适配文档结构。
- 提高 `RETRIEVAL_TOP_K`(如 6~8)。
- 把 `EMBEDDING_MODEL` 换成更强的 `BAAI/bge-large-zh-v1.5` 并重新入库。

## 🗺️ 后续可扩展方向

- 加入 **BM25 + 向量混合检索**(`EnsembleRetriever`)
- 接入 **Reranker**(如 `bge-reranker-v2-m3`)二次精排
- 支持**多用户 / 多知识库**(按 `collection_name` 隔离)
- 接入 **Milvus / Qdrant** 替换 Chroma 以支持大规模数据
- 加入**对话历史压缩**与多轮上下文重写

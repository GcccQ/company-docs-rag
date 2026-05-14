# 混合检索和 Reranker 功能更新

## 新增功能

### 1. 混合检索（BM25 + 向量检索）

结合关键词检索（BM25）和语义检索（向量），提升检索准确率。

**在 Streamlit UI 中：**
- 侧边栏 → 高级检索 → 勾选"混合检索 (BM25 + 向量)"
- 点击"应用设置"

### 2. Reranker 重排序

使用 BGE Reranker 模型对检索结果进行二次精排，提高相关性。

**在 Streamlit UI 中：**
- 侧边栏 → 高级检索 → 勾选"Reranker 重排序"
- 点击"应用设置"

### 3. Skills 系统集成

Streamlit UI 现在显示已加载的 Skills

## 新增文件

- rag/hybrid_retriever.py - 混合检索实现
- rag/reranker.py - Reranker 实现
- app.py - 更新的 Streamlit UI

## 安装新依赖

pip install -r requirements.txt

新增依赖：rank-bm25>=0.2.2

## 性能对比

纯向量检索 < 混合检索 < 混合检索 + Reranker

## 注意事项

1. 混合检索初始化：首次使用需要几秒钟构建 BM25 索引
2. Reranker 性能：建议 CPU 环境 Top-K 设置为 4-6
3. 内存占用：Reranker 模型约占用 500MB-1GB 内存

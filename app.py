"""Streamlit 前端:企业知识库问答 + 文档管理 + Skills。

启动: streamlit run app.py
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path

import streamlit as st

from config import SETTINGS
from rag.chain import build_rag_chain
from rag.embedder import build_embeddings
from rag.loader import load_documents
from rag.splitter import split_documents
from rag.vectorstore import build_vectorstore, delete_documents_by_sources
from rag.file_tracker import FileTracker
from skills import get_skill_registry
from mcp.registry import get_mcp_tool_registry, initialize_mcp_servers_sync

st.set_page_config(
    page_title="企业知识库 RAG 问答",
    page_icon="📚",
    layout="wide",
)


@st.cache_resource(show_spinner="正在加载 Embedding 模型,首次启动会下载模型...")
def get_embeddings():
    return build_embeddings()


@st.cache_resource(show_spinner="正在初始化 RAG 问答链...")
def get_chain(use_hybrid=False, use_reranker=False):
    return build_rag_chain(use_hybrid=use_hybrid, use_reranker=use_reranker)


def reset_chain_cache():
    get_chain.clear()


@st.cache_resource(show_spinner="正在连接 MCP 服务器...")
def get_mcp_status():
    return initialize_mcp_servers_sync()


def reset_mcp_cache():
    get_mcp_status.clear()


def sidebar():
    st.sidebar.title("📚 知识库管理")

    st.sidebar.markdown("**LLM**: `{}`".format(SETTINGS.llm.model))
    st.sidebar.markdown("**Embedding**: `{}`".format(SETTINGS.embedding.model))
    st.sidebar.markdown("**向量库**: `{}`".format(SETTINGS.vector_db_dir.name))
    st.sidebar.divider()

    st.sidebar.subheader("📤 上传文档入库")
    uploaded = st.sidebar.file_uploader(
        "支持 PDF / Word / TXT / Markdown / CSV / Excel",
        type=["pdf", "docx", "txt", "md", "markdown", "csv", "xlsx", "xls"],
        accept_multiple_files=True,
    )
    col1, col2 = st.sidebar.columns(2)
    reset_db = col1.checkbox("清空重建", value=False, help="勾选后会先删除已有向量库")
    do_ingest = col2.button("开始入库", type="primary", use_container_width=True)

    if do_ingest:
        if not uploaded:
            st.sidebar.warning("请先选择文件。")
        else:
            ingest_uploaded(uploaded, reset=reset_db)

    st.sidebar.divider()

    st.sidebar.subheader("⚙️ 检索参数")
    st.session_state.setdefault("top_k", SETTINGS.top_k)
    st.session_state.setdefault("score_threshold", SETTINGS.score_threshold)
    st.session_state.setdefault("use_hybrid", False)
    st.session_state.setdefault("use_reranker", False)

    st.session_state.top_k = st.sidebar.slider("Top-K", 1, 10, st.session_state.top_k)
    st.session_state.score_threshold = st.sidebar.slider(
        "相似度阈值", 0.0, 1.0, float(st.session_state.score_threshold), 0.05
    )

    with st.sidebar.expander("🔬 高级检索"):
        st.session_state.use_hybrid = st.checkbox(
            "混合检索 (BM25 + 向量)",
            value=st.session_state.use_hybrid,
            help="结合关键词检索和语义检索"
        )
        st.session_state.use_reranker = st.checkbox(
            "Reranker 重排序",
            value=st.session_state.use_reranker,
            help="使用 BGE Reranker 对结果重排序"
        )

        if st.session_state.use_hybrid or st.session_state.use_reranker:
            if st.button("应用设置", use_container_width=True):
                reset_chain_cache()
                st.success("设置已应用，请重新提问")

    st.sidebar.divider()

    # 显示已入库文件列表
    with st.sidebar.expander("📁 已入库文件"):
        tracker = FileTracker(SETTINGS.tracker_file)
        records = tracker.get_all_records()

        if not records:
            st.caption("暂无已入库文件")
        else:
            st.caption(f"共 {len(records)} 个文件")
            for record in sorted(records, key=lambda r: r.ingested_at, reverse=True):
                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"**{record.file_name}**")
                    st.caption(f"  • 文档块: {record.chunk_count}")
                    st.caption(f"  • 入库时间: {record.ingested_at[:19]}")
                    st.caption(f"  • 文件大小: {record.file_size / 1024:.1f} KB")

                with col2:
                    # 删除按钮
                    if st.button("🗑️", key=f"del_{record.file_path}", help="删除此文件记录"):
                        embeddings = get_embeddings()
                        delete_documents_by_sources([record.file_path], embeddings)
                        tracker.remove_file(Path(record.file_path))
                        reset_chain_cache()
                        st.success(f"已删除 {record.file_name} 的记录和向量数据")
                        st.rerun()

    st.sidebar.divider()

    with st.sidebar.expander("🔌 MCP 工具"):
        st.caption(f"状态: {'已启用' if SETTINGS.mcp.enabled else '未启用'}")
        st.caption(f"配置文件: `{SETTINGS.mcp.servers_config_file.name}`")

        if not SETTINGS.mcp.enabled:
            st.info("MCP 未启用。请在 `.env` 中设置 `MCP_ENABLED=true`。")
        elif not SETTINGS.mcp.servers:
            st.info("尚未配置 MCP Server。请编辑 `mcp_servers.json`。")
        else:
            st.write(f"已配置 {len(SETTINGS.mcp.servers)} 个 MCP Server:")
            for name, cfg in SETTINGS.mcp.servers.items():
                state = "停用" if not cfg.get("enabled", True) else "待连接"
                st.caption(f"• **{name}** · {state}")

            if st.button("连接/刷新 MCP", use_container_width=True):
                with st.spinner("正在连接 MCP 服务器..."):
                    reset_mcp_cache()
                    st.session_state.mcp_status = get_mcp_status()
                    st.success("MCP 连接完成！")

            status = st.session_state.get("mcp_status")
            if status:
                # 显示调试信息
                st.caption(f"调试信息: {status}")

                for name, info in status.get("servers", {}).items():
                    if info.get("disabled"):
                        st.caption(f"⏸️ {name}: 已停用")
                    else:
                        st.caption(
                            f"✅ {name}: 发现 {info.get('tools', 0)} 个工具, 注册 {info.get('registered', 0)} 个"
                        )
                for name, error in status.get("errors", {}).items():
                    st.error(f"{name}: {error}")

            tools = get_mcp_tool_registry().list_mcp_tools()
            if tools:
                st.write(f"已注册 {len(tools)} 个 MCP 工具:")
                for tool in tools:
                    st.caption(f"• `{tool.metadata.name}` - {tool.metadata.description}")
            else:
                st.caption("暂无已注册 MCP 工具。")

    st.sidebar.divider()

    # Skills 管理
    with st.sidebar.expander("🛠️ Skills 管理"):
        registry = get_skill_registry()
        skills = registry.list_skills()
        st.write(f"已加载 {len(skills)} 个 Skills:")
        
        # 初始化 Skills 状态
        if "enabled_skills" not in st.session_state:
            st.session_state.enabled_skills = {skill.metadata.name: True for skill in skills}
        
        # 为每个 Skill 添加开关
        for skill in skills:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.caption(f"• **{skill.metadata.name}**")
                st.caption(f"  {skill.metadata.description}")
            with col2:
                enabled = st.checkbox(
                    "启用",
                    value=st.session_state.enabled_skills.get(skill.metadata.name, True),
                    key=f"skill_{skill.metadata.name}",
                    label_visibility="collapsed"
                )
                st.session_state.enabled_skills[skill.metadata.name] = enabled
        
        # 显示统计
        enabled_count = sum(st.session_state.enabled_skills.values())
        st.caption(f"✅ 已启用: {enabled_count} / {len(skills)}")


    st.sidebar.divider()
    if st.sidebar.button("🗑️ 清空向量库", use_container_width=True):
        clear_db()


def ingest_uploaded(files, reset: bool = False):
    SETTINGS.docs_dir.mkdir(parents=True, exist_ok=True)
    saved_paths = []
    for f in files:
        target = SETTINGS.docs_dir / f.name
        with open(target, "wb") as fp:
            fp.write(f.getbuffer())
        saved_paths.append(target)

    # 初始化文件追踪器
    tracker = FileTracker(SETTINGS.tracker_file)

    # 如果不是重置模式，只处理新增或修改的文件
    if not reset:
        files_to_process = tracker.get_new_or_modified_files(saved_paths)
        if not files_to_process:
            st.sidebar.info("所有文件都已入库，无需重新处理。")
            return
        st.sidebar.info(f"检测到 {len(files_to_process)} 个新增或修改的文件")
    else:
        files_to_process = saved_paths
        tracker.clear()  # 重置模式下清空追踪记录

    progress = st.sidebar.progress(0.0, text="加载文档...")
    docs = load_documents(files_to_process)
    if not docs:
        st.sidebar.error("文档解析失败,请检查文件。")
        return

    progress.progress(0.3, text=f"切分 {len(docs)} 段...")
    chunks = split_documents(
        docs, chunk_size=SETTINGS.chunk_size, chunk_overlap=SETTINGS.chunk_overlap
    )

    progress.progress(0.6, text=f"向量化 {len(chunks)} 个 chunk...")
    embeddings = get_embeddings()
    if not reset:
        delete_documents_by_sources(files_to_process, embeddings)
    build_vectorstore(chunks, embeddings, reset=reset)

    # 更新文件追踪记录
    for file_path in files_to_process:
        # 计算该文件对应的 chunk 数量
        file_chunks = [c for c in chunks if c.metadata.get('source') == str(file_path)]
        tracker.add_file(file_path, len(file_chunks))

    progress.progress(1.0, text="完成 ✅")
    time.sleep(0.4)
    progress.empty()
    reset_chain_cache()
    st.sidebar.success(f"已入库 {len(chunks)} 个 chunk,来自 {len(files_to_process)} 个文件。")

    # 显示已入库文件统计
    all_records = tracker.get_all_records()
    st.sidebar.info(f"总计已入库 {len(all_records)} 个文件")


def clear_db():
    if SETTINGS.vector_db_dir.exists():
        shutil.rmtree(SETTINGS.vector_db_dir)
    FileTracker(SETTINGS.tracker_file).clear()
    reset_chain_cache()
    st.sidebar.success("向量库已清空。")


def main():
    sidebar()

    st.title("📚 企业私有知识库问答")
    st.caption("基于 RAG(检索增强生成)技术,回答严格依据已入库的内部文档。")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                render_sources(msg["sources"])

    question = st.chat_input("请输入三交史相关的问题，稍后我会给你答案")
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    if not SETTINGS.llm.api_key:
        with st.chat_message("assistant"):
            st.error("尚未配置 `LLM_API_KEY`,请在 `.env` 中填入后重启应用。")
        return

    try:
        chain = get_chain(
            use_hybrid=st.session_state.get("use_hybrid", False),
            use_reranker=st.session_state.get("use_reranker", False)
        )
        chain.top_k = st.session_state.top_k
        chain.score_threshold = st.session_state.score_threshold
    except Exception as e:
        with st.chat_message("assistant"):
            st.error(f"初始化失败:{e}")
        return

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_text = ""
        sources = []
        try:
            for token, src in chain.stream(question):
                full_text += token
                sources = src
                placeholder.markdown(full_text + "▌")
            placeholder.markdown(full_text)
        except Exception as e:
            placeholder.error(f"调用 LLM 失败:{e}")
            return
        if sources:
            render_sources(sources)

    st.session_state.messages.append(
        {"role": "assistant", "content": full_text, "sources": sources}
    )


def render_sources(docs):
    with st.expander(f"📎 引用来源({len(docs)} 条)"):
        for i, d in enumerate(docs, 1):
            name = d.metadata.get("file_name") or d.metadata.get("source", "unknown")
            page = d.metadata.get("page")
            score = d.metadata.get("_score")
            rerank_score = d.metadata.get("rerank_score")

            head = f"**[{i}] {name}**"
            if isinstance(page, int):
                head += f" · 第 {page + 1} 页"
            if isinstance(score, float):
                head += f" · 相似度 {score:.3f}"
            if isinstance(rerank_score, float):
                head += f" · Rerank {rerank_score:.3f}"

            st.markdown(head)
            preview = d.page_content.strip().replace("\n", " ")
            if len(preview) > 300:
                preview = preview[:300] + "..."
            st.caption(preview)


if __name__ == "__main__":
    main()

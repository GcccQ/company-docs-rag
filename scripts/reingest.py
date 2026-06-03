"""重新导入文档脚本 - 修复中文编码问题

使用方法:
1. 停止 Streamlit 应用
2. 运行: python reingest.py
3. 重新启动 Streamlit 应用
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import SETTINGS
from rag.embedder import build_embeddings
from rag.loader import load_documents
from rag.splitter import split_documents
from rag.vectorstore import build_vectorstore


def main():
    print("=" * 60)
    print("重新导入文档 - 修复中文编码问题")
    print("=" * 60)

    # 清空旧的向量数据库
    if SETTINGS.vector_db_dir.exists():
        print(f"\n正在删除旧的向量数据库: {SETTINGS.vector_db_dir}")
        try:
            shutil.rmtree(SETTINGS.vector_db_dir)
            print("✓ 旧数据库已删除")
        except PermissionError:
            print("✗ 无法删除数据库（文件被占用）")
            print("  请先停止 Streamlit 应用，然后重新运行此脚本")
            return

    # 加载文档
    print(f"\n正在加载文档: {SETTINGS.docs_dir}")
    docs = load_documents(SETTINGS.docs_dir)
    print(f"✓ 已加载 {len(docs)} 个文档")

    if not docs:
        print("✗ 没有找到文档，请检查文档目录")
        return

    # 显示第一个文档的预览
    print("\n第一个文档预览:")
    print("-" * 60)
    print(docs[0].page_content[:300])
    print("-" * 60)

    # 切分文档
    print(f"\n正在切分文档 (chunk_size={SETTINGS.chunk_size}, overlap={SETTINGS.chunk_overlap})...")
    chunks = split_documents(
        docs,
        chunk_size=SETTINGS.chunk_size,
        chunk_overlap=SETTINGS.chunk_overlap
    )
    print(f"✓ 已创建 {len(chunks)} 个文档块")

    # 构建 Embedding 模型
    print(f"\n正在加载 Embedding 模型: {SETTINGS.embedding.model}")
    embeddings = build_embeddings()
    print("✓ Embedding 模型已加载")

    # 构建向量数据库
    print(f"\n正在构建向量数据库: {SETTINGS.vector_db_dir}")
    build_vectorstore(chunks, embeddings, reset=True)
    print("✓ 向量数据库构建完成")

    print("\n" + "=" * 60)
    print("✓ 重新导入完成！")
    print("=" * 60)
    print("\n现在可以重新启动 Streamlit 应用:")
    print("  streamlit run app.py")


if __name__ == "__main__":
    main()

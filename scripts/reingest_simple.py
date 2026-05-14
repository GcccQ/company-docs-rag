"""重新导入文档脚本 - 简化版（无特殊字符）"""
import shutil
from pathlib import Path

from config import SETTINGS
from rag.embedder import build_embeddings
from rag.loader import load_documents, iter_files
from rag.splitter import split_documents
from rag.vectorstore import build_vectorstore
from rag.file_tracker import FileTracker


def main():
    print("=" * 60)
    print("Re-ingesting documents with fixed encoding")
    print("=" * 60)

    # Clear old vector database
    if SETTINGS.vector_db_dir.exists():
        print(f"\nDeleting old database: {SETTINGS.vector_db_dir}")
        try:
            shutil.rmtree(SETTINGS.vector_db_dir)
            print("OK - Old database deleted")
        except PermissionError:
            print("ERROR - Cannot delete database (file in use)")
            print("Please stop Streamlit first, then run this script again")
            return

    # Clear file tracker
    tracker = FileTracker(SETTINGS.tracker_file)
    tracker.clear()
    print("OK - File tracker cleared")

    # Load documents
    print(f"\nLoading documents from: {SETTINGS.docs_dir}")
    docs = load_documents(SETTINGS.docs_dir)
    print(f"OK - Loaded {len(docs)} documents")

    if not docs:
        print("ERROR - No documents found")
        return

    # Show preview
    print("\nFirst document preview:")
    print("-" * 60)
    print(docs[0].page_content[:300])
    print("-" * 60)

    # Split documents
    print(f"\nSplitting documents (chunk_size={SETTINGS.chunk_size}, overlap={SETTINGS.chunk_overlap})...")
    chunks = split_documents(
        docs,
        chunk_size=SETTINGS.chunk_size,
        chunk_overlap=SETTINGS.chunk_overlap
    )
    print(f"OK - Created {len(chunks)} chunks")

    # Build embeddings
    print(f"\nLoading embedding model: {SETTINGS.embedding.model}")
    print("This may take a while on first run (downloading model)...")
    embeddings = build_embeddings()
    print("OK - Embedding model loaded")

    # Build vector store
    print(f"\nBuilding vector database: {SETTINGS.vector_db_dir}")
    build_vectorstore(chunks, embeddings, reset=True)
    print("OK - Vector database built")

    # Update file tracker
    print("\nUpdating file tracker...")
    all_files = list(iter_files(SETTINGS.docs_dir))
    for file_path in all_files:
        file_chunks = [c for c in chunks if c.metadata.get('source') == str(file_path)]
        tracker.add_file(file_path, len(file_chunks))
    print(f"OK - Tracked {len(all_files)} files")

    print("\n" + "=" * 60)
    print("SUCCESS - Re-ingestion complete!")
    print("=" * 60)
    print(f"\nStatistics:")
    print(f"  - Files: {len(all_files)}")
    print(f"  - Documents: {len(docs)}")
    print(f"  - Chunks: {len(chunks)}")
    print("\nYou can now restart Streamlit:")
    print("  streamlit run app.py")


if __name__ == "__main__":
    main()

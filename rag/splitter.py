"""文本切分:递归按中文/英文分隔符切分。"""
from __future__ import annotations

from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# 中文友好的分隔符:段落 -> 中文句号/问号/叹号 -> 分号 -> 逗号 -> 空格
CHINESE_SEPARATORS = [
    "\n\n",
    "\n",
    "。",
    "!",
    "?",
    "!",
    "?",
    ";",
    ";",
    "、",
    ",",
    ",",
    " ",
    "",
]


def split_documents(
    docs: List[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=CHINESE_SEPARATORS,
        length_function=len,
        is_separator_regex=False,
    )
    chunks = splitter.split_documents(docs)
    # 给每个 chunk 加序号,便于溯源
    for i, c in enumerate(chunks):
        c.metadata["chunk_id"] = i
    return chunks

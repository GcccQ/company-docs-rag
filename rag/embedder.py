"""Embedding 工厂:支持本地 HuggingFace 与 OpenAI 兼容 API。"""
from __future__ import annotations

import os

from langchain_core.embeddings import Embeddings

from config import EmbeddingConfig, SETTINGS

# 设置 HuggingFace 镜像站（如果配置了）
if "HF_ENDPOINT" in os.environ:
    os.environ["HF_ENDPOINT"] = os.environ["HF_ENDPOINT"]


def build_embeddings(cfg: EmbeddingConfig | None = None) -> Embeddings:
    cfg = cfg or SETTINGS.embedding

    if cfg.type == "huggingface":
        # 本地中文 embedding,首次运行自动下载到 HuggingFace 缓存目录
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(
            model_name=cfg.model,
            model_kwargs={"device": cfg.device},
            encode_kwargs={"normalize_embeddings": True},
        )

    if cfg.type == "openai":
        from langchain_openai import OpenAIEmbeddings

        if not cfg.api_key:
            raise ValueError("使用 OpenAI Embedding 必须提供 EMBEDDING_API_KEY")
        return OpenAIEmbeddings(
            model=cfg.model,
            base_url=cfg.base_url,
            api_key=cfg.api_key,
        )

    raise ValueError(f"未知的 EMBEDDING_TYPE: {cfg.type}")

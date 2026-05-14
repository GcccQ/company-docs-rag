"""全局配置:从 .env 读取,集中管理。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 加载 .env(若不存在则使用系统环境变量 / 默认值)
load_dotenv()

ROOT_DIR = Path(__file__).parent.resolve()


def _get(key: str, default: str | None = None) -> str:
    val = os.getenv(key, default)
    if val is None:
        raise ValueError(f"环境变量 {key} 未设置,请检查 .env")
    return val


def _get_int(key: str, default: int) -> int:
    return int(os.getenv(key, str(default)))


def _get_float(key: str, default: float) -> float:
    return float(os.getenv(key, str(default)))


@dataclass
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    temperature: float
    max_tokens: int


@dataclass
class EmbeddingConfig:
    type: str  # huggingface | openai
    model: str
    device: str
    base_url: str | None
    api_key: str | None


@dataclass
class MCPConfig:
    enabled: bool
    servers: dict  # MCP 服务器配置
    timeout: int


@dataclass
class AgentConfig:
    enabled: bool
    max_iterations: int
    verbose: bool


@dataclass
class Settings:
    llm: LLMConfig
    embedding: EmbeddingConfig
    vector_db_dir: Path
    collection_name: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    score_threshold: float
    docs_dir: Path
    mcp: MCPConfig
    agent: AgentConfig
    skills_dir: Path
    tracker_file: Path


def load_settings() -> Settings:
    llm = LLMConfig(
        base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1"),
        api_key=os.getenv("LLM_API_KEY", ""),
        model=os.getenv("LLM_MODEL", "deepseek-chat"),
        temperature=_get_float("LLM_TEMPERATURE", 0.1),
        max_tokens=_get_int("LLM_MAX_TOKENS", 2048),
    )

    embedding = EmbeddingConfig(
        type=os.getenv("EMBEDDING_TYPE", "huggingface").lower(),
        model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5"),
        device=os.getenv("EMBEDDING_DEVICE", "cpu"),
        base_url=os.getenv("EMBEDDING_BASE_URL"),
        api_key=os.getenv("EMBEDDING_API_KEY"),
    )

    vector_db_dir = Path(os.getenv("VECTOR_DB_DIR", "./db/chroma"))
    if not vector_db_dir.is_absolute():
        vector_db_dir = ROOT_DIR / vector_db_dir

    docs_dir = Path(os.getenv("DOCS_DIR", "./data/documents"))
    if not docs_dir.is_absolute():
        docs_dir = ROOT_DIR / docs_dir

    skills_dir = Path(os.getenv("SKILLS_DIR", "./skills/custom"))
    if not skills_dir.is_absolute():
        skills_dir = ROOT_DIR / skills_dir

    # MCP 配置
    mcp = MCPConfig(
        enabled=os.getenv("MCP_ENABLED", "false").lower() == "true",
        servers={},  # 从 MCP_SERVERS_CONFIG 文件加载
        timeout=_get_int("MCP_TIMEOUT", 30),
    )

    # Agent 配置
    agent = AgentConfig(
        enabled=os.getenv("AGENT_ENABLED", "false").lower() == "true",
        max_iterations=_get_int("AGENT_MAX_ITERATIONS", 10),
        verbose=os.getenv("AGENT_VERBOSE", "false").lower() == "true",
    )

    tracker_file = Path(os.getenv("TRACKER_FILE", "./db/file_tracker.json"))
    if not tracker_file.is_absolute():
        tracker_file = ROOT_DIR / tracker_file

    return Settings(
        llm=llm,
        embedding=embedding,
        vector_db_dir=vector_db_dir,
        collection_name=os.getenv("COLLECTION_NAME", "enterprise_kb"),
        chunk_size=_get_int("CHUNK_SIZE", 500),
        chunk_overlap=_get_int("CHUNK_OVERLAP", 50),
        top_k=_get_int("RETRIEVAL_TOP_K", 4),
        score_threshold=_get_float("SCORE_THRESHOLD", 0.0),
        docs_dir=docs_dir,
        mcp=mcp,
        agent=agent,
        skills_dir=skills_dir,
        tracker_file=tracker_file,
    )


# 单例,便于其他模块直接 import
SETTINGS = load_settings()

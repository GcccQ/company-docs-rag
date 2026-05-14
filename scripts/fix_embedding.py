"""快速修复脚本 - 切换到阿里云 Embedding API

这个脚本会自动修改 .env 文件，使用阿里云的 Embedding API 而不是下载本地模型。
"""
import re
from pathlib import Path


def main():
    env_file = Path(".env")

    if not env_file.exists():
        print("错误: .env 文件不存在")
        return

    print("正在修改 .env 文件...")

    # 读取现有内容
    content = env_file.read_text(encoding="utf-8")

    # 修改 Embedding 配置
    # 1. 修改 EMBEDDING_TYPE
    content = re.sub(
        r'EMBEDDING_TYPE=huggingface',
        'EMBEDDING_TYPE=openai',
        content
    )

    # 2. 注释掉 HuggingFace 相关配置
    content = re.sub(
        r'^(EMBEDDING_MODEL=BAAI/bge-small-zh-v1\.5)$',
        r'# \1  # 已切换到阿里云 API',
        content,
        flags=re.MULTILINE
    )
    content = re.sub(
        r'^(EMBEDDING_DEVICE=cpu)$',
        r'# \1  # 已切换到阿里云 API',
        content,
        flags=re.MULTILINE
    )

    # 3. 取消注释或添加阿里云 Embedding 配置
    if "EMBEDDING_BASE_URL" not in content or "# EMBEDDING_BASE_URL" in content:
        # 在 EMBEDDING_TYPE 后面添加配置
        embedding_config = """
# 阿里云 DashScope Embedding API（无需下载模型）
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_API_KEY=sk-7e8e08792cf546d993b0a163ec6f96c2
EMBEDDING_MODEL=text-embedding-v3
"""
        content = re.sub(
            r'(EMBEDDING_TYPE=openai)',
            r'\1' + embedding_config,
            content
        )

    # 写回文件
    env_file.write_text(content, encoding="utf-8")

    print("✓ .env 文件已更新")
    print("\n配置已修改为:")
    print("  EMBEDDING_TYPE=openai")
    print("  EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1")
    print("  EMBEDDING_MODEL=text-embedding-v3")
    print("\n现在可以重启 Streamlit 应用:")
    print("  streamlit run app.py")


if __name__ == "__main__":
    main()

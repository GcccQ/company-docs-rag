"""下载 Embedding 模型到本地

这个脚本会将 BAAI/bge-small-zh-v1.5 模型下载到项目的 models/ 目录
"""
import os
from pathlib import Path

# 设置 HuggingFace 镜像
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

def download_model():
    model_name = "BAAI/bge-small-zh-v1.5"
    local_dir = Path("models/bge-small-zh-v1.5")

    print(f"Downloading {model_name} to {local_dir}...")
    print("This may take a few minutes...")
    print(f"Using mirror: {os.environ.get('HF_ENDPOINT')}")

    try:
        # 使用 sentence-transformers 直接下载
        from sentence_transformers import SentenceTransformer

        print("\nDownloading model files...")
        model = SentenceTransformer(model_name, cache_folder="./models_cache")

        # 保存到指定目录
        local_dir.parent.mkdir(parents=True, exist_ok=True)
        model.save(str(local_dir))

        print(f"\nSuccess! Model downloaded to: {local_dir.absolute()}")
        print("\nNext steps:")
        print("1. Update .env file:")
        print(f"   EMBEDDING_MODEL={local_dir.absolute()}")
        print("2. Restart the application")

    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check your internet connection")
        print("2. Make sure HuggingFace mirror is accessible")
        print("3. Try running the script again")

if __name__ == "__main__":
    download_model()

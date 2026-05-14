# Embedding 模型下载问题解决方案

## 问题
Embedding 模型无法下载，界面显示"正在加载 Embedding 模型,首次启动会下载模型..."后卡住。

## 原因
HuggingFace 模型下载需要访问 `huggingface.co`，在中国大陆可能被墙或速度很慢。

---

## 解决方案（选择其一）

### 方案 1：使用阿里云 DashScope Embedding API（推荐，最简单）

**优点：**
- 无需下载模型
- 速度快，稳定
- 你已经有阿里云 API Key

**步骤：**

1. 修改 `.env` 文件：
```bash
# 改为使用 OpenAI 兼容的 Embedding API
EMBEDDING_TYPE=openai
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_API_KEY=sk-7e8e08792cf546d993b0a163ec6f96c2
EMBEDDING_MODEL=text-embedding-v3
```

2. 重启 Streamlit 应用

---

### 方案 2：使用 HuggingFace 镜像站（国内加速）

**优点：**
- 仍然使用本地模型
- 不需要 API 费用

**步骤：**

1. 设置 HuggingFace 镜像环境变量（在运行前执行）：

**Windows PowerShell:**
```powershell
$env:HF_ENDPOINT="https://hf-mirror.com"
streamlit run app.py
```

**Windows CMD:**
```cmd
set HF_ENDPOINT=https://hf-mirror.com
streamlit run app.py
```

2. 重启 Streamlit 应用

---

## 推荐方案

**如果你想快速解决问题：** 使用 **方案 1**（阿里云 API）

**如果你想节省 API 费用：** 使用 **方案 2**（HuggingFace 镜像）

---

## 验证是否成功

成功后，Streamlit 界面应该显示：
- 侧边栏显示 Embedding 模型名称
- 可以上传文档并入库
- 可以正常提问并获得答案

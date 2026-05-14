# 完整修复指南 - RAG 系统无法回答问题

## 问题总结

你的 RAG 系统有两个问题：

1. **中文编码问题** - Excel 文件中的中文被存储为乱码
2. **Embedding 模型下载失败** - HuggingFace 模型无法下载

---

## 快速修复步骤（推荐）

### 第 1 步：停止 Streamlit 应用

如果 Streamlit 正在运行，在终端按 `Ctrl+C` 停止。

### 第 2 步：修复 Embedding 配置

运行自动修复脚本：
```bash
python fix_embedding.py
```

这会自动将 Embedding 切换到阿里云 API（无需下载模型）。

**或者手动修改 `.env` 文件：**
```bash
# 将这一行
EMBEDDING_TYPE=huggingface

# 改为
EMBEDDING_TYPE=openai

# 并添加以下配置
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_API_KEY=sk-7e8e08792cf546d993b0a163ec6f96c2
EMBEDDING_MODEL=text-embedding-v3
```

### 第 3 步：重新导入文档（修复中文编码）

运行重新导入脚本：
```bash
python reingest.py
```

这会：
- 删除旧的乱码数据库
- 使用修复后的加载器重新加载 Excel 文件
- 重建向量数据库（正确的中文编码）

### 第 4 步：重启 Streamlit

```bash
streamlit run app.py
```

### 第 5 步：测试

在界面中输入问题：
```
商族始祖契了哪个氏族之女为妻？
```

应该能正确回答并引用《史记·殷本纪》的内容。

---

## 验证成功

修复成功后，你应该看到：

1. ✅ Streamlit 界面正常加载，无卡顿
2. ✅ 侧边栏显示 Embedding 模型：`text-embedding-v3`
3. ✅ 可以正常提问并获得中文答案
4. ✅ 答案引用了正确的文档来源

# 项目文件结构说明

## 目录结构

```
sanjiaoshi_rag/
├── .env                    # 环境变量配置
├── app.py                  # Streamlit 主应用
├── config.py               # 全局配置管理
├── requirements.txt        # Python 依赖包列表
│
├── docs/                   # 文档目录
├── scripts/                # 脚本目录
├── logs/                   # 日志目录
├── rag/                    # RAG 核心模块
├── data/documents/         # 上传的文档
└── db/                     # 数据库目录
```

## 文件分类

### 根目录
- app.py - Streamlit 应用入口
- config.py - 配置管理
- .env - 环境变量

### docs/ - 所有文档
### scripts/ - 所有脚本
### logs/ - 所有日志
### rag/ - 核心代码

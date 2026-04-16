# 员工手册智能问答系统

基于 RAG (Retrieval-Augmented Generation) 技术的员工手册问答系统，支持命令行和 Web API 两种使用方式。

## 技术栈

- **LangChain**: 应用框架
- **llm**: 远程大模型接口
- **ChromaDB**: 向量数据库
- **FastAPI**: Web API 框架
- **uv**: Python 包管理工具

## 项目结构

```
.
├── config.py          # 配置管理
├── model.py           # 模型定义 (LLM, Embedding)
├── create_db.py       # 离线知识库构建
├── qa_chain.py        # RAG 问答链
├── cli.py             # 命令行问答系统
├── api.py             # FastAPI 后端服务
├── use.py             # 简化使用入口
├── data/              # 文档数据目录
│   └── 奥德-员工手册.pdf
├── output/            # 向量数据库存储
│   └── chroma_db/
├── pyproject.toml     # 项目配置
└── .env               # 环境变量配置
```

## 快速开始

### 1. 安装 Ollama 并下载模型（项目实际使用的api调用大模型）

```bash
# 安装 Ollama (如果未安装)
# macOS/Linux: curl -fsSL https://ollama.com/install.sh | sh
# Windows: 从 https://ollama.com/download 下载安装

# 查看已有模型
ollama list

# 如果没有合适的模型，拉取推荐模型
# LLM 模型 (选择一个即可)
ollama pull qwen2:7b       # 推荐，中文效果好
ollama pull llama3.1:8b    # 通用模型
ollama pull mistral:7b     # 轻量高效

# Embedding 模型
ollama pull nomic-embed-text  # 推荐，体积小效果好
ollama pull mxbai-embed-large # 更大更精确
```

### 2. 配置环境变量

```bash
# 复制示例配置
#cp.env.example .env

# 编辑 .env 文件，配置模型名称
# LLM_MODEL=qwen2:7b
# EMBEDDING_MODEL=nomic-embed-text
```

### 3. 安装依赖 (使用 uv)

```bash
# 安装 uv (如果未安装)
pip install uv

# 创建虚拟环境并安装依赖
uv venv
uv pip sync
```

或者使用 pip:

```bash
pip install -e .
```

### 4. 构建知识库

```bash
# 首次运行会自动创建向量数据库
python create_db.py

# 强制重建知识库
python create_db.py --rebuild
```

### 5. 运行问答系统

#### 命令行模式

```bash
# 交互式问答
python cli.py

# 单次问答
python cli.py "公司员工行为规范有哪些要求？"

# 显示相关文档
python cli.py -d "请假流程是怎样的？"
```

#### Web API 模式

```bash
# 启动 API 服务
python api.py

# 或使用 uvicorn
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

## API 接口文档

启动服务后访问: http://localhost:8000/docs

### 主要接口

#### POST /api/query

问答接口，支持流式和非流式响应。

**请求体:**
```json
{
  "question": "员工请假流程是怎样的？",
  "stream": true,
  "show_sources": true
}
```

**非流式响应:**
```json
{
  "question": "员工请假流程是怎样的？",
  "answer": "根据员工手册...",
  "sources": [
    {"content": "相关文档内容...", "index": 0}
  ]
}
```

**流式响应 (SSE):**
```
data: {"type": "sources", "data": [...]}
data: {"type": "answer_start"}
data: {"type": "answer_chunk", "data": "根"}
data: {"type": "answer_chunk", "data": "据"}
...
data: {"type": "answer_end"}
```

#### GET /api/query/stream

流式问答接口 (GET 方法)。

#### GET /api/sources

获取相关文档来源。

## 配置说明

编辑 `.env` 文件进行配置:

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| OLLAMA_BASE_URL | Ollama 服务地址 | http://localhost:11434 |
| LLM_MODEL | 大语言模型名称 | qwen2:7b |
| EMBEDDING_MODEL | Embedding 模型名称 | nomic-embed-text |
| CHROMA_PERSIST_DIR | 向量数据库路径 | ./output/chroma_db |
| DOCUMENT_PATH | 文档路径 | ./data/奥德-员工手册.pdf |
| CHUNK_SIZE | 文本分割大小 | 500 |
| CHUNK_OVERLAP | 文本分割重叠 | 100 |
| RETRIEVER_K | 检索文档数量 | 3 |

## 使用示例

### Python 代码调用

```python
from qa_chain import qa, qa_stream, get_relevant_docs

# 非流式问答
answer = qa("公司有哪些福利？")
print(answer)

# 流式问答
for chunk in qa_stream("年假怎么计算？"):
    print(chunk, end="", flush=True)

# 获取相关文档
docs = get_relevant_docs("考勤制度")
for doc in docs:
    print(doc.page_content)
```

### curl 测试 API

```bash
# 非流式请求
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "请假流程", "stream": false}'

# 流式请求
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "请假流程", "stream": true}'
```

## Web 前端界面

启动服务后，访问 http://localhost:8000 即可使用 Web 图形界面。

### 前端功能

- 对话式问答界面
- 流式输出显示（实时显示回答）
- 显示参考文档来源
- 历史对话记录（本地存储）
- 响应式设计，支持移动端

### 使用说明

1. 在输入框中输入问题
2. 按 Enter 或点击发送按钮
3. 系统会实时流式显示回答
4. 可点击"查看参考文档"查看来源

### 前端技术

- 纯 HTML/CSS/JavaScript，无需额外构建
- 使用 Server-Sent Events (SSE) 实现流式响应
- LocalStorage 存储历史记录

## 常见问题

### 1. Ollama 连接失败（大模型远程连接失败）

确保 Ollama 服务正在运行:
```bash
ollama serve
```

### 2. 模型未找到

使用 `ollama list` 检查模型是否已下载，或修改 `.env` 中的模型名称。

### 3. 向量数据库加载失败

删除 `output/chroma_db` 目录后重新运行 `create_db.py`。

## 许可证

MIT License

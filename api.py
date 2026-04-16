"""
FastAPI 后端服务
提供问答API接口，支持流式响应
"""
import json
from typing import Optional, AsyncGenerator

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import settings
from qa_chain import qa_stream, qa, get_relevant_docs
import dotenv
dotenv.load_dotenv()
# 创建FastAPI应用
app = FastAPI(
    title="员工手册智能问答系统",
    description="基于RAG的员工手册问答API，支持流式和非流式响应",
    version="1.0.0",
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件目录
STATIC_DIR = Path(__file__).parent / "static"

# 挂载静态文件
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ==================== 数据模型 ====================

class QueryRequest(BaseModel):
    """查询请求模型"""
    question: str = Field(..., description="用户问题", min_length=1)
    stream: bool = Field(default=True, description="是否使用流式响应")
    show_sources: bool = Field(default=False, description="是否返回来源文档")


class SourceDocument(BaseModel):
    """来源文档模型"""
    content: str = Field(..., description="文档内容")
    index: int = Field(..., description="文档索引")


class QueryResponse(BaseModel):
    """查询响应模型"""
    question: str = Field(..., description="用户问题")
    answer: str = Field(..., description="回答内容")
    sources: Optional[list[SourceDocument]] = Field(default=None, description="来源文档")


class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(default="ok", description="服务状态")
    message: str = Field(default="服务运行正常", description="状态消息")


# ==================== API路由 ====================

@app.get("/", response_class=HTMLResponse)
async def root():
    """根路径，返回前端页面"""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return HTMLResponse(content="<h1>前端文件未找到</h1><p>请确保 static/index.html 存在</p>")


@app.get("/api/info", response_model=dict)
async def api_info():
    """API信息接口"""
    return {
        "name": "员工手册智能问答系统",
        "version": "1.0.0",
        "description": "基于RAG的员工手册问答API",
        "docs": "/docs",
        "endpoints": {
            "query": "/api/query",
            "query_stream": "/api/query/stream",
            "health": "/health",
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查接口"""
    return HealthResponse()


@app.post("/api/query")
async def query_knowledge_base(request: QueryRequest):
    """
    问答接口

    - **question**: 用户问题
    - **stream**: 是否使用流式响应（默认True）
    - **show_sources**: 是否返回来源文档（默认False）
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    # 流式响应
    if request.stream:
        return StreamingResponse(
            stream_response_generator(request.question, request.show_sources),
            media_type="text/event-stream",
        )

    # 非流式响应
    try:
        answer = qa(request.question)

        response_data = {
            "question": request.question,
            "answer": answer,
        }

        if request.show_sources:
            docs = get_relevant_docs(request.question)
            response_data["sources"] = [
                {"content": doc.page_content, "index": i}
                for i, doc in enumerate(docs)
            ]

        return response_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理问题时出错: {str(e)}")


@app.get("/api/query/stream")
async def query_stream(
    question: str = Query(..., description="用户问题"),
    show_sources: bool = Query(default=False, description="是否返回来源文档"),
):
    """
    流式问答接口（GET方法）

    - **question**: 用户问题
    - **show_sources**: 是否返回来源文档
    """
    if not question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    return StreamingResponse(
        stream_response_generator(question, show_sources),
        media_type="text/event-stream",
    )


@app.get("/api/sources")
async def get_sources(question: str = Query(..., description="用户问题")):
    """
    获取相关文档来源

    - **question**: 用户问题
    """
    if not question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        docs = get_relevant_docs(question)
        return {
            "question": question,
            "sources": [
                {"content": doc.page_content, "index": i}
                for i, doc in enumerate(docs)
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检索文档时出错: {str(e)}")


# ==================== 辅助函数 ====================

async def stream_response_generator(question: str, show_sources: bool) -> AsyncGenerator[str, None]:
    """
    生成SSE流式响应

    Args:
        question: 用户问题
        show_sources: 是否显示来源文档

    Yields:
        str: SSE格式的数据
    """
    try:
        # 如果需要显示来源，先发送来源信息
        if show_sources:
            docs = get_relevant_docs(question)
            sources_data = {
                "type": "sources",
                "data": [
                    {"content": doc.page_content, "index": i}
                    for i, doc in enumerate(docs)
                ]
            }
            yield f"data: {json.dumps(sources_data, ensure_ascii=False)}\n\n"

        # 发送回答开始标记
        yield f"data: {json.dumps({'type': 'answer_start'}, ensure_ascii=False)}\n\n"

        # 流式生成回答
        for chunk in qa_stream(question):
            chunk_data = {
                "type": "answer_chunk",
                "data": chunk
            }
            yield f"data: {json.dumps(chunk_data, ensure_ascii=False)}\n\n"

        # 发送回答结束标记
        yield f"data: {json.dumps({'type': 'answer_end'}, ensure_ascii=False)}\n\n"

    except Exception as e:
        error_data = {
            "type": "error",
            "data": str(e)
        }
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"


# ==================== 启动配置 ====================

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        "api:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )

"""
项目配置模块
从环境变量加载配置，提供默认值
"""
import os
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()
# print(os.getenv("HOST"))

class Settings(BaseModel):
    """项目配置类"""
    # Ollama配置
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL")

    # 模型配置
    llm_model: str = os.getenv("LLM_MODEL")
    embedding_model: str = os.getenv("EMBEDDING_MODEL")

    # 向量数据库配置
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR")

    # 文档配置
    document_path: str = os.getenv("DOCUMENT_PATH")

    # 服务器配置
    host: str = os.getenv("HOST")
    port: int = int(os.getenv('PORT'))

    # RAG配置
    chunk_size: int = 500
    chunk_overlap: int = 100
    retriever_k: int = 6

    @property
    def chroma_path(self) -> Path:
        """获取向量数据库路径"""
        return Path(self.chroma_persist_dir)

    @property
    def doc_path(self) -> Path:
        """获取文档路径"""
        return Path(self.document_path)


# 全局配置实例
settings = Settings()

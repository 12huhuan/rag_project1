"""
离线知识库构建模块
负责加载PDF文档、分割文本、创建向量数据库
"""
import os
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_text_splitters import CharacterTextSplitter

from config import settings
from model import embeddings
import dotenv
dotenv.load_dotenv()
def load_pdf(file_path: str) -> list[str]:
    """
    加载PDF文档，提取所有页面的文本

    Args:
        file_path: PDF文件路径

    Returns:
        list[str]: 每页的文本内容列表
    """
    doc = fitz.open(file_path)
    pages_text = []

    for page_num in range(doc.page_count):
        page = doc.load_page(page_num)
        text = page.get_text()
        if text.strip():  # 只保留非空页面
            pages_text.append(text)

    doc.close()
    print(f"已加载PDF文档: {file_path}, 共 {len(pages_text)} 页")
    return pages_text


def split_documents(
    texts: list[str],
) -> list[Document]:
    """
    将文本分割成适当大小的文档块

    Args:
        texts: 文本列表
        chunk_size: 每块大小，默认使用配置值
        chunk_overlap: 重叠大小，默认使用配置值

    Returns:
        list[Document]: 分割后的文档列表
    """
    chunk_size =settings.chunk_size
    chunk_overlap =settings.chunk_overlap

    text_splitter = CharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n"],
        is_separator_regex=False,
    )

    chunks = text_splitter.create_documents(texts)
    print(f"文档分割完成: 共 {len(chunks)} 个文本块")
    return chunks


def create_vector_store(
    documents: list[Document],
    persist_directory: str,
) -> Chroma:
    """
    创建向量数据库

    Args:
        documents: 文档列表
        persist_directory: 持久化目录

    Returns:
        Chroma: 向量数据库实例
    """
    # 确保目录存在
    Path(persist_directory).mkdir(parents=True, exist_ok=True)

    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=persist_directory,
    )
    print(f"向量数据库创建完成: {persist_directory}")
    return vector_store


def load_vector_store(persist_directory: str) -> Chroma:
    """
    加载已有的向量数据库

    Args:
        persist_directory: 持久化目录

    Returns:
        Chroma: 向量数据库实例
    """
    vector_store = Chroma(
        persist_directory=persist_directory,
        embedding_function=embeddings,
    )
    return vector_store


def create_db(
    # file_path: Optional[str] = None,
    # persist_directory: Optional[str] = None,
    force_rebuild: bool = False,
) -> VectorStoreRetriever:
    """
    创建或加载知识库检索器

    Args:
        file_path: PDF文件路径，默认使用配置值
        persist_directory: 向量数据库持久化目录，默认使用配置值
        force_rebuild: 是否强制重建向量数据库

    Returns:
        VectorStoreRetriever: 检索器实例
    """
    file_path =settings.document_path
    persist_directory =settings.chroma_persist_dir
    # print(file_path)
    # with open('data/奥德-员工手册.pdf')
    # 检查是否已有向量数据库
    if os.path.exists(persist_directory) and not force_rebuild:
        print(f"加载已有向量数据库: {persist_directory}")
        vector_store = load_vector_store(persist_directory)
    else:
        print(f"创建新的向量数据库...")
        # 加载PDF文档
        pages = load_pdf(file_path)

        # 分割文档
        chunks = split_documents(pages)

        # 创建向量数据库
        vector_store = create_vector_store(chunks, persist_directory)

    # 创建检索器
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.retriever_k},
    )

    return retriever


def get_retriever() -> VectorStoreRetriever:
    """
    获取知识库检索器（便捷函数）

    Returns:
        VectorStoreRetriever: 检索器实例
    """
    return create_db()


if __name__ == '__main__':
    # print(load_pdf('data/奥德-员工手册.pdf'))
    print(create_db)
    # 测试知识库构建
    retriever = create_db(force_rebuild=False)

    # 测试检索
    test_query = "公司员工行为规范"
    docs = retriever.invoke(test_query)
    print(f"\n测试查询: {test_query}")
    print(f"检索到 {len(docs)} 个相关文档:")
    for i, doc in enumerate(docs):
        print(f"\n--- 文档 {i + 1} ---")
        print(doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content)

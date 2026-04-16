"""
RAG问答链模块
实现基于检索增强生成的问答功能
"""
from typing import Generator, Optional

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableParallel

from config import settings
from create_db import get_retriever
from model import get_llm


def format_docs(docs: list[Document]) -> str:
    """
    格式化检索到的文档

    Args:
        docs: 文档列表

    Returns:
        str: 格式化后的文本
    """
    return "\n\n".join([doc.page_content for doc in docs])


def create_rag_prompt() -> ChatPromptTemplate:
    """
    创建RAG提示模板

    Returns:
        ChatPromptTemplate: 提示模板
    """
    template = """你是一个专业的企业内部助手，负责回答员工关于公司规章制度的问题。

请根据以下检索到的内容回答用户的问题。如果检索到的内容无法回答用户的问题，请诚实地回答"根据现有员工手册，我无法找到相关信息"。

检索到的内容：
{context}

用户问题：{question}

请用专业、友好的语气直接回答用户的问题，回答要准确、完整。如果引用了具体的规定，请说明来源。"""

    return ChatPromptTemplate.from_template(template)


def create_qa_chain():
    """
    创建RAG问答链

    Returns:
        问答链
    """
    retriever = get_retriever()
    llm = get_llm()
    prompt = create_rag_prompt()

    # 构建链
    chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain


def qa(query: str) -> str:
    """
    问答函数（非流式）

    Args:
        query: 用户问题

    Returns:
        str: 回答内容
    """
    chain = create_qa_chain()
    return chain.invoke(query)


def qa_stream(query: str) -> Generator[str, None, None]:
    """
    问答函数（流式输出）

    Args:
        query: 用户问题

    Yields:
        str: 回答内容的片段
    """
    chain = create_qa_chain()
    for chunk in chain.stream(query):
        yield chunk


def get_relevant_docs(query: str, k: Optional[int] = None) -> list[Document]:
    """
    获取与问题相关的文档

    Args:
        query: 用户问题
        k: 返回文档数量，默认使用配置值

    Returns:
        list[Document]: 相关文档列表
    """
    retriever = get_retriever()
    if k:
        retriever.search_kwargs["k"] = k
    return retriever.invoke(query)


if __name__ == '__main__':
    # 测试问答
    test_question = "公司员工行为规范有哪些要求？"

    print("=" * 50)
    print(f"问题: {test_question}")
    print("=" * 50)

    # 先测试检索到的原始文档
    print("\n--- 测试文档检索 ---")
    docs = get_relevant_docs(test_question, k=5)
    print(f"检索到 {len(docs)} 个相关文档:")
    for i, doc in enumerate(docs):
        print(f"\n[文档 {i+1}]")
        print(f"来源: {doc.metadata.get('source', '未知')}")
        print(f"页码: {doc.metadata.get('page', '未知')}")
        print(f"相似度分数: {doc.metadata.get('score', 'N/A')}")
        print(f"内容预览:")
        print(doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content)
        print("-" * 50)

    if not docs:
        print("\n⚠️ 警告: 没有检索到任何相关文档！")
        print("可能的原因:")
        print("1. 向量数据库中没有相关内容")
        print("2. 查询关键词与文档内容不匹配")
        print("3. 需要重建向量数据库")
    else:
        print("\n--- 非流式回答 ---")
        answer = qa(test_question)
        print(answer)

        print("\n--- 流式回答 ---")
        for chunk in qa_stream(test_question):
            print(chunk, end="", flush=True)
        print()

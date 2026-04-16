"""
模型模块
配置LLM和Embedding模型，使用Ollama作为后端
"""
from openai import base_url

# from langchain_ollama import ChatOllama, OllamaEmbeddings
from config import settings
from langchain_openai import ChatOpenAI
from langchain_community.embeddings import DashScopeEmbeddings
import os
import dotenv
dotenv.load_dotenv()
def get_llm() :
    """
    获取LLM模型实例

    Returns:
        ChatOllama: Ollama聊天模型实例
    """
    return ChatOpenAI(
        model=settings.llm_model,
        api_key=os.getenv('OPENAI_API_KEY'),
        base_url=settings.ollama_base_url,
        temperature=0.7,
        streaming=True,
        extra_body={'enable_thinking': False}
    )


def get_embeddings():
    """
    获取Embedding模型实例

    Returns:
        OllamaEmbeddings: Ollama嵌入模型实例
    """
    return DashScopeEmbeddings(
        model=settings.embedding_model,
        dashscope_api_key=os.getenv('OPENAI_API_KEY'),
        # base_url='https://maas-api.ai-yuanjing.com/openapi/compatible-mode/v1/embeddings'
        # base_url=settings.ollama_base_url,
    )


# 默认实例
llm = get_llm()
embeddings = get_embeddings()


if __name__ == '__main__':
    # 测试模型连接
    print("测试LLM模型...")
    try:
        response = llm.invoke("你好，请简单介绍一下自己。")
        print(f"LLM响应: {response.content}")
    except Exception as e:
        print(f"LLM连接失败: {e}")

    print("\n测试Embedding模型...")
    try:
        emb = embeddings.embed_query("测试文本")
        print(f"Embedding维度: {len(emb)}")
    except Exception as e:
        print(f"Embedding连接失败: {e}")

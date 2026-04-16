"""
命令行问答系统
支持流式输出的交互式问答界面
"""
import sys
from qa_chain import qa_stream, get_relevant_docs


def print_banner():
    """打印欢迎横幅"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║        员工手册智能问答系统 (RAG)                              ║
║                                                               ║
║        基于 llm + LangChain + ChromaDB                     ║
║                                                               ║
║        输入问题进行查询，输入 'quit' 或 'exit' 退出            ║
║        输入 'docs:问题' 查看相关文档片段                       ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def print_separator():
    """打印分隔线"""
    print("\n" + "─" * 60 + "\n")


def stream_answer(query: str):
    """
    流式输出回答

    Args:
        query: 用户问题
    """
    print("\n📝 回答:\n")
    try:
        for chunk in qa_stream(query):
            print(chunk, end="", flush=True)
        print()  # 换行
    except Exception as e:
        print(f"\n❌ 生成回答时出错: {e}")
        return False
    return True


def show_relevant_docs(query: str):
    """
    显示相关文档片段

    Args:
        query: 用户问题
    """
    print("\n📚 相关文档片段:\n")
    try:
        docs = get_relevant_docs(query)
        for i, doc in enumerate(docs, 1):
            print(f"--- 文档 {i} ---")
            content = doc.page_content
            # 显示完整内容
            print(content)
            print()
    except Exception as e:
        print(f"❌ 检索文档时出错: {e}")


def process_query(query: str) -> bool:
    """
    处理用户查询

    Args:
        query: 用户问题

    Returns:
        bool: 是否继续运行
    """
    query = query.strip()

    if not query:
        return True

    # 处理退出命令
    if query.lower() in ['quit', 'exit', 'q', '退出']:
        print("\n👋 感谢使用，再见！\n")
        return False

    # 处理查看文档命令
    if query.lower().startswith('docs:'):
        actual_query = query[5:].strip()
        if actual_query:
            show_relevant_docs(actual_query)
        else:
            print("❌ 请输入要查询的内容，例如: docs:员工行为规范")
        return True

    # 处理普通问答
    stream_answer(query)
    return True


def run_interactive():
    """运行交互式问答"""
    print_banner()

    while True:
        try:
            # 获取用户输入
            query = input("❓ 请输入问题: ")

            if not process_query(query):
                break

            print_separator()

        except KeyboardInterrupt:
            print("\n\n👋 感谢使用，再见！\n")
            break
        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            print("请重试...\n")


def run_single(query: str, show_docs: bool = False):
    """
    运行单次问答

    Args:
        query: 用户问题
        show_docs: 是否显示相关文档
    """
    print(f"❓ 问题: {query}")
    print_separator()

    if show_docs:
        show_relevant_docs(query)
        print_separator()

    stream_answer(query)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="员工手册智能问答系统")
    parser.add_argument("query", nargs="?", help="问题内容（可选，不提供则进入交互模式）")
    parser.add_argument("-d", "--docs", action="store_true", help="显示相关文档片段")
    parser.add_argument("-i", "--interactive", action="store_true", help="强制进入交互模式")

    args = parser.parse_args()

    if args.query and not args.interactive:
        # 单次问答模式
        run_single(args.query, args.docs)
    else:
        # 交互模式
        run_interactive()


if __name__ == '__main__':
    main()

"""
简化使用入口
快速测试问答功能
"""
from qa_chain import qa, qa_stream, get_relevant_docs


def interactive_qa():
    """交互式问答"""
    print("=" * 50)
    print("员工手册智能问答系统")
    print("输入 'quit' 退出，输入 'docs:问题' 查看相关文档")
    print("=" * 50)

    while True:
        query = input("\n请输入问题: ").strip()

        if not query:
            continue

        if query.lower() in ['quit', 'exit', 'q']:
            print("再见！")
            break

        # 显示相关文档
        if query.lower().startswith('docs:'):
            actual_query = query[5:].strip()
            docs = get_relevant_docs(actual_query)
            print(f"\n相关文档片段 ({len(docs)}个):")
            for i, doc in enumerate(docs):
                print(f"\n--- 文档 {i+1} ---")
                print(doc.page_content)
            continue

        # 流式回答
        print("\n回答: ", end="")
        for chunk in qa_stream(query):
            print(chunk, end="", flush=True)
        print()


if __name__ == '__main__':
    # 方式1: 直接问答
    # answer = qa("公司员工行为规范有哪些？")
    # print(answer)

    # 方式2: 流式问答
    # for chunk in qa_stream("公司员工行为规范有哪些？"):
    #     print(chunk, end="", flush=True)

    # 方式3: 交互式问答
    interactive_qa()

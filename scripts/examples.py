"""使用示例：演示如何使用扩展后的 RAG 系统。"""
from __future__ import annotations

# ============================================================================
# 示例 1: 基础 RAG 查询（保持向后兼容）
# ============================================================================
def example_basic_rag():
    """基础 RAG 查询示例。"""
    from rag.chain import build_rag_chain

    print("=" * 60)
    print("示例 1: 基础 RAG 查询")
    print("=" * 60)

    # 构建 RAG 链
    chain = build_rag_chain()

    # 提问
    question = "公司的请假流程是什么？"
    answer = chain.ask(question)

    print(f"问题: {answer.question}")
    print(f"答案: {answer.answer}")
    print(f"来源数量: {len(answer.sources)}")
    print()


# ============================================================================
# 示例 2: 使用 Skills
# ============================================================================
def example_skills():
    """使用 Skills 示例。"""
    from skills import get_skill

    print("=" * 60)
    print("示例 2: 使用 Skills")
    print("=" * 60)

    # 获取知识库搜索 Skill
    search_skill = get_skill("knowledge_search")
    if search_skill:
        result = search_skill.execute(query="请假流程", top_k=3)
        if result.success:
            print(f"搜索到 {result.data['count']} 条结果")
            for i, item in enumerate(result.data["results"], 1):
                print(f"\n结果 {i}:")
                print(f"  内容: {item['content'][:100]}...")
                print(f"  相似度: {item['score']}")
        else:
            print(f"执行失败: {result.error}")
    else:
        print("未找到 knowledge_search Skill")

    print()


# ============================================================================
# 示例 3: 列出所有可用的 Skills
# ============================================================================
def example_list_skills():
    """列出所有 Skills。"""
    from skills import get_skill_registry

    print("=" * 60)
    print("示例 3: 列出所有可用的 Skills")
    print("=" * 60)

    registry = get_skill_registry()
    skills = registry.list_skills()

    print(f"共有 {len(skills)} 个 Skills:\n")
    for skill in skills:
        print(f"名称: {skill.metadata.name}")
        print(f"描述: {skill.metadata.description}")
        print(f"分类: {skill.metadata.category}")
        print(f"标签: {', '.join(skill.metadata.tags)}")
        print(f"参数: {len(skill.metadata.parameters)} 个")
        print("-" * 40)

    print()


def main():
    """运行所有示例。"""
    print("\n" + "=" * 60)
    print("RAG 系统扩展功能示例")
    print("=" * 60 + "\n")

    try:
        example_basic_rag()
    except Exception as e:
        print(f"示例 1 失败: {e}\n")

    try:
        example_skills()
    except Exception as e:
        print(f"示例 2 失败: {e}\n")

    try:
        example_list_skills()
    except Exception as e:
        print(f"示例 3 失败: {e}\n")

    print("=" * 60)
    print("所有示例运行完毕")
    print("=" * 60)


if __name__ == "__main__":
    main()

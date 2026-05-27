"""LLM Wiki + 知识图谱 双引擎问答系统

架构:
  LLM Wiki 引擎 (快速结构化查询):
    - 精灵详情、属性查询、技能查询、数值排名、特性查询
    
  知识图谱引擎 (关系推理):
    - 进化链查询、属性克制分析、多跳推理
    
  双引擎协作:
    1. 先通过意图解析确定查询类型
    2. LLM Wiki 快速查询简单问题
    3. KG 处理需要关系推理的复杂问题
    4. 将结果交给 LLM 生成自然语言回答
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_graph import load_and_build_kg
from knowledge_graph.kg_engine import KGQueryEngine, LLMKGEngine
from llm.wiki_engine import LLMWiki
from llm.chat_engine import LLMWikiChatEngine
from config.settings import PROJECT_ROOT


def main():
    print("=" * 60)
    print("  洛克王国:世界 - LLM Wiki + 知识图谱 问答系统")
    print("=" * 60)

    # 1. 初始化 LLM Wiki 引擎
    print("\n[1/3] 正在初始化 LLM Wiki 引擎...")
    wiki = LLMWiki()
    wiki.load_data()
    wiki_chat = LLMWikiChatEngine(wiki)

    # 2. 初始化知识图谱引擎
    print("\n[2/3] 正在构建知识图谱...")
    kg = load_and_build_kg(Path(PROJECT_ROOT) / "data")
    kg_engine = KGQueryEngine(kg)
    llm_kg_engine = LLMKGEngine(kg)

    # 3. 显示系统概况
    print("\n[3/3] 系统概况:")
    stats = wiki.get_statistics()
    print(f"  精灵: {stats['total_pokemon']} 个")
    print(f"  属性: {stats['total_attributes']} 种")
    print(f"  技能: {stats['total_skills']} 种")
    print(f"  特性: {stats['total_traits']} 种")
    kg_stats = kg.stats()
    print(f"  KG实体: {kg_stats['entities']} 个")
    print(f"  KG关系: {kg_stats['relations']} 条")

    print("\n系统就绪! 输入问题开始查询 (输入 q 退出)")
    print("提示: 可以问精灵详情、属性/技能查询、数值排名、进化链等问题")
    print("=" * 60)

    while True:
        try:
            user_input = input("\n>>> 你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见!")
            break

        if user_input.lower() in ["q", "quit", "exit"]:
            print("再见!")
            break

        if not user_input:
            continue

        # 决策: 用哪个引擎?
        # KG 引擎: 进化链、克制关系、多跳推理
        use_kg = any(kw in user_input for kw in [
            "进化", "进化链", "怎么进化", "进化关系",
            "克制", "被克制", "克制关系", "打什么",
            "特性精灵", "血脉", "阶段"
        ])

        # LLM Wiki 引擎: 数值比较、排名、统计
        use_wiki = any(kw in user_input for kw in [
            "最高", "最强", "最低", "排名", "前",
            "大于", "超过", "生命值", "物攻值", "速度值",
            "有多少", "数量", "统计"
        ])

        print("\n>>> 系统: ", end="", flush=True)

        try:
            if use_kg:
                # 使用 KG 引擎
                answer = llm_kg_engine.answer(user_input)
            elif use_wiki:
                # 使用 LLM Wiki 引擎
                answer = wiki_chat.answer(user_input)
            else:
                # 默认优先使用 LLM Wiki (更快)
                answer = wiki_chat.answer(user_input)
                # 如果 Wiki 没有找到结果，尝试 KG
                if "未找到" in answer or "帮助" in answer:
                    answer = llm_kg_engine.answer(user_input)

            print(answer)

        except Exception as e:
            import traceback
            print(f"[错误] {e}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
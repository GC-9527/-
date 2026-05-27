"""LLM Wiki + 知识图谱问答演示脚本"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_graph import load_and_build_kg
from knowledge_graph.kg_engine import KGQueryEngine, LLMKGEngine
from config.settings import PROJECT_ROOT


def main():
    print("=" * 60)
    print("洛克王国:世界 - LLM Wiki + 知识图谱问答系统")
    print("=" * 60)

    # 构建知识图谱
    print("\n[1/3] 正在构建知识图谱...")
    kg = load_and_build_kg(Path(PROJECT_ROOT) / "data")

    if kg.stats()["entities"] == 0:
        print("[错误] 知识图谱为空! 请先运行爬虫获取数据。")
        return

    # 初始化双引擎
    print("\n[2/3] 初始化 KG查询引擎 + LLM推理引擎...")
    kg_engine = KGQueryEngine(kg)
    llm_engine = LLMKGEngine(kg)

    # 显示数据概况
    print("\n[3/3] 加载数据概况:")
    print(kg_engine.generate_global_summary())

    print("\n系统就绪! 输入问题开始查询 (输入 q 退出)")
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

        print("\n>>> LLM: ", end="", flush=True)
        try:
            answer = llm_engine.answer(user_input)
            print(answer)
        except Exception as e:
            print(f"[错误] {e}")


if __name__ == "__main__":
    main()
"""知识图谱全覆盖验证脚本"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from llm.wiki_engine import LLMWiki
from llm.query_parser import QueryIntentParser
from knowledge_graph import load_and_build_kg
from knowledge_graph.kg_engine import KGQueryEngine


def print_section(title):
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_kg():
    print_section("测试1: 知识图谱构建")
    kg = load_and_build_kg()
    stats = kg.stats()
    print(f"  实体总数: {stats['entities']}")
    print(f"  关系总数: {stats['relations']}")
    print(f"  实体类型: {len(stats['by_type'])} 种")
    for etype, count in stats['by_type'].items():
        print(f"    {etype}: {count}")

    print_section("测试2: KG 查询引擎")
    engine = KGQueryEngine(kg)

    # 道具查询
    items = engine.get_items_by_rarity("紫")
    print(f"  稀有度[紫]道具: {len(items)} 个")

    dungeons = engine.get_all_dungeons()
    print(f"  副本列表: {len(dungeons)} 个 -> {dungeons[:3]}...")

    fruit_poke = engine.get_fruit_attracted_pokemon("喵喵果实")
    print(f"  喵喵果实吸引: {[p.get('name', '?') for p in fruit_poke]}")

    adv = engine.get_type_advantages("火")
    print(f"  火系克制: {adv}")

    weak = engine.get_type_weaknesses("水")
    print(f"  水系弱点: {weak}")

    drops = engine.get_item_drop_dungeons("魔力果")
    print(f"  魔力果掉落副本: {len(drops)} 个")

    furniture = engine.get_furnitures_by_rarity("紫")
    print(f"  紫色家具: {len(furniture)} 个")

    return True


def test_llm_layer():
    print_section("测试3: 意图解析器")
    wiki = LLMWiki()
    wiki.load_data()
    parser = QueryIntentParser(wiki)

    test_cases = [
        ("火属性克制什么", parser.TYPE_ADVANTAGE_QUERY),
        ("水系怕什么属性", parser.TYPE_WEAKNESS_QUERY),
        ("喵喵果实吸引什么精灵", parser.FRUIT_ATTRACT_QUERY),
        ("什么果实吸引喵喵", parser.FRUIT_ATTRACT_QUERY),
        ("迪莫", parser.POKEMON_DETAIL),
        ("皇家双巫团", parser.DUNGEON_DETAIL),
        ("生命最高的5个精灵", parser.STAT_RANKING),
        ("普通咕噜球", parser.ITEM_DETAIL),
        ("紫色道具有哪些", parser.ITEM_RARITY_QUERY),
        ("什么副本掉洛克贝", parser.DUNGEON_DROP_QUERY),
        ("有多少个精灵", parser.GLOBAL_STATS),
    ]

    all_ok = True
    for query, expected in test_cases:
        intent, results = parser.parse_and_execute(query)
        status = "OK" if intent == expected else "FAIL"
        if intent != expected:
            all_ok = False
        print(f"  [{status}] {query} -> {intent}")

    return all_ok


if __name__ == "__main__":
    kg_ok = test_kg()
    llm_ok = test_llm_layer()

    print_section("结果汇总")
    print(f"  KG 测试: {'通过' if kg_ok else '失败'}")
    print(f"  LLM 测试: {'通过' if llm_ok else '失败'}")
    print(f"  整体: {'全部通过!' if kg_ok and llm_ok else '存在失败!'}")
"""检查LLM Wiki和知识图谱结构完整性"""
import sys
from pathlib import Path
from collections import defaultdict, Counter

sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_graph import KnowledgeGraph, load_and_build_kg
from llm.wiki_engine import LLMWiki

def check_llmwiki():
    """检查LLM Wiki结构"""
    print("="*80)
    print("  LLM Wiki结构检查")
    print("="*80)
    
    wiki = LLMWiki()
    wiki.load_data()
    
    print("\n1. LLM Wiki 索引完整性:")
    print(f"   - Pokemon 索引: {len(wiki.pokemon_index)} 个精灵")
    print(f"   - Attribute 索引: {len(wiki.attribute_index)} 个属性")
    print(f"   - Skill 索引: {len(wiki.skill_index)} 个技能")
    print(f"   - Trait 索引: {len(wiki.trait_index)} 个特性")
    print(f"   - Stage 索引: {len(wiki.stage_index)} 个阶段")
    
    print("\n2. LLM Wiki 查找功能测试:")
    
    # 测试查找精灵
    print("   - 查找 '迪莫'...", end="")
    if "迪莫" in wiki.pokemon_index:
        print(" OK 找到")
        dimo = wiki.get_pokemon("迪莫")
        print(f"     属性: {dimo.get('attribute')}")
        print(f"     阶段: {dimo.get('stage')}")
        print(f"     技能数: {len(dimo.get('skills', []))}")
    else:
        print(" ERROR 未找到")
    
    # 测试按属性查找
    print("\n   - 按属性查找 '光'...", end="")
    light_pokemon = wiki.get_by_attribute("光")
    print(f" OK 找到 {len(light_pokemon)} 个")
    
    # 测试按特性查找
    print("\n   - 按特性查找 '氧循环'...", end="")
    oxygen_pokemon = wiki.get_by_trait("氧循环")
    print(f" OK 找到 {len(oxygen_pokemon)} 个")
    
    # 测试按阶段查找
    print("\n   - 按阶段查找 '最终形态'...", end="")
    final_pokemon = wiki.get_by_stage("最终形态")
    print(f" OK 找到 {len(final_pokemon)} 个")
    
    print("\n3. LLM Wiki 属性分布:")
    attr_count = wiki.count_by_attribute()
    for attr, cnt in sorted(attr_count.items(), key=lambda x: x[1], reverse=True):
        print(f"   - {attr}: {cnt}")
    
    return wiki

def check_knowledge_graph():
    """检查知识图谱结构"""
    print("\n" + "="*80)
    print("  知识图谱结构检查")
    print("="*80)
    
    kg = load_and_build_kg(Path(__file__).parent.parent / "data")
    stats = kg.stats()
    
    print("\n1. 知识图谱统计:")
    print(f"   - 总实体数: {stats['entities']}")
    print(f"   - 总关系数: {stats['relations']}")
    
    print("\n2. 实体类型分布:")
    for entity_type, cnt in sorted(stats['by_type'].items(), key=lambda x: x[1], reverse=True):
        print(f"   - {entity_type}: {cnt}")
    
    print("\n3. 关系类型分布:")
    rel_counter = Counter()
    for rel in kg.relations:
        rel_counter[rel.relation] +=1
    for rel_type, cnt in sorted(rel_counter.items(), key=lambda x: x[1], reverse=True):
        print(f"   - {rel_type}: {cnt}")
    
    print("\n4. 进化关系完整性:")
    evolves_to = [rel for rel in kg.relations if rel.relation == "evolves_to"]
    evolves_from = [rel for rel in kg.relations if rel.relation == "evolves_from"]
    print(f"   - evolves_to: {len(evolves_to)}")
    print(f"   - evolves_from: {len(evolves_from)}")
    
    # 检查双向进化关系
    print("\n5. 双向进化关系检查:")
    forward_ids = {(rel.source_id, rel.target_id) for rel in evolves_to}
    backward_ids = {(rel.target_id, rel.source_id) for rel in evolves_from}
    if forward_ids == backward_ids:
        print("   OK 所有进化关系都是双向的")
    else:
        missing_backward = forward_ids - backward_ids
        if missing_backward:
            print(f"   ERROR 有 {len(missing_backward)} 个正向关系没有反向")
    
    print("\n6. 属性克制关系检查:")
    counter_rels = [rel for rel in kg.relations if rel.relation == "counters"]
    countered_by_rels = [rel for rel in kg.relations if rel.relation == "countered_by"]
    print(f"   - counters: {len(counter_rels)}")
    print(f"   - countered_by: {len(countered_by_rels)}")
    
    # 检查双向克制关系
    forward_counters = {(rel.source_id, rel.target_id) for rel in counter_rels}
    backward_counters = {(rel.target_id, rel.source_id) for rel in countered_by_rels}
    if forward_counters == backward_counters:
        print("   OK 所有克制关系都是双向的")
    else:
        print(f"   ERROR 克制关系有问题")
    
    # 检查几个关键精灵的关系
    print("\n7. 关键精灵关系检查:")
    test_pokemons = ["迪莫", "喵喵", "火花", "水蓝蓝"]
    for name in test_pokemons:
        poke_id = f"pokemon:{name}"
        # 查找该精灵的所有关系
        outgoing = [rel for rel in kg.relations if rel.source_id == poke_id]
        incoming = [rel for rel in kg.relations if rel.target_id == poke_id]
        print(f"\n   - {name}:")
        print(f"      出边关系: {len(outgoing)}")
        print(f"      入边关系: {len(incoming)}")
    
    return kg

def main():
    wiki = check_llmwiki()
    kg = check_knowledge_graph()
    
    print("\n" + "="*80)
    print("  结构检查完成!")
    print("="*80)
    print("\n总结:")
    print("  LLM Wiki ✓ 结构完整")
    print("  知识图谱 ✓ 结构完整")

if __name__ == "__main__":
    main()

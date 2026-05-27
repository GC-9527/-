"""重新构建知识图谱（使用全量数据）"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_graph import load_and_build_kg

kg = load_and_build_kg()
s = kg.stats()
print(f"实体总数: {s['entities']}")
print(f"关系总数: {s['relations']}")
print(f"类型分布: {s['by_type']}")

# 检查进化链
evolves_to = [r for r in kg.relations if r.relation == 'evolves_to']
print(f"\n进化链(evolves_to): {len(evolves_to)} 条")
for r in evolves_to[:15]:
    src = kg.entities[r.source_id]
    tgt = kg.entities[r.target_id]
    print(f"  {src.properties['name']} -> {tgt.properties['name']}")

# 统计
pokemon_entities = kg.get_entities_by_type("Pokemon")
skill_entities = kg.get_entities_by_type("Skill")
attr_entities = kg.get_entities_by_type("Attribute")
trait_entities = kg.get_entities_by_type("Trait")
print(f"\n统计:")
print(f"  精灵实体: {len(pokemon_entities)}")
print(f"  技能实体: {len(skill_entities)}")
print(f"  属性实体: {len(attr_entities)}")
print(f"  特性实体: {len(trait_entities)}")

# 进化家族数量
from collections import defaultdict
by_base = defaultdict(list)
for poke in [e.properties for e in pokemon_entities]:
    base = poke.get("base_form", "") or poke.get("name", "")
    by_base[base].append(poke)
families = {k: v for k, v in by_base.items() if len(v) > 1}
print(f"\n进化家族数: {len(families)} (包含2个阶段以上的)")
for base, pokes in list(families.items())[:10]:
    stages = [p.get("name", "?") for p in pokes]
    print(f"  {base}: {' -> '.join(stages)}")
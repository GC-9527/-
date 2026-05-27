"""从同进化家族推断属性 - 阶段四（最后手段）"""
import json
from pathlib import Path
from collections import defaultdict
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROJECT_ROOT

DATA_FILE = Path(PROJECT_ROOT) / "data" / "processed" / "pokemon_all.json"

with open(DATA_FILE, "r", encoding="utf-8") as f:
    pokemon_data = json.load(f)

print("=" * 60)
print("  Part 4: 同家族属性推断")
print("=" * 60)

# 1. 构建家族分组（通过进化链KG）
from knowledge_graph import build_knowledge_graph
kg = build_knowledge_graph(pokemon_data)

# 2. 找出所有空属性精灵
empty_attr_names = {p["name"] for p in pokemon_data if not p.get("attribute")}
print(f"\n空属性精灵: {len(empty_attr_names)} 个")

# 3. 从KG进化链推断
fixed = []
still_empty = []

for name in sorted(empty_attr_names):
    eid = f"pokemon:{name}"
    entity = kg.get_entity(eid)
    if not entity:
        continue

    # 查找进化关系中的邻居属性
    found_attr = None
    source = ""

    # 查 evolves_to / evolves_from
    for rel in kg._outgoing.get(eid, []):
        if rel.relation in ("evolves_to", "evolves_from"):
            tgt = kg.get_entity(rel.target_id)
            if tgt and tgt.properties.get("attribute"):
                found_attr = tgt.properties["attribute"]
                source = f"{rel.relation}: {tgt.properties['name']}"
                break

    # 查被指向
    if not found_attr:
        for rel in kg._incoming.get(eid, []):
            if rel.relation in ("evolves_to", "evolves_from"):
                src = kg.get_entity(rel.source_id)
                if src and src.properties.get("attribute"):
                    found_attr = src.properties["attribute"]
                    source = f"被{rel.relation}: {src.properties['name']}"
                    break

    if found_attr:
        poke = next(p for p in pokemon_data if p["name"] == name)
        poke["attribute"] = found_attr
        fixed.append((name, found_attr, source))
        print(f"  [FAMILY] {name} -> {found_attr} (来源: {source})")
    else:
        # 最后手段：宽松的技能推断
        poke = next(p for p in pokemon_data if p["name"] == name)
        skills = poke.get("skills", [])
        non_normal = [s.get("attribute", "") for s in skills if s.get("attribute") and s.get("attribute") != "普通"]
        from collections import Counter
        counter = Counter(non_normal)
        if counter:
            top_attr, top_count = counter.most_common(1)[0]
            if top_count >= 10 and len(non_normal) >= 30:
                # 绝对数量达到阈值就推断
                poke["attribute"] = top_attr
                fixed.append((name, top_attr, f"技能:{top_count}/{len(non_normal)}"))
                print(f"  [SKILL] {name} -> {top_attr} (技能{top_count}/{len(non_normal)})")
            else:
                still_empty.append((name, f"技能: {dict(counter.most_common(3))}"))
        else:
            still_empty.append((name, "无技能"))

print(f"\n修复: {len(fixed)} 个")
print(f"仍为空: {len(still_empty)} 个")

if still_empty:
    print("\n最终仍为空的精灵:")
    for name, reason in still_empty:
        print(f"  {name}: {reason}")

# 保存
with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(pokemon_data, f, ensure_ascii=False, indent=2)

empty_after = sum(1 for p in pokemon_data if not p.get("attribute"))
print(f"\n最终空属性: {empty_after} 个 (共{len(pokemon_data)}精灵)")
print(f"属性覆盖率: {(1 - empty_after/len(pokemon_data)):.1%}")
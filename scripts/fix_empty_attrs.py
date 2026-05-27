"""从进化链推断并修复空属性 - 阶段二"""

import json
import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROJECT_ROOT

DATA_FILE = Path(PROJECT_ROOT) / "data" / "processed" / "pokemon_all.json"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


print("=" * 60)
print("  Part 2: 从进化链推断空属性")
print("=" * 60)

pokemon_data = load_data()

# 1. 构建知识图谱来获取进化关系
from knowledge_graph import build_knowledge_graph
kg = build_knowledge_graph(pokemon_data)

# 2. 找出所有空属性精灵
empty_attr_names = {p["name"] for p in pokemon_data if not p.get("attribute")}
print(f"\n空属性精灵: {len(empty_attr_names)} 个")

# 3. 从KG进化链推断属性
inferred = []
failed = []

for name in sorted(empty_attr_names):
    eid = f"pokemon:{name}"
    entity = kg.get_entity(eid)
    if not entity:
        failed.append((name, "KG中找不到实体"))
        continue

    # 查找进化关系中的邻居
    neighbors = []
    # evolves_to 邻居
    for rel in kg._outgoing.get(eid, []):
        if rel.relation == "evolves_to":
            tgt = kg.get_entity(rel.target_id)
            if tgt and tgt.properties.get("attribute"):
                neighbors.append(("进化目标", tgt.properties["name"], tgt.properties["attribute"]))

    # evolves_from 邻居
    for rel in kg._outgoing.get(eid, []):
        if rel.relation == "evolves_from":
            tgt = kg.get_entity(rel.target_id)
            if tgt and tgt.properties.get("attribute"):
                neighbors.append(("进化来源", tgt.properties["name"], tgt.properties["attribute"]))

    # 被其他精灵指向
    for rel in kg._incoming.get(eid, []):
        if rel.relation in ("evolves_to", "evolves_from"):
            src = kg.get_entity(rel.source_id)
            if src and src.properties.get("attribute"):
                neighbors.append((f"被指向({rel.relation})", src.properties["name"], src.properties["attribute"]))

    if neighbors:
        # 取第一个邻居的属性
        rel_type, neighbor_name, attr = neighbors[0]
        # 在原始数据中修改
        poke = next(p for p in pokemon_data if p["name"] == name)
        poke["attribute"] = attr
        inferred.append((name, attr, f"{rel_type}: {neighbor_name}"))
        print(f"  [FIX] {name} <- {attr} (来源: {rel_type} {neighbor_name})")
    else:
        failed.append((name, "无进化关系邻居"))

print(f"\n修复成功: {len(inferred)} 个")
print(f"无法修复: {len(failed)} 个")

if failed:
    print("\n无法修复的精灵:")
    for name, reason in failed:
        poke = next(p for p in pokemon_data if p["name"] == name)
        has_skills = len(poke.get("skills", []))
        has_stats = bool(poke.get("stats"))
        print(f"  {name}: {reason} | 技能={has_skills} stats={has_stats}")

# 保存
save_data(pokemon_data)

# 验证
print(f"\n[验证] 重新统计空属性...")
empty_after = sum(1 for p in pokemon_data if not p.get("attribute"))
print(f"修复前: {len(empty_attr_names)}, 修复后: {empty_after}")
print(f"减少: {len(empty_attr_names) - empty_after} 个")

print("\n" + "=" * 60)
print("  空属性修复完成!")
print("=" * 60)
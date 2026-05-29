"""分析数据字段用于策略模块设计"""
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path(r"c:\Users\初号机驾驶员\Desktop\AI大模型应用第22期\LLM_Wiki\data\processed")

# 1. 精灵数据
with open(DATA_DIR / "pokemon_all.json", "r", encoding="utf-8") as f:
    pokemon_list = json.load(f)

STAT_MAP = {"生命": "hp", "速度": "speed", "物攻": "attack", "物防": "defense", "魔攻": "sp_attack", "魔防": "sp_defense"}

def get_stats(p):
    s = p.get("stats", {})
    return {STAT_MAP.get(k, k): int(v) for k, v in s.items()}

def get_bst(p):
    return sum(get_stats(p).values())

p1 = pokemon_list[0]
print("=== 解析后的种族值 ===")
print(f"  迪莫: {get_stats(p1)} BST={get_bst(p1)}")

# BST 排名
top = sorted(pokemon_list, key=get_bst, reverse=True)[:15]
print(f"\n=== Top 15 BST ===")
for p in top:
    s = get_stats(p)
    print(f"  {p['name']}({p['attribute']}) BST={get_bst(p)} HP={s['hp']} 攻={s['attack']} 防={s['defense']} 魔攻={s['sp_attack']} 魔防={s['sp_defense']} 速={s['speed']}")

# 属性分布
attrs = Counter(p.get("attribute", "") for p in pokemon_list)
print(f"\n=== 属性分布 ({len(attrs)}种) ===")
for a, c in attrs.most_common():
    print(f"  {a}: {c}")

# 进化阶段
stages = Counter(p.get("stage", "") for p in pokemon_list)
print(f"\n=== 进化阶段 ===")
for s, c in stages.most_common():
    print(f"  {s}: {c}")

# 血统
bloodlines = Counter(p.get("bloodline", "") for p in pokemon_list)
print(f"\n=== 血统分布 (前10) ===")
for b, c in bloodlines.most_common(10):
    print(f"  {b}: {c}")

# 2. 属性克制
with open(DATA_DIR / "type_relations.json", "r", encoding="utf-8") as f:
    type_rels = json.load(f)

print(f"\n=== 属性克制矩阵 ({len(type_rels)}种) ===")
for tr in type_rels:
    print(f"  {tr['name_cn']}: 克制={tr.get('super_effective',[])}  不利={tr.get('not_very_effective',[])}")

# 3. 技能数据分析
print(f"\n=== 技能数据 ===")
skill_names = set()
skill_damages = set()
skill_types = set()
skill_attrs = set()
for p in pokemon_list:
    for s in p.get("skills", []):
        skill_names.add(s.get("name", ""))
        skill_damages.add(s.get("damage", ""))
        skill_types.add(s.get("type", ""))
        skill_attrs.add(s.get("attribute", ""))

print(f"  唯一技能名: {len(skill_names)}")
print(f"  伤害值范围: {sorted(skill_damages, key=lambda x: int(x) if x.isdigit() else 0)}")
print(f"  技能类型: {skill_types}")
print(f"  技能属性: {len(skill_attrs)}种 -> {sorted(skill_attrs)}")

# 血统技能
all_bloodline_skills = set()
for p in pokemon_list:
    bs = p.get("bloodline_skill", "")
    for s in bs.split(","):
        s = s.strip()
        if s:
            all_bloodline_skills.add(s)
print(f"  血统技能: {len(all_bloodline_skills)}个")

print("\n=== 汇总 ===")
print(f"  精灵: {len(pokemon_list)}")
print(f"  属性: {len(attrs)}种")
print(f"  技能: {len(skill_names)}种")
print(f"  平均BST: {sum(get_bst(p) for p in pokemon_list)/len(pokemon_list):.0f}")
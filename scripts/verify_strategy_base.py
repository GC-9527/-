"""验证策略模块基础设施"""
import sys
sys.path.insert(0, ".")

from strategy.type_chart import TypeChart
from strategy.stats_utils import load_pokemon_data, parse_pokemon, get_role_score, get_best_skill

print("=== 1. TypeChart ===")
tc = TypeChart()
print(f"  属性数: {len(tc.get_all_attributes())}")
print(f"  火->草: {tc.get_effectiveness('火', '草')}")
print(f"  火->水: {tc.get_effectiveness('火', '水')}")
print(f"  火弱点: {tc.get_weaknesses('火')}")
print(f"  火抗性: {tc.get_resistances('火')}")

print("\n=== 2. Stats Utils ===")
pokemon = load_pokemon_data()
p = parse_pokemon(pokemon[0])
print(f"  迪莫: BST={p['bst']}  stats={p['stats']}")
print(f"  角色评分: {get_role_score(p)}")
bs = get_best_skill(p, "光")
print(f"  最强本系技能: {bs['name']} 伤害={bs['damage']}")

print("\n=== 3. Top 10 BST ===")
all_parsed = [parse_pokemon(d) for d in pokemon]
top10 = sorted(all_parsed, key=lambda x: x["bst"], reverse=True)[:10]
for x in top10:
    print(f"  {x['name']}({x['attribute']}) BST={x['bst']} 速={x['stats']['speed']}")

print("\n全部通过!")
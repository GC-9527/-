"""验证补充的三个方法"""
import sys
sys.path.insert(0, ".")

from strategy.team_builder import TeamBuilder

tb = TeamBuilder()

print("=== 1. find_coverage_gaps('火') ===")
gaps = tb.find_coverage_gaps("火")
print(f"弱点: {gaps['weaknesses']}")
for g in gaps["coverage_gaps"]:
    print(f"  {g['weakness']} -> 补盲: {g['cover_attributes'][:4]} 例: {g['example_pokemon'][:3]}")

print("\n=== 2. suggest_roles ===")
roles = tb.suggest_roles(["迪莫", "火花", "水蓝蓝"])
for r in roles:
    print(f"  {r['name']}({r['attribute']}) BST={r['bst']} 角色={r['role']}")
    print(f"    评分: 输出={r['role_scores']['attacker']:.0f} 坦克={r['role_scores']['tank']:.0f} 速攻={r['role_scores']['sweeper']:.0f}")

print("\n=== 3. rate_pokemon_role('圣剑骑士') ===")
r = tb.rate_pokemon_role("圣剑骑士")
print(f"  {r['name']}({r['attribute']}) BST={r['bst']} 最佳={r['best_role']}")
print(f"  评分: {r['roles']}")

print("\n全部通过!")
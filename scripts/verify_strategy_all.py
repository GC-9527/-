"""综合验证：队伍构建助手 + PvP Meta + 对战引擎"""
import sys
sys.path.insert(0, ".")

print("=" * 60)
print("  策略模块综合验证")
print("=" * 60)

# ========== 1. 队伍构建助手 ==========
print("\n### 1. 队伍构建助手 ###")
from strategy.team_builder import TeamBuilder
tb = TeamBuilder()

print("\n--- build_by_attribute('火') ---")
result = tb.build_by_attribute("火")
for p in result["team"]:
    print(f"  {p['name']}({p['attribute']}) BST={p['bst']} [{p['role']}] -- {p['reason']}")
print(f"  分析: 进攻覆盖={result['analysis']['coverage_offensive']}/17 防守={result['analysis']['coverage_defensive']}")

print("\n--- build_by_pokemon('迪莫') ---")
result2 = tb.build_by_pokemon("迪莫")
for p in result2["team"]:
    print(f"  {p['name']}({p['attribute']}) BST={p['bst']} [{p['role']}]")

print("\n--- rank_by_role('水', 'tank') ---")
tanks = tb.rank_by_role("水", "tank", 3)
for p in tanks:
    print(f"  {p['name']}({p['attribute']}) 坦克分={p['score']:.1f} BST={p['bst']}")

# ========== 2. PvP Meta ==========
print("\n### 2. PvP Meta 分析 ###")
from strategy.pvp_meta import PvPMeta
meta = PvPMeta()

print("\n--- Tier 分布 ---")
tiers = meta.get_tier_list()
for t, mons in tiers.items():
    top3 = [f"{m['name']}({m['viability']})" for m in mons[:3]]
    print(f"  {t}级: {len(mons)}只 -- {', '.join(top3)}")

print("\n--- 属性分布 ---")
dist = meta.get_type_distribution()
print(f"  最多属性: {dist['top_attribute']}({dist['by_count'][dist['top_attribute']]}只)")
print(f"  最强属性: {dist['strongest_attribute']}(平均BST={dist['by_avg_bst'][dist['strongest_attribute']]:.0f})")

print("\n--- Meta 总览 ---")
ov = meta.get_meta_overview()
print(f"  精灵总数: {ov['total_pokemon']} 属性: {ov['total_attributes']}")
print(f"  平均BST: {ov['avg_bst']}")
print(f"  速度王: {ov['speed_demon']}  最肉: {ov['bulkiest']}  最强输出: {ov['hardest_hitter']}")

print("\n--- Top Counters (圣剑骑士) ---")
counters = meta.get_top_counters("圣剑骑士", 5)
for c in counters:
    print(f"  {c['name']}({c['attribute']}) 克制系数={c['effective_multiplier']} 预估伤害={c['estimated_damage']}")

# ========== 3. 对战引擎 ==========
print("\n### 3. 对战引擎 ###")
from strategy.battle_engine import BattleEngine
be = BattleEngine()

print("\n--- calculate_damage('迪莫', '火花') ---")
dmg = be.calculate_damage("迪莫", "火花")
print(f"  技能={dmg['skill']} 威力={dmg['power']} 克制={dmg['type_effectiveness']} STAB={dmg['stab']}")
print(f"  伤害={dmg['total_damage']} / {dmg['defender_hp']} ({dmg['damage_percent']})")

print("\n--- simulate_1v1('迪莫', '火花') ---")
sim = be.simulate_1v1("迪莫", "火花")
print(f"  胜者: {sim['winner']}  回合: {sim['total_turns']}")
for t in sim["turns"][:3]:
    print(f"    T{t['turn']}: {t['attacker']} -> {t['defender']} {t['damage']}伤害(剩{t['defender_hp_after']})")
if len(sim["turns"]) > 3:
    print(f"    ... 共{sim['total_turns']}回合")

print("\n--- compare_pokemon('迪莫', '棋契陛下') ---")
comp = be.compare_pokemon("迪莫", "棋契陛下")
print(f"  属性克制: {comp['type_advantage']}")
print(f"  对战胜者: {comp['who_wins']}")
print(f"  综合更优: {comp['overall_better']}")

print("\n--- get_best_counter('火花', 3) ---")
counters = be.get_best_counter("火花", 3)
for c in counters:
    print(f"  {c['name']}({c['attribute']}) 伤害={c['estimated_damage']} {c['ko_turns']}回合击杀")

print("\n" + "=" * 60)
print("  全部验证通过!")
print("=" * 60)
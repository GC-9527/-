"""全面数据审计脚本 - 检查所有缺失字段和异常"""
import json
from pathlib import Path
from collections import defaultdict, Counter

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

def main():
    print("="*80)
    print("  全面数据集审计报告")
    print("="*80)
    
    # 加载数据
    with open(POKE_ALL, "r", encoding="utf-8") as f:
        pokes = json.load(f)
    print(f"\n总精灵数量: {len(pokes)}")
    
    # 字段定义
    ALL_FIELDS = [
        "name", "url", "attribute", "stats", "trait", 
        "trait_desc", "evolution", "stage", "description", 
        "height", "weight", "bloodline_skill", "base_form", 
        "skills", "pokemon_type", "acquire"
    ]
    CRITICAL_FIELDS = ["name", "url", "attribute", "stats"]
    IMPORTANT_FIELDS = ["trait", "trait_desc", "stage", "base_form"]
    
    # 统计
    missing_stats = defaultdict(list)
    empty_stats = defaultdict(list)
    stats_integrity = defaultdict(list)
    skill_stats = defaultdict(list)
    
    # 遍历每个精灵
    for p in pokes:
        name = p["name"]
        
        # 检查字段缺失
        for field in ALL_FIELDS:
            if field not in p:
                missing_stats[field].append(name)
        
        # 检查空值
        for field in p:
            value = p[field]
            if value is None or (isinstance(value, (str, list, dict)) and len(value) == 0):
                empty_stats[field].append(name)
        
        # 检查stats完整性
        stats = p.get("stats", {})
        expected_stat_names = ["生命", "速度", "物攻", "物防", "魔攻", "魔防"]
        missing_stat_names = []
        for sn in expected_stat_names:
            if sn not in stats or not stats[sn]:
                missing_stat_names.append(sn)
        if missing_stat_names:
            stats_integrity[name] = missing_stat_names
        
        # 检查技能
        skills = p.get("skills", [])
        if not skills:
            skill_stats["无技能"].append(name)
        else:
            # 检查每个技能的完整性
            for sk in skills:
                sk_name = sk.get("name", "")
                for sk_field in ["name", "attribute", "type", "damage"]:
                    if sk_field not in sk or not sk[sk_field]:
                        skill_stats[f"{name}:{sk_name}缺{sk_field}"].append(name)
    
    # 输出报告
    print("\n" + "="*80)
    print("  1. 字段缺失统计")
    print("="*80)
    for field in ALL_FIELDS:
        cnt = len(missing_stats.get(field, []))
        is_critical = field in CRITICAL_FIELDS
        is_important = field in IMPORTANT_FIELDS
        mark = " [CRITICAL]" if is_critical else (" [IMPORTANT]" if is_important else "")
        print(f"  {field:20s} : {cnt:3d} 个精灵 {mark}")
        if cnt > 0 and (is_critical or is_important or cnt < 20):
            print(f"      前{min(10, cnt)}个: {missing_stats[field][:10]}")
    
    print("\n" + "="*80)
    print("  2. 空值统计")
    print("="*80)
    for field in sorted(empty_stats.keys()):
        cnt = len(empty_stats[field])
        print(f"  {field:20s} : {cnt:3d} 个精灵")
        if cnt > 0 and cnt < 20:
            print(f"      精灵: {empty_stats[field]}")
    
    print("\n" + "="*80)
    print("  3. Stats 字段完整性")
    print("="*80)
    if stats_integrity:
        for name, missing in list(stats_integrity.items())[:20]:
            print(f"  {name:15s} 缺少: {missing}")
        if len(stats_integrity) > 20:
            print(f"  ... 还有 {len(stats_integrity) - 20} 个")
    else:
        print("  ✓ 所有精灵的 stats 字段都完整")
    
    print("\n" + "="*80)
    print("  4. 属性分布统计")
    print("="*80)
    attr_counter = Counter()
    for p in pokes:
        attr_counter[p.get("attribute", "未知")] += 1
    for attr, cnt in attr_counter.most_common():
        print(f"  {attr:10s} : {cnt:3d} 个精灵")
    
    print("\n" + "="*80)
    print("  5. 阶段分布统计")
    print("="*80)
    stage_counter = Counter()
    for p in pokes:
        stage_counter[p.get("stage", "未知")] += 1
    for stage, cnt in stage_counter.most_common():
        print(f"  {stage:15s} : {cnt:3d} 个精灵")
    
    print("\n" + "="*80)
    print("  6. 详细问题清单")
    print("="*80)
    
    # 汇总所有有问题的精灵
    problem_pokemons = set()
    for field in empty_stats:
        problem_pokemons.update(empty_stats[field])
    problem_pokemons.update(stats_integrity.keys())
    
    print(f"\n有问题的精灵总数: {len(problem_pokemons)} / {len(pokes)} ({len(problem_pokemons)/len(pokes)*100:.1f}%)")
    
    # 逐个检查
    print("\n详细问题清单:")
    for name in sorted(problem_pokemons):
        p = next((x for x in pokes if x["name"] == name), None)
        if not p:
            continue
        problems = []
        for field in ALL_FIELDS:
            if field not in p or not p.get(field):
                problems.append(field)
        stats = p.get("stats", {})
        missing_stat_names = [sn for sn in ["生命", "速度", "物攻", "物防", "魔攻", "魔防"] 
                               if sn not in stats or not stats[sn]]
        if missing_stat_names:
            problems.append(f"stats缺{missing_stat_names}")
        if problems:
            print(f"  {name:15s} : {', '.join(problems)}")
    
    print("\n" + "="*80)
    print("  审计完成!")
    print("="*80)

if __name__ == "__main__":
    main()

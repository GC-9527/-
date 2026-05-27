"""简洁数据集审计报告"""
import json
from pathlib import Path
from collections import defaultdict, Counter

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

def main():
    print("="*80)
    print("  数据集完整性审计报告")
    print("="*80)
    
    with open(POKE_ALL, "r", encoding="utf-8") as f:
        pokes = json.load(f)
    
    print(f"\n总精灵数量: {len(pokes)}")
    
    # 统计缺失
    empty_counts = defaultdict(int)
    critical_empty = []
    
    for p in pokes:
        name = p["name"]
        
        # 检查核心字段
        issues = []
        if not p.get("stats"):
            issues.append("无stats")
            empty_counts["stats"] +=1
        if not p.get("attribute"):
            issues.append("无属性")
            empty_counts["attribute"] +=1
        
        # 检查其他空值
        for field in ["trait", "stage", "base_form", "description", "trait_desc"]:
            if not p.get(field):
                empty_counts[field] +=1
        
        # 检查 stats 6项是否都有
        stats = p.get("stats", {})
        missing_stat_names = []
        for sn in ["生命", "速度", "物攻", "物防", "魔攻", "魔防"]:
            if sn not in stats or not stats[sn]:
                missing_stat_names.append(sn)
        if missing_stat_names:
            empty_counts["stats项缺失"] +=1
        
        if issues or missing_stat_names:
            critical_empty.append( (name, issues, missing_stat_names) )
    
    # 输出核心问题
    print("\n" + "="*80)
    print("  核心问题统计")
    print("="*80)
    
    print("\n严重问题精灵 (需修复):")
    if critical_empty:
        print(f"\n共 {len(critical_empty)} 个:")
        for name, issues, missing_stats in critical_empty:
            print(f"  {name}")
            if issues:
                print(f"    - {', '.join(issues)}")
            if missing_stats:
                print(f"    - stats缺: {missing_stats}")
    else:
        print("  ✓ 无严重问题!")
    
    print("\n" + "="*80)
    print("  空值汇总统计")
    print("="*80)
    for field in sorted(empty_counts.keys()):
        cnt = empty_counts[field]
        pct = (cnt / len(pokes)) * 100
        print(f"  {field:20s} : {cnt:4d} ({pct:5.1f}%)")
    
    print("\n" + "="*80)
    print("  数据完整性摘要")
    print("="*80)
    print(f"  完整率: {100 - len(critical_empty)/len(pokes)*100:.1f}%")
    print(f"  属性覆盖率: {(len(pokes) - empty_counts.get('attribute',0))/len(pokes)*100:.1f}%")
    print(f"  Stats 完整率: {(len(pokes) - empty_counts.get('stats项缺失',0))/len(pokes)*100:.1f}%")
    print("\n审计完成!")

if __name__ == "__main__":
    main()

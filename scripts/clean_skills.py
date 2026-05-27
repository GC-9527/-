"""清理技能数据，过滤掉无效数据"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
INPUT_FILE = DATA_DIR / "skills_all.json"
OUTPUT_FILE = DATA_DIR / "skills_clean.json"

print("=" * 60)
print("  技能数据清理")
print("=" * 60)

# 加载数据
print(f"\n加载技能数据: {INPUT_FILE}")
data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

# 过滤有效技能（有属性或类别）
valid_skills = []
for sk in data:
    name = sk.get("name", "")
    # 过滤明显的非技能页面
    skip_names = [
        "opensearch_desc.php", "首页", "图鉴", "地图", "工具", "攻略",
        "其他", "WIKI首页", "精灵图鉴", "精灵筛选", "道具图鉴",
        "道具筛选", "技能图鉴", "技能筛选", "属性克制", "地区形态",
        "首领形态", "副本BOSS", "阵容", "蛋组", "任务", "性格",
        "炼金", "服装", "世界观", "邮件", "特殊:", "分类:"
    ]
    if any(n in name for n in skip_names):
        continue
    if (sk.get("attribute") or sk.get("category")) and name:
        valid_skills.append(sk)

print(f"原始数据: {len(data)} 条")
print(f"有效技能: {len(valid_skills)} 条")

# 保存清理后的数据
OUTPUT_FILE.write_text(json.dumps(valid_skills, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n清理后数据已保存: {OUTPUT_FILE}")

# 统计信息
print("\n" + "=" * 60)
print("  统计信息")
print("=" * 60)

from collections import defaultdict

cat_stats = defaultdict(int)
attr_stats = defaultdict(int)
for sk in valid_skills:
    cat_stats[sk.get("category", "其他")] += 1
    attr_stats[sk.get("attribute", "其他")] += 1

print(f"\n技能类别:")
for cat, count in sorted(cat_stats.items()):
    print(f"  {cat}: {count}")

print(f"\n属性分布 (Top 15):")
for attr, count in sorted(attr_stats.items(), key=lambda x: -x[1])[:15]:
    print(f"  {attr}: {count}")

print(f"\n字段完整率:")
fields = ["name", "attribute", "category", "energy_cost", "power", "effect", "description", "version"]
for field in fields:
    count = sum(1 for s in valid_skills if s.get(field))
    print(f"  {field}: {count}/{len(valid_skills)} ({count/len(valid_skills)*100:.1f}%)")

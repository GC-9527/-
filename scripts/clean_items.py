"""清理道具数据 - 去掉非道具页面，统计有效道具"""
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
INPUT = DATA_DIR / "items_all.json"

with open(INPUT, "r", encoding="utf-8") as f:
    items = json.load(f)

print(f"原始数据: {len(items)} 条")

# 过滤: 只保留有 main_category 字段的道具
valid_items = [i for i in items if i.get("main_category")]
print(f"有效道具: {len(valid_items)} 条")

# 分类统计
cat_counter = Counter()
for item in valid_items:
    cat_counter[item.get("main_category", "未知")] += 1

print(f"\n分类统计:")
for cat, cnt in cat_counter.most_common():
    print(f"  {cat}: {cnt}")

# 字段完整率
fields = ["name", "rarity", "main_category", "sub_category", "usage", "description", "source", "icon", "version"]
print(f"\n字段完整率:")
for field in fields:
    count = sum(1 for i in valid_items if i.get(field))
    pct = count / len(valid_items) * 100 if valid_items else 0
    print(f"  {field}: {count}/{len(valid_items)} ({pct:.1f}%)")

# 保存清理后的数据
with open(INPUT, "w", encoding="utf-8") as f:
    json.dump(valid_items, f, ensure_ascii=False, indent=2)
print(f"\n已保存清理后数据: {len(valid_items)} 条 -> {INPUT}")

# 列出非道具页面的类型
non_items = [i for i in items if not i.get("main_category")]
non_cat = Counter()
for ni in non_items:
    name = ni.get("name", "")
    if "特殊:" in name:
        non_cat["特殊页面"] += 1
    elif "MediaWiki:" in name:
        non_cat["MediaWiki页"] += 1
    elif "index.php" in name:
        non_cat["系统页"] += 1
    elif "Widget" in name:
        non_cat["Widget"] += 1
    elif "Gadget" in name:
        non_cat["Gadget"] += 1
    else:
        non_cat["其他非道具"] += 1

print(f"\n剔除的非道具页面 {len(non_items)} 条:")
for cat, cnt in non_cat.most_common():
    print(f"  {cat}: {cnt}")
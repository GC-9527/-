"""找出所有缺失关键字段的精灵，生成重爬列表"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

# 按缺失字段分类
missing_stage = []
missing_base_form = []
missing_trait = []
missing_desc = []
missing_stats = []
# 综合缺失（wikitext完全失败的那种）
missing_core = []

for p in pokes:
    name = p["name"]
    url = p["url"]
    
    has_stage = bool(p.get("stage"))
    has_base = bool(p.get("base_form"))
    has_trait = bool(p.get("trait"))
    has_desc = bool(p.get("description"))
    has_stats = bool(p.get("stats"))

    if not has_stage:
        missing_stage.append(name)
    if not has_base:
        missing_base_form.append(name)
    if not has_trait:
        missing_trait.append(name)
    if not has_desc:
        missing_desc.append(name)
    if not has_stats:
        missing_stats.append(name)

    # 核心字段缺失3个以上的，说明wikitext完全失败
    missing_count = sum([not has_stage, not has_base, not has_trait, not has_desc])
    if missing_count >= 3:
        missing_core.append({"name": name, "url": url, "missing": missing_count})

print(f"缺少 stage:      {len(missing_stage)} 个")
print(f"缺少 base_form:  {len(missing_base_form)} 个")  
print(f"缺少 trait:      {len(missing_trait)} 个")
print(f"缺少 description:{len(missing_desc)} 个")
print(f"缺少 stats:      {len(missing_stats)} 个")
print(f"\n核心字段大量缺失(wikitext失败): {len(missing_core)} 个")

print(f"\n{'='*60}")
print("需要重爬的精灵列表:")
print(f"{'='*60}")
for i, item in enumerate(missing_core, 1):
    print(f"  {i:2d}. {item['name']}")
    print(f"      缺失 {item['missing']} 个核心字段 | {item['url']}")

# 单独检查 stats 缺失的
if missing_stats:
    print(f"\n缺少stats的精灵:")
    for name in missing_stats:
        p = next((p for p in pokes if p["name"] == name), None)
        if p:
            print(f"  {name}: url={p['url']}")

# 保存重爬列表
to_recrawl = [{"name": item["name"], "url": item["url"]} for item in missing_core]
# 加上缺stats的
for name in missing_stats:
    if name not in [m["name"] for m in missing_core]:
        p = next((p for p in pokes if p["name"] == name), None)
        if p:
            to_recrawl.append({"name": name, "url": p["url"]})

with open(DATA_DIR / "pokemon_to_recrawl.json", "w", encoding="utf-8") as f:
    json.dump(to_recrawl, f, ensure_ascii=False, indent=2)
print(f"\n已保存 {len(to_recrawl)} 个待重爬精灵到 pokemon_to_recrawl.json")
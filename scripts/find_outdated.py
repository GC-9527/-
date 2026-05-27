import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

# 找出所有需要重新爬取的精灵
outdated = []
for p in pokes:
    # 检查是否有旧的默认 stats
    stats = p.get("stats", {})
    is_default_stats = (
        stats.get("生命") == "100" and
        stats.get("速度") == "120" and
        stats.get("物攻") == "20" and
        stats.get("物防") == "15" and
        stats.get("魔攻") == "20" and
        stats.get("魔防") == "25"
    )

    # 检查是否缺少重要字段
    missing_fields = []
    if not p.get("trait"):
        missing_fields.append("trait")
    if not p.get("description"):
        missing_fields.append("description")
    if not p.get("base_form"):
        missing_fields.append("base_form")
    if not p.get("stage"):
        missing_fields.append("stage")

    if is_default_stats or missing_fields:
        outdated.append({
            "name": p["name"],
            "url": p["url"],
            "is_default_stats": is_default_stats,
            "missing_fields": missing_fields
        })

print(f"发现 {len(outdated)} 个可能过期的精灵:\n")
for i, p in enumerate(outdated[:20], 1):
    print(f"{i}. {p['name']}")
    print(f"   默认stats: {p['is_default_stats']}, 缺少: {p['missing_fields']}")
    print(f"   URL: {p['url']}\n")

if len(outdated) > 20:
    print(f"... 还有 {len(outdated) - 20} 个")

print(f"\n总计: {len(outdated)} 个需要重新爬取")

# 保存到文件
with open(DATA_DIR / "pokemon_outdated.json", "w", encoding="utf-8") as f:
    json.dump([{"name": p["name"], "url": p["url"]} for p in outdated], f, ensure_ascii=False, indent=2)
print(f"\n已保存到 pokemon_outdated.json")

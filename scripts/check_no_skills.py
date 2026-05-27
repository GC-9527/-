"""检查缺少技能的精灵"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"

with open(DATA_DIR / "pokemon_all.json", "r", encoding="utf-8") as f:
    pokes = json.load(f)

no_skill = [p for p in pokes if not p.get("skills") or len(p["skills"]) == 0]
print(f"缺少技能的精灵: {len(no_skill)} 个")
for p in no_skill:
    print(f"  - {p['name']} ({p.get('url', '?')})")
    print(f"    attribute: {p.get('attribute')}")
    print(f"    stage: {p.get('stage')}")
    print(f"    stats: {p.get('stats')}")
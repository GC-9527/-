import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

# 找鸭吉吉
for p in pokes:
    if p["name"] in ["鸭吉吉", "奇丽草", "星尘虫"]:
        print(f"{'='*60}")
        print(f"精灵: {p['name']}")
        print(f"{'='*60}")
        for k, v in p.items():
            if k != "skills":
                print(f"{k}: {v}")
        print(f"\n技能数量: {len(p.get('skills', []))}")
        print()

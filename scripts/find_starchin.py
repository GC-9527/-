"""查找星尘虫并输出完整数据"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

for p in pokes:
    if p.get("name") == "星尘虫":
        print("="*60)
        print("星尘虫 完整数据")
        print("="*60)
        print(json.dumps(p, ensure_ascii=False, indent=2))
        break

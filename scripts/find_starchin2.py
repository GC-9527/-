"""查找星尘虫并输出不含emoji的摘要"""
import json
from pathlib import Path
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

for p in pokes:
    if p.get("name") == "星尘虫":
        print("="*60)
        print("星尘虫 数据摘要")
        print("="*60)
        print(f"name: {p.get('name')}")
        print(f"url: {p.get('url')}")
        print(f"attribute: {p.get('attribute')}")
        print(f"stats: {p.get('stats')}")
        print(f"trait: {p.get('trait')}")
        print(f"trait_desc: {p.get('trait_desc')}")
        print(f"evolution: {p.get('evolution')}")
        print(f"stage: {p.get('stage')}")
        print(f"description: {p.get('description')}")
        print(f"height: {p.get('height')}")
        print(f"weight: {p.get('weight')}")
        print(f"bloodline_skill: {p.get('bloodline_skill')}")
        print(f"base_form: {p.get('base_form')}")
        print(f"skills: {len(p.get('skills', []))} 个技能")
        break

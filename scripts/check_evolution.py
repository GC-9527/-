
"""检查进化链数据"""
import json
from pathlib import Path

data_path = Path(__file__).parent.parent / "data" / "processed" / "pokemon_all.json"
data = json.load(open(data_path, 'r', encoding='utf-8'))

targets = ["喵喵", "喵呜", "魔力猫"]

for name in targets:
    print("\n" + "="*50)
    print(f"精灵: {name}")
    print("="*50)
    pokemon = next((x for x in data if x['name'] == name), None)
    if pokemon:
        print(f"属性: {pokemon.get('attribute')}")
        print(f"阶段: {pokemon.get('stage')}")
        print(f"进化: {pokemon.get('evolution')}")
        print()

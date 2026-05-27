"""更新星尘虫数据到 pokemon_all.json"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

# 星尘虫的新数据
starch = {
    "name": "星尘虫",
    "url": "https://wiki.biligame.com/rocom/%E6%98%9F%E5%B0%98%E8%99%AB",
    "attribute": "虫",
    "trait": "契约的形状",
    "trait_desc": "根据捕捉所用的咕噜球，入场时获得不同效果。",
    "stage": "Ⅰ阶",
    "description": "洛克与精灵开始缔结契约的时候诞生的物种。以精灵契约为食，是极其稀少的物种。囫囵吞下咕噜球后，先整个保存在身体里一段时间，非常久之后才能完全消化掉。虽然也能吃其他食物，但很难从中获取养分。",
    "base_form": "星辰虫",
    "stats": {}
}

# 更新数据
updated = False
for i, p in enumerate(pokes):
    if p["name"] == "星尘虫":
        old_skills = p.get("skills", [])
        starch["skills"] = old_skills
        pokes[i] = starch
        updated = True
        print(f"更新 星尘虫: 属性={starch['attribute']}, 阶段={starch['stage']}, 特性={starch['trait']}")
        print(f"  基础形态={starch['base_form']}, 技能数={len(old_skills)}")
        break

if updated:
    with open(POKE_ALL, "w", encoding="utf-8") as f:
        json.dump(pokes, f, ensure_ascii=False, indent=2)
    print("已保存!")
else:
    print("未找到星尘虫")
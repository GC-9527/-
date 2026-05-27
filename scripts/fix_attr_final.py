"""从技能属性推断精灵属性 - 最后手段（低阈值）"""
import json
from pathlib import Path
from collections import Counter
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROJECT_ROOT

DATA_FILE = Path(PROJECT_ROOT) / "data" / "processed" / "pokemon_all.json"

with open(DATA_FILE, "r", encoding="utf-8") as f:
    pokemon_data = json.load(f)

print("=" * 60)
print("  Part 4: 最后手段 - 技能推断(宽松阈值)")
print("=" * 60)

empty_attr = [p for p in pokemon_data if not p.get("attribute")]
print(f"\n空属性精灵: {len(empty_attr)} 个\n")

fixed = []
still_empty = []

for poke in empty_attr:
    name = poke["name"]
    skills = poke.get("skills", [])

    if not skills:
        still_empty.append((name, "无技能"))
        continue

    non_normal = [s.get("attribute", "") for s in skills if s.get("attribute") and s.get("attribute") != "普通"]

    if not non_normal:
        still_empty.append((name, "仅普通技能"))
        continue

    counter = Counter(non_normal)
    most_common = counter.most_common(2)
    top_attr, top_count = most_common[0]
    total = len(non_normal)
    ratio = top_count / total

    if len(most_common) >= 2:
        second_attr, second_count = most_common[1]
        print(f"  {name}: top={top_attr}({top_count}/{total}, {ratio:.0%})  second={second_attr}({second_count}/{total})")
    else:
        print(f"  {name}: top={top_attr}({top_count}/{total}, {ratio:.0%})")

    # 宽松阈值: top_count >= 10 且 ratio >= 0.15
    if top_count >= 10 and ratio >= 0.15:
        poke["attribute"] = top_attr
        fixed.append((name, top_attr, top_count, total))
        print(f"    -> [FIX] {name} = {top_attr} ({top_count}/{total})")
    elif top_count >= 16:
        # 不管比例, 绝对数量足够大就采纳
        poke["attribute"] = top_attr
        fixed.append((name, top_attr, top_count, total))
        print(f"    -> [FIX-ABS] {name} = {top_attr} ({top_count}/{total})")
    else:
        still_empty.append((name, f"top={top_attr}({top_count}/{total})"))

print(f"\n修复: {len(fixed)} 个")
for name, attr, cnt, total in fixed:
    print(f"  {name} = {attr} ({cnt}/{total})")

print(f"\n仍为空: {len(still_empty)} 个")
for name, reason in still_empty:
    print(f"  {name}: {reason}")

# 保存
with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(pokemon_data, f, ensure_ascii=False, indent=2)

empty_after = sum(1 for p in pokemon_data if not p.get("attribute"))
print(f"\n最终空属性: {empty_after} 个 (共{len(pokemon_data)}精灵)")
print(f"属性覆盖率: {(1 - empty_after/len(pokemon_data)):.1%}")
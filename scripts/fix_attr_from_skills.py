"""从技能属性推断精灵属性 v2 - 排除通用"普通"技能干扰"""
import json
from pathlib import Path
from collections import Counter
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROJECT_ROOT

DATA_FILE = Path(PROJECT_ROOT) / "data" / "processed" / "pokemon_all.json"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


pokemon_data = load_data()

# 回滚之前4个低置信修复（它们都是被"普通"误导的）
rolled_back = 0
for poke in pokemon_data:
    if poke.get("attribute") == "普通":
        if not poke.get("base_form") and not poke.get("trait"):
            poke["attribute"] = ""
            rolled_back += 1
            print(f"  [ROLLBACK] {poke['name']}: 普通 -> 空")
print()

# 重新读空属性列表
empty_attr = [p for p in pokemon_data if not p.get("attribute")]
print(f"空属性精灵: {len(empty_attr)} 个 (含回滚的{rolled_back}个)\n")

high_conf_fixed = []
low_conf_fixed = []
still_empty = []

for poke in empty_attr:
    name = poke["name"]
    skills = poke.get("skills", [])

    if not skills:
        still_empty.append((name, "无技能"))
        continue

    # 排除"普通"属性（通用技能，不代表精灵属性）
    non_normal_attrs = [s.get("attribute", "") for s in skills if s.get("attribute") and s.get("attribute") != "普通"]

    if not non_normal_attrs:
        # 所有技能都是普通属性，无法判断
        still_empty.append((name, "仅普通技能"))
        continue

    counter = Counter(non_normal_attrs)
    total_non_normal = len(non_normal_attrs)
    most_common = counter.most_common(2)

    top_attr, top_count = most_common[0]
    ratio = top_count / total_non_normal

    if len(most_common) == 1:
        # 只有一种非普通技能属性
        poke["attribute"] = top_attr
        high_conf_fixed.append((name, top_attr, top_count, total_non_normal))
        print(f"  [HIGH] {name} -> {top_attr} (非普通技能{top_count}个, 100%)")
    elif ratio >= 0.5 and top_count >= 8:
        # 超过一半的非普通技能，且绝对数量>=8
        second_attr, second_count = most_common[1]
        poke["attribute"] = top_attr
        high_conf_fixed.append((name, top_attr, top_count, total_non_normal))
        print(f"  [HIGH] {name} -> {top_attr} ({top_count}/{total_non_normal}, {ratio:.0%}, 第二:{second_attr}={second_count})")
    elif top_count >= 14 and top_count >= most_common[1][1] * 1.5:
        # 绝对数量>=14且是第二名的1.5倍
        second_attr, second_count = most_common[1]
        poke["attribute"] = top_attr
        low_conf_fixed.append((name, top_attr, top_count, total_non_normal, second_attr, second_count))
        print(f"  [LOW-A] {name} -> {top_attr} ({top_count}/{total_non_normal}, 第二:{second_attr}={second_count})")
    elif top_count >= 6 and top_count >= most_common[1][1] * 2:
        # 绝对数量>=6且是第二名的2倍
        second_attr, second_count = most_common[1]
        poke["attribute"] = top_attr
        low_conf_fixed.append((name, top_attr, top_count, total_non_normal, second_attr, second_count))
        print(f"  [LOW-B] {name} -> {top_attr} ({top_count}/{total_non_normal}, 第二:{second_attr}={second_count})")
    else:
        still_empty.append((name, f"不够确定: top={top_attr}({top_count}/{total_non_normal})"))

print(f"\n--- 汇总 ---")
print(f"高置信修复: {len(high_conf_fixed)} 个")
print(f"低置信修复: {len(low_conf_fixed)} 个")
print(f"仍为空: {len(still_empty)} 个")
print(f"已回滚: {rolled_back} 个")

if still_empty:
    print(f"\n仍为空的精灵:")
    for name, reason in still_empty:
        print(f"  {name}: {reason}")

# 保存
save_data(pokemon_data)

empty_after = sum(1 for p in pokemon_data if not p.get("attribute"))
print(f"\n最终空属性: {empty_after} 个 (共{len(pokemon_data)}精灵)")
print(f"属性覆盖率: {(1 - empty_after/len(pokemon_data)):.1%}")
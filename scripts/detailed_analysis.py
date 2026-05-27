import json
from pathlib import Path
from collections import Counter, defaultdict
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"
POKE_INDEX = DATA_DIR / "pokemon_index.json"
ATTR_DIR = DATA_DIR / "attributes"

def print_sep(title):
    print(f"\n{'='*80}")
    print(f"  {title}")
    print(f"{'='*80}\n")

def main():
    print_sep("详细数据分析报告")

    # 1. 读取数据
    with open(POKE_ALL, "r", encoding="utf-8") as f:
        pokes = json.load(f)
    with open(POKE_INDEX, "r", encoding="utf-8") as f:
        index = json.load(f)

    print(f"pokemon_all.json: {len(pokes)} 个精灵")
    print(f"pokemon_index.json: {len(index)} 个索引条目")

    # 2. 对比 index 和 all 的差异
    all_names = {p["name"] for p in pokes}
    index_names = {p["name"] for p in index}
    missing_from_all = index_names - all_names
    print(f"\n索引中有但 pokemon_all 中没有的精灵: {len(missing_from_all)} 个")
    if missing_from_all:
        print(f"缺失的精灵: {list(missing_from_all)[:20]}")
        if len(missing_from_all) > 20:
            print(f"... 还有 {len(missing_from_all) - 20} 个")

    # 3. 检查属性分布
    print_sep("属性分布")
    attr_count = Counter()
    for p in pokes:
        attr = p.get("attribute", "未知")
        attr_count[attr] += 1
    for attr, cnt in sorted(attr_count.items()):
        print(f"  {attr}: {cnt} 个精灵")

    # 4. 检查属性文件实际内容
    print_sep("属性文件详细检查")
    attr_files = list(ATTR_DIR.glob("*.json"))
    for f in attr_files:
        try:
            with open(f, "r", encoding="utf-8") as f_obj:
                data = json.load(f_obj)
                if isinstance(data, dict) and "pokemon" in data:
                    file_cnt = len(data["pokemon"])
                    expected_cnt = data.get("count", "N/A")
                    print(f"  {f.name}: 实际 {file_cnt} 个, 声明 {expected_cnt} 个")
                    if file_cnt != expected_cnt:
                        print(f"    [WARN] 数量不匹配!")
        except Exception as e:
            print(f"  {f.name}: 读取失败 - {e}")

    # 5. 检查进化信息
    print_sep("进化信息检查")
    evolution_status = defaultdict(int)
    for p in pokes:
        evo = p.get("evolution", "")
        if not evo:
            evolution_status["无进化信息"] += 1
        elif evo == "无法进化":
            evolution_status["无法进化"] += 1
        else:
            evolution_status["有进化信息"] += 1
    for status, cnt in evolution_status.items():
        print(f"  {status}: {cnt} 个")

    # 6. 检查缺失字段的精灵列表
    print_sep("缺失字段的精灵示例")
    fields_to_check = ["stage", "base_form", "trait", "description", "stats"]
    for field in fields_to_check:
        missing = [p["name"] for p in pokes if not p.get(field)]
        if missing:
            print(f"\n缺少 {field} 的精灵 ({len(missing)} 个):")
            print(f"  {missing[:10]}")
            if len(missing) > 10:
                print(f"  ... 还有 {len(missing) - 10} 个")

    print_sep("分析完成")

if __name__ == "__main__":
    main()

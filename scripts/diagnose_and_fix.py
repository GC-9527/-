"""数据诊断与修正脚本
1. 分析空属性精灵的根因（wikitext失败 vs HTML回退失败）
2. 检测进化链阶段排序异常并自动修正
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROJECT_ROOT

DATA_FILE = Path(PROJECT_ROOT) / "data" / "processed" / "pokemon_all.json"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[OK] 已保存 {len(data)} 个精灵到 pokemon_all.json")


# ============================================================
# Part 1: 空属性诊断
# ============================================================
def diagnose_empty_attributes(pokemon_data):
    """诊断所有空属性精灵"""
    print("=" * 60)
    print("  Part 1: 空属性精灵诊断")
    print("=" * 60)

    empty_attr = [p for p in pokemon_data if not p.get("attribute")]
    print(f"\n空属性精灵总数: {len(empty_attr)}")

    # 分类
    no_wikitext_no_skills = []  # wikitext 404 + 技能也为空
    no_wikitext_has_skills = []  # wikitext 404 + 但有技能(HTML爬取)
    has_wikitext_no_attr = []   # wikitext成功但属性为空(罕见)
    unknown = []

    for p in empty_attr:
        name = p["name"]
        has_stats = bool(p.get("stats"))
        has_base_form = bool(p.get("base_form"))
        has_skills = bool(p.get("skills"))
        has_trait = bool(p.get("trait"))

        # 判断wikitext是否成功: 有base_form或trait说明wikitext成功
        wikitext_ok = has_base_form or has_trait or has_stats
        html_ok = has_skills  # HTML至少能获取技能

        if not wikitext_ok and not html_ok:
            no_wikitext_no_skills.append(name)
        elif not wikitext_ok and html_ok:
            no_wikitext_has_skills.append(name)
        elif wikitext_ok:
            has_wikitext_no_attr.append(name)
        else:
            unknown.append(name)

    print(f"\n[分类1] wikitext 404 + HTML无技能: {len(no_wikitext_no_skills)} 个")
    if no_wikitext_no_skills:
        print(f"  示例: {', '.join(no_wikitext_no_skills[:10])}")

    print(f"\n[分类2] wikitext 404 + HTML有技能但无属性: {len(no_wikitext_has_skills)} 个")
    if no_wikitext_has_skills:
        print(f"  示例: {', '.join(no_wikitext_has_skills[:10])}")

    print(f"\n[分类3] wikitext成功但属性字段为空: {len(has_wikitext_no_attr)} 个")
    if has_wikitext_no_attr:
        for name in has_wikitext_no_attr[:10]:
            p = next(x for x in pokemon_data if x["name"] == name)
            print(f"  {name}: base_form={p.get('base_form','?')} trait={p.get('trait','?')} stats_keys={list(p.get('stats',{}).keys())[:3]}")

    print(f"\n[分类4] 其他: {len(unknown)} 个")

    # 分类2是重点: wikitext不行但HTML能爬到技能, 却无法从HTML提取属性
    # 说明 _extract_attribute_html 对这些页面失效
    print(f"\n[结论] 分类2的{len(no_wikitext_has_skills)}个精灵需要修复HTML属性提取")
    print(f"        分类1的{len(no_wikitext_no_skills)}个精灵连HTML都没有, 可能是空页面")

    return {
        "no_wikitext_no_skills": no_wikitext_no_skills,
        "no_wikitext_has_skills": no_wikitext_has_skills,
        "has_wikitext_no_attr": has_wikitext_no_attr,
        "unknown": unknown,
    }


# ============================================================
# Part 2: 进化链阶段排序诊断与修正
# ============================================================
def diagnose_evolution_stages(pokemon_data):
    """诊断进化链阶段排序问题"""
    print("\n" + "=" * 60)
    print("  Part 2: 进化链阶段排序诊断")
    print("=" * 60)

    stage_order = {"Ⅰ阶": 1, "Ⅱ阶": 2, "Ⅲ阶": 3, "最终形态": 4}

    # 按base_form分组
    by_base = defaultdict(list)
    for p in pokemon_data:
        base = p.get("base_form") or p.get("name")
        by_base[base].append(p)

    # 检查每个家族
    families_with_issues = []
    fix_count = 0

    for base_name, pokes in by_base.items():
        if len(pokes) < 2:
            continue

        # 按阶段排序
        sorted_by_stage = sorted(pokes, key=lambda p: stage_order.get(p.get("stage", ""), 999))

        # 按种族值总和排序（作为验证手段）
        def get_stat_total(p):
            stats = p.get("stats", {})
            return sum(int(v) for v in stats.values() if v.isdigit())

        sorted_by_stats = sorted(pokes, key=get_stat_total)

        # 检测问题1: 同一个家族中有多个同阶段精灵
        stage_counts = defaultdict(list)
        for p in sorted_by_stage:
            stage = p.get("stage", "") or "(空)"
            stage_counts[stage].append(p["name"])

        dup_stages = {k: v for k, v in stage_counts.items() if len(v) > 1}
        if dup_stages:
            families_with_issues.append({
                "family": base_name,
                "issue_type": "重复阶段",
                "detail": dup_stages,
                "pokes": sorted_by_stage,
            })

        # 检测问题2: 阶段标注与种族值不匹配
        # 如果种族值递增但阶段标记不是递增, 说明阶段标错了
        stat_totals = [(p["name"], p.get("stage", ""), get_stat_total(p)) for p in sorted_by_stage]
        if stat_totals:
            # 检查: 应该是进化一阶种族值更高
            names = [s[0] for s in stat_totals]
            stats = [s[2] for s in stat_totals]
            stages = [s[1] for s in stat_totals]

            # 如果有高于最高阶的种族值出现在非最终形态
            max_stat = max(stats) if stats else 0
            for i, (name, stage, stat) in enumerate(stat_totals):
                if stat > 0 and max_stat > 0 and stat == max_stat and stage not in ("最终形态", "Ⅲ阶"):
                    # 这个精灵种族值最高但不是最终形态 -> 阶段可能标错了
                    families_with_issues.append({
                        "family": base_name,
                        "issue_type": "种族值最高但非最终形态",
                        "detail": f"{name}({stage}) stat={stat}, max={max_stat}",
                        "pokes": sorted_by_stage,
                    })
                    break

    # 报告
    print(f"\n发现 {len(families_with_issues)} 个家族存在阶段排序问题:\n")

    for issue in families_with_issues:
        base = issue["family"]
        itype = issue["issue_type"]
        detail = issue["detail"]
        pokes = issue["pokes"]

        names_stages = [(p["name"], p.get("stage", "") or "?") for p in pokes]
        print(f"  [{itype}] {base}:")
        print(f"    详情: {detail}")
        print(f"    阶段分布: {', '.join([f'{n}({s})' for n,s in names_stages])}")

    # 自动修正: 对"重复阶段"的家族, 按种族值重新分配阶段
    print(f"\n[自动修正] 尝试按种族值递增修正阶段标注...")
    stage_labels = ["Ⅰ阶", "Ⅱ阶", "Ⅲ阶", "最终形态"]

    for issue in families_with_issues:
        if issue["issue_type"] != "重复阶段":
            continue

        base = issue["family"]
        pokes = issue["pokes"]

        # 按种族值排序
        pokes_sorted = sorted(pokes, key=lambda p: sum(
            int(v) for v in p.get("stats", {}).values() if v.isdigit()
        ))

        # 如果排序后的顺序确实递增, 重新分配阶段
        if len(pokes_sorted) <= 4:
            new_order = []
            for i, poke in enumerate(pokes_sorted):
                old_stage = poke.get("stage", "")
                if i < len(stage_labels):
                    new_stage = stage_labels[i]
                else:
                    new_stage = "最终形态"

                if old_stage != new_stage:
                    # 在原始数据中修改
                    orig = next(p for p in pokemon_data if p["name"] == poke["name"])
                    orig["stage"] = new_stage
                    new_order.append(f"{poke['name']}: {old_stage}->{new_stage}")
                    fix_count += 1

            if new_order:
                names_stages = [(p["name"], p.get("stage", "")) for p in pokes_sorted]
                chain = " -> ".join([f"{n}({s})" for n, s in names_stages])
                print(f"  [FIXED] {base}: {chain}")
                print(f"          修正: {', '.join(new_order)}")

    print(f"\n共修正了 {fix_count} 个精灵的阶段标注")

    return families_with_issues, fix_count


# ============================================================
# Part 3: 针对修复后的验证
# ============================================================
def verify_fix(pokemon_data):
    """验证修正后的进化链是否正确"""
    print("\n" + "=" * 60)
    print("  Part 3: 修正后验证")
    print("=" * 60)

    from knowledge_graph import build_knowledge_graph
    kg = build_knowledge_graph(pokemon_data)

    # 抽样验证关键家族
    test_cases = [
        ("喵喵", ["喵喵", "喵呜", "叶冕魔力猫", "魔力猫"]),
        ("奇丽草", ["奇丽草", "奇丽叶", "奇丽果", "奇丽花"]),
        ("逗逗", ["逗逗", "气球猫", "梦想三三", "奇梦咪"]),
        ("火花", ["火花", "焰火", "火神"]),
    ]

    all_ok = True
    for base, expected_names in test_cases:
        # 从KG中获取进化链
        from knowledge_graph.kg_engine import KGQueryEngine
        engine = KGQueryEngine(kg)

        # 找到进化链: 从任意一个预期名称开始
        chain = engine.get_evolution_chain(expected_names[0])
        chain_names = [c["name"] for c in chain]

        # 检查expected_names是否都在chain中
        missing = [n for n in expected_names if n not in chain_names]
        extra = [n for n in chain_names if n not in expected_names]

        if not missing and not extra:
            status = "[OK]"
        else:
            status = "[WARN]"
            all_ok = False

        print(f"  {status} {base}: {' -> '.join(chain_names)}")
        if missing:
            print(f"        缺失: {missing}")
        if extra:
            print(f"        多余: {extra}")

    # 统计
    # 从KG获取
    evolves_to = [r for r in kg.relations if r.relation == "evolves_to"]
    print(f"\n进化链总数: {len(evolves_to)} 条")
    print(f"验证结果: {'全部通过' if all_ok else '存在问题'}")
    return all_ok


# ============================================================
# Main
# ============================================================
def main():
    print("洛克王国Wiki - 数据诊断与修正工具")
    print("=" * 60)

    pokemon_data = load_data()
    print(f"加载 {len(pokemon_data)} 个精灵数据\n")

    # Part 1: 空属性诊断
    diag = diagnose_empty_attributes(pokemon_data)

    # Part 2: 进化链阶段修正
    issues, fix_count = diagnose_evolution_stages(pokemon_data)

    if fix_count > 0:
        # 重新按名称去重
        seen = set()
        deduped = []
        for p in pokemon_data:
            if p["name"] not in seen:
                seen.add(p["name"])
                deduped.append(p)
        pokemon_data = deduped

        # 保存修正后的数据
        save_data(pokemon_data)

        # Part 3: 验证
        verify_fix(pokemon_data)

    print("\n" + "=" * 60)
    print("  诊断与修正完成!")
    print(f"  空属性精灵: {len(diag['no_wikitext_has_skills'])} 个需修复HTML提取")
    print(f"  阶段修正: {fix_count} 个精灵")
    print("=" * 60)


if __name__ == "__main__":
    main()
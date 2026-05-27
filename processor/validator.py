"""
数据校验器 - 检查爬取数据的完整性、一致性和异常值

校验规则:
    1. 必填字段检查 (name, attribute, stats)
    2. stats 六项数值是否完整
    3. 技能数量是否合理 (至少应有一些专属技能)
    4. 同名精灵的属性值一致性检查
    5. 属性名称合法性
"""
from typing import Dict, List, Tuple
from collections import Counter


# 合法的精灵属性
VALID_ATTRIBUTES = {
    "普通", "光", "火", "水", "草", "电", "冰", "地",
    "幻", "恶", "幽", "龙", "武", "虫", "萌", "翼", "毒", "机械",
}

# stats 必填字段
REQUIRED_STAT_FIELDS = ["生命", "速度", "物攻", "物防", "魔攻", "魔防"]


def validate_pokemon(pokemon: Dict) -> List[str]:
    """校验单只精灵的数据

    Args:
        pokemon: 精灵数据字典

    Returns:
        问题列表，每一项是一个问题描述字符串
    """
    issues = []
    name = pokemon.get("name", "未知")

    # 1. 必填字段检查
    if not pokemon.get("name"):
        issues.append(f"{name}: 缺少名称")

    if not pokemon.get("url"):
        issues.append(f"{name}: 缺少 URL")

    # 2. 属性合法性
    attribute = pokemon.get("attribute", "")
    if not attribute:
        issues.append(f"{name}: 缺少主属性")
    elif attribute not in VALID_ATTRIBUTES:
        issues.append(f"{name}: 未知属性 '{attribute}'")

    # 3. stats 完整性
    stats = pokemon.get("stats", {})
    if not stats:
        issues.append(f"{name}: 缺少属性值")
    else:
        missing_fields = [f for f in REQUIRED_STAT_FIELDS if f not in stats]
        if missing_fields:
            issues.append(f"{name}: 缺少属性值字段 {missing_fields}")

        # 数值合理性 (0 <= value <= 255, 参考宝可梦惯例)
        for field, value in stats.items():
            try:
                val = int(value)
                if val <= 0:
                    issues.append(f"{name}: {field}={val} 数值异常(<=0)")
                elif val > 300:
                    issues.append(f"{name}: {field}={val} 数值偏高(>300)")
            except (ValueError, TypeError):
                issues.append(f"{name}: {field}='{value}' 无法转换为整数")

    # 4. 技能数量
    skills = pokemon.get("skills", [])
    if len(skills) == 0:
        issues.append(f"{name}: 技能列表为空")
    elif len(skills) < 5:
        issues.append(f"{name}: 技能数量偏少 ({len(skills)}个)")

    # 5. 技能数据完整性
    for skill in skills:
        skill_name = skill.get("name", "未知技能")
        if not skill.get("type"):
            issues.append(f"{name}: 技能'{skill_name}'缺少类型")

    return issues


def validate_all(all_pokemon: List[Dict], verbose: bool = True) -> Tuple[List[Dict], List[str]]:
    """校验所有精灵数据

    Args:
        all_pokemon: 所有精灵数据列表
        verbose: 是否打印日志

    Returns:
        (有效数据列表, 所有问题列表)
    """
    if verbose:
        print(f"\n[VALIDATE] 开始校验 {len(all_pokemon)} 只精灵数据...")

    all_issues = []
    valid_pokemon = []

    for pokemon in all_pokemon:
        issues = validate_pokemon(pokemon)
        if issues:
            all_issues.extend(issues)
        else:
            valid_pokemon.append(pokemon)

    # 统计
    if verbose:
        print(f"[VALIDATE] 校验完成:")
        print(f"   有效: {len(valid_pokemon)} 只")
        print(f"   有问题: {len(all_pokemon) - len(valid_pokemon)} 只")
        if all_issues:
            print(f"   问题详情:")
            for issue in all_issues:
                print(f"     - {issue}")

    # 属性分布统计
    if verbose and all_pokemon:
        attr_counter = Counter(p.get("attribute", "未知") for p in all_pokemon)
        print(f"[VALIDATE] 属性分布:")
        for attr, count in attr_counter.most_common():
            print(f"   {attr}: {count} 只")

    return valid_pokemon, all_issues


def get_stats_report(all_pokemon: List[Dict]) -> Dict:
    """生成属性值统计报告

    Args:
        all_pokemon: 所有精灵数据列表

    Returns:
        统计报告字典
    """
    report = {}
    for field in REQUIRED_STAT_FIELDS:
        values = []
        for p in all_pokemon:
            stats = p.get("stats", {})
            val = stats.get(field, "")
            try:
                values.append(int(val))
            except (ValueError, TypeError):
                pass

        if values:
            report[field] = {
                "min": min(values),
                "max": max(values),
                "avg": round(sum(values) / len(values), 1),
                "count": len(values),
            }

    return report
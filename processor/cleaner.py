"""
数据清洗器 - 清理爬取数据中的噪音、重复和格式问题

清洗规则:
    1. 技能去重 (同名技能只保留第一个)
    2. 清理 description 中的特殊符号 (✦)
    3. 清理空值和空字符串字段
    4. 统一 height 字段格式
"""
import re
from typing import Dict, List, Any
from collections import OrderedDict


def clean_description(text: str) -> str:
    """清理技能描述中的特殊符号

    Args:
        text: 原始描述文本

    Returns:
        清理后的描述
    """
    if not text:
        return ""
    # 去除 ✦ 前缀
    text = text.lstrip("✦").strip()
    # 去除多余空白
    text = re.sub(r'\s+', ' ', text)
    return text


def deduplicate_skills(skills: List[Dict], verbose: bool = True) -> List[Dict]:
    """技能去重 - 按技能名称去重，保留第一个出现的

    Args:
        skills: 技能列表
        verbose: 是否打印日志

    Returns:
        去重后的技能列表
    """
    if not skills:
        return []

    seen = OrderedDict()
    for skill in skills:
        name = skill.get("name", "")
        if name not in seen:
            seen[name] = skill

    removed = len(skills) - len(seen)
    if removed > 0 and verbose:
        print(f"      [CLEAN] 技能去重: {len(skills)} -> {len(seen)} (去除 {removed} 个重复)")

    return list(seen.values())


def clean_pokemon_data(pokemon: Dict, verbose: bool = True) -> Dict:
    """清理单只精灵的数据

    Args:
        pokemon: 原始精灵数据
        verbose: 是否打印日志

    Returns:
        清理后的精灵数据
    """
    cleaned = {}

    # 名称
    cleaned["name"] = pokemon.get("name", "")

    # URL
    cleaned["url"] = pokemon.get("url", "")

    # 属性
    cleaned["attribute"] = pokemon.get("attribute", "")

    # 属性值 (已经是字符串)
    stats = pokemon.get("stats", {})
    if stats:
        cleaned["stats"] = stats

    # 特性
    trait = pokemon.get("trait", "")
    if trait:
        cleaned["trait"] = trait

    # 特性描述
    trait_desc = pokemon.get("trait_desc", "")
    if trait_desc:
        cleaned["trait_desc"] = clean_description(trait_desc)

    # 进化
    evolution = pokemon.get("evolution", "")
    if evolution:
        cleaned["evolution"] = evolution

    # 阶段
    stage = pokemon.get("stage", "")
    if stage:
        cleaned["stage"] = stage

    # 描述
    description = pokemon.get("description", "")
    if description:
        cleaned["description"] = clean_description(description)

    # 获得方式
    acquire = pokemon.get("acquire", "")
    if acquire:
        cleaned["acquire"] = acquire

    # 体型
    height = pokemon.get("height", "")
    if height:
        cleaned["height"] = height

    # 重量
    weight = pokemon.get("weight", "")
    if weight:
        cleaned["weight"] = weight

    # 血脉技能
    bloodline = pokemon.get("bloodline_skill", "")
    if bloodline:
        cleaned["bloodline_skill"] = bloodline

    # 技能列表 - 去重 + 清理描述
    skills = pokemon.get("skills", [])
    if skills:
        cleaned_skills = []
        seen_skill_names = set()
        for skill in skills:
            name = skill.get("name", "")
            if name and name not in seen_skill_names:
                seen_skill_names.add(name)
                cleaned_skill = {
                    "name": name,
                    "damage": skill.get("damage", ""),
                    "type": skill.get("type", ""),
                    "description": clean_description(skill.get("description", "")),
                    "attribute": skill.get("attribute", ""),
                }
                cleaned_skills.append(cleaned_skill)

        removed = len(skills) - len(cleaned_skills)
        if removed > 0 and verbose:
            print(f"      [CLEAN] 技能去重: {len(skills)} -> {len(cleaned_skills)} (去除 {removed} 个重复)")

        cleaned["skills"] = cleaned_skills

    return cleaned


def clean_all_pokemon(all_pokemon: List[Dict], verbose: bool = True) -> List[Dict]:
    """清理所有精灵数据

    Args:
        all_pokemon: 所有精灵数据列表
        verbose: 是否打印日志

    Returns:
        清理后的精灵数据列表
    """
    if verbose:
        print(f"[CLEAN] 开始清理 {len(all_pokemon)} 只精灵数据...")

    cleaned_list = []
    total_skills_before = 0
    total_skills_after = 0

    for pokemon in all_pokemon:
        skills_before = len(pokemon.get("skills", []))
        cleaned = clean_pokemon_data(pokemon, verbose=verbose)
        skills_after = len(cleaned.get("skills", []))
        total_skills_before += skills_before
        total_skills_after += skills_after
        cleaned_list.append(cleaned)

    if verbose:
        print(f"[CLEAN] 清理完成: 总技能 {total_skills_before} -> {total_skills_after} (去除 {total_skills_before - total_skills_after} 个重复)")
        print(f"[CLEAN] description 特殊符号已清理")

    return cleaned_list
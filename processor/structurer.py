"""
数据结构化器 - 将清理后的 JSON 数据转换为 RAG 检索用的文本文档

生成的文档类型:
    1. 精灵概览文档 - 名称、属性、数值、特性、进化等
    2. 技能详情文档 - 每个技能单独成一个文档 (含精灵关联)
    3. 属性汇总文档 - 按属性分类的精灵列表
"""
import json
from typing import Dict, List, Optional
from pathlib import Path

try:
    from config.settings import PROCESSED_DATA_DIR
except ImportError:
    PROJECT_ROOT = Path(__file__).parent.parent
    PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"


def pokemon_to_overview_text(pokemon: Dict) -> str:
    """将精灵数据转换为概览文本

    Args:
        pokemon: 清理后的精灵数据

    Returns:
        概览文本字符串
    """
    parts = []

    # 标题
    name = pokemon.get("name", "未知")
    attribute = pokemon.get("attribute", "未知")
    parts.append(f"精灵名称: {name}")
    parts.append(f"主属性: {attribute}")

    # 进化阶段
    stage = pokemon.get("stage", "")
    if stage:
        parts.append(f"进化阶段: {stage}")

    # 进化条件
    evolution = pokemon.get("evolution", "")
    if evolution:
        parts.append(f"进化条件: {evolution}")

    # 属性值
    stats = pokemon.get("stats", {})
    if stats:
        stat_parts = [f"{k}: {v}" for k, v in stats.items()]
        parts.append(f"属性值: {', '.join(stat_parts)}")

    # 特性
    trait = pokemon.get("trait", "")
    trait_desc = pokemon.get("trait_desc", "")
    if trait:
        parts.append(f"特性: {trait}")
        if trait_desc:
            parts.append(f"特性效果: {trait_desc}")

    # 描述
    description = pokemon.get("description", "")
    if description:
        parts.append(f"精灵描述: {description}")

    # 获得方式
    acquire = pokemon.get("acquire", "")
    if acquire:
        parts.append(f"获得方式: {acquire}")

    # 体型
    height = pokemon.get("height", "")
    if height:
        parts.append(f"体型: {height}")

    # 技能数量
    skills = pokemon.get("skills", [])
    if skills:
        parts.append(f"可学技能数量: {len(skills)}个")

    return "\n".join(parts)


def skills_to_documents(pokemon: Dict, verbose: bool = True) -> List[Dict]:
    """将精灵的技能列表转换为独立的文本文档

    每个技能生成一个独立文档，包含精灵名称、技能名称、类型、威力、描述

    Args:
        pokemon: 清理后的精灵数据
        verbose: 是否打印日志

    Returns:
        技能文档列表，每个包含 id, text, metadata
    """
    documents = []
    pokemon_name = pokemon.get("name", "未知")
    pokemon_attr = pokemon.get("attribute", "未知")

    for skill in pokemon.get("skills", []):
        skill_name = skill.get("name", "")
        skill_type = skill.get("type", "")
        damage = skill.get("damage", "")
        desc = skill.get("description", "")
        skill_attr = skill.get("attribute", "")

        # 构建文本
        parts = [
            f"技能名称: {skill_name}",
            f"所属精灵: {pokemon_name}",
            f"技能属性: {skill_attr}",
            f"技能类型: {skill_type}",
            f"威力: {damage}",
            f"效果: {desc}",
        ]
        text = "\n".join(parts)

        doc = {
            "id": f"skill_{pokemon_name}_{skill_name}",
            "text": text,
            "metadata": {
                "type": "skill",
                "pokemon_name": pokemon_name,
                "pokemon_attribute": pokemon_attr,
                "skill_name": skill_name,
                "skill_attribute": skill_attr,
                "skill_type": skill_type,
                "damage": damage,
            }
        }
        documents.append(doc)

    if verbose:
        print(f"      [STRUCT] {pokemon_name}: 生成 {len(documents)} 个技能文档")

    return documents


def overview_to_documents(all_pokemon: List[Dict], verbose: bool = True) -> List[Dict]:
    """将所有精灵的概览转换为文档列表

    Args:
        all_pokemon: 清理后的所有精灵数据
        verbose: 是否打印日志

    Returns:
        概览文档列表
    """
    documents = []

    for pokemon in all_pokemon:
        text = pokemon_to_overview_text(pokemon)
        doc = {
            "id": f"pokemon_{pokemon.get('name', 'unknown')}",
            "text": text,
            "metadata": {
                "type": "pokemon_overview",
                "pokemon_name": pokemon.get("name", ""),
                "attribute": pokemon.get("attribute", ""),
                "stage": pokemon.get("stage", ""),
            }
        }
        documents.append(doc)

    if verbose:
        print(f"[STRUCT] 生成 {len(documents)} 个精灵概览文档")

    return documents


def build_all_documents(all_pokemon: List[Dict], verbose: bool = True) -> List[Dict]:
    """构建所有 RAG 检索文档

    包含:
        - 精灵概览文档 (每个精灵 1 个)
        - 技能详情文档 (每个技能 1 个)

    Args:
        all_pokemon: 清理后的所有精灵数据
        verbose: 是否打印日志

    Returns:
        所有文档的列表
    """
    if verbose:
        print(f"\n[STRUCT] 开始构建文档...")

    all_docs = []

    # 1. 精灵概览文档
    overview_docs = overview_to_documents(all_pokemon, verbose=verbose)
    all_docs.extend(overview_docs)

    # 2. 技能详情文档
    total_skills = 0
    for pokemon in all_pokemon:
        skill_docs = skills_to_documents(pokemon, verbose=verbose)
        all_docs.extend(skill_docs)
        total_skills += len(skill_docs)

    if verbose:
        print(f"[STRUCT] 文档构建完成: {len(overview_docs)} 个概览 + {total_skills} 个技能 = {len(all_docs)} 个文档")

    return all_docs


def save_documents_to_file(documents: List[Dict], file_path: Path, verbose: bool = True) -> None:
    """将文档列表保存为 JSON 文件

    Args:
        documents: 文档列表
        file_path: 保存路径
        verbose: 是否打印日志
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2)

    if verbose:
        print(f"[STRUCT] 文档已保存: {file_path} ({len(documents)} 条)")
"""精灵种族值和技能解析工具"""
import json
from pathlib import Path
from typing import Dict, List, Optional, Any


# stats 字典中文键 -> 英文属性名
STAT_MAP = {
    "生命": "hp",
    "速度": "speed",
    "物攻": "attack",
    "物防": "defense",
    "魔攻": "sp_attack",
    "魔防": "sp_defense",
}

# 英文属性名 -> 中文标签
STAT_LABELS = {
    "hp": "生命",
    "attack": "物攻",
    "defense": "物防",
    "sp_attack": "魔攻",
    "sp_defense": "魔防",
    "speed": "速度",
}


def load_pokemon_data(data_dir: Optional[Path] = None) -> List[Dict]:
    """加载精灵数据"""
    if data_dir is None:
        data_dir = Path(__file__).parent.parent / "data" / "processed"
    with open(data_dir / "pokemon_all.json", "r", encoding="utf-8") as f:
        return json.load(f)


def parse_pokemon(raw: Dict) -> Dict[str, Any]:
    """将原始精灵数据解析为统一格式

    返回:
        {
            "name": str,
            "attribute": str,
            "stats": {"hp": int, "attack": int, "defense": int, "sp_attack": int, "sp_defense": int, "speed": int},
            "bst": int,
            "skills": [{"name": str, "damage": int, "type": str, "attribute": str}, ...],
            "trait": str,
            "trait_desc": str,
            "stage": str,
            "bloodline_skill": [str, ...],
            "evolution": str,
        }
    """
    raw_stats = raw.get("stats", {})
    stats = {}
    for cn_key, en_key in STAT_MAP.items():
        val = raw_stats.get(cn_key, "0")
        stats[en_key] = int(val) if str(val).isdigit() else 0

    skills = []
    for s in raw.get("skills", []):
        dmg = s.get("damage", "0")
        skills.append({
            "name": s.get("name", ""),
            "damage": int(dmg) if str(dmg).lstrip("-").isdigit() else 0,
            "type": s.get("type", ""),
            "attribute": s.get("attribute", ""),
            "description": s.get("description", ""),
        })

    bloodline = []
    bs = raw.get("bloodline_skill", "")
    if bs:
        bloodline = [x.strip() for x in bs.split(",") if x.strip()]

    return {
        "name": raw.get("name", ""),
        "attribute": raw.get("attribute", ""),
        "stats": stats,
        "bst": sum(stats.values()),
        "skills": skills,
        "trait": raw.get("trait", ""),
        "trait_desc": raw.get("trait_desc", ""),
        "stage": raw.get("stage", ""),
        "bloodline_skill": bloodline,
        "evolution": raw.get("evolution", ""),
        "height": raw.get("height", ""),
        "base_form": raw.get("base_form", ""),
    }


def get_best_skill(pokemon: Dict, prefer_type: Optional[str] = None) -> Optional[Dict]:
    """获取精灵最强的攻击技能（优先本系技能）"""
    skills = pokemon.get("skills", [])
    atk_skills = [s for s in skills if s["type"] in ("物攻", "魔攻") and s["damage"] > 0]
    if not atk_skills:
        return None

    # 优先本系
    if prefer_type:
        stab_skills = [s for s in atk_skills if s["attribute"] == prefer_type]
        if stab_skills:
            return max(stab_skills, key=lambda s: s["damage"])

    return max(atk_skills, key=lambda s: s["damage"])


def get_role_score(pokemon: Dict) -> Dict[str, float]:
    """评估精灵的各角色适配度分数"""
    s = pokemon["stats"]
    return {
        "attacker": (s["attack"] + s["sp_attack"]) / 4,  # 输出者
        "tank": (s["hp"] * 0.5 + s["defense"] * 0.5 + s["sp_defense"] * 0.5) / 3,  # 坦克
        "support": (s["hp"] + s["speed"]) / 4,  # 辅助
        "sweeper": (max(s["attack"], s["sp_attack"]) + s["speed"]) / 3,  # 速攻手
    }
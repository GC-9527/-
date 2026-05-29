"""PvP Meta 环境分析模块

提供精灵环境可行性评分、Tier分级、属性分布、克制热力图、
Counter分析和Meta环境总览等功能。
"""

from pathlib import Path
from typing import Dict, List, Optional, Any

from strategy.type_chart import TypeChart
from strategy.stats_utils import (
    load_pokemon_data,
    parse_pokemon,
    get_role_score,
    get_best_skill,
)


class PvPMeta:
    """PvP Meta 环境分析类

    基于精灵种族值和属性克制关系，分析当前环境的Meta状态，
    包括Tier分级、属性分布、克制矩阵和Counter分析。
    """

    def __init__(self, data_dir: Optional[Path] = None):
        """初始化 PvPMeta

        Args:
            data_dir: 数据目录路径，默认为 strategy/../data/processed
        """
        self.type_chart = TypeChart(data_dir)
        raw = load_pokemon_data(data_dir)
        self.pokemon = [parse_pokemon(p) for p in raw]
        self.all_attributes = self.type_chart.get_all_attributes()

        # 缓存精灵名到索引的映射，加速按名查找
        self._name_index: Dict[str, int] = {}
        for i, p in enumerate(self.pokemon):
            self._name_index[p["name"]] = i

    def _calc_viability(self, pokemon: Dict) -> float:
        """计算单精灵的环境可行性评分（0-100）

        综合考虑BST、速度、弱点、克制面、抗性和技能伤害。

        Args:
            pokemon: 解析后的精灵数据字典

        Returns:
            float: 可行性评分，范围 0-100
        """
        s = pokemon["stats"]
        bst = pokemon["bst"]

        # BST分：700为满分基准，占比40%
        bst_score = min(bst / 700 * 40, 40)

        # 速度分：150为满分基准，占比20%
        speed_score = min(s["speed"] / 150 * 20, 20)

        # 弱点扣分：弱点越多扣分越多，最多扣15分
        weaknesses = self.type_chart.get_weaknesses(pokemon["attribute"])
        weakness_penalty = min(len(weaknesses) / 5 * 15, 15)

        # 克制面加分：能克制的属性越多加分越多，最多加10分
        super_eff = self.type_chart.super_effective.get(pokemon["attribute"], [])
        coverage_bonus = min(len(super_eff) / 6 * 10, 10)

        # 抗性加分：能抵抗的属性越多加分越多，最多加10分
        resists = self.type_chart.get_resistances(pokemon["attribute"])
        resist_bonus = min(len(resists) / 6 * 10, 10)

        # 平均伤害加分：有高伤害技能加分，最多加5分
        skills = pokemon.get("skills", [])
        atk_skills = [s for s in skills if s["type"] in ("物攻", "魔攻") and s["damage"] > 0]
        max_dmg = max([s["damage"] for s in atk_skills]) if atk_skills else 0
        dmg_bonus = min(max_dmg / 10 * 5, 5)

        score = bst_score + speed_score - weakness_penalty + coverage_bonus + resist_bonus + dmg_bonus
        return round(max(0, min(100, score)), 1)

    def get_pokemon_viability(self, name: str) -> Optional[float]:
        """查询指定精灵的环境可行性评分

        Args:
            name: 精灵名称

        Returns:
            Optional[float]: 可行性评分，未找到返回 None
        """
        idx = self._name_index.get(name)
        if idx is None:
            return None
        return self._calc_viability(self.pokemon[idx])

    def get_tier_list(self) -> Dict[str, List[Dict]]:
        """获取基于BST和可行性评分的Tier分级列表

        Tier分级规则：
            S级（神）：BST >= 700
            A级（优秀）：BST 600-699
            B级（良好）：BST 500-599
            C级（普通）：BST 400-499
            D级（较弱）：BST < 400
        每个Tier内按可行性评分降序排列。

        Returns:
            Dict[str, List[Dict]]: {
                "S": [{"name": str, "attribute": str, "bst": int, "viability": float}, ...],
                "A": [...], "B": [...], "C": [...], "D": [...]
            }
        """
        tiers: Dict[str, List[Dict]] = {"S": [], "A": [], "B": [], "C": [], "D": []}

        for p in self.pokemon:
            bst = p["bst"]
            viability = self._calc_viability(p)
            entry = {
                "name": p["name"],
                "attribute": p["attribute"],
                "bst": bst,
                "viability": viability,
            }

            if bst >= 700:
                tiers["S"].append(entry)
            elif bst >= 600:
                tiers["A"].append(entry)
            elif bst >= 500:
                tiers["B"].append(entry)
            elif bst >= 400:
                tiers["C"].append(entry)
            else:
                tiers["D"].append(entry)

        # 每个Tier内按可行性评分降序排列
        for tier in tiers:
            tiers[tier].sort(key=lambda x: x["viability"], reverse=True)

        return tiers

    def get_type_distribution(self) -> Dict[str, Any]:
        """环境属性分布分析

        统计各属性的精灵数量、占比、平均BST，找出数量最多和平均BST最高的属性。

        Returns:
            Dict: {
                "by_count": {"水": 37, "草": 35, ...},
                "by_percentage": {"水": "10.0%", ...},
                "by_avg_bst": {"机械": 650, "武": 580, ...},
                "top_attribute": "水",
                "strongest_attribute": "机械",
            }
        """
        by_count: Dict[str, int] = {}
        by_total_bst: Dict[str, int] = {}
        total = len(self.pokemon)

        for p in self.pokemon:
            attr = p["attribute"]
            by_count[attr] = by_count.get(attr, 0) + 1
            by_total_bst[attr] = by_total_bst.get(attr, 0) + p["bst"]

        by_percentage = {}
        by_avg_bst = {}
        for attr in by_count:
            count = by_count[attr]
            by_percentage[attr] = f"{count / total * 100:.1f}%"
            by_avg_bst[attr] = round(by_total_bst[attr] / count, 1)

        # 数量最多的属性
        top_attribute = max(by_count, key=lambda k: by_count[k])
        # 平均BST最高的属性
        strongest_attribute = max(by_avg_bst, key=lambda k: by_avg_bst[k])

        return {
            "by_count": by_count,
            "by_percentage": by_percentage,
            "by_avg_bst": by_avg_bst,
            "top_attribute": top_attribute,
            "strongest_attribute": strongest_attribute,
        }

    def get_counter_matrix(self) -> Dict[str, Any]:
        """属性克制热力图矩阵

        构建 属性数 x 属性数 的克制系数矩阵，用于前端可视化。
        行 = 攻击方属性，列 = 防御方属性，值为克制系数（2.0 / 1.0 / 0.5）。

        Returns:
            Dict: {
                "attributes": ["火", "水", "草", ...],
                "matrix": [
                    [1.0, 0.5, 2.0, 1.0, ...],  # 火攻击各属性
                    [2.0, 1.0, 0.5, 1.0, ...],  # 水攻击各属性
                    ...
                ]
            }
        """
        attrs = self.all_attributes
        matrix = []
        for atk_attr in attrs:
            row = []
            for def_attr in attrs:
                row.append(self.type_chart.get_effectiveness(atk_attr, def_attr))
            matrix.append(row)

        return {
            "attributes": attrs,
            "matrix": matrix,
        }

    def get_top_counters(self, target_name: str, top_n: int = 5) -> List[Dict]:
        """找出最能克制目标精灵的其他精灵（跨属性Counter分析）

        分析逻辑：
        1. 找到目标精灵的属性
        2. 找出克制该属性的所有属性
        3. 从这些属性的精灵中按BST排序
        4. 计算每个Counter的估算伤害（最强技能伤害 * 克制倍率）

        Args:
            target_name: 目标精灵名称
            top_n: 返回前N个Counter，默认5

        Returns:
            List[Dict]: [
                {"name": str, "attribute": str, "bst": int,
                 "effective_multiplier": float, "estimated_damage": float},
                ...
            ]
        """
        # 查找目标精灵
        target_idx = self._name_index.get(target_name)
        if target_idx is None:
            return []

        target = self.pokemon[target_idx]
        target_attr = target["attribute"]

        # 找出克制目标属性的所有属性
        weaknesses = self.type_chart.get_weaknesses(target_attr)
        if not weaknesses:
            return []

        # 收集克制属性的所有精灵
        counters = []
        for p in self.pokemon:
            if p["name"] == target_name:
                continue
            if p["attribute"] not in weaknesses:
                continue

            # 获取最強技能
            best_skill = get_best_skill(p)
            skill_dmg = best_skill["damage"] if best_skill else 0

            effective_mult = self.type_chart.get_effectiveness(p["attribute"], target_attr)
            estimated_damage = round(skill_dmg * effective_mult, 1)

            counters.append({
                "name": p["name"],
                "attribute": p["attribute"],
                "bst": p["bst"],
                "effective_multiplier": effective_mult,
                "estimated_damage": estimated_damage,
            })

        # 按BST降序排列，取前 top_n
        counters.sort(key=lambda x: x["bst"], reverse=True)
        return counters[:top_n]

    def get_meta_overview(self) -> Dict[str, Any]:
        """Meta 环境总览

        汇总当前环境的整体状态，包括精灵总数、属性数、Tier分布、
        平均BST、环境速度王、最肉精灵和最强输出精灵。

        Returns:
            Dict: {
                "total_pokemon": int,
                "total_attributes": int,
                "tier_distribution": {"S": 8, "A": 45, "B": 120, "C": 150, "D": 48},
                "avg_bst": float,
                "top_attribute": str,
                "strongest_attribute": str,
                "speed_demon": str,
                "bulkiest": str,
                "hardest_hitter": str,
            }
        """
        tier_list = self.get_tier_list()
        tier_distribution = {tier: len(entries) for tier, entries in tier_list.items()}

        total_pokemon = len(self.pokemon)
        total_attributes = len(self.all_attributes)

        # 平均BST
        avg_bst = round(sum(p["bst"] for p in self.pokemon) / total_pokemon, 1)

        # 属性分布
        type_dist = self.get_type_distribution()
        top_attribute = type_dist["top_attribute"]
        strongest_attribute = type_dist["strongest_attribute"]

        # 速度最高的精灵
        speed_demon_pokemon = max(self.pokemon, key=lambda p: p["stats"]["speed"])
        speed_demon = speed_demon_pokemon["name"]

        # 综合耐久最高的精灵（HP + 物防 + 魔防）
        bulkiest_pokemon = max(
            self.pokemon,
            key=lambda p: p["stats"]["hp"] + p["stats"]["defense"] + p["stats"]["sp_defense"]
        )
        bulkiest = bulkiest_pokemon["name"]

        # 物攻/魔攻最高的精灵
        hardest_hitter_pokemon = max(
            self.pokemon,
            key=lambda p: max(p["stats"]["attack"], p["stats"]["sp_attack"])
        )
        hardest_hitter = hardest_hitter_pokemon["name"]

        return {
            "total_pokemon": total_pokemon,
            "total_attributes": total_attributes,
            "tier_distribution": tier_distribution,
            "avg_bst": avg_bst,
            "top_attribute": top_attribute,
            "strongest_attribute": strongest_attribute,
            "speed_demon": speed_demon,
            "bulkiest": bulkiest,
            "hardest_hitter": hardest_hitter,
        }
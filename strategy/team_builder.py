"""队伍构建助手 - 基于属性克制关系的智能队伍构建"""
from pathlib import Path
from typing import Dict, List, Optional

from strategy.type_chart import TypeChart
from strategy.stats_utils import (
    load_pokemon_data,
    parse_pokemon,
    get_role_score,
    get_best_skill,
    STAT_MAP,
    STAT_LABELS,
)


class TeamBuilder:
    """智能队伍构建器，基于属性克制和精灵数据构建最优队伍"""

    def __init__(self, data_dir: Optional[Path] = None):
        """初始化队伍构建器

        Args:
            data_dir: 数据目录路径，默认使用 data/processed
        """
        self.type_chart = TypeChart(data_dir)
        raw = load_pokemon_data(data_dir)
        self.pokemon = [parse_pokemon(p) for p in raw]
        self.pokemon_by_name = {p["name"]: p for p in self.pokemon}
        self.pokemon_by_attr: Dict[str, List[Dict]] = {}
        for p in self.pokemon:
            attr = p["attribute"]
            if attr not in self.pokemon_by_attr:
                self.pokemon_by_attr[attr] = []
            self.pokemon_by_attr[attr].append(p)

    # =================== 核心构建方法 ===================

    def build_by_attribute(self, attr: str, team_size: int = 5) -> Dict:
        """以指定属性为核心构建队伍

        构建逻辑：
        1. 从该属性中选出BST最高的最终形态/Ⅰ阶精灵作为核心（3只）
        2. 分析该属性的弱点属性
        3. 寻找能克制这些弱点的精灵作为补盲成员（2只）
        4. 计算队伍的攻击覆盖面和防御覆盖面

        Args:
            attr: 核心属性名称，如 "火"、"水"、"草"
            team_size: 队伍大小，默认5

        Returns:
            {
                "team": [{"name": str, "attribute": str, "bst": int, "role": str, "reason": str}, ...],
                "analysis": {"theme": str, "weaknesses": [...], "coverage_offensive": int,
                             "coverage_defensive": int, "type_coverage_score": str}
            }
        """
        # 1. 分析核心属性的克制面
        coverage = self.type_chart.get_coverage(attr)
        weaknesses = coverage["weak_to"]

        # 2. 从该属性选3只（BST最高的最终形态/Ⅰ阶）
        candidates = [
            p
            for p in self.pokemon_by_attr.get(attr, [])
            if p["stage"] in ("最终形态", "Ⅰ阶")
        ]
        candidates.sort(key=lambda x: x["bst"], reverse=True)
        core = candidates[:3]

        # 3. 找补盲精灵：克制核心属性弱点的精灵
        used_names = {p["name"] for p in core}
        fillers: List[Dict] = []
        for weak_attr in weaknesses:
            for p in self.pokemon:
                if p["name"] in used_names:
                    continue
                # 如果该精灵的属性克制 weak_attr
                if p["attribute"] in self.type_chart.weak_to.get(weak_attr, []):
                    fillers.append(p)
                    used_names.add(p["name"])
                    if len(fillers) >= 2:
                        break
            if len(fillers) >= 2:
                break

        # 4. 去重、排序
        fillers = sorted(fillers, key=lambda x: x["bst"], reverse=True)[:2]

        team = core + fillers
        team = team[:team_size]

        # 5. 分析队伍的属性覆盖面
        analysis = self._analyze_team(team, attr)

        # 组装返回结果
        return {
            "team": [
                {
                    "name": p["name"],
                    "attribute": p["attribute"],
                    "bst": p["bst"],
                    "role": self._assign_role(p),
                    "reason": self._get_reason(p, attr, i, len(core)),
                }
                for i, p in enumerate(team)
            ],
            "analysis": analysis,
        }

    def build_by_pokemon(self, name: str, team_size: int = 5) -> Dict:
        """以指定精灵为核心构建队伍

        构建逻辑与 build_by_attribute 一致，但核心精灵固定为指定的精灵。

        Args:
            name: 精灵名称
            team_size: 队伍大小，默认5

        Returns:
            同 build_by_attribute 的返回格式
        """
        # 找到指定精灵
        core_pokemon = self.pokemon_by_name.get(name)
        if core_pokemon is None:
            return {
                "team": [],
                "analysis": {
                    "theme": f"未找到精灵 {name}",
                    "weaknesses": [],
                    "coverage_offensive": 0,
                    "coverage_defensive": 0,
                    "type_coverage_score": "0.0%",
                },
            }

        attr = core_pokemon["attribute"]

        # 分析核心属性的克制面
        coverage = self.type_chart.get_coverage(attr)
        weaknesses = coverage["weak_to"]

        # 核心精灵固定为指定的精灵
        core = [core_pokemon]

        # 从同属性中再选2只（排除已选中的核心精灵）
        used_names = {core_pokemon["name"]}
        candidates = [
            p
            for p in self.pokemon_by_attr.get(attr, [])
            if p["stage"] in ("最终形态", "Ⅰ阶") and p["name"] not in used_names
        ]
        candidates.sort(key=lambda x: x["bst"], reverse=True)
        extra_core = candidates[:2]
        for p in extra_core:
            used_names.add(p["name"])
        core.extend(extra_core)

        # 找补盲精灵：克制核心属性弱点的精灵
        fillers: List[Dict] = []
        for weak_attr in weaknesses:
            for p in self.pokemon:
                if p["name"] in used_names:
                    continue
                if p["attribute"] in self.type_chart.weak_to.get(weak_attr, []):
                    fillers.append(p)
                    used_names.add(p["name"])
                    if len(fillers) >= 2:
                        break
            if len(fillers) >= 2:
                break

        fillers = sorted(fillers, key=lambda x: x["bst"], reverse=True)[:2]

        team = core + fillers
        team = team[:team_size]

        # 分析
        analysis = self._analyze_team(team, attr)

        return {
            "team": [
                {
                    "name": p["name"],
                    "attribute": p["attribute"],
                    "bst": p["bst"],
                    "role": self._assign_role(p),
                    "reason": self._get_reason(p, attr, i, len(core)),
                }
                for i, p in enumerate(team)
            ],
            "analysis": analysis,
        }

    # =================== 分析工具 ===================

    def analyze_type_coverage(self, team_names: List[str]) -> Dict:
        """分析给定精灵名列表的属性覆盖度

        从两个维度分析：
        - offensive_coverage: 队伍精灵的技能属性能克制多少种属性
        - defensive_coverage: 有多少种属性不克制队伍成员（即不存在3只及以上共同弱点）
        - weakness_overlap: 存在共同弱点的属性及受影响的精灵数量

        Args:
            team_names: 精灵名称列表

        Returns:
            {
                "offensive_coverage": int,         # 能克制的属性种类数
                "offensive_score": str,            # 克制覆盖率百分比
                "defensive_coverage": int,         # 不克制队伍成员的属性数
                "defensive_score": str,            # 防御覆盖率百分比
                "weakness_overlap": {attr: int},   # 共同弱点统计
                "total_attributes": int,
            }
        """
        # 获取精灵数据
        team = []
        for name in team_names:
            p = self.pokemon_by_name.get(name)
            if p:
                team.append(p)

        if not team:
            return {
                "offensive_coverage": 0,
                "offensive_score": "0.0%",
                "defensive_coverage": 0,
                "defensive_score": "0.0%",
                "weakness_overlap": {},
                "total_attributes": len(self.type_chart.get_all_attributes()),
            }

        total_attrs = len(self.type_chart.get_all_attributes())

        # 攻击覆盖面：考虑精灵属性 + 技能属性
        offensive_covered: set = set()
        for p in team:
            # 精灵本身属性
            attr = p["attribute"]
            for target in self.type_chart.super_effective.get(attr, []):
                offensive_covered.add(target)
            # 技能属性
            for skill in p.get("skills", []):
                skill_attr = skill.get("attribute", "")
                if skill_attr and skill["type"] in ("物攻", "魔攻"):
                    for target in self.type_chart.super_effective.get(
                        skill_attr, []
                    ):
                        offensive_covered.add(target)

        # 防御覆盖面：统计每种属性是队伍中多少只精灵的弱点
        weakness_count: Dict[str, int] = {}
        for p in team:
            for w in self.type_chart.get_weaknesses(p["attribute"]):
                weakness_count[w] = weakness_count.get(w, 0) + 1

        # 有3只及以上共同弱点的属性视为防御盲点
        defensive_blind = sum(
            1 for c in weakness_count.values() if c >= 3
        )
        defensive_covered = total_attrs - defensive_blind

        # 共同弱点详情（存在弱点的属性及受影响精灵数）
        weakness_overlap = {
            attr: count
            for attr, count in weakness_count.items()
            if count >= 1
        }

        return {
            "offensive_coverage": len(offensive_covered),
            "offensive_score": f"{len(offensive_covered) / total_attrs:.1%}",
            "defensive_coverage": defensive_covered,
            "defensive_score": f"{defensive_covered / total_attrs:.1%}",
            "weakness_overlap": weakness_overlap,
            "total_attributes": total_attrs,
        }

    def rank_by_role(self, attr: str, role: str, top_n: int = 5) -> List[Dict]:
        """按指定角色排名某属性的精灵

        Args:
            attr: 属性名称，如 "火"
            role: 角色类型，可选 "attacker"(输出手), "tank"(坦克),
                  "sweeper"(速攻手), "support"(辅助)
            top_n: 返回前N名

        Returns:
            [
                {"name": str, "attribute": str, "bst": int, "role": str, "score": float}, ...
            ]
        """
        role_names = {
            "attacker": "输出手",
            "tank": "坦克",
            "sweeper": "速攻手",
            "support": "辅助",
        }

        candidates = self.pokemon_by_attr.get(attr, [])
        scored = []
        for p in candidates:
            scores = get_role_score(p)
            scored.append(
                {
                    "name": p["name"],
                    "attribute": p["attribute"],
                    "bst": p["bst"],
                    "role": role_names.get(role, role),
                    "score": scores.get(role, 0),
                }
            )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_n]

    def find_cover_pokemon(
        self, weaknesses: List[str], exclude_attrs: Optional[List[str]] = None, top_n: int = 5
    ) -> List[Dict]:
        """寻找能克制指定弱点属性的精灵

        排除具有 exclude_attrs 中属性的精灵（避免属性重叠）。

        Args:
            weaknesses: 需要克制的弱点属性列表
            exclude_attrs: 需要排除的属性列表
            top_n: 返回前N名

        Returns:
            [
                {"name": str, "attribute": str, "bst": int,
                 "covers": [str], "role": str}, ...
            ]
        """
        exclude_attrs = exclude_attrs or []
        exclude_set = set(exclude_attrs)
        weakness_set = set(weaknesses)

        results = []
        for p in self.pokemon:
            # 排除指定属性
            if p["attribute"] in exclude_set:
                continue

            # 检查该精灵的属性是否能克制任意弱点属性
            covers = []
            for weak_attr in weakness_set:
                if p["attribute"] in self.type_chart.weak_to.get(weak_attr, []):
                    covers.append(weak_attr)
                else:
                    # 也检查精灵的技能是否能覆盖
                    for skill in p.get("skills", []):
                        skill_attr = skill.get("attribute", "")
                        if skill_attr and skill["type"] in ("物攻", "魔攻"):
                            if skill_attr in self.type_chart.weak_to.get(
                                weak_attr, []
                            ):
                                covers.append(weak_attr)
                                break

            if covers:
                results.append(
                    {
                        "name": p["name"],
                        "attribute": p["attribute"],
                        "bst": p["bst"],
                        "covers": list(set(covers)),
                        "role": self._assign_role(p),
                    }
                )

        results.sort(key=lambda x: (len(x["covers"]), x["bst"]), reverse=True)
        return results[:top_n]

    def find_coverage_gaps(self, attr: str) -> Dict:
        """找出某属性的防守短板，推荐补盲属性

        Args:
            attr: 属性名称，如 "火"

        Returns:
            {
                "attribute": str,
                "weaknesses": [str],
                "recommended_cover_attributes": [
                    {"attribute": str, "covers": [str], "example_pokemon": [...]}, ...
                ],
            }
        """
        weaknesses = self.type_chart.get_weaknesses(attr)
        gaps = []
        for weak_attr in weaknesses:
            counter_attrs = self.type_chart.weak_to.get(weak_attr, [])
            examples = []
            for ca in counter_attrs[:3]:
                best = self.rank_by_role(ca, "sweeper", 3)
                examples.extend([p["name"] for p in best])
            gaps.append({
                "weakness": weak_attr,
                "cover_attributes": counter_attrs,
                "example_pokemon": list(set(examples))[:5],
            })
        return {
            "attribute": attr,
            "weaknesses": weaknesses,
            "coverage_gaps": gaps,
        }

    def suggest_roles(self, team_names: List[str]) -> List[Dict]:
        """为队伍中的精灵自动分配角色

        Args:
            team_names: 精灵名称列表

        Returns:
            [
                {"name": str, "attribute": str, "bst": int,
                 "role": str, "role_scores": {"attacker": float, ...}}, ...
            ]
        """
        result = []
        for name in team_names:
            p = self.pokemon_by_name.get(name)
            if p:
                scores = get_role_score(p)
                role = self._assign_role(p)
                result.append({
                    "name": p["name"],
                    "attribute": p["attribute"],
                    "bst": p["bst"],
                    "role": role,
                    "role_scores": scores,
                })
        return result

    def rate_pokemon_role(self, name: str) -> Dict:
        """基于种族值评估单精灵各角色适配度

        Args:
            name: 精灵名称

        Returns:
            {"name": str, "attribute": str, "bst": int,
             "roles": {"attacker": float, "tank": float, "sweeper": float, "support": float},
             "best_role": str}
        """
        p = self.pokemon_by_name.get(name)
        if not p:
            return {}
        scores = get_role_score(p)
        role_names = {
            "attacker": "输出手", "tank": "坦克",
            "sweeper": "速攻手", "support": "辅助",
        }
        best = max(scores, key=scores.get)
        return {
            "name": p["name"],
            "attribute": p["attribute"],
            "bst": p["bst"],
            "roles": scores,
            "best_role": role_names.get(best, "输出手"),
        }

    # =================== 内部辅助方法 ===================

    def _analyze_team(self, team: List[Dict], core_attr: str) -> Dict:
        """分析队伍的属性覆盖情况

        Args:
            team: 队伍精灵列表
            core_attr: 核心属性

        Returns:
            {"theme": str, "weaknesses": [...], "coverage_offensive": int,
             "coverage_defensive": int, "type_coverage_score": str}
        """
        # 收集队伍所有属性
        all_attrs: set = set()
        for p in team:
            all_attrs.add(p["attribute"])

        # 攻击覆盖面：队伍属性能克制多少种属性（仅考虑精灵自身属性）
        offensive_coverage: set = set()
        for a in all_attrs:
            for target in self.type_chart.super_effective.get(a, []):
                offensive_coverage.add(target)

        # 防御覆盖面：统计共同弱点
        weakness_count: Dict[str, int] = {}
        for p in team:
            for w in self.type_chart.get_weaknesses(p["attribute"]):
                weakness_count[w] = weakness_count.get(w, 0) + 1

        total_attrs = len(self.type_chart.get_all_attributes())
        # 有3只及以上共同弱点的属性视为防御盲点
        defensive_blind = sum(
            1 for c in weakness_count.values() if c >= 3
        )
        defensive_covered = total_attrs - defensive_blind

        # 核心弱点
        weaknesses = self.type_chart.get_coverage(core_attr)["weak_to"]

        return {
            "theme": f"{core_attr}系核心队伍",
            "weaknesses": weaknesses,
            "coverage_offensive": len(offensive_coverage),
            "coverage_defensive": defensive_covered,
            "type_coverage_score": f"{len(offensive_coverage) / total_attrs:.1%}",
        }

    def _assign_role(self, pokemon: Dict) -> str:
        """为精灵分配最优角色

        Args:
            pokemon: 精灵数据字典

        Returns:
            角色中文名，如 "输出手"、"坦克"、"速攻手"、"辅助"
        """
        scores = get_role_score(pokemon)
        best = max(scores, key=scores.get)
        role_names = {
            "attacker": "输出手",
            "tank": "坦克",
            "support": "辅助",
            "sweeper": "速攻手",
        }
        return role_names.get(best, "输出手")

    def _get_reason(
        self, pokemon: Dict, core_attr: str, index: int, core_count: int
    ) -> str:
        """生成精灵入选队伍的原因说明

        Args:
            pokemon: 精灵数据字典
            core_attr: 核心属性
            index: 在队伍中的索引位置
            core_count: 核心成员数量

        Returns:
            原因说明字符串
        """
        if index < core_count:
            return f"核心{core_attr}系成员"
        else:
            return f"补盲{core_attr}系弱点"
"""对战引擎 - 精灵伤害计算、1v1模拟、克制分析"""
from pathlib import Path
from typing import Dict, List, Optional, Any
from strategy.type_chart import TypeChart
from strategy.stats_utils import (
    load_pokemon_data, parse_pokemon, get_role_score, get_best_skill,
    STAT_MAP, STAT_LABELS
)

# 对战等级（用于伤害公式）
LEVEL = 50


class BattleEngine:
    """精灵对战引擎 - 伤害计算、模拟对战、克制分析"""

    def __init__(self, data_dir: Optional[Path] = None):
        """初始化对战引擎，加载属性克制表和精灵数据"""
        self.type_chart = TypeChart(data_dir)
        raw = load_pokemon_data(data_dir)
        self.pokemon = [parse_pokemon(p) for p in raw]
        self.pokemon_by_name = {p["name"]: p for p in self.pokemon}

    def _get_pokemon(self, name: str) -> Dict:
        """通过名称获取精灵数据，找不到则抛出 KeyError"""
        if name not in self.pokemon_by_name:
            raise KeyError(f"未找到精灵: {name}")
        return self.pokemon_by_name[name]

    def _calc_base_damage(self, attacker: Dict, defender: Dict, skill: Dict) -> int:
        """内部伤害计算（确定性，无随机数）

        伤害公式:
            base = ((2 * LEVEL / 5 + 2) * power * atk_stat / def_stat / 50 + 2)
            damage = round(base * type_effectiveness * stab)
        """
        dmg_value = skill["damage"]
        power = dmg_value * 20  # damage 范围 1-10，映射为 power 20-200

        if skill["type"] == "物攻":
            atk_stat = attacker["stats"]["attack"]
            def_stat = defender["stats"]["defense"]
        elif skill["type"] == "魔攻":
            atk_stat = attacker["stats"]["sp_attack"]
            def_stat = defender["stats"]["sp_defense"]
        else:
            return 0  # 非攻击技能

        # 防止除零：防御最低为1
        if def_stat <= 0:
            def_stat = 1

        base = ((2 * LEVEL / 5 + 2) * power * atk_stat / def_stat / 50 + 2)
        type_mult = self.type_chart.get_effectiveness(skill["attribute"], defender["attribute"])

        # 本系加成 (STAB)
        stab = 1.5 if skill["attribute"] == attacker["attribute"] else 1.0

        return round(base * type_mult * stab)

    def calculate_damage(
        self,
        attacker_name: str,
        defender_name: str,
        skill_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """计算攻击方对防御方的伤害值

        若未指定技能名称，自动选择攻击方最强的本系攻击技能。

        Returns:
            {
                "attacker": str,          # 攻击方名称
                "defender": str,          # 防御方名称
                "skill": str,             # 技能名称
                "skill_attribute": str,   # 技能属性
                "skill_type": str,        # 技能类型（物攻/魔攻）
                "skill_damage": int,      # 技能基础伤害值
                "power": int,             # 映射后的威力
                "type_effectiveness": float,  # 属性克制系数
                "stab": float,            # 本系加成
                "total_damage": int,      # 最终伤害
                "defender_hp": int,       # 防御方总HP
                "damage_percent": str,    # 伤害占比
            }
        """
        attacker = self._get_pokemon(attacker_name)
        defender = self._get_pokemon(defender_name)

        # 选择技能
        if skill_name:
            skill = next((s for s in attacker["skills"] if s["name"] == skill_name), None)
            if skill is None:
                raise ValueError(f"精灵 {attacker_name} 没有技能: {skill_name}")
            if skill["type"] not in ("物攻", "魔攻"):
                raise ValueError(f"技能 {skill_name} 不是攻击技能（类型为 {skill['type']}）")
        else:
            skill = get_best_skill(attacker, attacker["attribute"])
            if skill is None:
                raise ValueError(f"精灵 {attacker_name} 没有可用的攻击技能")

        dmg_value = skill["damage"]
        power = dmg_value * 20
        type_effectiveness = self.type_chart.get_effectiveness(
            skill["attribute"], defender["attribute"]
        )
        stab = 1.5 if skill["attribute"] == attacker["attribute"] else 1.0
        total_damage = self._calc_base_damage(attacker, defender, skill)
        defender_hp = defender["stats"]["hp"] * 2

        if defender_hp > 0:
            damage_percent = f"{(total_damage / defender_hp * 100):.1f}%"
        else:
            damage_percent = "0.0%"

        return {
            "attacker": attacker_name,
            "defender": defender_name,
            "skill": skill["name"],
            "skill_attribute": skill["attribute"],
            "skill_type": skill["type"],
            "skill_damage": dmg_value,
            "power": power,
            "type_effectiveness": type_effectiveness,
            "stab": stab,
            "total_damage": total_damage,
            "defender_hp": defender_hp,
            "damage_percent": damage_percent,
        }

    def simulate_1v1(self, p1_name: str, p2_name: str) -> Dict[str, Any]:
        """模拟两只精灵1v1对战（确定性，无随机数）

        对战规则:
            1. 比较速度，速度快的先手
            2. 每回合双方各自使用最强攻击技能
            3. HP = stats["hp"] * 2（近似满级满努力）
            4. 一方HP降至0或以下时对战结束

        Returns:
            {
                "pokemon1": {"name", "hp_total", "attribute"},
                "pokemon2": {"name", "hp_total", "attribute"},
                "winner": str,
                "turns": [{turn, attacker, defender, damage, defender_hp_after}, ...],
                "total_turns": int,
                "pokemon1_damage_dealt": int,
                "pokemon2_damage_dealt": int,
                "analysis": str,
            }
        """
        p1 = self._get_pokemon(p1_name)
        p2 = self._get_pokemon(p2_name)

        p1_hp_total = p1["stats"]["hp"] * 2
        p2_hp_total = p2["stats"]["hp"] * 2
        p1_hp = p1_hp_total
        p2_hp = p2_hp_total

        # 获取双方最强技能
        p1_skill = get_best_skill(p1, p1["attribute"])
        p2_skill = get_best_skill(p2, p2["attribute"])

        if p1_skill is None or p2_skill is None:
            raise ValueError(
                f"精灵缺少攻击技能: "
                f"{p1_name if p1_skill is None else ''}"
                f"{p2_name if p2_skill is None else ''}"
            )

        # 确定先手：速度快的先手，速度相同则 p1 先手
        p1_speed = p1["stats"]["speed"]
        p2_speed = p2["stats"]["speed"]
        p1_first = p1_speed >= p2_speed

        turns = []
        turn_num = 0
        round_num = 1

        while p1_hp > 0 and p2_hp > 0:
            if p1_first:
                # p1 先攻击
                turn_num += 1
                dmg = min(self._calc_base_damage(p1, p2, p1_skill), p2_hp)
                p2_hp -= dmg
                turns.append({
                    "turn": turn_num,
                    "attacker": p1_name,
                    "defender": p2_name,
                    "damage": dmg,
                    "defender_hp_after": p2_hp,
                })
                if p2_hp <= 0:
                    break

                # p2 反击
                turn_num += 1
                dmg = min(self._calc_base_damage(p2, p1, p2_skill), p1_hp)
                p1_hp -= dmg
                turns.append({
                    "turn": turn_num,
                    "attacker": p2_name,
                    "defender": p1_name,
                    "damage": dmg,
                    "defender_hp_after": p1_hp,
                })
            else:
                # p2 先攻击
                turn_num += 1
                dmg = min(self._calc_base_damage(p2, p1, p2_skill), p1_hp)
                p1_hp -= dmg
                turns.append({
                    "turn": turn_num,
                    "attacker": p2_name,
                    "defender": p1_name,
                    "damage": dmg,
                    "defender_hp_after": p1_hp,
                })
                if p1_hp <= 0:
                    break

                # p1 反击
                turn_num += 1
                dmg = min(self._calc_base_damage(p1, p2, p1_skill), p2_hp)
                p2_hp -= dmg
                turns.append({
                    "turn": turn_num,
                    "attacker": p1_name,
                    "defender": p2_name,
                    "damage": dmg,
                    "defender_hp_after": p2_hp,
                })

            round_num += 1

        # 判断胜者
        winner = p1_name if p2_hp <= 0 else p2_name

        # 计算双方总输出伤害
        p1_damage_dealt = sum(t["damage"] for t in turns if t["attacker"] == p1_name)
        p2_damage_dealt = sum(t["damage"] for t in turns if t["attacker"] == p2_name)

        # 生成分析文本
        analysis = self._generate_analysis(
            p1, p2, winner, p1_speed, p2_speed
        )

        return {
            "pokemon1": {
                "name": p1_name,
                "hp_total": p1_hp_total,
                "attribute": p1["attribute"],
            },
            "pokemon2": {
                "name": p2_name,
                "hp_total": p2_hp_total,
                "attribute": p2["attribute"],
            },
            "winner": winner,
            "turns": turns,
            "total_turns": len(turns),
            "pokemon1_damage_dealt": p1_damage_dealt,
            "pokemon2_damage_dealt": p2_damage_dealt,
            "analysis": analysis,
        }

    def _generate_analysis(
        self,
        p1: Dict,
        p2: Dict,
        winner: str,
        p1_speed: int,
        p2_speed: int
    ) -> str:
        """生成1v1对战的结果分析文本"""
        winner_pokemon = p1 if winner == p1["name"] else p2
        loser_pokemon = p2 if winner == p1["name"] else p1
        winner_speed = p1_speed if winner == p1["name"] else p2_speed
        loser_speed = p2_speed if winner == p1["name"] else p1_speed

        winner_skill = get_best_skill(winner_pokemon, winner_pokemon["attribute"])
        if winner_skill is None:
            return f"{winner}胜"

        type_eff = self.type_chart.get_effectiveness(
            winner_skill["attribute"], loser_pokemon["attribute"]
        )

        parts = [f"{winner}胜："]

        if winner_speed > loser_speed:
            parts.append(f"速度更快({winner_speed} vs {loser_speed})，")
        elif winner_speed == loser_speed:
            parts.append(f"速度相同({winner_speed})，")
        else:
            parts.append(f"虽速度较慢({winner_speed} vs {loser_speed})，")

        if type_eff == 2.0:
            parts.append(
                f"且{winner_skill['attribute']}系技能克制{loser_pokemon['attribute']}系(2x)，"
            )
        elif type_eff == 0.5:
            parts.append(
                f"虽然{winner_skill['attribute']}系技能被{loser_pokemon['attribute']}系抵抗(0.5x)，"
            )
        else:
            parts.append(
                f"{winner_skill['attribute']}系技能对{loser_pokemon['attribute']}系的属性克制系数为1.0（中性），"
            )

        parts.append("总伤害输出更高")
        return "".join(parts)

    def get_ko_turns(self, attacker_name: str, defender_name: str) -> Dict[str, Any]:
        """计算攻击方击杀防御方需要多少回合（不考虑防御方反击）

        Returns:
            {
                "attacker": str,
                "defender": str,
                "damage_per_turn": int,
                "defender_hp": int,
                "ko_turns": int,
                "can_ohko": bool,
            }
        """
        attacker = self._get_pokemon(attacker_name)
        defender = self._get_pokemon(defender_name)

        skill = get_best_skill(attacker, attacker["attribute"])
        if skill is None:
            raise ValueError(f"精灵 {attacker_name} 没有可用的攻击技能")

        damage_per_turn = self._calc_base_damage(attacker, defender, skill)
        defender_hp = defender["stats"]["hp"] * 2

        if damage_per_turn <= 0:
            ko_turns = 999
            can_ohko = False
        else:
            # 向上取整：需要多少回合能将血量打光
            ko_turns = (defender_hp + damage_per_turn - 1) // damage_per_turn
            can_ohko = damage_per_turn >= defender_hp

        return {
            "attacker": attacker_name,
            "defender": defender_name,
            "damage_per_turn": damage_per_turn,
            "defender_hp": defender_hp,
            "ko_turns": ko_turns,
            "can_ohko": can_ohko,
        }

    def get_best_counter(
        self, target_name: str, top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """找出最能克制目标精灵的其他精灵

        筛选逻辑:
            1. 找到对目标属性有克制效果（系数>=1.0）的属性
            2. 从这些属性中筛选高 BST 精灵
            3. 计算每个候选精灵的实际伤害
            4. 按伤害排序，返回 top_n 结果

        Returns:
            [
                {
                    "name": str,
                    "attribute": str,
                    "type_effectiveness": float,
                    "estimated_damage": int,
                    "ko_turns": int,
                    "bst": int,
                },
                ...
            ]
        """
        target = self._get_pokemon(target_name)
        target_attr = target["attribute"]
        target_hp = target["stats"]["hp"] * 2

        candidates = []
        for p in self.pokemon:
            if p["name"] == target_name:
                continue

            # 属性克制系数
            type_eff = self.type_chart.get_effectiveness(
                p["attribute"], target_attr
            )
            if type_eff < 1.0:
                # 跳过被目标抵抗的精灵（0.5x），只看中性及以上
                continue

            # 计算实际伤害
            skill = get_best_skill(p, p["attribute"])
            if skill is None:
                continue

            estimated_damage = self._calc_base_damage(p, target, skill)
            ko_turns = 0
            if estimated_damage > 0:
                ko_turns = (target_hp + estimated_damage - 1) // estimated_damage
            else:
                ko_turns = 999

            candidates.append({
                "name": p["name"],
                "attribute": p["attribute"],
                "type_effectiveness": type_eff,
                "estimated_damage": estimated_damage,
                "ko_turns": ko_turns,
                "bst": p["bst"],
            })

        # 按估计伤害降序排列，伤害相同时按 BST 降序
        candidates.sort(key=lambda x: (x["estimated_damage"], x["bst"]), reverse=True)
        return candidates[:top_n]

    def compare_pokemon(self, p1_name: str, p2_name: str) -> Dict[str, Any]:
        """两只精灵的详细对比分析

        对比维度:
            1. 六项种族值逐一对比
            2. 属性克制关系分析
            3. 1v1 模拟对战结果
            4. 互打伤害对比
            5. 综合判定整体更优的一方

        Returns:
            {
                "pokemon1": {"name", "attribute", "bst", "stats"},
                "pokemon2": {"name", "attribute", "bst", "stats"},
                "stat_comparison": {stat_key: {pokemon1, pokemon2, advantage}, ...},
                "type_advantage": str,
                "who_wins": str,
                "damage_to_each": {poke1_to_poke2, poke2_to_poke1},
                "overall_better": str,
            }
        """
        p1 = self._get_pokemon(p1_name)
        p2 = self._get_pokemon(p2_name)

        # 六项种族值对比
        stat_comparison = {}
        for stat_key in STAT_LABELS:
            v1 = p1["stats"][stat_key]
            v2 = p2["stats"][stat_key]
            if v1 > v2:
                advantage = "pokemon1"
            elif v2 > v1:
                advantage = "pokemon2"
            else:
                advantage = "equal"
            stat_comparison[stat_key] = {
                "pokemon1": v1,
                "pokemon2": v2,
                "advantage": advantage,
            }

        # 属性克制关系
        tc = self.type_chart
        eff_1to2 = tc.get_effectiveness(p1["attribute"], p2["attribute"])
        eff_2to1 = tc.get_effectiveness(p2["attribute"], p1["attribute"])

        if eff_1to2 > eff_2to1:
            type_advantage = f"{p1_name}克制{p2_name}"
        elif eff_2to1 > eff_1to2:
            type_advantage = f"{p2_name}克制{p1_name}"
        else:
            type_advantage = "互无克制关系"

        # 模拟对战确定胜者
        sim = self.simulate_1v1(p1_name, p2_name)
        who_wins = sim["winner"]

        # 互打伤害
        p1_skill = get_best_skill(p1, p1["attribute"])
        p2_skill = get_best_skill(p2, p2["attribute"])
        dmg_1to2 = self._calc_base_damage(p1, p2, p1_skill) if p1_skill else 0
        dmg_2to1 = self._calc_base_damage(p2, p1, p2_skill) if p2_skill else 0

        # 综合判定整体更优的一方
        # BST 优先，BST 相近时看属性克制
        if p1["bst"] > p2["bst"]:
            overall_better = p1_name
        elif p2["bst"] > p1["bst"]:
            overall_better = p2_name
        else:
            # BST 相同，看属性克制->模拟结果
            if eff_1to2 > eff_2to1:
                overall_better = p1_name
            elif eff_2to1 > eff_1to2:
                overall_better = p2_name
            else:
                overall_better = who_wins

        return {
            "pokemon1": {
                "name": p1_name,
                "attribute": p1["attribute"],
                "bst": p1["bst"],
                "stats": p1["stats"],
            },
            "pokemon2": {
                "name": p2_name,
                "attribute": p2["attribute"],
                "bst": p2["bst"],
                "stats": p2["stats"],
            },
            "stat_comparison": stat_comparison,
            "type_advantage": type_advantage,
            "who_wins": who_wins,
            "damage_to_each": {
                "poke1_to_poke2": dmg_1to2,
                "poke2_to_poke1": dmg_2to1,
            },
            "overall_better": overall_better,
        }
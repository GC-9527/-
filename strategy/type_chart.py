"""属性克制矩阵工具"""
import json
from pathlib import Path
from typing import Dict, List, Optional


class TypeChart:
    """管理属性克制关系，从 type_relations.json 加载"""

    def __init__(self, data_dir: Optional[Path] = None):
        if data_dir is None:
            data_dir = Path(__file__).parent.parent / "data" / "processed"
        with open(data_dir / "type_relations.json", "r", encoding="utf-8") as f:
            self._data = json.load(f)

        # 攻击方 -> 克制的属性列表
        self.super_effective: Dict[str, List[str]] = {}
        # 攻击方 -> 不利的属性列表
        self.not_very_effective: Dict[str, List[str]] = {}
        # 防御方 -> 被哪些属性克制
        self.weak_to: Dict[str, List[str]] = {}
        # 防御方 -> 抵抗哪些属性
        self.resists: Dict[str, List[str]] = {}

        for entry in self._data:
            name = entry["name_cn"]
            se = entry.get("super_effective", [])
            nve = entry.get("not_very_effective", [])
            self.super_effective[name] = se
            self.not_very_effective[name] = nve

        # 构建反向索引
        for attr in self.super_effective:
            self.weak_to[attr] = []
            self.resists[attr] = []
        for atk_attr, targets in self.super_effective.items():
            for tgt in targets:
                if tgt not in self.weak_to:
                    self.weak_to[tgt] = []
                self.weak_to[tgt].append(atk_attr)
        for atk_attr, targets in self.not_very_effective.items():
            for tgt in targets:
                if tgt not in self.resists:
                    self.resists[tgt] = []
                self.resists[tgt].append(atk_attr)

    def get_effectiveness(self, attack_attr: str, defend_attr: str) -> float:
        """返回攻击属性对防御属性的克制系数 (2.0 / 1.0 / 0.5)"""
        if defend_attr in self.super_effective.get(attack_attr, []):
            return 2.0
        if defend_attr in self.not_very_effective.get(attack_attr, []):
            return 0.5
        return 1.0

    def get_weaknesses(self, attr: str) -> List[str]:
        """返回某属性的弱点（被哪些属性克制）"""
        return self.weak_to.get(attr, [])

    def get_resistances(self, attr: str) -> List[str]:
        """返回某属性的抗性（抵抗哪些属性）"""
        return self.resists.get(attr, [])

    def get_all_attributes(self) -> List[str]:
        """返回所有属性名"""
        return list(self.super_effective.keys())

    def get_coverage(self, attr: str) -> Dict[str, List[str]]:
        """返回某属性的完整克制面"""
        return {
            "super_effective": self.super_effective.get(attr, []),
            "not_very_effective": self.not_very_effective.get(attr, []),
            "weak_to": self.weak_to.get(attr, []),
            "resists": self.resists.get(attr, []),
        }
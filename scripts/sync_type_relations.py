"""
同步属性克制数据到游戏数据库
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import defaultdict


class TypeRelationDatabase:
    """属性克制数据库"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.type_relations: List[Dict] = []
        self.type_by_name: Dict[str, Dict] = {}
        self.super_effective_index: Dict[str, List[Dict]] = defaultdict(list)
        self.not_very_effective_index: Dict[str, List[Dict]] = defaultdict(list)
        self.matrix: Dict[str, Dict[str, float]] = {}
        self._loaded = False
    
    def load_from_file(self, file_path: Optional[Path] = None):
        """从 type_relations.json 加载数据"""
        if file_path is None:
            file_path = self.data_dir / "processed" / "type_relations.json"
        
        with open(file_path, "r", encoding="utf-8") as f:
            self.type_relations = json.load(f)
        
        # 构建索引
        for type_info in self.type_relations:
            name = type_info.get("name_cn", "")
            if name:
                self.type_by_name[name] = type_info
            
            # 克制索引（我克制谁）
            for super_type in type_info.get("super_effective", []):
                self.super_effective_index[super_type].append(type_info)
            
            # 被克制索引（谁克制我）
            for not_very_type in type_info.get("not_very_effective", []):
                self.not_very_effective_index[not_very_type].append(type_info)
        
        # 加载克制矩阵
        matrix_path = self.data_dir / "processed" / "type_matrix.json"
        if matrix_path.exists():
            with open(matrix_path, "r", encoding="utf-8") as f:
                matrix_data = json.load(f)
                self.matrix = matrix_data.get("matrix", {})
        
        self._loaded = True
        print(f"[TypeRelationDB] 加载了 {len(self.type_relations)} 个属性克制关系")
    
    def get_type_info(self, type_name: str) -> Optional[Dict]:
        """获取属性信息"""
        return self.type_by_name.get(type_name)
    
    def get_super_effective_against(self, type_name: str) -> List[Dict]:
        """获取该属性克制哪些属性"""
        type_info = self.type_by_name.get(type_name)
        if type_info:
            results = []
            for super_type in type_info.get("super_effective", []):
                results.append(self.type_by_name.get(super_type))
            return [r for r in results if r]
        return []
    
    def get_weak_to(self, type_name: str) -> List[Dict]:
        """获取该属性被哪些属性克制"""
        type_info = self.type_by_name.get(type_name)
        if type_info:
            results = []
            for not_very_type in type_info.get("not_very_effective", []):
                results.append(self.type_by_name.get(not_very_type))
            return [r for r in results if r]
        return []
    
    def get_type_effectiveness(self, attack_type: str, defend_type: str) -> float:
        """获取属性相克关系数值（攻击方 vs 防御方）"""
        if attack_type in self.matrix and defend_type in self.matrix[attack_type]:
            return self.matrix[attack_type][defend_type]
        return 1.0
    
    def get_all_types(self) -> List[str]:
        """获取所有属性列表"""
        return list(self.type_by_name.keys())
    
    def get_type_summary(self, type_name: str) -> str:
        """生成属性摘要字符串"""
        type_info = self.type_by_name.get(type_name)
        if not type_info:
            return f"属性 '{type_name}' 未找到"
        
        name_cn = type_info.get("name_cn", "")
        name_en = type_info.get("name_en", "")
        pokemon_count = type_info.get("pokemon_count", 0)
        super_effective = type_info.get("super_effective", [])
        not_very_effective = type_info.get("not_very_effective", [])
        
        summary = f"【{name_cn}属性】\n"
        if name_en:
            summary += f"英文: {name_en}\n"
        summary += f"拥有精灵数: {pokemon_count}\n"
        
        if super_effective:
            summary += f"克制: {', '.join(super_effective)}\n"
        
        if not_very_effective:
            summary += f"被克制: {', '.join(not_very_effective)}\n"
        
        return summary
    
    def get_type_matchup_analysis(self, attack_type: str, defend_types: List[str]) -> str:
        """分析属性相克关系（用于精灵对战分析）"""
        results = []
        
        for defend_type in defend_types:
            effectiveness = self.get_type_effectiveness(attack_type, defend_type)
            if effectiveness > 1.0:
                results.append(f"{defend_type}: 克制 (x{effectiveness})")
            elif effectiveness < 1.0:
                results.append(f"{defend_type}: 抵抗 (x{effectiveness})")
            else:
                results.append(f"{defend_type}: 普通 (x1.0)")
        
        return f"{attack_type} 属性攻击分析:\n  " + "\n  ".join(results)


def sync_type_relations_to_database():
    """同步属性克制数据到数据库"""
    print("=" * 70)
    print("属性克制数据同步到游戏数据库")
    print("=" * 70)
    
    # 加载属性克制数据
    data_dir = Path("data")
    type_db = TypeRelationDatabase(data_dir)
    type_db.load_from_file()
    
    print(f"\n成功加载属性克制数据:")
    print(f"  - 属性总数: {len(type_db.type_relations)}")
    print(f"  - 属性列表: {type_db.get_all_types()}")
    
    # 测试查询功能
    print(f"\n" + "=" * 70)
    print("测试属性克制查询功能:")
    print("=" * 70)
    
    # 测试几个属性
    test_types = ["火", "水", "草", "光"]
    for test_type in test_types:
        print(f"\n--- {test_type}属性 ---")
        
        # 克制关系
        super_types = type_db.get_super_effective_against(test_type)
        if super_types:
            print(f"  克制: {', '.join([t.get('name_cn', '') for t in super_types])}")
        
        # 被克制关系
        weak_types = type_db.get_weak_to(test_type)
        if weak_types:
            print(f"  被克制: {', '.join([t.get('name_cn', '') for t in weak_types])}")
        
        # 摘要
        print(f"  {type_db.get_type_summary(test_type).strip()}")
    
    # 测试属性相克分析
    print(f"\n" + "=" * 70)
    print("测试属性相克关系分析:")
    print("=" * 70)
    
    # 测试几种攻击情况
    matchups = [
        ("火", ["草", "水", "冰"]),
        ("水", ["火", "地", "机械"]),
        ("光", ["恶", "幽", "草"]),
    ]
    
    for attack_type, defend_types in matchups:
        analysis = type_db.get_type_matchup_analysis(attack_type, defend_types)
        print(f"\n{analysis}")
    
    print(f"\n" + "=" * 70)
    print("属性克制数据同步完成！")
    print("=" * 70)
    
    return type_db


if __name__ == "__main__":
    sync_type_relations_to_database()

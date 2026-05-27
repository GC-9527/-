"""
游戏数据库 - 提供精灵、道具、家具等数据的统一查询接口
"""
import json
from pathlib import Path
from typing import Dict, List, Optional
from collections import defaultdict


class GameDatabase:
    """游戏主数据库 - 整合所有数据"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.pokemon_list: List[Dict] = []
        self.item_list: List[Dict] = []
        self.pokemon_by_name: Dict[str, Dict] = {}
        self.item_by_name: Dict[str, Dict] = {}
        self.pokemon_by_attribute: Dict[str, List[Dict]] = defaultdict(list)
        self.item_by_rarity: Dict[str, List[Dict]] = defaultdict(list)
        self.item_by_category: Dict[str, List[Dict]] = defaultdict(list)
        self.item_by_sub_category: Dict[str, List[Dict]] = defaultdict(list)
        self.skill_index: Dict[str, List[Dict]] = defaultdict(list)
        self._loaded = False
    
    def load_from_file(self, pokemon_path: Optional[Path] = None, item_path: Optional[Path] = None):
        """从 JSON 文件加载数据"""
        if pokemon_path is None:
            pokemon_path = self.data_dir / "processed" / "pokemon_all.json"
        
        if item_path is None:
            item_path = self.data_dir / "processed" / "items_all.json"
        
        with open(pokemon_path, "r", encoding="utf-8") as f:
            self.pokemon_list = json.load(f)
        
        with open(item_path, "r", encoding="utf-8") as f:
            self.item_list = json.load(f)
        
        # 构建索引
        for poke in self.pokemon_list:
            name = poke.get("name", "")
            if name:
                self.pokemon_by_name[name] = poke
            
            attr = poke.get("attribute", "")
            if attr:
                self.pokemon_by_attribute[attr].append(poke)
            
            # 技能索引
            skill_names = poke.get("skill_names", [])
            for skill in skill_names:
                if skill:
                    self.skill_index[skill].append(poke)
        
        for item in self.item_list:
            name = item.get("name", "")
            if name:
                self.item_by_name[name] = item
            
            rarity = item.get("rarity", "")
            if rarity:
                self.item_by_rarity[rarity].append(item)
            
            category = item.get("main_category", "")
            if category:
                self.item_by_category[category].append(item)
            
            sub_category = item.get("sub_category", "")
            if sub_category:
                self.item_by_sub_category[sub_category].append(item)
        
        self._loaded = True
        print(f"[GameDB] 加载了 {len(self.pokemon_list)} 个精灵, {len(self.item_list)} 个道具")
    
    def get_pokemon_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询精灵"""
        return self.pokemon_by_name.get(name)
    
    def get_item_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询道具"""
        return self.item_by_name.get(name)
    
    def get_items_by_category(self, category: str) -> List[Dict]:
        """按主分类查询道具"""
        return self.item_by_category.get(category, [])
    
    def get_items_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询道具"""
        return self.item_by_rarity.get(rarity, [])
    
    def get_items_by_sub_category(self, sub_category: str) -> List[Dict]:
        """按子分类查询道具（如精灵奖牌、时装兑换券等装备分类）"""
        return self.item_by_sub_category.get(sub_category, [])
    
    def get_equipment_items(self) -> List[Dict]:
        """获取所有装备类道具（精灵奖牌 + 时装兑换券）"""
        equipment = []
        for sub_cat in ["精灵奖牌", "时装兑换券"]:
            equipment.extend(self.item_by_sub_category.get(sub_cat, []))
        return equipment
    
    def get_all_sub_categories(self) -> List[str]:
        """获取所有子分类列表"""
        return list(self.item_by_sub_category.keys())
    
    def get_pokemon_by_attribute(self, attribute: str) -> List[Dict]:
        """按属性查询精灵"""
        return self.pokemon_by_attribute.get(attribute, [])
    
    def search_skills(self, skill_name: str) -> List[Dict]:
        """查询哪些精灵有某个技能"""
        return self.skill_index.get(skill_name, [])
    
    def filter_by_stats(self, stat_name: str, op: str, value: int) -> List[Dict]:
        """按数值筛选: 例如 '生命>100', '物攻>=80'"""
        result = []
        for poke in self.pokemon_list:
            stats = poke.get("stats", {})
            if stat_name not in stats:
                continue
            try:
                poke_val = int(stats[stat_name])
                if op == ">" and poke_val > value:
                    result.append(poke)
                elif op == "<" and poke_val < value:
                    result.append(poke)
                elif op == ">=" and poke_val >= value:
                    result.append(poke)
                elif op == "<=" and poke_val <= value:
                    result.append(poke)
                elif op == "==" and poke_val == value:
                    result.append(poke)
            except (ValueError, TypeError):
                continue
        return result
    
    def get_all_attributes(self) -> List[str]:
        """获取所有属性列表"""
        return list(self.pokemon_by_attribute.keys())
    
    def get_pokemon_summary(self, poke: Dict) -> str:
        """生成精灵摘要字符串"""
        name = poke.get("name", "未知")
        attr = poke.get("attribute", "未知")
        stage = poke.get("stage", "")
        stats = poke.get("stats", {})
        trait = poke.get("trait", "")
        trait_desc = poke.get("trait_desc", "")
        desc = poke.get("description", "")

        summary = f"【{name}】\n"
        summary += f"属性: {attr}\n"
        if stage:
            summary += f"阶段: {stage}\n"
        if trait:
            summary += f"特性: {trait}\n"
            if trait_desc:
                summary += f"特性效果: {trait_desc}\n"
        if stats:
            stat_str = ", ".join([f"{k}:{v}" for k, v in stats.items()])
            summary += f"数值: {stat_str}\n"
        if desc:
            summary += f"简介: {desc}\n"
        return summary
    
    def format_skill_info(self, skill: Dict) -> str:
        """格式化技能信息"""
        name = skill.get("name", "未知")
        s_attr = skill.get("attribute", "未知")
        s_type = skill.get("type", "未知")
        damage = skill.get("damage", "未知")
        desc = skill.get("description", "")

        result = f"【{name}】 ({s_attr}属性, {s_type})\n"
        result += f"威力: {damage}\n"
        if desc:
            result += f"描述: {desc}\n"
        return result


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
        """获取克制该属性的属性列表"""
        return self.super_effective_index.get(type_name, [])
    
    def get_not_very_effective_against(self, type_name: str) -> List[Dict]:
        """获取抵抗该属性的属性列表"""
        return self.not_very_effective_index.get(type_name, [])
    
    def get_type_effectiveness(self, attack_type: str, defend_type: str) -> float:
        """获取属性克制系数"""
        if attack_type in self.matrix and defend_type in self.matrix[attack_type]:
            return self.matrix[attack_type][defend_type]
        return 1.0
    
    def get_type_summary(self, type_info: Dict) -> str:
        """生成属性关系摘要"""
        name = type_info.get("name_cn", "未知")
        super_effective = type_info.get("super_effective", [])
        not_very_effective = type_info.get("not_very_effective", [])
        
        summary = f"【{name}属性】\n"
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


class FurnitureDatabase:
    """家具数据库"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.furniture_list: List[Dict] = []
        self.furniture_by_name: Dict[str, Dict] = {}
        self.furniture_by_rarity: Dict[str, List[Dict]] = defaultdict(list)
        self.furniture_by_type: Dict[str, List[Dict]] = defaultdict(list)
        self._loaded = False
    
    def load_from_file(self, file_path: Optional[Path] = None):
        """从 furnitures_all.json 加载数据"""
        if file_path is None:
            file_path = self.data_dir / "processed" / "furnitures_all.json"
        
        with open(file_path, "r", encoding="utf-8") as f:
            self.furniture_list = json.load(f)
        
        # 构建索引
        for furniture in self.furniture_list:
            name = furniture.get("name", "")
            if name:
                self.furniture_by_name[name] = furniture
            
            rarity = furniture.get("rarity", "")
            if rarity:
                self.furniture_by_rarity[rarity].append(furniture)
            
            # 家具类型
            f_type = furniture.get("furniture_type", "") or furniture.get("sub_category", "")
            if f_type:
                self.furniture_by_type[f_type].append(furniture)
        
        self._loaded = True
        print(f"[FurnitureDB] 加载了 {len(self.furniture_list)} 个家具")
    
    def get_furniture_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询家具"""
        return self.furniture_by_name.get(name)
    
    def get_furnitures_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询家具"""
        return self.furniture_by_rarity.get(rarity, [])
    
    def get_furnitures_by_type(self, f_type: str) -> List[Dict]:
        """按类型查询家具"""
        return self.furniture_by_type.get(f_type, [])
    
    def get_all_rarities(self) -> List[str]:
        """获取所有稀有度列表"""
        return list(self.furniture_by_rarity.keys())
    
    def get_all_types(self) -> List[str]:
        """获取所有类型列表"""
        return list(self.furniture_by_type.keys())
    
    def get_furniture_summary(self, furniture: Dict) -> str:
        """生成家具摘要字符串"""
        name = furniture.get("name", "未知")
        rarity = furniture.get("rarity", "未知")
        f_type = furniture.get("furniture_type", "") or furniture.get("sub_category", "")
        usage = furniture.get("usage", "")
        description = furniture.get("description", "")
        source = furniture.get("source", "")
        
        summary = f"【{name}】\n"
        summary += f"稀有度: {rarity}\n"
        if f_type:
            summary += f"类型: {f_type}\n"
        if usage:
            summary += f"用途: {usage}\n"
        if description:
            summary += f"描述: {description}\n"
        if source:
            summary += f"获取方式: {source}\n"
        return summary


class FruitDatabase:
    """精灵果实数据库"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.fruit_list: List[Dict] = []
        self.fruit_by_name: Dict[str, Dict] = {}
        self.fruit_by_rarity: Dict[str, List[Dict]] = defaultdict(list)
        self.fruit_by_type: Dict[str, List[Dict]] = defaultdict(list)
        self._loaded = False
    
    def load_from_file(self, file_path: Optional[Path] = None):
        """从 fruits_all.json 加载数据"""
        if file_path is None:
            file_path = self.data_dir / "processed" / "fruits_all.json"
        
        with open(file_path, "r", encoding="utf-8") as f:
            self.fruit_list = json.load(f)
        
        # 构建索引
        for fruit in self.fruit_list:
            name = fruit.get("name", "")
            if name:
                self.fruit_by_name[name] = fruit
            
            rarity = fruit.get("rarity", "")
            if rarity:
                self.fruit_by_rarity[rarity].append(fruit)
            
            # 果实类型
            f_type = fruit.get("fruit_type", "") or fruit.get("sub_category", "")
            if f_type:
                self.fruit_by_type[f_type].append(fruit)
        
        self._loaded = True
        print(f"[FruitDB] 加载了 {len(self.fruit_list)} 个精灵果实")
    
    def get_fruit_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询果实"""
        return self.fruit_by_name.get(name)
    
    def get_fruits_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询果实"""
        return self.fruit_by_rarity.get(rarity, [])
    
    def get_fruits_by_type(self, f_type: str) -> List[Dict]:
        """按类型查询果实"""
        return self.fruit_by_type.get(f_type, [])
    
    def get_all_rarities(self) -> List[str]:
        """获取所有稀有度列表"""
        return list(self.fruit_by_rarity.keys())
    
    def get_all_types(self) -> List[str]:
        """获取所有类型列表"""
        return list(self.fruit_by_type.keys())
    
    def get_fruit_summary(self, fruit: Dict) -> str:
        """生成果实摘要字符串"""
        name = fruit.get("name", "未知")
        rarity = fruit.get("rarity", "未知")
        f_type = fruit.get("fruit_type", "") or fruit.get("sub_category", "")
        usage = fruit.get("usage", "")
        description = fruit.get("description", "")
        source = fruit.get("source", "")
        
        summary = f"【{name}】\n"
        summary += f"稀有度: {rarity}\n"
        if f_type:
            summary += f"类型: {f_type}\n"
        if usage:
            summary += f"用途: {usage}\n"
        if description:
            summary += f"描述: {description}\n"
        if source:
            summary += f"获取方式: {source}\n"
        return summary


class ClothingDatabase:
    """服装数据库"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.clothing_list: List[Dict] = []
        self.clothing_by_name: Dict[str, Dict] = {}
        self.clothing_by_rarity: Dict[str, List[Dict]] = defaultdict(list)
        self.clothing_by_position: Dict[str, List[Dict]] = defaultdict(list)
        self._loaded = False
    
    def load_from_file(self, file_path: Optional[Path] = None):
        """从 clothings_all.json 加载数据"""
        if file_path is None:
            file_path = self.data_dir / "processed" / "clothings_all.json"
        
        with open(file_path, "r", encoding="utf-8") as f:
            self.clothing_list = json.load(f)
        
        # 构建索引
        for clothing in self.clothing_list:
            name = clothing.get("name", "")
            if name:
                self.clothing_by_name[name] = clothing
            
            rarity = clothing.get("rarity", "")
            if rarity:
                self.clothing_by_rarity[rarity].append(clothing)
            
            # 着装部位
            position = clothing.get("position", "")
            if position:
                self.clothing_by_position[position].append(clothing)
        
        self._loaded = True
        print(f"[ClothingDB] 加载了 {len(self.clothing_list)} 个服装")
    
    def get_clothing_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询服装"""
        return self.clothing_by_name.get(name)
    
    def get_clothings_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询服装"""
        return self.clothing_by_rarity.get(rarity, [])
    
    def get_clothings_by_position(self, position: str) -> List[Dict]:
        """按部位查询服装"""
        return self.clothing_by_position.get(position, [])
    
    def get_all_rarities(self) -> List[str]:
        """获取所有稀有度列表"""
        return list(self.clothing_by_rarity.keys())
    
    def get_all_positions(self) -> List[str]:
        """获取所有部位列表"""
        return list(self.clothing_by_position.keys())
    
    def get_clothing_summary(self, clothing: Dict) -> str:
        """生成服装摘要字符串"""
        name = clothing.get("name", "未知")
        rarity = clothing.get("rarity", "未知")
        position = clothing.get("position", "")
        usage = clothing.get("usage", "")
        description = clothing.get("description", "")
        source = clothing.get("source", "")
        
        summary = f"【{name}】\n"
        summary += f"稀有度: {rarity}\n"
        if position:
            summary += f"部位: {position}\n"
        if usage:
            summary += f"用途: {usage}\n"
        if description:
            summary += f"描述: {description}\n"
        if source:
            summary += f"获取方式: {source}\n"
        return summary


class DungeonDatabase:
    """副本数据库"""
    
    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir
        self.dungeon_list: List[Dict] = []
        self.dungeon_by_name: Dict[str, Dict] = {}
        self._loaded = False
    
    def load_from_file(self, file_path: Optional[Path] = None):
        """从 dungeons_all.json 加载数据"""
        if file_path is None:
            file_path = self.data_dir / "processed" / "dungeons_all.json"
        
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.dungeon_list = data.get("dungeons", [])
        
        # 构建索引
        for dungeon in self.dungeon_list:
            name = dungeon.get("name", "")
            if name:
                self.dungeon_by_name[name] = dungeon
        
        self._loaded = True
        print(f"[DungeonDB] 加载了 {len(self.dungeon_list)} 个副本")
    
    def get_dungeon_by_name(self, name: str) -> Optional[Dict]:
        """按名称查询副本"""
        return self.dungeon_by_name.get(name)
    
    def get_dungeons_by_stage_count(self, stage_count: int) -> List[Dict]:
        """按关卡数量查询副本"""
        return [d for d in self.dungeon_list if d.get("total_stages") == stage_count]
    
    def get_dungeons_with_drop(self, drop_name: str) -> List[Dict]:
        """查询包含指定掉落物品的副本"""
        result = []
        for dungeon in self.dungeon_list:
            drops = dungeon.get("drops", [])
            for drop in drops:
                if drop_name in drop.get("name", ""):
                    result.append(dungeon)
                    break
        return result
    
    def get_all_drop_items(self) -> List[str]:
        """获取所有掉落物品名称"""
        items = set()
        for dungeon in self.dungeon_list:
            drops = dungeon.get("drops", [])
            for drop in drops:
                item_name = drop.get("name", "")
                if item_name:
                    items.add(item_name)
        return sorted(list(items))
    
    def get_dungeon_summary(self, dungeon: Dict) -> str:
        """生成副本摘要字符串"""
        name = dungeon.get("name", "未知")
        description = dungeon.get("description", "")
        stages_info = dungeon.get("stages_info", "")
        drops = dungeon.get("drops", [])
        
        summary = f"【{name}】\n"
        if description:
            summary += f"描述: {description}\n"
        if stages_info:
            summary += f"关卡: {stages_info}\n"
        if drops:
            summary += f"掉落物品:\n"
            for drop in drops:
                drop_name = drop.get("name", "")
                quantity = drop.get("quantity", 1)
                rarity = drop.get("rarity", "")
                summary += f"  - {drop_name} x{quantity} ({rarity})\n"
        return summary

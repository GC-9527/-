"""
LLM Wiki 引擎 - 结构化数据查询 + LLM 生成回答

LLM Wiki 架构理念:
  1. 所有数据都是结构化的，提前预处理并建立索引
  2. 根据用户问题，通过关键词匹配直接从结构化数据中查询相关信息
  3. 将查询结果交给 LLM，由 LLM 整理成自然语言回答
  4. 不需要向量检索/RAG，不需要向量数据库

这与传统 RAG 的区别:
  - RAG: 向量检索找到相关文档片段 → 交给 LLM 总结
  - LLM Wiki: 结构化查询直接获取准确数据 → 交给 LLM 整理回答
"""
import json
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from collections import Counter, defaultdict

from config.settings import PROCESSED_DATA_DIR


class LLMWiki:
    """LLM Wiki 主引擎 - 基于结构化数据的问答系统

    数据结构:
      - pokemon_index: {name -> pokemon_data}
      - attribute_index: {attribute -> [pokemon_names]}
      - skill_index: {skill_name -> [pokemon_names]}
      - trait_index: {trait_name -> [pokemon_names]}
      - stage_index: {stage -> [pokemon_names]}
      - stat_index: {stat_name -> sorted[(value, pokemon_name)]}
      
      - item_index: {name -> item_data}
      - item_category_index: {category -> [item_names]}
      - item_rarity_index: {rarity -> [item_names]}
      
      - dungeon_index: {name -> dungeon_data}
      - drop_item_index: {item_name -> [dungeon_names]}
      
      - furniture_index: {name -> furniture_data}
      - furniture_rarity_index: {rarity -> [furniture_names]}
      - furniture_type_index: {type -> [furniture_names]}
      
      - fruit_index: {name -> fruit_data}
      - fruit_rarity_index: {rarity -> [fruit_names]}
      - fruit_type_index: {type -> [fruit_names]}
      
      - clothing_index: {name -> clothing_data}
      - clothing_rarity_index: {rarity -> [clothing_names]}
      - clothing_position_index: {position -> [clothing_names]}
    """

    def __init__(self):
        # ========== 精灵数据 ==========
        self.pokemon_index: Dict[str, Dict] = {}
        self.attribute_index: Dict[str, List[str]] = defaultdict(list)
        self.skill_index: Dict[str, List[str]] = defaultdict(list)
        self.trait_index: Dict[str, List[str]] = defaultdict(list)
        self.stage_index: Dict[str, List[str]] = defaultdict(list)
        self.stat_index: Dict[str, List[Tuple[int, str]]] = defaultdict(list)
        
        # ========== 道具数据 ==========
        self.item_index: Dict[str, Dict] = {}
        self.item_category_index: Dict[str, List[str]] = defaultdict(list)
        self.item_rarity_index: Dict[str, List[str]] = defaultdict(list)
        
        # ========== 副本数据 ==========
        self.dungeon_index: Dict[str, Dict] = {}
        self.drop_item_index: Dict[str, List[str]] = defaultdict(list)
        
        # ========== 家具数据 ==========
        self.furniture_index: Dict[str, Dict] = {}
        self.furniture_rarity_index: Dict[str, List[str]] = defaultdict(list)
        self.furniture_type_index: Dict[str, List[str]] = defaultdict(list)
        
        # ========== 精灵果实数据 ==========
        self.fruit_index: Dict[str, Dict] = {}
        self.fruit_rarity_index: Dict[str, List[str]] = defaultdict(list)
        self.fruit_type_index: Dict[str, List[str]] = defaultdict(list)
        
        # ========== 服装数据 ==========
        self.clothing_index: Dict[str, Dict] = {}
        self.clothing_rarity_index: Dict[str, List[str]] = defaultdict(list)
        self.clothing_position_index: Dict[str, List[str]] = defaultdict(list)
        
        self._loaded: bool = False

    def load_data(self, data_dir: Optional[Path] = None) -> None:
        """加载所有游戏数据并构建索引"""
        if data_dir is None:
            data_dir = Path(PROCESSED_DATA_DIR)

        print("[LLM Wiki] 开始加载数据...")

        # ========== 1. 加载精灵数据 ==========
        pokemon_path = data_dir / "pokemon_all.json"
        if pokemon_path.exists():
            with open(pokemon_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            for poke in data:
                name = poke.get("name", "")
                if not name:
                    continue
                self.pokemon_index[name] = poke
                
                attr = poke.get("attribute", "")
                if attr:
                    self.attribute_index[attr].append(name)
                
                for skill in poke.get("skills", []):
                    skill_name = skill.get("name", "")
                    if skill_name:
                        self.skill_index[skill_name].append(name)
                
                trait = poke.get("trait", "")
                if trait:
                    self.trait_index[trait].append(name)
                
                stage = poke.get("stage", "")
                if stage:
                    self.stage_index[stage].append(name)
                
                stats = poke.get("stats", {})
                for stat_name, stat_val in stats.items():
                    try:
                        val = int(stat_val)
                        self.stat_index[stat_name].append((val, name))
                    except (ValueError, TypeError):
                        pass
            
            for stat_name in self.stat_index:
                self.stat_index[stat_name].sort(reverse=True)

        # ========== 2. 加载道具数据 ==========
        items_path = data_dir / "items_all.json"
        if items_path.exists():
            with open(items_path, "r", encoding="utf-8") as f:
                items = json.load(f)
            
            for item in items:
                name = item.get("name", "")
                if not name:
                    continue
                self.item_index[name] = item
                
                rarity = item.get("rarity", "")
                if rarity:
                    self.item_rarity_index[rarity].append(name)
                
                category = item.get("main_category", "")
                if category:
                    self.item_category_index[category].append(name)

        # ========== 3. 加载副本数据 ==========
        dungeon_path = data_dir / "dungeons_all.json"
        if dungeon_path.exists():
            with open(dungeon_path, "r", encoding="utf-8") as f:
                dungeon_data = json.load(f)
                dungeons = dungeon_data.get("dungeons", [])
            
            for dungeon in dungeons:
                name = dungeon.get("name", "")
                if not name:
                    continue
                self.dungeon_index[name] = dungeon
                
                drops = dungeon.get("drops", [])
                for drop in drops:
                    item_name = drop.get("name", "")
                    if item_name:
                        self.drop_item_index[item_name].append(name)

        # ========== 4. 加载家具数据 ==========
        furniture_path = data_dir / "furnitures_all.json"
        if furniture_path.exists():
            with open(furniture_path, "r", encoding="utf-8") as f:
                furnitures = json.load(f)
            
            for furniture in furnitures:
                name = furniture.get("name", "")
                if not name:
                    continue
                self.furniture_index[name] = furniture
                
                rarity = furniture.get("rarity", "")
                if rarity:
                    self.furniture_rarity_index[rarity].append(name)
                
                ftype = furniture.get("furniture_type", "") or furniture.get("sub_category", "")
                if ftype:
                    self.furniture_type_index[ftype].append(name)

        # ========== 5. 加载精灵果实数据 ==========
        fruit_path = data_dir / "fruits_all.json"
        if fruit_path.exists():
            with open(fruit_path, "r", encoding="utf-8") as f:
                fruits = json.load(f)
            
            for fruit in fruits:
                name = fruit.get("name", "")
                if not name:
                    continue
                self.fruit_index[name] = fruit
                
                rarity = fruit.get("rarity", "")
                if rarity:
                    self.fruit_rarity_index[rarity].append(name)
                
                ftype = fruit.get("fruit_type", "") or fruit.get("sub_category", "")
                if ftype:
                    self.fruit_type_index[ftype].append(name)

        # ========== 6. 加载服装数据 ==========
        clothing_path = data_dir / "clothings_all.json"
        if clothing_path.exists():
            with open(clothing_path, "r", encoding="utf-8") as f:
                clothings = json.load(f)
            
            for clothing in clothings:
                name = clothing.get("name", "")
                if not name:
                    continue
                self.clothing_index[name] = clothing
                
                rarity = clothing.get("rarity", "")
                if rarity:
                    self.clothing_rarity_index[rarity].append(name)
                
                position = clothing.get("position", "")
                if position:
                    self.clothing_position_index[position].append(name)

        self._loaded = True
        print(f"[LLM Wiki] 数据加载完成:")
        print(f"  - 精灵: {len(self.pokemon_index)} 个")
        print(f"  - 道具: {len(self.item_index)} 个")
        print(f"  - 副本: {len(self.dungeon_index)} 个")
        print(f"  - 家具: {len(self.furniture_index)} 个")
        print(f"  - 精灵果实: {len(self.fruit_index)} 个")
        print(f"  - 服装: {len(self.clothing_index)} 个")

    # ========== 查询方法 ==========

    def get_pokemon(self, name: str) -> Optional[Dict]:
        """查询单个精灵的完整信息"""
        print(f"[LLM Wiki] 查询精灵: {name}")
        result = self.pokemon_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到精灵: {name} (属性: {result.get('attribute', '?')})")
        else:
            print(f"[LLM Wiki]   未找到精灵: {name}")
        return result

    def get_by_attribute(self, attribute: str) -> List[Dict]:
        """按属性查询精灵列表"""
        print(f"[LLM Wiki] 按属性查询: {attribute}")
        names = self.attribute_index.get(attribute, [])
        result = [self.pokemon_index[name] for name in names if name in self.pokemon_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_by_trait(self, trait: str) -> List[Dict]:
        """按特性查询精灵列表"""
        print(f"[LLM Wiki] 按特性查询: {trait}")
        names = self.trait_index.get(trait, [])
        result = [self.pokemon_index[name] for name in names if name in self.pokemon_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_by_stage(self, stage: str) -> List[Dict]:
        """按进化阶段查询精灵列表"""
        print(f"[LLM Wiki] 按阶段查询: {stage}")
        names = self.stage_index.get(stage, [])
        result = [self.pokemon_index[name] for name in names if name in self.pokemon_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_by_trait_and_attribute(self, trait: str, attribute: str) -> List[Dict]:
        """复合查询: 特性 + 属性"""
        print(f"[LLM Wiki] 复合查询: 特性={trait}, 属性={attribute}")
        trait_pokes = set(self.trait_index.get(trait, []))
        attr_pokes = set(self.attribute_index.get(attribute, []))
        intersection = trait_pokes & attr_pokes
        result = [self.pokemon_index[name] for name in intersection]
        print(f"[LLM Wiki]   特性={len(trait_pokes)}, 属性={len(attr_pokes)}, 交集={len(result)}")
        return result

    def get_by_attribute_and_stage(self, attribute: str, stage: str) -> List[Dict]:
        """复合查询: 属性 + 阶段"""
        print(f"[LLM Wiki] 复合查询: 属性={attribute}, 阶段={stage}")
        attr_pokes = set(self.attribute_index.get(attribute, []))
        stage_pokes = set(self.stage_index.get(stage, []))
        intersection = attr_pokes & stage_pokes
        result = [self.pokemon_index[name] for name in intersection]
        print(f"[LLM Wiki]   属性={len(attr_pokes)}, 阶段={len(stage_pokes)}, 交集={len(result)}")
        return result

    def get_by_skill(self, skill_name: str) -> List[Dict]:
        """查询哪些精灵拥有某个技能"""
        print(f"[LLM Wiki] 按技能查询: {skill_name}")
        names = self.skill_index.get(skill_name, [])
        result = [self.pokemon_index[name] for name in names if name in self.pokemon_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_pokemon_with_high_stat(self, stat_name: str, min_value: int) -> List[Dict]:
        """查询某项种族值大于等于指定值的精灵"""
        print(f"[LLM Wiki] 高种族值查询: {stat_name} >= {min_value}")
        result = []
        for val, name in self.stat_index.get(stat_name, []):
            if val >= min_value:
                if name in self.pokemon_index:
                    result.append(self.pokemon_index[name])
            else:
                break  # 已排序，后续都更小
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_pokemon_by_stat_range(self, stat_name: str, min_val: int, max_val: int) -> List[Dict]:
        """查询某项种族值在指定范围内的精灵"""
        print(f"[LLM Wiki] 种族值范围查询: {stat_name} 在 {min_val}-{max_val} 之间")
        result = []
        for val, name in self.stat_index.get(stat_name, []):
            if val > max_val:
                continue
            if val < min_val:
                break
            if name in self.pokemon_index:
                result.append(self.pokemon_index[name])
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵")
        return result

    def get_top_n_by_stat(self, stat_name: str, n: int = 10) -> List[Dict]:
        """获取某项种族值最高的 N 个精灵"""
        print(f"[LLM Wiki] 种族值 TOP{n}: {stat_name}")
        result = []
        count = 0
        for val, name in self.stat_index.get(stat_name, []):
            if count >= n:
                break
            if name in self.pokemon_index:
                result.append((val, self.pokemon_index[name]))
                count += 1
        print(f"[LLM Wiki]   返回 {len(result)} 个精灵 (最高: {result[0][0] if result else '?'})")
        return result

    # ========== 统计与聚合 ==========

    def get_statistics(self) -> Dict[str, Any]:
        """获取全局统计信息"""
        return {
            "total_pokemon": len(self.pokemon_index),
            "total_attributes": len(self.attribute_index),
            "total_skills": len(self.skill_index),
            "total_traits": len(self.trait_index),
            "attributes": sorted(self.attribute_index.keys()),
        }

    def count_by_attribute(self) -> Dict[str, int]:
        """按属性统计精灵数量"""
        return {attr: len(pokes) for attr, pokes in self.attribute_index.items()}

    # ========== 搜索匹配 ==========

    def fuzzy_search_pokemon(self, query: str) -> List[str]:
        """模糊搜索精灵名称（用于补全）"""
        query = query.lower()
        matches = []
        for name in self.pokemon_index.keys():
            if query in name.lower():
                matches.append(name)
        return matches

    # ========== 格式化工具 ==========

    def format_pokemon(self, poke: Dict) -> str:
        """格式化单个精灵信息为文本"""
        lines = []
        lines.append(f"【{poke.get('name', '未知')}】")
        lines.append(f"属性: {poke.get('attribute', '未知')}")

        stage = poke.get('stage', '')
        if stage:
            lines.append(f"进化阶段: {stage}")

        base_form = poke.get('base_form', '')
        if base_form and base_form != poke.get('name'):
            lines.append(f"初阶名称: {base_form}")

        trait = poke.get('trait', '')
        trait_desc = poke.get('trait_desc', '')
        if trait:
            lines.append(f"特性: {trait}")
            if trait_desc:
                lines.append(f"  {trait_desc}")

        stats = poke.get('stats', {})
        if stats:
            stat_str = ", ".join([f"{k} {v}" for k, v in stats.items()])
            lines.append(f"种族值: {stat_str}")

        description = poke.get('description', '')
        if description:
            lines.append(f"描述: {description}")

        bloodline = poke.get('bloodline_skill', '')
        if bloodline:
            lines.append(f"血脉技能: {bloodline}")

        skills = poke.get('skills', [])
        if skills:
            skill_names = [s.get('name', '') for s in skills][:10]
            lines.append(f"技能 ({len(skills)}个): {', '.join(filter(None, skill_names))}")

        return "\n".join(lines)

    def format_pokemon_list(self, pokes: List[Dict], max_lines: int = 20) -> str:
        """格式化精灵列表为文本"""
        if not pokes:
            return "未找到符合条件的精灵。"

        lines = []
        lines.append(f"找到 {len(pokes)} 个精灵:")

        for i, poke in enumerate(pokes[:max_lines]):
            name = poke.get('name', '未知')
            attr = poke.get('attribute', '未知')
            stage = poke.get('stage', '')
            stats = poke.get('stats', {})
            hp = stats.get('生命', '?')
            lines.append(f"  {i+1}. {name} - {attr} - 生命 {hp}")

        if len(pokes) > max_lines:
            lines.append(f"  ... 还有 {len(pokes) - max_lines} 个")

        return "\n".join(lines)

    def format_skill(self, skill: Dict) -> str:
        """格式化单个技能信息"""
        lines = []
        lines.append(f"【{skill.get('name', '未知')}】")
        lines.append(f"属性: {skill.get('attribute', '未知')}")
        lines.append(f"类型: {skill.get('type', '未知')}")
        lines.append(f"威力能耗: {skill.get('damage', '未知')}")
        desc = skill.get('description', '')
        if desc:
            lines.append(f"效果: {desc}")
        return "\n".join(lines)
    
    # ========== 副本查询方法 ==========
    
    def get_dungeon(self, name: str) -> Optional[Dict]:
        """查询单个副本的完整信息"""
        print(f"[LLM Wiki] 查询副本: {name}")
        result = self.dungeon_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到副本: {name}")
        else:
            print(f"[LLM Wiki]   未找到副本: {name}")
        return result
    
    def get_dungeons_with_drop(self, item_name: str) -> List[Dict]:
        """查询包含指定掉落物品的副本"""
        print(f"[LLM Wiki] 查询掉落 '{item_name}' 的副本")
        dungeon_names = self.drop_item_index.get(item_name, [])
        result = [self.dungeon_index[name] for name in dungeon_names if name in self.dungeon_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个副本")
        return result
    
    def get_all_dungeon_names(self) -> List[str]:
        """获取所有副本名称"""
        return sorted(list(self.dungeon_index.keys()))
    
    def format_dungeon(self, dungeon: Dict) -> str:
        """格式化单个副本信息为文本"""
        lines = []
        lines.append(f"【{dungeon.get('name', '未知')}】")
        
        desc = dungeon.get('description', '')
        if desc:
            lines.append(f"描述: {desc}")
        
        stages_info = dungeon.get('stages_info', '')
        if stages_info:
            lines.append(f"关卡: {stages_info}")
        
        drops = dungeon.get('drops', [])
        if drops:
            lines.append("掉落物品:")
            for drop in drops:
                dname = drop.get('name', '未知')
                dqty = drop.get('quantity', 1)
                drarity = drop.get('rarity', '')
                rarity_str = f" ({drarity})" if drarity else ""
                lines.append(f"  - {dname} x{dqty}{rarity_str}")
        
        return "\n".join(lines)
    
    # ========== 家具查询方法 ==========
    
    def get_furniture(self, name: str) -> Optional[Dict]:
        """查询单个家具的完整信息"""
        print(f"[LLM Wiki] 查询家具: {name}")
        result = self.furniture_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到家具: {name}")
        else:
            print(f"[LLM Wiki]   未找到家具: {name}")
        return result
    
    def get_furnitures_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询家具"""
        print(f"[LLM Wiki] 按稀有度查询家具: {rarity}")
        names = self.furniture_rarity_index.get(rarity, [])
        result = [self.furniture_index[name] for name in names if name in self.furniture_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个家具")
        return result
    
    def get_furnitures_by_type(self, ftype: str) -> List[Dict]:
        """按类型查询家具"""
        print(f"[LLM Wiki] 按类型查询家具: {ftype}")
        names = self.furniture_type_index.get(ftype, [])
        result = [self.furniture_index[name] for name in names if name in self.furniture_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个家具")
        return result
    
    def format_furniture(self, furniture: Dict) -> str:
        """格式化单个家具信息为文本"""
        lines = []
        lines.append(f"【{furniture.get('name', '未知')}】")
        
        rarity = furniture.get('rarity', '未知')
        lines.append(f"稀有度: {rarity}")
        
        ftype = furniture.get('furniture_type', '') or furniture.get('sub_category', '')
        if ftype:
            lines.append(f"类型: {ftype}")
        
        usage = furniture.get('usage', '')
        if usage:
            lines.append(f"用途: {usage}")
        
        desc = furniture.get('description', '')
        if desc:
            lines.append(f"描述: {desc}")
        
        source = furniture.get('source', '')
        if source:
            lines.append(f"获取方式: {source}")
        
        return "\n".join(lines)
    
    # ========== 精灵果实查询方法 ==========
    
    def get_fruit(self, name: str) -> Optional[Dict]:
        """查询单个精灵果实的完整信息"""
        print(f"[LLM Wiki] 查询精灵果实: {name}")
        result = self.fruit_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到精灵果实: {name}")
        else:
            print(f"[LLM Wiki]   未找到精灵果实: {name}")
        return result
    
    def get_fruits_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询精灵果实"""
        print(f"[LLM Wiki] 按稀有度查询精灵果实: {rarity}")
        names = self.fruit_rarity_index.get(rarity, [])
        result = [self.fruit_index[name] for name in names if name in self.fruit_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵果实")
        return result
    
    def get_fruits_by_type(self, ftype: str) -> List[Dict]:
        """按类型查询精灵果实"""
        print(f"[LLM Wiki] 按类型查询精灵果实: {ftype}")
        names = self.fruit_type_index.get(ftype, [])
        result = [self.fruit_index[name] for name in names if name in self.fruit_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个精灵果实")
        return result
    
    def format_fruit(self, fruit: Dict) -> str:
        """格式化单个精灵果实信息为文本"""
        lines = []
        lines.append(f"【{fruit.get('name', '未知')}】")
        
        rarity = fruit.get('rarity', '未知')
        lines.append(f"稀有度: {rarity}")
        
        ftype = fruit.get('fruit_type', '') or fruit.get('sub_category', '')
        if ftype:
            lines.append(f"类型: {ftype}")
        
        usage = fruit.get('usage', '')
        if usage:
            lines.append(f"用途: {usage}")
        
        desc = fruit.get('description', '')
        if desc:
            lines.append(f"描述: {desc}")
        
        source = fruit.get('source', '')
        if source:
            lines.append(f"获取方式: {source}")
        
        return "\n".join(lines)
    
    # ========== 服装查询方法 ==========
    
    def get_clothing(self, name: str) -> Optional[Dict]:
        """查询单个服装的完整信息"""
        print(f"[LLM Wiki] 查询服装: {name}")
        result = self.clothing_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到服装: {name}")
        else:
            print(f"[LLM Wiki]   未找到服装: {name}")
        return result
    
    def get_clothings_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询服装"""
        print(f"[LLM Wiki] 按稀有度查询服装: {rarity}")
        names = self.clothing_rarity_index.get(rarity, [])
        result = [self.clothing_index[name] for name in names if name in self.clothing_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个服装")
        return result
    
    def get_clothings_by_position(self, position: str) -> List[Dict]:
        """按着装部位查询服装"""
        print(f"[LLM Wiki] 按部位查询服装: {position}")
        names = self.clothing_position_index.get(position, [])
        result = [self.clothing_index[name] for name in names if name in self.clothing_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个服装")
        return result
    
    def format_clothing(self, clothing: Dict) -> str:
        """格式化单个服装信息为文本"""
        lines = []
        lines.append(f"【{clothing.get('name', '未知')}】")
        
        rarity = clothing.get('rarity', '未知')
        lines.append(f"稀有度: {rarity}")
        
        position = clothing.get('position', '')
        if position:
            lines.append(f"着装部位: {position}")
        
        usage = clothing.get('usage', '')
        if usage:
            lines.append(f"用途: {usage}")
        
        desc = clothing.get('description', '')
        if desc:
            lines.append(f"描述: {desc}")
        
        source = clothing.get('source', '')
        if source:
            lines.append(f"获取方式: {source}")
        
        return "\n".join(lines)
    
    # ========== 道具查询方法 ==========
    
    def get_item(self, name: str) -> Optional[Dict]:
        """查询单个道具的完整信息"""
        print(f"[LLM Wiki] 查询道具: {name}")
        result = self.item_index.get(name)
        if result:
            print(f"[LLM Wiki]   找到道具: {name}")
        else:
            print(f"[LLM Wiki]   未找到道具: {name}")
        return result
    
    def get_items_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询道具"""
        print(f"[LLM Wiki] 按稀有度查询道具: {rarity}")
        names = self.item_rarity_index.get(rarity, [])
        result = [self.item_index[name] for name in names if name in self.item_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个道具")
        return result
    
    def get_items_by_category(self, category: str) -> List[Dict]:
        """按分类查询道具"""
        print(f"[LLM Wiki] 按分类查询道具: {category}")
        names = self.item_category_index.get(category, [])
        result = [self.item_index[name] for name in names if name in self.item_index]
        print(f"[LLM Wiki]   找到 {len(result)} 个道具")
        return result
    
    def format_item(self, item: Dict) -> str:
        """格式化单个道具信息为文本"""
        lines = []
        lines.append(f"【{item.get('name', '未知')}】")
        
        rarity = item.get('rarity', '未知')
        lines.append(f"稀有度: {rarity}")
        
        category = item.get('main_category', '')
        if category:
            lines.append(f"分类: {category}")
        
        subcat = item.get('sub_category', '')
        if subcat:
            lines.append(f"子分类: {subcat}")
        
        usage = item.get('usage', '')
        if usage:
            lines.append(f"用途: {usage}")
        
        desc = item.get('description', '')
        if desc:
            lines.append(f"描述: {desc}")
        
        source = item.get('source', '')
        if source:
            lines.append(f"获取方式: {source}")
        
        return "\n".join(lines)
    
    # ========== 扩展的统计信息 ==========
    
    def get_full_statistics(self) -> Dict[str, Any]:
        """获取完整的全局统计信息"""
        return {
            "total_pokemon": len(self.pokemon_index),
            "total_attributes": len(self.attribute_index),
            "total_skills": len(self.skill_index),
            "total_traits": len(self.trait_index),
            "total_items": len(self.item_index),
            "total_dungeons": len(self.dungeon_index),
            "total_furnitures": len(self.furniture_index),
            "total_fruits": len(self.fruit_index),
            "total_clothings": len(self.clothing_index),
            "attributes": sorted(self.attribute_index.keys()),
        }

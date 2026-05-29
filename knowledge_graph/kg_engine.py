"""知识图谱查询 + LLM 推理引擎

LLM Wiki + 知识图谱 双引擎架构:
  1. KG 引擎: 结构化查询, 遍历实体关系, 多跳推理
  2. LLM 引擎: 理解自然语言, 将用户问题转为 KG 查询, 生成最终回答
"""
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

try:
    from dashscope import Generation
except ImportError:
    print("[WARN] dashscope not found, install with: pip install dashscope")
    Generation = None

from config.settings import DASHSCOPE_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from knowledge_graph import KnowledgeGraph, Entity, Relation, load_and_build_kg


class KGQueryEngine:
    """知识图谱查询引擎 - 提供图形遍历和结构化查询能力"""

    def __init__(self, kg: KnowledgeGraph):
        self.kg = kg

    # ---------- 基础查询 ----------

    def get_pokemon(self, name: str) -> Optional[Dict]:
        """查询精灵实体及其所有关系"""
        print(f"[KG引擎] 查询精灵: {name}")
        eid = f"pokemon:{name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            print(f"[KG引擎] 未找到精灵: {name}")
            return None
        print(f"[KG引擎] 找到精灵: {name} (属性: {entity.properties.get('attribute', '?')})")
        return self._entity_to_dict(entity, include_relations=True)

    def get_pokemon_by_attribute(self, attr_name: str) -> List[Dict]:
        """按属性查精灵"""
        print(f"[KG引擎] 按属性查询: {attr_name}")
        attr_id = f"attribute:{attr_name}"
        results = []
        for rel in self.kg._incoming.get(attr_id, []):
            if rel.relation == "has_attribute":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个精灵")
        return results

    # ---------- 关系查询 ----------

    def get_skills_of_pokemon(self, pokemon_name: str) -> List[Dict]:
        """查询精灵拥有的技能"""
        print(f"[KG引擎] 查询技能: {pokemon_name}")
        eid = f"pokemon:{pokemon_name}"
        skills = []
        for rel in self.kg._outgoing.get(eid, []):
            if rel.relation == "can_learn":
                skill_entity = self.kg.get_entity(rel.target_id, verbose=False)
                if skill_entity:
                    skills.append(skill_entity.properties)
        print(f"[KG引擎] 找到 {len(skills)} 个技能")
        return skills

    def get_pokemon_by_skill(self, skill_name: str) -> List[str]:
        """查询哪些精灵会某个技能"""
        print(f"[KG引擎] 查询哪些精灵会技能: {skill_name}")
        sid = f"skill:{skill_name}"
        pokemon_names = []
        for rel in self.kg._incoming.get(sid, []):
            if rel.relation == "can_learn":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    pokemon_names.append(entity.properties.get("name", ""))
        print(f"[KG引擎] 找到 {len(pokemon_names)} 个精灵")
        return pokemon_names

    def get_evolution_chain(self, pokemon_name: str) -> List[Dict]:
        """查询精灵的进化链"""
        print(f"[KG引擎] 查询进化链: {pokemon_name}")
        eid = f"pokemon:{pokemon_name}"
        chain = []

        # 向前追溯
        current = eid
        while True:
            prev_rels = [r for r in self.kg._outgoing.get(current, []) if r.relation == "evolves_from"]
            if not prev_rels:
                break
            prev_entity = self.kg.get_entity(prev_rels[0].target_id, verbose=False)
            if prev_entity:
                chain.insert(0, self._entity_to_dict(prev_entity, include_relations=False))
                current = prev_entity.id
            else:
                break

        # 当前精灵
        current_entity = self.kg.get_entity(eid, verbose=False)
        if current_entity:
            chain.append(self._entity_to_dict(current_entity, include_relations=False))

        # 向后追溯
        current = eid
        while True:
            next_rels = [r for r in self.kg._outgoing.get(current, []) if r.relation == "evolves_to"]
            if not next_rels:
                break
            next_entity = self.kg.get_entity(next_rels[0].target_id, verbose=False)
            if next_entity:
                chain.append(self._entity_to_dict(next_entity, include_relations=False))
                current = next_entity.id
            else:
                break

        print(f"[KG引擎] 进化链长度: {len(chain)}")
        return chain

    def get_counters(self, attr_name: str) -> List[str]:
        """查询某个属性克制哪些属性"""
        attr_id = f"attribute:{attr_name}"
        return [self.kg.get_entity(r.target_id, verbose=False).properties["name"]
                for r in self.kg._outgoing.get(attr_id, [])
                if r.relation == "counters" and self.kg.get_entity(r.target_id, verbose=False)]

    def get_countered_by(self, attr_name: str) -> List[str]:
        """查询某个属性被哪些属性克制"""
        attr_id = f"attribute:{attr_name}"
        return [self.kg.get_entity(r.source_id, verbose=False).properties["name"]
                for r in self.kg._incoming.get(attr_id, [])
                if r.relation == "counters"]

    # ---------- 多跳推理 ----------

    def find_counters_of_pokemon(self, pokemon_name: str) -> Dict:
        """多跳推理: 精灵 -> 属性 -> 克制哪些属性"""
        eid = f"pokemon:{pokemon_name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            return {}
        attr_name = entity.properties.get("attribute", "")
        return {
            "pokemon": pokemon_name,
            "attribute": attr_name,
            "counters": self.get_counters(attr_name),
            "countered_by": self.get_countered_by(attr_name),
        }

    def pokemon_battle_advantage(self, pokemon_name: str, target_attr: str) -> Dict:
        """分析精灵对某属性的战斗优势"""
        eid = f"pokemon:{pokemon_name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            return {}
        my_attr = entity.properties.get("attribute", "")
        counters = self.get_counters(my_attr)
        countered_by = self.get_countered_by(my_attr)
        return {
            "pokemon": pokemon_name,
            "my_attribute": my_attr,
            "target_attribute": target_attr,
            "is_advantage": target_attr in counters,
            "is_disadvantage": target_attr in countered_by,
            "my_counters": counters,
            "my_weaknesses": countered_by,
        }

    # ---------- 高级多跳查询 ----------
    def get_pokemon_by_trait(self, trait_name: str) -> List[Dict]:
        """查询具有某个特性的精灵"""
        results = []
        for entity in self.kg.get_entities_by_type("Pokemon"):
            if entity.properties.get("trait") == trait_name:
                results.append(self._entity_to_dict(entity, include_relations=False))
        return results

    def get_pokemon_by_stage(self, stage: str) -> List[Dict]:
        """查询处于某个进化阶段的精灵"""
        results = []
        for entity in self.kg.get_entities_by_type("Pokemon"):
            if entity.properties.get("stage") == stage:
                results.append(self._entity_to_dict(entity, include_relations=False))
        return results

    def get_pokemon_by_trait_and_attribute(self, trait_name: str, attribute: str) -> List[Dict]:
        """多跳推理: 特性+属性 -> 精灵"""
        attr_pokemon = self.get_pokemon_by_attribute(attribute)
        trait_pokemon = self.get_pokemon_by_trait(trait_name)
        trait_names = {p["name"] for p in trait_pokemon}
        return [p for p in attr_pokemon if p["name"] in trait_names]

    def get_pokemon_by_attribute_and_stage(self, attribute: str, stage: str) -> List[Dict]:
        """多跳推理: 属性+阶段 -> 精灵"""
        attr_pokemon = self.get_pokemon_by_attribute(attribute)
        return [p for p in attr_pokemon if p.get("stage") == stage]

    def get_pokemon_with_high_stats(self, stat_name: str, min_value: int = 100) -> List[Dict]:
        """查询某项种族值较高的精灵"""
        results = []
        for entity in self.kg.get_entities_by_type("Pokemon"):
            stats = entity.properties.get("stats", {})
            try:
                val = int(stats.get(stat_name, 0))
                if val >= min_value:
                    results.append(self._entity_to_dict(entity, include_relations=False))
            except:
                continue
        return results

    # ---------- 道具查询 ----------

    def get_item(self, name: str) -> Optional[Dict]:
        """查询单个道具"""
        print(f"[KG引擎] 查询道具: {name}")
        eid = f"item:{name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            print(f"[KG引擎] 未找到道具: {name}")
            return None
        return self._entity_to_dict(entity, include_relations=True)

    def get_items_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询道具"""
        print(f"[KG引擎] 按稀有度查询道具: {rarity}")
        rarity_id = f"rarity:{rarity}"
        results = []
        for rel in self.kg._incoming.get(rarity_id, []):
            if rel.relation == "has_rarity":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity and entity.type == "Item":
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个道具")
        return results

    def get_items_by_category(self, category: str) -> List[Dict]:
        """按类别查询道具"""
        print(f"[KG引擎] 按类别查询道具: {category}")
        cat_id = f"item_category:{category}"
        results = []
        for rel in self.kg._incoming.get(cat_id, []):
            if rel.relation == "belongs_to_category":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity and entity.type == "Item":
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个道具")
        return results

    def get_items_by_source(self, source: str) -> List[Dict]:
        """按来源查询道具"""
        print(f"[KG引擎] 按来源查询道具: {source}")
        src_id = f"source:{source}"
        results = []
        for rel in self.kg._incoming.get(src_id, []):
            if rel.relation == "obtained_from":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity and entity.type == "Item":
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个道具")
        return results

    # ---------- 副本查询 ----------

    def get_dungeon(self, name: str) -> Optional[Dict]:
        """查询单个副本"""
        print(f"[KG引擎] 查询副本: {name}")
        eid = f"dungeon:{name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            print(f"[KG引擎] 未找到副本: {name}")
            return None
        return self._entity_to_dict(entity, include_relations=True)

    def get_dungeon_drops(self, dungeon_name: str) -> List[Dict]:
        """查询副本的掉落列表"""
        print(f"[KG引擎] 查询副本掉落: {dungeon_name}")
        eid = f"dungeon:{dungeon_name}"
        drops = []
        for rel in self.kg._outgoing.get(eid, []):
            if rel.relation == "drops":
                drop_entity = self.kg.get_entity(rel.target_id, verbose=False)
                if drop_entity:
                    drops.append(drop_entity.properties)
        print(f"[KG引擎] 找到 {len(drops)} 个掉落物")
        return drops

    def get_item_drop_dungeons(self, item_name: str) -> List[str]:
        """查询某道具在哪些副本掉落"""
        print(f"[KG引擎] 查询道具掉落副本: {item_name}")
        dungeons = set()
        for entity_id in self.kg._by_type.get("DropSource", []):
            entity = self.kg.get_entity(entity_id, verbose=False)
            if entity and entity.properties.get("item_name") == item_name:
                dungeons.add(entity.properties.get("dungeon_name", ""))
        result = list(dungeons)
        print(f"[KG引擎] 找到 {len(result)} 个副本")
        return result

    def get_all_dungeons(self) -> List[str]:
        """返回所有副本名称列表"""
        return [e.properties["name"] for e in self.kg.get_entities_by_type("Dungeon")]

    # ---------- 家具查询 ----------

    def get_furniture(self, name: str) -> Optional[Dict]:
        """查询单个家具"""
        print(f"[KG引擎] 查询家具: {name}")
        eid = f"furniture:{name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            print(f"[KG引擎] 未找到家具: {name}")
            return None
        return self._entity_to_dict(entity, include_relations=True)

    def get_furnitures_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询家具"""
        print(f"[KG引擎] 按稀有度查询家具: {rarity}")
        rarity_id = f"rarity:{rarity}"
        results = []
        for rel in self.kg._incoming.get(rarity_id, []):
            if rel.relation == "has_rarity" and rel.source_id.startswith("furniture:"):
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个家具")
        return results

    def get_furnitures_by_source(self, source: str) -> List[Dict]:
        """按来源查询家具"""
        print(f"[KG引擎] 按来源查询家具: {source}")
        src_id = f"source:{source}"
        results = []
        for rel in self.kg._incoming.get(src_id, []):
            if rel.relation == "obtained_from" and rel.source_id.startswith("furniture:"):
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个家具")
        return results

    def get_all_furniture_names(self) -> List[str]:
        """返回所有家具名称列表"""
        return [e.properties["name"] for e in self.kg.get_entities_by_type("Furniture")]

    # ---------- 果实查询 ----------

    def get_fruit(self, name: str) -> Optional[Dict]:
        """查询单个果实"""
        print(f"[KG引擎] 查询果实: {name}")
        eid = f"fruit:{name}"
        entity = self.kg.get_entity(eid)
        if not entity:
            print(f"[KG引擎] 未找到果实: {name}")
            return None
        return self._entity_to_dict(entity, include_relations=True)

    def get_fruits_by_rarity(self, rarity: str) -> List[Dict]:
        """按稀有度查询果实"""
        print(f"[KG引擎] 按稀有度查询果实: {rarity}")
        rarity_id = f"rarity:{rarity}"
        results = []
        for rel in self.kg._incoming.get(rarity_id, []):
            if rel.relation == "has_rarity" and rel.source_id.startswith("fruit:"):
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    results.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(results)} 个果实")
        return results

    def get_fruit_attracted_pokemon(self, fruit_name: str) -> List[Dict]:
        """查询某果实吸引的精灵"""
        print(f"[KG引擎] 查询果实吸引的精灵: {fruit_name}")
        eid = f"fruit:{fruit_name}"
        pokemon_list = []
        for rel in self.kg._outgoing.get(eid, []):
            if rel.relation == "attracts":
                entity = self.kg.get_entity(rel.target_id, verbose=False)
                if entity:
                    pokemon_list.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(pokemon_list)} 个精灵")
        return pokemon_list

    def get_pokemon_attracting_fruits(self, pokemon_name: str) -> List[Dict]:
        """查询吸引某精灵的果实"""
        print(f"[KG引擎] 查询吸引精灵的果实: {pokemon_name}")
        eid = f"pokemon:{pokemon_name}"
        fruits = []
        for rel in self.kg._incoming.get(eid, []):
            if rel.relation == "attracts":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    fruits.append(self._entity_to_dict(entity, include_relations=False))
        print(f"[KG引擎] 找到 {len(fruits)} 个果实")
        return fruits

    # ---------- 属性克制（新） ----------

    def get_type_advantages(self, attr_name: str) -> List[str]:
        """查询某属性克制哪些属性（super_effective_against出边）"""
        print(f"[KG引擎] 查询属性优势: {attr_name}")
        attr_id = f"attribute:{attr_name}"
        advantages = []
        for rel in self.kg._outgoing.get(attr_id, []):
            if rel.relation == "super_effective_against":
                entity = self.kg.get_entity(rel.target_id, verbose=False)
                if entity:
                    advantages.append(entity.properties.get("name", ""))
        print(f"[KG引擎] {attr_name} 克制: {advantages}")
        return advantages

    def get_type_weaknesses(self, attr_name: str) -> List[str]:
        """查询某属性被哪些属性克制（super_effective_against入边 + resists入边）"""
        print(f"[KG引擎] 查询属性劣势: {attr_name}")
        attr_id = f"attribute:{attr_name}"
        weaknesses = set()
        # 被其他属性克制 (incoming super_effective_against)
        for rel in self.kg._incoming.get(attr_id, []):
            if rel.relation == "super_effective_against":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    weaknesses.add(entity.properties.get("name", ""))
        # 被其他属性抵抗 (incoming resists) - 即自身攻击被抵抗
        for rel in self.kg._incoming.get(attr_id, []):
            if rel.relation == "resists":
                entity = self.kg.get_entity(rel.source_id, verbose=False)
                if entity:
                    weaknesses.add(entity.properties.get("name", ""))
        result = list(weaknesses)
        print(f"[KG引擎] {attr_name} 被克制/抵抗于: {result}")
        return result

    # ---------- 辅助方法 ----------

    def _entity_to_dict(self, entity: Entity, include_relations: bool = False) -> Dict:
        result = {
            "id": entity.id,
            "type": entity.type,
            **entity.properties,
        }
        if include_relations:
            result["relations"] = [
                {"relation": r.relation, "direction": "->" if r.source_id == entity.id else "<-",
                 "target": self.kg.get_entity(r.target_id if r.source_id == entity.id else r.source_id, verbose=False).properties.get("name", "")
                 if self.kg.get_entity(r.target_id if r.source_id == entity.id else r.source_id, verbose=False) else ""}
                for r in (self.kg._outgoing.get(entity.id, []) + self.kg._incoming.get(entity.id, []))
            ]
        return result

    def get_kg_summary_for_llm(self, pokemon_name: str) -> str:
        """为 LLM 提供某个精灵的知识图谱摘要"""
        eid = f"pokemon:{pokemon_name}"
        entity = self.kg.get_entity(eid, verbose=False)
        if not entity:
            return f"未找到精灵: {pokemon_name}"

        p = entity.properties
        lines = [f"精灵: {p.get('name', '未知')}"]
        lines.append(f"属性: {p.get('attribute', '未知')}")
        lines.append(f"阶段: {p.get('stage', '未知')}")

        # 技能列表
        skills = self.get_skills_of_pokemon(pokemon_name)
        if skills:
            skill_names = [s["name"] for s in skills[:10]]
            lines.append(f"技能({len(skills)}个): {', '.join(skill_names)}...")

        # 进化链（关键！）
        chain = self.get_evolution_chain(pokemon_name)
        if len(chain) > 1:
            chain_names = [c["name"] for c in chain]
            lines.append(f"进化链: {' → '.join(chain_names)}")
            
            # 单独标记最终形态
            for c in chain:
                if c.get("stage") == "最终形态":
                    lines.append(f"最终形态: {c['name']}")

        # 克制关系
        attr = p.get("attribute", "")
        counters = self.get_counters(attr)
        countered_by = self.get_countered_by(attr)
        if counters:
            lines.append(f"克制: {', '.join(counters)}")
        if countered_by:
            lines.append(f"被克制: {', '.join(countered_by)}")

        # 特性
        trait = p.get("trait", "")
        if trait:
            lines.append(f"特性: {trait} - {p.get('trait_desc', '')}")

        # 种族值
        stats = p.get("stats", {})
        if stats:
            stat_str = ", ".join([f"{k}:{v}" for k, v in stats.items()])
            lines.append(f"种族值: {stat_str}")

        return "\n".join(lines)

    def generate_global_summary(self) -> str:
        """生成全局知识图谱摘要，供 LLM 理解数据规模"""
        stats = self.kg.stats()
        pokemon_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Pokemon")]
        attr_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Attribute")]
        skill_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Skill")]
        item_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Item")]
        dungeon_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Dungeon")]
        furniture_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Furniture")]
        fruit_list = [e.properties["name"] for e in self.kg.get_entities_by_type("Fruit")]

        return f"""知识图谱概况:
- 精灵数量: {len(pokemon_list)} 个
- 属性数量: {len(attr_list)} 种 ({', '.join(attr_list)})
- 技能数量: {len(skill_list)} 种
- 道具数量: {len(item_list)} 个
- 副本数量: {len(dungeon_list)} 个
- 家具数量: {len(furniture_list)} 个
- 果实数量: {len(fruit_list)} 个
- 关系数量: {stats['relations']} 条
- 精灵列表: {', '.join(pokemon_list[:30])}...
- 可用查询:
  get_pokemon / get_pokemon_by_attribute / get_skills_of_pokemon / 
  get_pokemon_by_skill / get_evolution_chain / get_counters / 
  find_counters_of_pokemon / pokemon_battle_advantage / 
  get_pokemon_by_trait / get_pokemon_by_stage / 
  get_pokemon_by_trait_and_attribute / get_pokemon_by_attribute_and_stage / 
  get_pokemon_with_high_stats / 
  get_item / get_items_by_rarity / get_items_by_category / get_items_by_source /
  get_dungeon / get_dungeon_drops / get_item_drop_dungeons / get_all_dungeons /
  get_furniture / get_furnitures_by_rarity / get_furnitures_by_source / get_all_furniture_names /
  get_fruit / get_fruits_by_rarity / get_fruit_attracted_pokemon / get_pokemon_attracting_fruits /
  get_type_advantages / get_type_weaknesses"""


class LLMKGEngine:
    """LLM + 知识图谱 双引擎"""

    def __init__(self, kg: KnowledgeGraph):
        self.kg_engine = KGQueryEngine(kg)
        self.kg = kg

        self.system_prompt = """你是洛克王国:世界的专业游戏顾问。
你拥有一个完整的知识图谱数据库，包含精灵、技能、属性、进化链、克制关系等数据。

你可以通过以下方式获取信息:
1. 查询精灵信息 - 精灵的详细属性、技能、进化链、克制关系
2. 按属性查询 - 某属性的所有精灵
3. 技能查询 - 哪些精灵会某个技能
4. 克制分析 - 精灵的战斗优势/劣势
5. 进化链查询 - 精灵的完整进化路径

回答要求:
- 基于实际数据回答，不要编造信息
- 回答简洁、准确、用中文
- 如果数据中没有相关信息，请明确告知用户
"""

    def _call_llm(self, messages: List[Dict]) -> str:
        """调用 DashScope Qwen 模型"""
        if Generation is None:
            return "[LLM not available] dashscope not installed"
        
        print(f"[LLM调用] 模型: {LLM_MODEL}")
        print(f"[LLM调用] API Key 已配置: {'是' if DASHSCOPE_API_KEY else '否'}")

        try:
            response = Generation.call(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    *messages,
                ],
                temperature=LLM_TEMPERATURE,
                max_tokens=LLM_MAX_TOKENS,
                api_key=DASHSCOPE_API_KEY,
            )
            
            print(f"[LLM调用] 响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                # DashScope 的返回格式是 output.text！
                if hasattr(response, 'output') and response.output is not None:
                    if hasattr(response.output, 'text') and response.output.text:
                        content = response.output.text
                        print(f"[LLM调用] [OK] 获取到回答，长度: {len(content)}")
                        return content
                return f"[LLM Error] 响应中找不到 output.text: {str(response)}"
            else:
                msg = response.message if hasattr(response, 'message') else "未知错误"
                return f"[LLM Error] {msg}"
        except Exception as e:
            import traceback
            print(f"[LLM调用] 异常堆栈: {traceback.format_exc()}")
            return f"[LLM Error] 调用异常: {str(e)}"

    def answer(self, user_query: str) -> str:
        """处理用户查询: 先执行KG查询, 再让LLM基于结果回答"""
        print("\n" + "="*40)
        print("[KG查询日志] 开始处理查询")
        print(f"[KG查询] 用户输入: {user_query}")
        
        try:
            # 1. 根据用户意图执行知识图谱查询
            kg_results = self._execute_kg_queries(user_query)
            
            print(f"[KG查询] 执行结果: {json.dumps(list(kg_results.keys()), ensure_ascii=False)}")
            
            if kg_results.get("error"):
                print(f"[KG查询] 出错: {kg_results['error']}")
                return f"查询出错: {kg_results['error']}"
            
            # 2. 准备 LLM 提示词
            prompt_parts = [f"用户问题: {user_query}\n"]
            prompt_parts.append("知识图谱查询结果:")
            prompt_parts.append(json.dumps(kg_results, ensure_ascii=False, indent=2))
            prompt_parts.append("\n请根据以上数据回答用户问题。")
            
            print(f"[KG查询] 最终Prompt长度: {len('\n'.join(prompt_parts))} 字符")
            
            # 3. 调用 LLM 生成回答
            print("[LLM调用] 正在调用 DashScope API...")
            answer = self._call_llm([{"role": "user", "content": "\n".join(prompt_parts)}])
            
            print("[LLM调用] 完成")
            print("="*40)
            return answer
        except Exception as e:
            print(f"[KG查询] 发生异常: {e}")
            import traceback
            print(traceback.format_exc())
            print("="*40)
            return f"处理时出错: {e}"

    def _execute_kg_queries(self, user_query: str) -> Dict:
        """根据用户意图执行知识图谱查询"""
        print("[KG查询] 识别查询意图...")
        
        # 这里使用关键词匹配来识别查询意图
        # 后续可以升级为让 LLM 生成函数调用

        # 获取所有实体名称
        pokemon_names = [e.properties["name"] for e in self.kg.get_entities_by_type("Pokemon")]
        attr_names = [e.properties["name"] for e in self.kg.get_entities_by_type("Attribute")]
        skill_names = [e.properties["name"] for e in self.kg.get_entities_by_type("Skill")]
        
        print(f"[KG查询] 已加载 {len(pokemon_names)} 精灵, {len(attr_names)} 属性, {len(skill_names)} 技能")

        results = {}

        # 模式1: 精灵详情查询
        matched_pokemon = [n for n in pokemon_names if n in user_query]
        if matched_pokemon:
            print(f"[KG查询] 模式1匹配: 精灵详情 -> {matched_pokemon}")
            results["pokemon_detail"] = [
                self.kg_engine.get_kg_summary_for_llm(name)
                for name in matched_pokemon
            ]

        # 模式2: 属性查询
        matched_attr = [a for a in attr_names if a in user_query]
        if matched_attr:
            print(f"[KG查询] 模式2匹配: 属性 -> {matched_attr}")
            for attr in matched_attr:
                pokemon_list = self.kg_engine.get_pokemon_by_attribute(attr)
                results[f"attribute_{attr}"] = {
                    "attribute": attr,
                    "pokemon_count": len(pokemon_list),
                    "pokemon": [p["name"] for p in pokemon_list],
                    "counters": self.kg_engine.get_counters(attr),
                    "countered_by": self.kg_engine.get_countered_by(attr),
                }

        # 模式3: 技能查询
        matched_skill = [s for s in skill_names if s in user_query]
        if matched_skill:
            print(f"[KG查询] 模式3匹配: 技能 -> {matched_skill}")
            for skill in matched_skill:
                users = self.kg_engine.get_pokemon_by_skill(skill)
                results[f"skill_{skill}"] = {"skill": skill, "learned_by": users}

        # 模式4: 克制/战斗分析
        if any(kw in user_query for kw in ["克制", "被克制", "克制关系", "什么属性"]):
            print(f"[KG查询] 模式4匹配: 克制/战斗分析")
            if matched_pokemon:
                for name in matched_pokemon:
                    results[f"battle_{name}"] = self.kg_engine.find_counters_of_pokemon(name)

        # 模式5: 进化链
        if any(kw in user_query for kw in ["进化", "进化链", "进化关系", "怎么进化"]):
            print(f"[KG查询] 模式5匹配: 进化链")
            if matched_pokemon:
                for name in matched_pokemon:
                    results[f"evolution_{name}"] = self.kg_engine.get_evolution_chain(name)

        # 模式6: 数值比较
        if any(kw in user_query for kw in ["最高", "最强", "最低", "比较", "排名"]):
            print(f"[KG查询] 模式6匹配: 数值比较")
            # 获取所有精灵stats用于比较
            all_pokemon = []
            for e in self.kg.get_entities_by_type("Pokemon"):
                p = e.properties
                all_pokemon.append({
                    "name": p["name"],
                    "attribute": p.get("attribute", ""),
                    "stats": p.get("stats", {}),
                })
            results["all_pokemon_stats"] = all_pokemon

        # 如果没匹配到任何模式，返回全局摘要
        if not results:
            print(f"[KG查询] 未匹配任何模式，返回全局摘要")
            results["global_summary"] = self.kg_engine.generate_global_summary()
        
        print(f"[KG查询] 查询执行完成，共 {len(results)} 个结果项")
        return results
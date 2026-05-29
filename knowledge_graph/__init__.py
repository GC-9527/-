"""知识图谱构建器 - 将精灵/道具/副本/家具/果实数据转为实体-关系图

实体类型:
  Pokemon       - 精灵
  Skill         - 技能
  Attribute     - 属性
  Trait         - 特性
  SkillType     - 技能类型(物攻/魔攻/防御/状态)
  EvolutionStage - 进化阶段
  StatCategory  - 种族值类别(生命/物攻/魔攻/物防/魔防/速度)
  Rarity        - 稀有度(统一实体)
  ItemCategory  - 道具类别
  Source        - 来源
  Item          - 道具
  Dungeon       - 副本
  DropSource    - 副本掉落源
  Furniture     - 家具
  Fruit         - 果实

关系类型:
  has_attribute    - 精灵 -> 属性
  can_learn        - 精灵 -> 技能
  evolves_to       - 精灵 -> 后一阶段精灵
  evolves_from     - 精灵 -> 前一阶段精灵
  has_trait        - 精灵 -> 特性
  skill_type       - 技能 -> 技能类型
  skill_attr       - 技能 -> 技能属性
  counters         - 属性 -> 克制的属性
  countered_by     - 属性 -> 被克制的属性
  belongs_to_stage - 精灵 -> 进化阶段
  has_stat         - 精灵 -> 种族值
  has_bloodline    - 精灵 -> 血脉技能
  shares_trait     - 精灵 -> 精灵(共享相同特性)
  has_rarity       - 道具/家具/果实/掉落源 -> 稀有度
  belongs_to_category - 道具 -> 道具类别
  obtained_from    - 道具/家具/果实 -> 来源
  drops            - 副本 -> 掉落源
  is_item          - 掉落源 -> 道具
  attracts         - 果实 -> 精灵(吸引关系)
  super_effective_against - 属性 -> 克制的属性(来自type_relations)
  resists          - 属性 -> 抵抗的属性(来自type_relations)
"""
import json
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Entity:
    """知识图谱实体"""
    id: str
    type: str  # Pokemon, Skill, Attribute, Trait, SkillType, EvolutionStage, StatCategory
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Relation:
    """知识图谱关系"""
    source_id: str
    relation: str
    target_id: str
    properties: Dict[str, Any] = field(default_factory=dict)


class KnowledgeGraph:
    """内存知识图谱"""

    def __init__(self):
        self.entities: Dict[str, Entity] = {}
        self.relations: List[Relation] = []
        # 索引加速查询
        self._outgoing: Dict[str, List[Relation]] = defaultdict(list)  # source -> relations
        self._incoming: Dict[str, List[Relation]] = defaultdict(list)  # target -> relations
        self._by_type: Dict[str, List[str]] = defaultdict(list)  # type -> entity_ids

    def add_entity(self, entity: Entity):
        self.entities[entity.id] = entity
        self._by_type[entity.type].append(entity.id)

    def add_relation(self, relation: Relation):
        self.relations.append(relation)
        self._outgoing[relation.source_id].append(relation)
        self._incoming[relation.target_id].append(relation)

    def get_entity(self, entity_id: str, verbose: bool = True) -> Optional[Entity]:
        """根据ID获取实体
        
        Args:
            entity_id: 实体ID
            verbose: 是否打印日志
        """
        entity = self.entities.get(entity_id)
        if verbose:
            print(f"[KG] 获取实体: {entity_id} -> {'找到' if entity else '未找到'}")
        return entity

    def get_entities_by_type(self, entity_type: str) -> List[Entity]:
        """根据类型获取所有实体"""
        entities = [self.entities[eid] for eid in self._by_type.get(entity_type, [])]
        print(f"[KG] 按类型查询: {entity_type} -> {len(entities)} 个实体")
        return entities

    def get_outgoing_relations(self, entity_id: str, relation_type: Optional[str] = None) -> List[Relation]:
        """获取实体的出边关系"""
        rels = self._outgoing.get(entity_id, [])
        if relation_type:
            filtered = [r for r in rels if r.relation == relation_type]
            print(f"[KG] 查询出边: {entity_id} (关系: {relation_type}) -> {len(filtered)} 条")
            return filtered
        print(f"[KG] 查询所有出边: {entity_id} -> {len(rels)} 条")
        return rels

    def get_incoming_relations(self, entity_id: str, relation_type: Optional[str] = None) -> List[Relation]:
        """获取实体的入边关系"""
        rels = self._incoming.get(entity_id, [])
        if relation_type:
            filtered = [r for r in rels if r.relation == relation_type]
            print(f"[KG] 查询入边: {entity_id} (关系: {relation_type}) -> {len(filtered)} 条")
            return filtered
        print(f"[KG] 查询所有入边: {entity_id} -> {len(rels)} 条")
        return rels

    def query_related(self, entity_id: str, relation: str, direction: str = "out") -> List[Entity]:
        """查询与某个实体有特定关系的所有实体"""
        print(f"[KG] 查询关联: {entity_id} {direction} {relation}")
        if direction == "out":
            rels = self.get_outgoing_relations(entity_id, relation)
            entities = [self.entities[r.target_id] for r in rels if r.target_id in self.entities]
        else:
            rels = self.get_incoming_relations(entity_id, relation)
            entities = [self.entities[r.source_id] for r in rels if r.source_id in self.entities]
        print(f"[KG]   找到 {len(entities)} 个关联实体")
        return entities

    def get_triples(self, entity_id: str) -> List[Tuple[str, str, str]]:
        """获取某个实体的所有三元组 [(predicate, direction, object_name)]"""
        triples = []
        for rel in self._outgoing.get(entity_id, []):
            target = self.entities.get(rel.target_id)
            target_name = target.properties.get("name", rel.target_id) if target else rel.target_id
            triples.append((rel.relation, "->", target_name))
        for rel in self._incoming.get(entity_id, []):
            source = self.entities.get(rel.source_id)
            source_name = source.properties.get("name", rel.source_id) if source else rel.source_id
            triples.append((rel.relation, "<-", source_name))
        return triples

    def stats(self) -> Dict[str, int]:
        return {
            "entities": len(self.entities),
            "relations": len(self.relations),
            "by_type": {k: len(v) for k, v in self._by_type.items()}
        }


def build_knowledge_graph(pokemon_data: List[Dict], items_data=None, dungeons_data=None,
                         fruits_data=None, furnitures_data=None, type_relations=None) -> KnowledgeGraph:
    """从精灵/道具/副本/家具/果实数据构建知识图谱

    实体类型: Pokemon, Skill, Attribute, Trait, EvolutionStage, StatCategory,
              Rarity, ItemCategory, Source, Item, Dungeon, DropSource, Furniture, Fruit
    关系类型:
        has_attribute  - 精灵 -> 属性
        can_learn      - 精灵 -> 技能
        evolves_from   - 精灵 -> 前一阶段名称
        evolves_to     - 精灵 -> 后一阶段名称
        has_trait      - 精灵 -> 特性
        skill_type     - 技能 -> 技能类型(物攻/魔攻/防御/状态)
        skill_attr     - 技能 -> 技能属性
        counters       - 属性 -> 克制的属性
        countered_by   - 属性 -> 被克制的属性
        belongs_to_stage - 精灵 -> 进化阶段
        has_stat       - 精灵 -> 种族值
        has_bloodline  - 精灵 -> 血脉技能
        shares_trait   - 精灵 -> 精灵(共享相同特性)
        has_rarity     - 道具/家具/果实/掉落源 -> 稀有度
        belongs_to_category - 道具 -> 道具类别
        obtained_from  - 道具/家具/果实 -> 来源
        drops          - 副本 -> 掉落源
        is_item        - 掉落源 -> 道具
        attracts       - 果实 -> 精灵(吸引关系)
        super_effective_against - 属性 -> 克制的属性(来自type_relations)
        resists        - 属性 -> 抵抗的属性(来自type_relations)
    """
    kg = KnowledgeGraph()

    # 0. 按名称去重（同一精灵的不同形态/皮肤只保留第一个）
    seen_names = set()
    deduped = []
    for poke in pokemon_data:
        name = poke.get("name", "")
        if name and name not in seen_names:
            seen_names.add(name)
            deduped.append(poke)
    pokemon_data = deduped

    # 属性克制关系表 (洛克王国:世界)
    # 格式: {属性: [克制的属性列表]}
    attribute_counters = {
        "普通": [],
        "草": ["水", "地"],
        "火": ["草", "冰", "虫", "机械"],
        "水": ["火", "地"],
        "电": ["水", "翼"],
        "冰": ["草", "地", "翼", "龙"],
        "地": ["火", "电", "毒", "机械"],
        "幻": ["恶", "幽"],
        "恶": ["幻", "幽"],
        "幽": ["幻", "恶"],
        "龙": ["龙"],
        "武": ["普通", "冰", "机械"],
        "虫": ["草", "幻", "恶"],
        "萌": ["武"],
        "翼": ["草", "虫", "武"],
        "毒": ["草", "萌"],
        "机械": ["冰", "萌"],
        "光": ["恶", "幽", "毒"],
    }

    # 1. 构建 Pokemon 实体
    for poke in pokemon_data:
        name = poke.get("name", "未知")
        poke_id = f"pokemon:{name}"
        poke_entity = Entity(
            id=poke_id,
            type="Pokemon",
            properties={
                "name": name,
                "attribute": poke.get("attribute", ""),
                "stage": poke.get("stage", ""),
                "base_form": poke.get("base_form", ""),
                "trait": poke.get("trait", ""),
                "trait_desc": poke.get("trait_desc", ""),
                "description": poke.get("description", ""),
                "stats": poke.get("stats", {}),
                "bloodline_skill": poke.get("bloodline_skill", ""),
                "evolution": poke.get("evolution", ""),
                "url": poke.get("url", ""),
            }
        )
        kg.add_entity(poke_entity)

        # 关系: has_attribute
        attr = poke.get("attribute", "")
        if attr:
            attr_id = f"attribute:{attr}"
            if attr_id not in kg.entities:
                kg.add_entity(Entity(id=attr_id, type="Attribute", properties={"name": attr}))
            kg.add_relation(Relation(poke_id, "has_attribute", attr_id))

        # 关系: has_trait
        trait = poke.get("trait", "")
        if trait:
            trait_id = f"trait:{trait}"
            if trait_id not in kg.entities:
                kg.add_entity(Entity(
                    id=trait_id, type="Trait",
                    properties={"name": trait, "description": poke.get("trait_desc", "")}
                ))
            kg.add_relation(Relation(poke_id, "has_trait", trait_id))

        # 关系: belongs_to_stage (精灵 -> 进化阶段)
        stage = poke.get("stage", "")
        if stage:
            stage_id = f"stage:{stage}"
            if stage_id not in kg.entities:
                kg.add_entity(Entity(id=stage_id, type="EvolutionStage", properties={"name": stage}))
            kg.add_relation(Relation(poke_id, "belongs_to_stage", stage_id))

        # 关系: has_stat (精灵 -> 种族值)
        stats = poke.get("stats", {})
        stat_category_map = {
            "生命": "HP", "物攻": "ATK", "魔攻": "SATK",
            "物防": "DEF", "魔防": "SDEF", "速度": "SPD"
        }
        for stat_name, stat_value in stats.items():
            try:
                int_val = int(stat_value)
                stat_cat = stat_category_map.get(stat_name, stat_name)
                stat_id = f"stat:{name}:{stat_cat}"
                if stat_id not in kg.entities:
                    kg.add_entity(Entity(
                        id=stat_id, type="StatCategory",
                        properties={
                            "name": stat_name,
                            "category": stat_cat,
                            "value": int_val,
                            "pokemon": name,
                        }
                    ))
                kg.add_relation(Relation(poke_id, "has_stat", stat_id))
            except (ValueError, TypeError):
                pass

        # 关系: has_bloodline (精灵 -> 血脉技能)
        bloodline = poke.get("bloodline_skill", "")
        if bloodline:
            bloodline_skills = [s.strip() for s in bloodline.split(",") if s.strip()]
            for bskill_name in bloodline_skills:
                bskill_id = f"skill:{bskill_name}"
                if bskill_id in kg.entities:
                    kg.add_relation(Relation(poke_id, "has_bloodline", bskill_id))

        # 2. 构建 Skill 实体和关系
        for skill in poke.get("skills", []):
            skill_name = skill.get("name", "")
            if not skill_name:
                continue
            skill_id = f"skill:{skill_name}"
            if skill_id not in kg.entities:
                kg.add_entity(Entity(
                    id=skill_id,
                    type="Skill",
                    properties={
                        "name": skill_name,
                        "type": skill.get("type", ""),       # 物攻/魔攻/防御/状态
                        "damage": skill.get("damage", ""),
                        "attribute": skill.get("attribute", ""),  # 技能属性
                        "description": skill.get("description", ""),
                    }
                ))

                # 关系: skill_type
                s_type = skill.get("type", "")
                if s_type:
                    type_id = f"skill_type:{s_type}"
                    if type_id not in kg.entities:
                        kg.add_entity(Entity(id=type_id, type="SkillType", properties={"name": s_type}))
                    kg.add_relation(Relation(skill_id, "skill_type", type_id))

                # 关系: skill_attr
                s_attr = skill.get("attribute", "")
                if s_attr:
                    s_attr_id = f"attribute:{s_attr}"
                    if s_attr_id not in kg.entities:
                        kg.add_entity(Entity(id=s_attr_id, type="Attribute", properties={"name": s_attr}))
                    kg.add_relation(Relation(skill_id, "skill_attr", s_attr_id))

            # 关系: can_learn (精灵 -> 技能)
            kg.add_relation(Relation(poke_id, "can_learn", skill_id))

    # 3. 智能推断进化链 (基于精灵初阶名称 + 阶段)
    # 同一个初阶名称的精灵属于同一进化家族
    # 阶段顺序: Ⅰ阶 → Ⅱ阶 → Ⅲ阶 → 最终形态
    stage_order = {"Ⅰ阶": 1, "Ⅱ阶": 2, "Ⅲ阶": 3, "最终形态": 4}
    
    # 按精灵初阶名称分组
    by_base_form = defaultdict(list)
    for poke in pokemon_data:
        base = poke.get("base_form") or poke.get("name")
        by_base_form[base].append(poke)
    
    # 对每个进化家族内的精灵，按阶段排序，建立进化关系
    for base_name, pokes in by_base_form.items():
        if len(pokes) < 2:
            continue  # 没有进化形态，跳过
        
        sorted_pokes = sorted(
            pokes,
            key=lambda p: stage_order.get(p.get("stage", ""), 999)
        )
        
        for i in range(len(sorted_pokes) - 1):
            cur = sorted_pokes[i]
            nxt = sorted_pokes[i + 1]
            
            cur_id = f"pokemon:{cur.get('name')}"
            nxt_id = f"pokemon:{nxt.get('name')}"
            
            kg.add_relation(Relation(cur_id, "evolves_to", nxt_id))
            kg.add_relation(Relation(nxt_id, "evolves_from", cur_id))

    # 4. 构建属性克制关系
    for attr, countered_list in attribute_counters.items():
        attr_id = f"attribute:{attr}"
        if attr_id not in kg.entities:
            kg.add_entity(Entity(id=attr_id, type="Attribute", properties={"name": attr}))
        for countered in countered_list:
            countered_id = f"attribute:{countered}"
            if countered_id not in kg.entities:
                kg.add_entity(Entity(id=countered_id, type="Attribute", properties={"name": countered}))
            # 克制关系
            kg.add_relation(Relation(attr_id, "counters", countered_id))
            # 被克制关系(反向)
            kg.add_relation(Relation(countered_id, "countered_by", attr_id))

    # 5. 构建跨精灵关系: 共享特性
    trait_to_pokemon = defaultdict(list)
    for poke in pokemon_data:
        trait = poke.get("trait", "")
        if trait:
            trait_to_pokemon[trait].append(poke.get("name", ""))
    # 同一特性的精灵之间添加 shares_trait 关系
    for trait, poke_names in trait_to_pokemon.items():
        for i in range(len(poke_names)):
            for j in range(i + 1, len(poke_names)):
                p1_id = f"pokemon:{poke_names[i]}"
                p2_id = f"pokemon:{poke_names[j]}"
                kg.add_relation(Relation(p1_id, "shares_trait", p2_id))

    # ============================================================
    # 6. 构建辅助实体: Rarity, ItemCategory, Source (B1-B3)
    # ============================================================
    all_non_pokemon_data = []
    if items_data:
        all_non_pokemon_data.append(("items", items_data))
    if fruits_data:
        all_non_pokemon_data.append(("fruits", fruits_data))
    if furnitures_data:
        all_non_pokemon_data.append(("furnitures", furnitures_data))

    if all_non_pokemon_data:
        # B1: Rarity 统一实体 (从 items/fruits/furnitures 中提取)
        rarity_set = set()
        for _, data_list in all_non_pokemon_data:
            if isinstance(data_list, list):
                for entry in data_list:
                    rarity = entry.get("rarity", "")
                    if rarity:
                        rarity_set.add(rarity)
        for rarity in rarity_set:
            rarity_id = f"rarity:{rarity}"
            if rarity_id not in kg.entities:
                kg.add_entity(Entity(id=rarity_id, type="Rarity", properties={"name": rarity}))
        print(f"[KG] 构建 Rarity 实体: {len(rarity_set)} 个")

        # B2: ItemCategory 实体 (从 items 的 main_category 提取)
        if items_data:
            category_set = set()
            for entry in items_data:
                cat = entry.get("main_category", "")
                if cat:
                    category_set.add(cat)
            for cat in category_set:
                cat_id = f"item_category:{cat}"
                if cat_id not in kg.entities:
                    kg.add_entity(Entity(id=cat_id, type="ItemCategory", properties={"name": cat}))
            print(f"[KG] 构建 ItemCategory 实体: {len(category_set)} 个")

        # B3: Source 实体 (从 items/fruits/furnitures 的 source 提取)
        source_set = set()
        for _, data_list in all_non_pokemon_data:
            if isinstance(data_list, list):
                for entry in data_list:
                    src = entry.get("source", "")
                    if src:
                        source_set.add(src)
        for src in source_set:
            src_id = f"source:{src}"
            if src_id not in kg.entities:
                kg.add_entity(Entity(id=src_id, type="Source", properties={"name": src}))
        print(f"[KG] 构建 Source 实体: {len(source_set)} 个")

    # ============================================================
    # B4: Item 实体 (道具)
    # ============================================================
    if items_data:
        item_count = 0
        for entry in items_data:
            name = entry.get("name", "")
            if not name:
                continue
            item_id = f"item:{name}"
            kg.add_entity(Entity(
                id=item_id,
                type="Item",
                properties={
                    "name": name,
                    "rarity": entry.get("rarity", ""),
                    "main_category": entry.get("main_category", ""),
                    "sub_category": entry.get("sub_category", ""),
                    "usage": entry.get("usage", ""),
                    "description": entry.get("description", ""),
                    "source": entry.get("source", ""),
                    "icon": entry.get("icon", ""),
                    "version": entry.get("version", ""),
                    "url": entry.get("url", ""),
                }
            ))
            item_count += 1

            # 关系: has_rarity
            rarity = entry.get("rarity", "")
            if rarity:
                kg.add_relation(Relation(item_id, "has_rarity", f"rarity:{rarity}"))

            # 关系: belongs_to_category
            cat = entry.get("main_category", "")
            if cat:
                kg.add_relation(Relation(item_id, "belongs_to_category", f"item_category:{cat}"))

            # 关系: obtained_from
            src = entry.get("source", "")
            if src:
                kg.add_relation(Relation(item_id, "obtained_from", f"source:{src}"))
        print(f"[KG] 构建 Item 实体: {item_count} 个")

    # ============================================================
    # B5-B6: Dungeon 实体 + DropSource 实体
    # ============================================================
    if dungeons_data:
        dungeons_list = dungeons_data.get("dungeons", []) if isinstance(dungeons_data, dict) else []
        dungeon_count = 0
        dropsource_count = 0
        for dungeon in dungeons_list:
            dname = dungeon.get("name", "")
            if not dname:
                continue
            dungeon_id = f"dungeon:{dname}"
            kg.add_entity(Entity(
                id=dungeon_id,
                type="Dungeon",
                properties={
                    "name": dname,
                    "description": dungeon.get("description", ""),
                    "stages_info": dungeon.get("stages_info", ""),
                    "total_stages": dungeon.get("total_stages", 0),
                    "completed_stages": dungeon.get("completed_stages", 0),
                }
            ))
            dungeon_count += 1

            # B6: 为每个掉落条目构建 DropSource 实体
            for drop in dungeon.get("drops", []):
                drop_item_name = drop.get("name", "")
                if not drop_item_name:
                    continue
                drop_id = f"dropsource:{dname}:{drop_item_name}"
                kg.add_entity(Entity(
                    id=drop_id,
                    type="DropSource",
                    properties={
                        "dungeon_name": dname,
                        "item_name": drop_item_name,
                        "quantity": drop.get("quantity", 0),
                        "rarity": drop.get("rarity", ""),
                        "icon": drop.get("icon", ""),
                    }
                ))
                dropsource_count += 1

                # 关系: Dungeon --drops--> DropSource
                kg.add_relation(Relation(dungeon_id, "drops", drop_id))

                # 关系: DropSource --is_item--> item:{item_name} (如果Item实体存在)
                item_ref_id = f"item:{drop_item_name}"
                if item_ref_id in kg.entities:
                    kg.add_relation(Relation(drop_id, "is_item", item_ref_id))

                # 关系: DropSource --has_rarity--> rarity:{rarity} (如果rarity实体存在)
                drop_rarity = drop.get("rarity", "")
                if drop_rarity:
                    drop_rarity_id = f"rarity:{drop_rarity}"
                    if drop_rarity_id in kg.entities:
                        kg.add_relation(Relation(drop_id, "has_rarity", drop_rarity_id))
        print(f"[KG] 构建 Dungeon 实体: {dungeon_count} 个")
        print(f"[KG] 构建 DropSource 实体: {dropsource_count} 个")

    # ============================================================
    # B7: Furniture 实体 (家具)
    # ============================================================
    if furnitures_data:
        furn_count = 0
        for entry in furnitures_data:
            name = entry.get("name", "")
            if not name:
                continue
            furn_id = f"furniture:{name}"
            kg.add_entity(Entity(
                id=furn_id,
                type="Furniture",
                properties={
                    "name": name,
                    "rarity": entry.get("rarity", ""),
                    "main_category": entry.get("main_category", ""),
                    "sub_category": entry.get("sub_category", ""),
                    "usage": entry.get("usage", ""),
                    "description": entry.get("description", ""),
                    "source": entry.get("source", ""),
                    "icon": entry.get("icon", ""),
                    "version": entry.get("version", ""),
                    "url": entry.get("url", ""),
                }
            ))
            furn_count += 1

            # 关系: has_rarity
            rarity = entry.get("rarity", "")
            if rarity:
                kg.add_relation(Relation(furn_id, "has_rarity", f"rarity:{rarity}"))

            # 关系: obtained_from
            src = entry.get("source", "")
            if src:
                kg.add_relation(Relation(furn_id, "obtained_from", f"source:{src}"))
        print(f"[KG] 构建 Furniture 实体: {furn_count} 个")

    # ============================================================
    # B8: Fruit 实体 (果实) - 含 attracts 关系
    # ============================================================
    if fruits_data:
        fruit_count = 0
        attracts_count = 0
        for entry in fruits_data:
            name = entry.get("name", "")
            if not name:
                continue
            fruit_id = f"fruit:{name}"
            kg.add_entity(Entity(
                id=fruit_id,
                type="Fruit",
                properties={
                    "name": name,
                    "rarity": entry.get("rarity", ""),
                    "main_category": entry.get("main_category", ""),
                    "sub_category": entry.get("sub_category", ""),
                    "usage": entry.get("usage", ""),
                    "description": entry.get("description", ""),
                    "source": entry.get("source", ""),
                    "icon": entry.get("icon", ""),
                    "version": entry.get("version", ""),
                    "url": entry.get("url", ""),
                }
            ))
            fruit_count += 1

            # 关系: has_rarity
            rarity = entry.get("rarity", "")
            if rarity:
                kg.add_relation(Relation(fruit_id, "has_rarity", f"rarity:{rarity}"))

            # 关系: obtained_from
            src = entry.get("source", "")
            if src:
                kg.add_relation(Relation(fruit_id, "obtained_from", f"source:{src}"))

            # 关系: attracts - 从果实名称推断精灵
            # 规则: 去掉"果实"后缀，在已有Pokemon实体中查找匹配
            inferred_pokemon_name = name.replace("果实", "")
            pokemon_id = f"pokemon:{inferred_pokemon_name}"
            if pokemon_id in kg.entities:
                kg.add_relation(Relation(fruit_id, "attracts", pokemon_id))
                attracts_count += 1
        print(f"[KG] 构建 Fruit 实体: {fruit_count} 个 (吸引关系: {attracts_count} 条)")

    # ============================================================
    # B9: 属性克制矩阵 (从 type_relations 加载，补充 super_effective_against / resists)
    # 保留原有硬编码 attribute_counters 的 counters/countered_by 关系不变
    # ============================================================
    if type_relations:
        super_eff_count = 0
        resists_count = 0
        for type_entry in type_relations:
            attr_name = type_entry.get("name_cn", "")
            if not attr_name:
                continue
            attr_id = f"attribute:{attr_name}"
            # 确保 Attribute 实体存在
            if attr_id not in kg.entities:
                kg.add_entity(Entity(id=attr_id, type="Attribute", properties={"name": attr_name}))

            # super_effective_against: attr 克制 target
            for target_name in type_entry.get("super_effective", []):
                target_id = f"attribute:{target_name}"
                if target_id not in kg.entities:
                    kg.add_entity(Entity(id=target_id, type="Attribute", properties={"name": target_name}))
                kg.add_relation(Relation(attr_id, "super_effective_against", target_id))
                super_eff_count += 1

            # resists: target 抵抗 attr (对应 not_very_effective)
            # 防御方(target) --resists--> 攻击方(attr)
            for target_name in type_entry.get("not_very_effective", []):
                target_id = f"attribute:{target_name}"
                if target_id not in kg.entities:
                    kg.add_entity(Entity(id=target_id, type="Attribute", properties={"name": target_name}))
                kg.add_relation(Relation(target_id, "resists", attr_id))
                resists_count += 1
        print(f"[KG] 构建属性克制矩阵: super_effective_against {super_eff_count} 条, resists {resists_count} 条")

    return kg


def load_and_build_kg(data_dir: Optional[Path] = None) -> KnowledgeGraph:
    """从文件加载全部数据并构建知识图谱

    加载数据文件: pokemon_all.json, items_all.json, dungeons_all.json,
                  fruits_all.json, furnitures_all.json, type_relations.json
    """
    if data_dir is None:
        data_dir = Path(__file__).parent.parent / "data"
    processed_dir = data_dir / "processed"

    # 加载精灵数据
    with open(processed_dir / "pokemon_all.json", "r", encoding="utf-8") as f:
        pokemon_data = json.load(f)

    # 加载道具数据
    items_data = None
    items_path = processed_dir / "items_all.json"
    if items_path.exists():
        with open(items_path, "r", encoding="utf-8") as f:
            items_data = json.load(f)
            print(f"[KG] 加载道具数据: {len(items_data)} 条")

    # 加载副本数据
    dungeons_data = None
    dungeons_path = processed_dir / "dungeons_all.json"
    if dungeons_path.exists():
        with open(dungeons_path, "r", encoding="utf-8") as f:
            dungeons_data = json.load(f)
            print(f"[KG] 加载副本数据: {len(dungeons_data.get('dungeons', []))} 个副本")

    # 加载果实数据
    fruits_data = None
    fruits_path = processed_dir / "fruits_all.json"
    if fruits_path.exists():
        with open(fruits_path, "r", encoding="utf-8") as f:
            fruits_data = json.load(f)
            print(f"[KG] 加载果实数据: {len(fruits_data)} 条")

    # 加载家具数据
    furnitures_data = None
    furnitures_path = processed_dir / "furnitures_all.json"
    if furnitures_path.exists():
        with open(furnitures_path, "r", encoding="utf-8") as f:
            furnitures_data = json.load(f)
            print(f"[KG] 加载家具数据: {len(furnitures_data)} 条")

    # 加载属性克制关系
    type_relations = None
    type_rel_path = processed_dir / "type_relations.json"
    if type_rel_path.exists():
        with open(type_rel_path, "r", encoding="utf-8") as f:
            type_relations = json.load(f)
            print(f"[KG] 加载属性克制关系: {len(type_relations)} 种属性")

    kg = build_knowledge_graph(
        pokemon_data, items_data, dungeons_data,
        fruits_data, furnitures_data, type_relations
    )
    print(f"[KG] 构建完成: {kg.stats()}")
    return kg
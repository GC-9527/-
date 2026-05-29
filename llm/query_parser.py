"""
LLM Wiki 查询意图解析器 - 将自然语言问题映射到结构化查询

这是 LLM Wiki 架构的核心组件:
  1. 分析用户问题的意图
  2. 从中提取查询参数(精灵名、属性名、技能名等)
  3. 执行对应的结构化查询
  4. 将查询结果格式化为 LLM 可理解的文本
"""
from typing import Dict, List, Any, Optional, Tuple
from llm.wiki_engine import LLMWiki

# 属性名关键词映射（用于模糊匹配）
ATTRIBUTE_KEYWORDS = {
    "光": ["光"], "冰": ["冰", "冰冻"], "地": ["地", "地面", "岩石"],
    "幻": ["幻", "幻象"], "幽": ["幽", "幽灵", "鬼"],
    "恶": ["恶", "邪恶", "暗黑", "黑暗"], "普通": ["普通", "一般"],
    "机械": ["机械", "机器"], "武": ["武", "格斗", "武术"],
    "毒": ["毒", "有毒"], "水": ["水"],
    "火": ["火", "火焰", "燃烧", "灼热"], "电": ["电", "雷电", "闪电"],
    "翼": ["翼", "飞行", "鸟"], "草": ["草", "植物"],
    "萌": ["萌", "可爱", "妖精"], "虫": ["虫", "昆虫"],
    "龙": ["龙"],
}

# 种族值中文名映射
STAT_NAME_MAP = {
    "生命": ["生命", "体力", "HP", "hp", "血量", "血"],
    "物攻": ["物攻", "物理攻击", "攻击"],
    "魔攻": ["魔攻", "魔法攻击", "特攻", "特殊攻击"],
    "物防": ["物防", "物理防御", "防御"],
    "魔防": ["魔防", "魔法防御", "特防", "特殊防御"],
    "速度": ["速度", "敏捷"],
}

# 阶段关键词
STAGE_KEYWORDS = {
    "Ⅰ阶": ["一阶", "1阶", "第一阶", "Ⅰ阶"],
    "Ⅱ阶": ["二阶", "2阶", "第二阶", "Ⅱ阶"],
    "Ⅲ阶": ["三阶", "3阶", "第三阶", "Ⅲ阶"],
    "最终形态": ["最终形态", "最终", "终极", "完全体"],
}


class QueryIntentParser:
    """查询意图解析器"""

    # ========== 精灵相关意图 ==========
    POKEMON_DETAIL = "pokemon_detail"          # 精灵详情
    ATTRIBUTE_LIST = "attribute_list"          # 某属性的精灵列表
    SKILL_QUERY = "skill_query"               # 技能查询
    STAT_RANKING = "stat_ranking"             # 种族值排名
    STAT_FILTER = "stat_filter"               # 种族值筛选
    TRAIT_QUERY = "trait_query"               # 特性查询
    STAGE_QUERY = "stage_query"               # 阶段查询
    
    # ========== 新数据类型意图 ==========
    DUNGEON_DETAIL = "dungeon_detail"         # 副本详情
    DUNGEON_DROP_QUERY = "dungeon_drop_query" # 副本掉落查询
    FURNITURE_DETAIL = "furniture_detail"     # 家具详情
    FURNITURE_RARITY_QUERY = "furniture_rarity_query"  # 家具稀有度查询
    FURNITURE_TYPE_QUERY = "furniture_type_query"      # 家具类型查询
    FRUIT_DETAIL = "fruit_detail"             # 精灵果实详情
    FRUIT_RARITY_QUERY = "fruit_rarity_query"  # 精灵果实稀有度查询
    FRUIT_TYPE_QUERY = "fruit_type_query"      # 精灵果实类型查询
    CLOTHING_DETAIL = "clothing_detail"       # 服装详情
    CLOTHING_RARITY_QUERY = "clothing_rarity_query"  # 服装稀有度查询
    CLOTHING_POSITION_QUERY = "clothing_position_query"  # 服装部位查询
    ITEM_DETAIL = "item_detail"               # 道具详情
    ITEM_RARITY_QUERY = "item_rarity_query"   # 道具稀有度查询
    ITEM_CATEGORY_QUERY = "item_category_query"  # 道具分类查询

    # ========== 知识图谱全覆盖新增意图 ==========
    TYPE_ADVANTAGE_QUERY = "type_advantage_query"     # 属性克制查询（X克制什么）
    TYPE_WEAKNESS_QUERY = "type_weakness_query"       # 属性弱点查询（X被什么克制）
    FRUIT_ATTRACT_QUERY = "fruit_attract_query"       # 果实吸引精灵查询
    ITEM_SOURCE_QUERY = "item_source_query"           # 道具来源查询
    FURNITURE_SOURCE_QUERY = "furniture_source_query" # 家具来源查询
    FRUIT_SOURCE_QUERY = "fruit_source_query"         # 果实来源查询
    
    # ========== 通用意图 ==========
    COMPOSITE_QUERY = "composite_query"       # 复合查询
    GLOBAL_STATS = "global_stats"             # 全局统计
    FUZZY_SEARCH = "fuzzy_search"             # 模糊搜索

    # ========== 策略模块意图 ==========
    TEAM_BUILD_QUERY = "team_build_query"      # 队伍构建
    PVP_META_QUERY = "pvp_meta_query"         # PvP Meta分析
    BATTLE_SIM_QUERY = "battle_sim_query"     # 对战模拟

    def __init__(self, wiki: LLMWiki):
        self.wiki = wiki

        # 策略模块延迟加载
        self._team_builder = None
        self._pvp_meta = None
        self._battle_engine = None

    def parse_and_execute(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """解析用户查询并执行对应的结构化查询

        Returns:
            (intent_type, query_results) - intent_type 用于选择 LLM prompt, query_results 是结构化数据
        """
        print(f"[意图解析器] 解析查询: {query}")
        results = {}
        intent = None

        # ========== 1. 检查是否有精灵名称匹配 ==========
        matched_pokemon = self._match_pokemon(query)
        if matched_pokemon:
            print(f"[意图解析器] 模式匹配: 精灵详情 -> {matched_pokemon}")
            intent = self.POKEMON_DETAIL
            for name in matched_pokemon:
                poke = self.wiki.get_pokemon(name)
                if poke:
                    results[f"pokemon_{name}"] = poke

        # ========== 2. 检查是否有副本名称匹配 ==========
        matched_dungeon = self._match_dungeon(query)
        if matched_dungeon:
            print(f"[意图解析器] 模式匹配: 副本详情 -> {matched_dungeon}")
            if not intent:
                intent = self.DUNGEON_DETAIL
            for name in matched_dungeon:
                dungeon = self.wiki.get_dungeon(name)
                if dungeon:
                    results[f"dungeon_{name}"] = dungeon

        # ========== 3. 检查是否有家具名称匹配 ==========
        matched_furniture = self._match_furniture(query)
        if matched_furniture:
            print(f"[意图解析器] 模式匹配: 家具详情 -> {matched_furniture}")
            if not intent:
                intent = self.FURNITURE_DETAIL
            for name in matched_furniture:
                furniture = self.wiki.get_furniture(name)
                if furniture:
                    results[f"furniture_{name}"] = furniture

        # ========== 4. 检查是否有精灵果实名称匹配 ==========
        matched_fruit = self._match_fruit(query)
        if matched_fruit:
            print(f"[意图解析器] 模式匹配: 精灵果实详情 -> {matched_fruit}")
            if not intent:
                intent = self.FRUIT_DETAIL
            for name in matched_fruit:
                fruit = self.wiki.get_fruit(name)
                if fruit:
                    results[f"fruit_{name}"] = fruit

        # ========== 5. 检查是否有服装名称匹配 ==========
        matched_clothing = self._match_clothing(query)
        if matched_clothing:
            print(f"[意图解析器] 模式匹配: 服装详情 -> {matched_clothing}")
            if not intent:
                intent = self.CLOTHING_DETAIL
            for name in matched_clothing:
                clothing = self.wiki.get_clothing(name)
                if clothing:
                    results[f"clothing_{name}"] = clothing

        # ========== 6. 检查是否有道具名称匹配 ==========
        matched_item = self._match_item(query)
        if matched_item:
            print(f"[意图解析器] 模式匹配: 道具详情 -> {matched_item}")
            if not intent:
                intent = self.ITEM_DETAIL
            for name in matched_item:
                item = self.wiki.get_item(name)
                if item:
                    results[f"item_{name}"] = item

        # ========== 7. 检查是否有副本掉落查询 ==========
        if any(kw in query for kw in ["掉落", "什么副本", "哪个副本", "哪里掉", "哪里出"]):
            # 检查是否提到了某个掉落物品
            for drop_item in self.wiki.drop_item_index.keys():
                if drop_item in query:
                    print(f"[意图解析器] 模式匹配: 副本掉落查询 -> {drop_item}")
                    dungeons = self.wiki.get_dungeons_with_drop(drop_item)
                    results["drop_query"] = {
                        "item": drop_item,
                        "dungeons": dungeons,
                    }
                    if not intent:
                        intent = self.DUNGEON_DROP_QUERY
                    break

        # ========== 8. 检查是否有属性查询（精灵） ==========
        matched_attr = self._match_attribute(query)
        if matched_attr:
            print(f"[意图解析器] 模式匹配: 属性查询 -> {matched_attr}")
            for attr in matched_attr:
                pokes = self.wiki.get_by_attribute(attr)
                results[f"attribute_{attr}"] = {
                    "attribute": attr,
                    "count": len(pokes),
                    "pokemon_names": [p["name"] for p in pokes],
                }
            if not intent:
                intent = self.ATTRIBUTE_LIST

        # ========== 9. 检查是否有家具类型/稀有度查询 ==========
        if any(kw in query for kw in ["家具", "家具类型", "稀有家具", "史诗家具", "紫家具"]):
            for rarity in self.wiki.furniture_rarity_index.keys():
                if rarity in query:
                    print(f"[意图解析器] 模式匹配: 家具稀有度查询 -> {rarity}")
                    furnitures = self.wiki.get_furnitures_by_rarity(rarity)
                    results[f"furniture_rarity_{rarity}"] = {
                        "rarity": rarity,
                        "count": len(furnitures),
                        "furniture_names": [f["name"] for f in furnitures],
                    }
                    if not intent:
                        intent = self.FURNITURE_RARITY_QUERY
                    break
            for ftype in self.wiki.furniture_type_index.keys():
                if ftype in query:
                    print(f"[意图解析器] 模式匹配: 家具类型查询 -> {ftype}")
                    furnitures = self.wiki.get_furnitures_by_type(ftype)
                    results[f"furniture_type_{ftype}"] = {
                        "type": ftype,
                        "count": len(furnitures),
                        "furniture_names": [f["name"] for f in furnitures],
                    }
                    if not intent:
                        intent = self.FURNITURE_TYPE_QUERY
                    break

        # ========== 10. 检查是否有精灵果实类型/稀有度查询 ==========
        if any(kw in query for kw in ["精灵果实", "果实类型", "稀有果实", "史诗果实"]):
            for rarity in self.wiki.fruit_rarity_index.keys():
                if rarity in query:
                    print(f"[意图解析器] 模式匹配: 精灵果实稀有度查询 -> {rarity}")
                    fruits = self.wiki.get_fruits_by_rarity(rarity)
                    results[f"fruit_rarity_{rarity}"] = {
                        "rarity": rarity,
                        "count": len(fruits),
                        "fruit_names": [f["name"] for f in fruits],
                    }
                    if not intent:
                        intent = self.FRUIT_RARITY_QUERY
                    break
            for ftype in self.wiki.fruit_type_index.keys():
                if ftype in query:
                    print(f"[意图解析器] 模式匹配: 精灵果实类型查询 -> {ftype}")
                    fruits = self.wiki.get_fruits_by_type(ftype)
                    results[f"fruit_type_{ftype}"] = {
                        "type": ftype,
                        "count": len(fruits),
                        "fruit_names": [f["name"] for f in fruits],
                    }
                    if not intent:
                        intent = self.FRUIT_TYPE_QUERY
                    break

        # ========== 11. 检查是否有服装部位/稀有度查询 ==========
        if any(kw in query for kw in ["服装", "服装部位", "稀有服装", "头部", "身体", "手部", "脚部"]):
            for rarity in self.wiki.clothing_rarity_index.keys():
                if rarity in query:
                    print(f"[意图解析器] 模式匹配: 服装稀有度查询 -> {rarity}")
                    clothings = self.wiki.get_clothings_by_rarity(rarity)
                    results[f"clothing_rarity_{rarity}"] = {
                        "rarity": rarity,
                        "count": len(clothings),
                        "clothing_names": [c["name"] for c in clothings],
                    }
                    if not intent:
                        intent = self.CLOTHING_RARITY_QUERY
                    break
            for position in self.wiki.clothing_position_index.keys():
                if position in query:
                    print(f"[意图解析器] 模式匹配: 服装部位查询 -> {position}")
                    clothings = self.wiki.get_clothings_by_position(position)
                    results[f"clothing_position_{position}"] = {
                        "position": position,
                        "count": len(clothings),
                        "clothing_names": [c["name"] for c in clothings],
                    }
                    if not intent:
                        intent = self.CLOTHING_POSITION_QUERY
                    break

        # ========== 12. 检查是否有道具分类/稀有度查询 ==========
        if any(kw in query for kw in ["道具", "道具分类", "稀有道具", "史诗道具"]):
            for rarity in self.wiki.item_rarity_index.keys():
                if rarity in query:
                    print(f"[意图解析器] 模式匹配: 道具稀有度查询 -> {rarity}")
                    items = self.wiki.get_items_by_rarity(rarity)
                    results[f"item_rarity_{rarity}"] = {
                        "rarity": rarity,
                        "count": len(items),
                        "item_names": [i["name"] for i in items],
                    }
                    if not intent:
                        intent = self.ITEM_RARITY_QUERY
                    break
            for category in self.wiki.item_category_index.keys():
                if category in query:
                    print(f"[意图解析器] 模式匹配: 道具分类查询 -> {category}")
                    items = self.wiki.get_items_by_category(category)
                    results[f"item_category_{category}"] = {
                        "category": category,
                        "count": len(items),
                        "item_names": [i["name"] for i in items],
                    }
                    if not intent:
                        intent = self.ITEM_CATEGORY_QUERY
                    break

        # ========== 13. 检查是否有技能查询（精灵） ==========
        if any(kw in query for kw in ["技能", "会", "谁有", "谁能", "哪个精灵会"]):
            for skill_name in self.wiki.skill_index.keys():
                if skill_name in query:
                    print(f"[意图解析器] 模式匹配: 技能查询 -> {skill_name}")
                    pokes = self.wiki.get_by_skill(skill_name)
                    results[f"skill_{skill_name}"] = {
                        "skill_name": skill_name,
                        "learned_by": [p["name"] for p in pokes],
                    }
                    if not intent:
                        intent = self.SKILL_QUERY
                    break

        # ========== 14. 检查种族值排名查询 ==========
        if any(kw in query for kw in ["最高", "最强", "排名", "前", "top", "Top", "TOP"]):
            matched_stat = self._match_stat_name(query)
            if matched_stat:
                print(f"[意图解析器] 模式匹配: 种族值排名 -> {matched_stat}")
                n = self._extract_number(query, default=5)
                top = self.wiki.get_top_n_by_stat(matched_stat, n)
                results["stat_ranking"] = {
                    "stat_name": matched_stat,
                    "top_n": n,
                    "ranking": [(val, poke["name"]) for val, poke in top],
                }
                if not intent:
                    intent = self.STAT_RANKING

        # ========== 15. 检查种族值筛选查询 ==========
        if any(kw in query for kw in ["大于", "小于", "超过", "低于", ">=", ">", "<", "至少"]):
            matched_stat = self._match_stat_name(query)
            if matched_stat and intent != self.STAT_RANKING:
                print(f"[意图解析器] 模式匹配: 种族值筛选 -> {matched_stat}")
                threshold = self._extract_number(query, default=100)
                if any(kw in query for kw in ["大于", "超过", ">", "至少"]):
                    pokes = self.wiki.get_pokemon_with_high_stat(matched_stat, threshold)
                else:
                    pokes = self.wiki.get_pokemon_by_stat_range(matched_stat, 0, threshold)
                results["stat_filter"] = {
                    "stat_name": matched_stat,
                    "threshold": threshold,
                    "count": len(pokes),
                    "pokemon_names": [p["name"] for p in pokes],
                }
                if not intent:
                    intent = self.STAT_FILTER

        # ========== 16. 特性查询 ==========
        if any(kw in query for kw in ["特性", "特质", "被动"]):
            for trait_name in self.wiki.trait_index.keys():
                if trait_name in query:
                    print(f"[意图解析器] 模式匹配: 特性查询 -> {trait_name}")
                    pokes = self.wiki.get_by_trait(trait_name)
                    results[f"trait_{trait_name}"] = {
                        "trait": trait_name,
                        "count": len(pokes),
                        "pokemon_names": [p["name"] for p in pokes],
                    }
                    if not intent:
                        intent = self.TRAIT_QUERY
                    break

        # ========== 17. 阶段查询 ==========
        if any(kw in query for kw in ["阶段", "进化阶段", "等级", "形态"]):
            matched_stage = self._match_stage(query)
            if matched_stage:
                print(f"[意图解析器] 模式匹配: 阶段查询 -> {matched_stage}")
                pokes = self.wiki.get_by_stage(matched_stage)
                results[f"stage_{matched_stage}"] = {
                    "stage": matched_stage,
                    "count": len(pokes),
                    "pokemon_names": [p["name"] for p in pokes],
                }
                if not intent:
                    intent = self.STAGE_QUERY

        # ========== 17.5 属性克制查询 ==========
        if any(kw in query for kw in ["克制什么", "克制哪些", "克什么", "克制什么属性", "打什么好打", "克制的属性"]):
            matched_attr = self._match_attribute(query)
            if matched_attr:
                # 使用硬编码属性克制表（与KG中的attribute_counters一致）
                attribute_counters = {
                    "普通": [], "草": ["水", "地"], "火": ["草", "冰", "虫", "机械"],
                    "水": ["火", "地"], "电": ["水", "翼"], "冰": ["草", "地", "翼", "龙"],
                    "地": ["火", "电", "毒", "机械"], "幻": ["恶", "幽"], "恶": ["幻", "幽"],
                    "幽": ["幻", "恶"], "龙": ["龙"], "武": ["普通", "冰", "机械"],
                    "虫": ["草", "幻", "恶"], "萌": ["武"], "翼": ["草", "虫", "武"],
                    "毒": ["草", "萌"], "机械": ["冰", "萌"], "光": ["恶", "幽", "毒"],
                }
                for attr in matched_attr:
                    counters = attribute_counters.get(attr, [])
                    results[f"type_advantage_{attr}"] = {"attribute": attr, "counters": counters}
                intent = self.TYPE_ADVANTAGE_QUERY

        # ========== 17.6 属性弱点查询 ==========
        if any(kw in query for kw in ["被什么克制", "怕什么", "弱点", "怕什么属性", "打什么不好打"]):
            matched_attr = self._match_attribute(query)
            if matched_attr:
                attribute_counters = {
                    "普通": [], "草": ["水", "地"], "火": ["草", "冰", "虫", "机械"],
                    "水": ["火", "地"], "电": ["水", "翼"], "冰": ["草", "地", "翼", "龙"],
                    "地": ["火", "电", "毒", "机械"], "幻": ["恶", "幽"], "恶": ["幻", "幽"],
                    "幽": ["幻", "恶"], "龙": ["龙"], "武": ["普通", "冰", "机械"],
                    "虫": ["草", "幻", "恶"], "萌": ["武"], "翼": ["草", "虫", "武"],
                    "毒": ["草", "萌"], "机械": ["冰", "萌"], "光": ["恶", "幽", "毒"],
                }
                # 反向查找：哪些属性克制我
                countered_by = []
                for atk_attr, targets in attribute_counters.items():
                    for attr in matched_attr:
                        if attr in targets:
                            countered_by.append(atk_attr)
                for attr in matched_attr:
                    results[f"type_weakness_{attr}"] = {"attribute": attr, "countered_by": list(set(countered_by))}
                intent = self.TYPE_WEAKNESS_QUERY

        # ========== 17.7 果实吸引精灵查询 ==========
        if any(kw in query for kw in ["吸引", "吸引什么", "吸引哪个", "什么果实吸引", "哪个果实吸引"]):
            # 模式1: "喵喵果实吸引什么精灵" -> 从果实名推断精灵
            for fruit_name in self.wiki.fruit_index.keys():
                if fruit_name in query:
                    # 去掉"果实"后缀，查找匹配的精灵
                    inferred_pokemon = fruit_name.replace("果实", "")
                    if inferred_pokemon in self.wiki.pokemon_index:
                        results[f"fruit_attract_{fruit_name}"] = {
                            "fruit": fruit_name,
                            "attracts": [inferred_pokemon],
                            "pokemon_detail": self.wiki.get_pokemon(inferred_pokemon),
                        }
                        intent = self.FRUIT_ATTRACT_QUERY
                        break

            # 模式2: "什么果实吸引迪莫" -> 从精灵名反查果实
            matched_pokemon = self._match_pokemon(query)
            if matched_pokemon:
                for pname in matched_pokemon:
                    attracting_fruits = []
                    for fruit_name in self.wiki.fruit_index.keys():
                        inferred = fruit_name.replace("果实", "")
                        if inferred == pname:
                            attracting_fruits.append(fruit_name)
                    if attracting_fruits:
                        results[f"pokemon_attracted_{pname}"] = {
                            "pokemon": pname,
                            "attracting_fruits": attracting_fruits,
                        }
                        intent = self.FRUIT_ATTRACT_QUERY

        # ========== 17.8 道具来源查询 ==========
        if any(kw in query for kw in ["道具来源", "从哪里获得"]) or ("获得" in query and "道具" in query):
            matched_item = self._match_item(query)
            if matched_item:
                for name in matched_item:
                    item = self.wiki.item_index.get(name)
                    if item:
                        results[f"item_source_{name}"] = {"name": name, "source": item.get("source", "未知")}
                if not intent:
                    intent = self.ITEM_SOURCE_QUERY

        # ========== 17.9 家具来源查询 ==========
        if any(kw in query for kw in ["家具来源"]) or ("获得" in query and "家具" in query):
            matched_furniture = self._match_furniture(query)
            if matched_furniture:
                for name in matched_furniture:
                    furniture = self.wiki.furniture_index.get(name)
                    if furniture:
                        results[f"furniture_source_{name}"] = {"name": name, "source": furniture.get("source", "未知")}
                if not intent:
                    intent = self.FURNITURE_SOURCE_QUERY

        # ========== 17.10 果实来源查询 ==========
        if any(kw in query for kw in ["果实来源"]) or ("获得" in query and "果实" in query):
            matched_fruit = self._match_fruit(query)
            if matched_fruit:
                for name in matched_fruit:
                    fruit = self.wiki.fruit_index.get(name)
                    if fruit:
                        results[f"fruit_source_{name}"] = {"name": name, "source": fruit.get("source", "未知")}
                if not intent:
                    intent = self.FRUIT_SOURCE_QUERY

        # ========== 18. 全局统计 ==========
        if any(kw in query for kw in ["统计", "概况", "总数", "多少种", "所有属性", "多少个", "一共有"]):
            print(f"[意图解析器] 模式匹配: 全局统计")
            results["global_stats"] = self.wiki.get_full_statistics()
            if not intent:
                intent = self.GLOBAL_STATS

        # ========== 19. 模糊搜索 ==========
        if any(kw in query for kw in ["搜索", "查找", "找", "有没有"]):
            if not intent:
                pokemon_term = self._extract_pokemon_term(query)
                if pokemon_term:
                    print(f"[意图解析器] 模式匹配: 模糊搜索 -> {pokemon_term}")
                    matches = self.wiki.fuzzy_search_pokemon(pokemon_term)
                    if matches:
                        results["fuzzy_search"] = {
                            "query": pokemon_term,
                            "matches": matches,
                        }
                        intent = self.FUZZY_SEARCH

        # ========== 20. 队伍构建查询 ==========
        if any(kw in query for kw in ["组队", "配队", "队伍", "帮我组", "帮我配", "阵容", "组建"]):
            # 模式1: "帮我组一个火系队伍"
            for attr_name in self.wiki.attribute_index.keys():
                if attr_name in query:
                    print(f"[意图解析器] 模式匹配: 队伍构建(属性) -> {attr_name}")
                    tb = self._get_team_builder()
                    result = tb.build_by_attribute(attr_name, team_size=5)
                    results = {"team_build": result}
                    intent = self.TEAM_BUILD_QUERY
                    break

            # 模式2: "以迪莫为核心组队"
            matched_pokemon = self._match_pokemon(query)
            if matched_pokemon:
                print(f"[意图解析器] 模式匹配: 队伍构建(精灵) -> {matched_pokemon[0]}")
                tb = self._get_team_builder()
                result = tb.build_by_pokemon(matched_pokemon[0], team_size=5)
                results = {"team_build": result}
                intent = self.TEAM_BUILD_QUERY

            # 模式3: "分析队伍(迪莫,火花,水蓝蓝)"
            if "分析队伍" in query or "队伍分析" in query:
                matched_pokemon = self._match_pokemon(query)
                if len(matched_pokemon) >= 2:
                    print(f"[意图解析器] 模式匹配: 队伍分析 -> {matched_pokemon[:6]}")
                    tb = self._get_team_builder()
                    result = tb.analyze_type_coverage(matched_pokemon[:6])
                    results = {"team_analysis": result}
                    intent = self.TEAM_BUILD_QUERY

        # ========== 21. PvP Meta 查询 ==========
        if any(kw in query for kw in ["meta", "环境", "tier", "分级", "梯度", "排名榜", "最强精灵", "top"]) or ("pvp" in query.lower()):
            meta = self._get_pvp_meta()

            # "环境总览" 或 "meta环境"
            if any(kw in query for kw in ["总览", "概况", "环境"]):
                print(f"[意图解析器] 模式匹配: PvP Meta -> 环境总览")
                results = {"meta_overview": meta.get_meta_overview()}
                intent = self.PVP_META_QUERY

            # "tier分级" 或 "梯度排行"
            elif any(kw in query for kw in ["tier", "分级", "梯度", "排行", "排名"]):
                print(f"[意图解析器] 模式匹配: PvP Meta -> Tier分级")
                results = {"tier_list": meta.get_tier_list()}
                intent = self.PVP_META_QUERY

            # "最强精灵" 或 "top"
            elif any(kw in query for kw in ["最强", "top", "最厉害"]):
                print(f"[意图解析器] 模式匹配: PvP Meta -> Top精灵")
                tier_list = meta.get_tier_list()
                results = {"tier_list": tier_list, "top_highlight": "S"}
                intent = self.PVP_META_QUERY

            # "属性分布"
            elif any(kw in query for kw in ["分布", "数量"]):
                print(f"[意图解析器] 模式匹配: PvP Meta -> 属性分布")
                results = {"type_distribution": meta.get_type_distribution()}
                intent = self.PVP_META_QUERY

        # ========== 22. 对战模拟查询 ==========
        if any(kw in query for kw in ["对战", "单挑", "vs", "谁强", "谁厉害", "打不过", "伤害计算", "克制", "counter"]) or ("pk" in query.lower()):
            be = self._get_battle_engine()

            # 找查询中的两个精灵名
            matched = self._match_pokemon(query)
            if len(matched) >= 2:
                # "迪莫和火花谁厉害" / "迪莫 vs 火花"
                print(f"[意图解析器] 模式匹配: 对战对比 -> {matched[0]} vs {matched[1]}")
                result = be.compare_pokemon(matched[0], matched[1])
                results = {"battle_compare": result}
                intent = self.BATTLE_SIM_QUERY
            elif len(matched) == 1:
                # 可能是 "谁能克制迪莫"
                if any(kw in query for kw in ["克制", "counter", "针对"]):
                    print(f"[意图解析器] 模式匹配: 对战Counter -> {matched[0]}")
                    counters = be.get_best_counter(matched[0], 5)
                    results = {"battle_counter": {
                        "target": matched[0],
                        "counters": counters,
                    }}
                    intent = self.BATTLE_SIM_QUERY

        # 如果没有任何意图匹配，返回帮助信息
        if not results:
            print(f"[意图解析器] 未匹配任何模式，返回帮助信息")
            results["help"] = {
                "message": "请告诉我你想查询什么，例如：\n"
                           "- 迪莫（精灵详情）\n"
                           "- 皇家双巫团（副本详情）\n"
                           "- 毛垫床（家具详情）\n"
                           "- 魔力果（精灵果实详情）\n"
                           "- 火属性有哪些精灵\n"
                           "- 哪些精灵会猛烈撞击\n"
                           "- 生命最高的5个精灵\n"
                           "- 氧气循环特性的精灵\n"
                           "- 什么副本掉魔力果？\n"
                           "- 有什么稀有家具？\n"
                           "- 火属性克制什么\n"
                           "- 水系怕什么属性\n"
                           "- 喵喵果实吸引什么精灵\n"
                           "- 什么果实吸引迪莫\n"
                           "- 帮我组火系队伍\n"
                           "- 分析队伍(迪莫, 火花, 水蓝蓝)\n"
                           "- meta环境总览\n"
                           "- tier梯度排行\n"
                           "- 迪莫和火花谁厉害\n"
                           "- 谁能克制迪莫\n"
            }
            intent = "help"
        
        print(f"[意图解析器] 最终意图: {intent}, 结果项数: {len(results)}")
        return intent, results

    # ========== 辅助方法 - 匹配各种名称 ==========

    def _match_pokemon(self, query: str) -> List[str]:
        """从查询中匹配精灵名称"""
        matched = []
        for name in self.wiki.pokemon_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_dungeon(self, query: str) -> List[str]:
        """从查询中匹配副本名称"""
        matched = []
        for name in self.wiki.dungeon_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_furniture(self, query: str) -> List[str]:
        """从查询中匹配家具名称"""
        matched = []
        for name in self.wiki.furniture_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_fruit(self, query: str) -> List[str]:
        """从查询中匹配精灵果实名称"""
        matched = []
        for name in self.wiki.fruit_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_clothing(self, query: str) -> List[str]:
        """从查询中匹配服装名称"""
        matched = []
        for name in self.wiki.clothing_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_item(self, query: str) -> List[str]:
        """从查询中匹配道具名称"""
        matched = []
        for name in self.wiki.item_index.keys():
            if name in query:
                matched.append(name)
        return matched

    def _match_attribute(self, query: str) -> List[str]:
        """从查询中匹配属性名称"""
        matched = []
        for attr, keywords in ATTRIBUTE_KEYWORDS.items():
            for kw in keywords:
                if kw in query:
                    matched.append(attr)
                    break
        return list(set(matched))

    def _match_stat_name(self, query: str) -> Optional[str]:
        """从查询中匹配种族值名称"""
        for stat_name, keywords in STAT_NAME_MAP.items():
            for kw in keywords:
                if kw in query:
                    return stat_name
        return None

    def _match_stage(self, query: str) -> Optional[str]:
        """从查询中匹配进化阶段"""
        for stage, keywords in STAGE_KEYWORDS.items():
            for kw in keywords:
                if kw in query:
                    return stage
        return None

    def _extract_number(self, query: str, default: int = 5) -> int:
        """从查询中提取数字"""
        digits = ""
        found_digit = False
        for ch in query:
            if ch.isdigit():
                digits += ch
                found_digit = True
            elif found_digit:
                break
        if digits:
            return int(digits)
        return default

    def _extract_pokemon_term(self, query: str) -> Optional[str]:
        """从查询中提取可能的精灵名称碎片"""
        ignore_words = {"哪个", "谁", "什么", "有哪些", "有没有", "搜索", "查找", "找", "会", "精灵", "属性", "技能"}
        for word in ignore_words:
            query = query.replace(word, "")
        query = query.strip()
        if len(query) >= 2:
            return query
        return None

    # ========== 策略模块延迟加载 ==========

    def _get_team_builder(self):
        """延迟加载队伍构建器"""
        if self._team_builder is None:
            from strategy.team_builder import TeamBuilder
            self._team_builder = TeamBuilder()
        return self._team_builder

    def _get_pvp_meta(self):
        """延迟加载PvP Meta分析器"""
        if self._pvp_meta is None:
            from strategy.pvp_meta import PvPMeta
            self._pvp_meta = PvPMeta()
        return self._pvp_meta

    def _get_battle_engine(self):
        """延迟加载对战引擎"""
        if self._battle_engine is None:
            from strategy.battle_engine import BattleEngine
            self._battle_engine = BattleEngine()
        return self._battle_engine

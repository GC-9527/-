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
    
    # ========== 通用意图 ==========
    COMPOSITE_QUERY = "composite_query"       # 复合查询
    GLOBAL_STATS = "global_stats"             # 全局统计
    FUZZY_SEARCH = "fuzzy_search"             # 模糊搜索

    def __init__(self, wiki: LLMWiki):
        self.wiki = wiki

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

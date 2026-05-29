"""
LLM Wiki 聊天引擎 - 整合结构化查询 + LLM 回答生成

架构:
  用户问题 -> QueryIntentParser(意图+参数提取) -> LLMWiki(结构化查询)
  -> ContextAssembler(格式化上下文) -> LLM(生成回答) -> 用户

这是纯 LLM Wiki 架构, 不依赖向量检索/RAG.
"""
import json
from typing import Dict, List, Any, Optional

try:
    from dashscope import Generation
except ImportError:
    Generation = None

from config.settings import DASHSCOPE_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from llm.wiki_engine import LLMWiki
from llm.query_parser import QueryIntentParser


class LLMWikiChatEngine:
    """LLM Wiki 聊天引擎 - 结构化数据 + LLM 回答"""

    def __init__(self, wiki: LLMWiki):
        self.wiki = wiki
        self.parser = QueryIntentParser(wiki)

        self.system_prompt = """你是洛克王国:世界的专业游戏顾问。
你拥有一个完整的结构化游戏数据库，包含精灵、道具、副本、家具、精灵果实、服装等所有信息。

你的回答必须:
1. 基于实际数据，不编造信息
2. 准确、简洁、用中文
3. 如果数据中没有相关信息，明确告知用户
4. 涉及列表时，列出关键信息
5. 涉及数值比较时，给出具体数值

你可以回答以下类型的问题:
- 精灵详情: 某个精灵的属性、种族值、技能、特性等
- 属性查询: 某属性有哪些精灵，属性之间的克制关系
- 技能查询: 哪些精灵会某个技能
- 数值比较: 某项种族值最高/最低的精灵
- 特性查询: 拥有某个特性的精灵
- 副本详情: 某个副本的描述、关卡、掉落物品
- 副本掉落: 哪些副本掉落某个物品
- 家具详情/查询: 家具的稀有度、类型、获取方式
- 精灵果实详情/查询: 果实的稀有度、类型、获取方式
- 服装详情/查询: 服装的稀有度、着装部位、获取方式
- 道具详情/查询: 道具的稀有度、分类、获取方式
- 属性克制: 某属性克制哪些属性，被哪些属性克制
- 果实吸引: 什么果实吸引某精灵，某果实吸引什么精灵
- 获取方式: 道具/家具/果实的获取来源
- 队伍构建: 根据属性或精灵组建队伍，分析队伍覆盖度
- Meta分析: 查看环境总览、Tier分级、属性分布
- 对战模拟: 对比两只精灵，计算伤害，找Counter精灵
"""

    def _call_llm(self, messages: List[Dict]) -> str:
        """调用 DashScope LLM"""
        print("[LLM Wiki] 正在调用 LLM...")
        print(f"[LLM Wiki] 模型: {LLM_MODEL}")
        print(f"[LLM Wiki] API Key 配置: {'已配置' if DASHSCOPE_API_KEY else '未配置'}")
        
        if Generation is None:
            print("[LLM Wiki] LLM 不可用: dashscope 未安装")
            return "[LLM 不可用] dashscope 未安装"

        try:
            print(f"[LLM Wiki] 发送消息数: {len(messages)}")
            response = Generation.call(
                model=LLM_MODEL,
                messages=messages,
                temperature=LLM_TEMPERATURE,
                max_tokens=LLM_MAX_TOKENS,
                api_key=DASHSCOPE_API_KEY,
            )

            print(f"[LLM Wiki] 响应状态: {response.status_code}")
            
            if response.status_code == 200:
                if hasattr(response, 'output') and response.output is not None:
                    if hasattr(response.output, 'text') and response.output.text:
                        answer = response.output.text
                        print(f"[LLM Wiki] LLM 返回成功，长度: {len(answer)}")
                        return answer
                print(f"[LLM Wiki] LLM 返回格式异常")
                return f"[LLM 返回格式异常] {str(response)}"
            else:
                msg = response.message if hasattr(response, 'message') else "未知错误"
                print(f"[LLM Wiki] LLM 错误: {msg}")
                return f"[LLM 错误] {msg}"
        except Exception as e:
            print(f"[LLM Wiki] LLM 调用异常: {str(e)}")
            import traceback
            print(f"[LLM Wiki] 堆栈跟踪: {traceback.format_exc()}")
            return f"[LLM 调用异常] {str(e)}"

    def answer(self, user_query: str) -> str:
        """处理用户查询并返回 LLM 生成的回答"""
        print("\n" + "=" * 60)
        print(f"[LLM Wiki 引擎] 开始处理查询")
        print(f"[LLM Wiki 引擎] 用户输入: {user_query}")
        print("=" * 60)

        # 步骤1: 解析意图并执行结构化查询
        print("\n[LLM Wiki 引擎] 步骤1: 解析意图并执行查询")
        intent, results = self.parser.parse_and_execute(user_query)
        print(f"[LLM Wiki 引擎] 识别意图: {intent}")
        print(f"[LLM Wiki 引擎] 查询结果项数: {len(results)} 个项")

        # 步骤2: 如果是帮助信息，直接返回
        if intent == "help" and "help" in results:
            print("[LLM Wiki 引擎] 直接返回帮助信息")
            print("=" * 60)
            return results["help"]["message"]

        # 步骤3: 将结构化查询结果格式化为 LLM 上下文
        print("\n[LLM Wiki 引擎] 步骤2: 格式化查询结果为上下文")
        context = self._format_context(intent, results)
        print(f"[LLM Wiki 引擎] 上下文长度: {len(context)} 字符")

        # 步骤4: 让 LLM 基于上下文生成自然语言回答
        print("\n[LLM Wiki 引擎] 步骤3: 调用 LLM 生成回答")
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"用户问题: {user_query}\n\n查询结果:\n{context}\n\n请根据以上查询结果回答用户问题。"}
        ]

        answer = self._call_llm(messages)
        print("\n" + "=" * 60)
        print("[LLM Wiki 引擎] 查询处理完成")
        print("=" * 60)
        return answer

    def direct_query(self, user_query: str) -> str:
        """直接查询模式 - 不需要 LLM, 直接返回结构化数据"""
        intent, results = self.parser.parse_and_execute(user_query)
        return self._format_context(intent, results)

    def _format_context(self, intent: str, results: Dict) -> str:
        """将结构化查询结果格式化为 LLM 可理解的文本"""
        parts = []

        # ========== 精灵相关格式化 ==========
        if intent == self.parser.POKEMON_DETAIL:
            for key, poke in results.items():
                parts.append(self.wiki.format_pokemon(poke))

        elif intent == self.parser.ATTRIBUTE_LIST:
            for key, data in results.items():
                parts.append(f"属性【{data['attribute']}】共有 {data['count']} 个精灵:")
                parts.append(", ".join(data["pokemon_names"]))

        elif intent == self.parser.SKILL_QUERY:
            for key, data in results.items():
                users = data["learned_by"]
                parts.append(f"技能【{data['skill_name']}】共有 {len(users)} 个精灵掌握:")
                parts.append(", ".join(users))

        elif intent == self.parser.STAT_RANKING:
            ranking_data = results.get("stat_ranking", {})
            stat_name = ranking_data.get("stat_name", "")
            parts.append(f"{stat_name}值最高的 {ranking_data.get('top_n', 0)} 个精灵:")
            for i, (val, name) in enumerate(ranking_data.get("ranking", []), 1):
                parts.append(f"  {i}. {name} ({stat_name} {val})")

        elif intent == self.parser.STAT_FILTER:
            filter_data = results.get("stat_filter", {})
            parts.append(f"{filter_data.get('stat_name', '')} 阈值为 {filter_data.get('threshold', '')} 的精灵 ({filter_data.get('count', 0)} 个):")
            parts.append(", ".join(filter_data.get("pokemon_names", [])))

        elif intent == self.parser.TRAIT_QUERY:
            for key, data in results.items():
                parts.append(f"特性【{data['trait']}】精灵 ({data['count']} 个):")
                parts.append(", ".join(data["pokemon_names"]))

        elif intent == self.parser.STAGE_QUERY:
            for key, data in results.items():
                parts.append(f"阶段【{data['stage']}】精灵 ({data['count']} 个):")
                parts.append(", ".join(data["pokemon_names"]))

        # ========== 副本相关格式化 ==========
        elif intent == self.parser.DUNGEON_DETAIL:
            for key, dungeon in results.items():
                parts.append(self.wiki.format_dungeon(dungeon))

        elif intent == self.parser.DUNGEON_DROP_QUERY:
            drop_query = results.get("drop_query", {})
            item = drop_query.get("item", "")
            dungeons = drop_query.get("dungeons", [])
            parts.append(f"掉落【{item}】的副本共有 {len(dungeons)} 个:")
            for dungeon in dungeons:
                parts.append(f"- {dungeon['name']}")

        # ========== 家具相关格式化 ==========
        elif intent == self.parser.FURNITURE_DETAIL:
            for key, furniture in results.items():
                parts.append(self.wiki.format_furniture(furniture))

        elif intent == self.parser.FURNITURE_RARITY_QUERY:
            for key, data in results.items():
                parts.append(f"稀有度【{data['rarity']}】的家具 ({data['count']} 个):")
                parts.append(", ".join(data["furniture_names"]))

        elif intent == self.parser.FURNITURE_TYPE_QUERY:
            for key, data in results.items():
                parts.append(f"类型【{data['type']}】的家具 ({data['count']} 个):")
                parts.append(", ".join(data["furniture_names"]))

        # ========== 精灵果实相关格式化 ==========
        elif intent == self.parser.FRUIT_DETAIL:
            for key, fruit in results.items():
                parts.append(self.wiki.format_fruit(fruit))

        elif intent == self.parser.FRUIT_RARITY_QUERY:
            for key, data in results.items():
                parts.append(f"稀有度【{data['rarity']}】的精灵果实 ({data['count']} 个):")
                parts.append(", ".join(data["fruit_names"]))

        elif intent == self.parser.FRUIT_TYPE_QUERY:
            for key, data in results.items():
                parts.append(f"类型【{data['type']}】的精灵果实 ({data['count']} 个):")
                parts.append(", ".join(data["fruit_names"]))

        # ========== 服装相关格式化 ==========
        elif intent == self.parser.CLOTHING_DETAIL:
            for key, clothing in results.items():
                parts.append(self.wiki.format_clothing(clothing))

        elif intent == self.parser.CLOTHING_RARITY_QUERY:
            for key, data in results.items():
                parts.append(f"稀有度【{data['rarity']}】的服装 ({data['count']} 个):")
                parts.append(", ".join(data["clothing_names"]))

        elif intent == self.parser.CLOTHING_POSITION_QUERY:
            for key, data in results.items():
                parts.append(f"着装部位【{data['position']}】的服装 ({data['count']} 个):")
                parts.append(", ".join(data["clothing_names"]))

        # ========== 属性克制格式化 ==========
        elif intent == self.parser.TYPE_ADVANTAGE_QUERY:
            for key, data in results.items():
                attr = data.get("attribute", "")
                counters = data.get("counters", [])
                if counters:
                    parts.append(f"【{attr}系】克制以下属性: {', '.join(counters)}")
                else:
                    parts.append(f"【{attr}系】不克制任何属性")

        elif intent == self.parser.TYPE_WEAKNESS_QUERY:
            for key, data in results.items():
                attr = data.get("attribute", "")
                countered_by = data.get("countered_by", [])
                if countered_by:
                    parts.append(f"【{attr}系】被以下属性克制: {', '.join(countered_by)}")
                else:
                    parts.append(f"【{attr}系】没有被任何属性克制")

        # ========== 果实吸引格式化 ==========
        elif intent == self.parser.FRUIT_ATTRACT_QUERY:
            for key, data in results.items():
                if "fruit" in data:
                    fruit = data.get("fruit", "")
                    attracts = data.get("attracts", [])
                    poke_detail = data.get("pokemon_detail")
                    parts.append(f"【{fruit}】吸引的精灵: {', '.join(attracts)}")
                    if poke_detail:
                        parts.append(self.wiki.format_pokemon(poke_detail))
                elif "pokemon" in data:
                    pokemon = data.get("pokemon", "")
                    fruits = data.get("attracting_fruits", [])
                    parts.append(f"吸引【{pokemon}】的果实: {', '.join(fruits)}")

        # ========== 来源查询格式化 ==========
        elif intent == self.parser.ITEM_SOURCE_QUERY:
            for key, data in results.items():
                parts.append(f"道具【{data.get('name', '')}】获取方式: {data.get('source', '未知')}")

        elif intent == self.parser.FURNITURE_SOURCE_QUERY:
            for key, data in results.items():
                parts.append(f"家具【{data.get('name', '')}】获取方式: {data.get('source', '未知')}")

        elif intent == self.parser.FRUIT_SOURCE_QUERY:
            for key, data in results.items():
                parts.append(f"精灵果实【{data.get('name', '')}】获取方式: {data.get('source', '未知')}")

        # ========== 道具相关格式化 ==========
        elif intent == self.parser.ITEM_DETAIL:
            for key, item in results.items():
                parts.append(self.wiki.format_item(item))

        elif intent == self.parser.ITEM_RARITY_QUERY:
            for key, data in results.items():
                parts.append(f"稀有度【{data['rarity']}】的道具 ({data['count']} 个):")
                parts.append(", ".join(data["item_names"]))

        elif intent == self.parser.ITEM_CATEGORY_QUERY:
            for key, data in results.items():
                parts.append(f"分类【{data['category']}】的道具 ({data['count']} 个):")
                parts.append(", ".join(data["item_names"]))

        # ========== 全局统计 ==========
        elif intent == self.parser.GLOBAL_STATS:
            stats = results.get("global_stats", {})
            parts.append(f"洛克王国:世界 数据概况:")
            parts.append(f"- 精灵总数: {stats.get('total_pokemon', 0)} 个")
            parts.append(f"- 属性种类: {stats.get('total_attributes', 0)} 种")
            parts.append(f"- 技能种类: {stats.get('total_skills', 0)} 种")
            parts.append(f"- 特性种类: {stats.get('total_traits', 0)} 种")
            parts.append(f"- 道具总数: {stats.get('total_items', 0)} 个")
            parts.append(f"- 副本总数: {stats.get('total_dungeons', 0)} 个")
            parts.append(f"- 家具总数: {stats.get('total_furnitures', 0)} 个")
            parts.append(f"- 精灵果实总数: {stats.get('total_fruits', 0)} 个")
            parts.append(f"- 服装总数: {stats.get('total_clothings', 0)} 个")

        elif intent == self.parser.FUZZY_SEARCH:
            search_data = results.get("fuzzy_search", {})
            matches = search_data.get("matches", [])
            parts.append(f"搜索 '{search_data.get('query', '')}' 找到 {len(matches)} 个精灵:")
            parts.append(", ".join(matches))

        # ========== 队伍构建格式化 ==========
        elif intent == self.parser.TEAM_BUILD_QUERY:
            if "team_build" in results:
                data = results["team_build"]
                team = data.get("team", [])
                analysis = data.get("analysis", {})
                parts.append(f"=== {analysis.get('theme', '组队推荐')} ===\n")
                for i, p in enumerate(team, 1):
                    parts.append(
                        f"{i}. {p['name']}({p['attribute']}系) BST={p['bst']} "
                        f"角色: {p['role']} - {p['reason']}"
                    )
                parts.append(
                    f"\n分析: 进攻覆盖 {analysis.get('coverage_offensive', 0)}/17, "
                    f"防守覆盖 {analysis.get('coverage_defensive', 0)}/17, "
                    f"覆盖度: {analysis.get('type_coverage_score', 'N/A')}"
                )
                weaknesses = analysis.get("weaknesses", [])
                if weaknesses:
                    parts.append(f"注意: 队伍共同弱点为 {', '.join(weaknesses)} 系")
            elif "team_analysis" in results:
                data = results["team_analysis"]
                parts.append(
                    f"队伍属性覆盖分析:\n"
                    f"  进攻覆盖: {data.get('offensive_coverage', 0)}/18\n"
                    f"  防御覆盖: {data.get('defensive_coverage', 0)}/18\n"
                    f"  覆盖度评分: {data.get('offensive_score', 'N/A')}"
                )

        # ========== PvP Meta 格式化 ==========
        elif intent == self.parser.PVP_META_QUERY:
            if "meta_overview" in results:
                ov = results["meta_overview"]
                tier_dist = ov.get("tier_distribution", {})
                parts.append(
                    f"=== PvP Meta 环境总览 ===\n"
                    f"精灵总数: {ov.get('total_pokemon', '?')} | 属性: {ov.get('total_attributes', '?')}\n"
                    f"平均BST: {ov.get('avg_bst', '?')}\n"
                    f"Tier分布: S={tier_dist.get('S',0)} A={tier_dist.get('A',0)} "
                    f"B={tier_dist.get('B',0)} C={tier_dist.get('C',0)} D={tier_dist.get('D',0)}\n"
                    f"速度王: {ov.get('speed_demon', '?')} | "
                    f"最肉: {ov.get('bulkiest', '?')} | "
                    f"最强输出: {ov.get('hardest_hitter', '?')}"
                )
            elif "tier_list" in results:
                tier_list = results["tier_list"]
                highlight = results.get("top_highlight", "")
                for tier in ["S", "A", "B"]:
                    mons = tier_list.get(tier, [])
                    if mons:
                        names = [f"{m['name']}({m['viability']})" for m in mons[:5]]
                        parts.append(f"【{tier}级】{', '.join(names)}")
            elif "type_distribution" in results:
                dist = results["type_distribution"]
                parts.append(f"最多属性: {dist.get('top_attribute', '?')}")
                parts.append(f"最强属性: {dist.get('strongest_attribute', '?')}")

        # ========== 对战模拟格式化 ==========
        elif intent == self.parser.BATTLE_SIM_QUERY:
            if "battle_compare" in results:
                comp = results["battle_compare"]
                p1 = comp.get("pokemon1", {})
                p2 = comp.get("pokemon2", {})
                parts.append(
                    f"=== {p1.get('name','?')} vs {p2.get('name','?')} ===\n"
                    f"{p1.get('name','?')}: {p1.get('attribute','?')}系 BST={p1.get('bst','?')}\n"
                    f"{p2.get('name','?')}: {p2.get('attribute','?')}系 BST={p2.get('bst','?')}\n"
                    f"属性关系: {comp.get('type_advantage', '?')}\n"
                    f"对战胜者: {comp.get('who_wins', '?')}\n"
                    f"综合评估: {comp.get('overall_better', '?')}更优"
                )
            elif "battle_counter" in results:
                data = results["battle_counter"]
                target = data.get("target", "?")
                counters = data.get("counters", [])
                parts.append(f"克制【{target}】的精灵 Top {len(counters)}:")
                for i, c in enumerate(counters, 1):
                    parts.append(
                        f"  {i}. {c.get('name','?')}({c.get('attribute','?')}系) "
                        f"克制系数={c.get('type_effectiveness','?')} "
                        f"预估伤害={c.get('estimated_damage','?')} "
                        f"{c.get('ko_turns','?')}回合击杀"
                    )

        elif intent == self.parser.COMPOSITE_QUERY:
            parts.append(json.dumps(results, ensure_ascii=False, indent=2))

        return "\n".join(parts) if parts else "未找到相关数据。"

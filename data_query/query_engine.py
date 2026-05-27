"""LLM Wiki 查询引擎 - 结构化查询与 LLM 问答"""
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import sys
import os

# 导入 DashScope
try:
    from dashscope import Generation
except ImportError:
    print("[WARN] dashscope not found, install with: pip install dashscope")
    Generation = None

from config.settings import DASHSCOPE_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from data_query.database import PokemonDatabase


class LLMQueryEngine:
    def __init__(self, db: PokemonDatabase):
        self.db = db
        self.system_prompt = """你是洛克王国:世界的专业游戏顾问。
你需要根据提供的精灵数据库信息回答用户问题。
回答要准确、简洁、用中文。

你可以使用以下几种查询方式获取数据（但不需要在回答中暴露这些细节）：
1. 按精灵名查询 - 获取某个精灵的详细信息
2. 按属性筛选 - 获取某个属性的所有精灵
3. 按数值筛选 - 获取符合数值条件的精灵
4. 按技能查询 - 获取哪些精灵会某个技能
"""

    def _call_llm(self, prompt: str) -> str:
        """调用 DashScope Qwen 模型"""
        if Generation is None:
            return "[LLM not available] dashscope not installed"

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt}
        ]

        response = Generation.call(
            model=LLM_MODEL,
            messages=messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            api_key=DASHSCOPE_API_KEY
        )

        if response.status_code == 200:
            if hasattr(response, 'output') and response.output is not None:
                if hasattr(response.output, 'text') and response.output.text:
                    return response.output.text
            return f"[LLM Error] 返回格式异常: {str(response)}"
        else:
            return f"[LLM Error] {response.message}"

    def answer(self, user_query: str) -> str:
        """处理用户查询并返回答案"""
        # 1. 分析查询意图，获取相关数据
        context = self._gather_context(user_query)

        # 2. 让 LLM 基于上下文回答
        final_prompt = f"用户问题: {user_query}\n\n参考数据:\n{context}\n\n请根据参考数据回答用户问题。"
        return self._call_llm(final_prompt)

    def _gather_context(self, user_query: str) -> str:
        """根据查询收集相关数据作为上下文"""
        query_lower = user_query.lower()
        parts = []

        # 模式1: 询问某个精灵 ("迪莫怎么样" "喵喵的属性是什么")
        for poke_name in self.db.pokemon_by_name.keys():
            if poke_name in user_query:
                poke = self.db.pokemon_by_name[poke_name]
                parts.append(self.db.get_pokemon_summary(poke))
                # 加一些技能信息
                skills = poke.get("skills", [])
                if skills:
                    parts.append(f"{poke_name}的技能示例:")
                    for s in skills[:5]:  # 前5个技能
                        parts.append(f"- {s['name']} ({s['type']})")
                break

        # 模式2: 按属性查询 ("光属性的精灵有哪些" "草属性精灵")
        for attr in self.db.get_all_attributes():
            if attr in user_query:
                pokes = self.db.get_pokemon_by_attribute(attr)
                names = [p["name"] for p in pokes]
                parts.append(f"{attr}属性的精灵: {', '.join(names)}")
                # 显示每个精灵的简要信息
                for poke in pokes:
                    stats = poke.get("stats", {})
                    parts.append(f"  - {poke['name']}: 生命{stats.get('生命','?')}, 速度{stats.get('速度','?')}")
                break

        # 模式3: 按技能查询 ("哪些精灵会放晴" "猛烈撞击谁有")
        for skill_name in self.db.skill_index.keys():
            if skill_name in user_query:
                skill_users = self.db.search_skills(skill_name)
                parts.append(f"技能【{skill_name}】:")
                for su in skill_users[:10]:  # 前10个
                    parts.append(f"  - {su['pokemon']} ({su['pokemon_attr']})")
                # 显示技能详情
                if skill_users:
                    sample = skill_users[0]
                    parts.append(f"\n技能详情: {self.db.format_skill_info(sample)}")
                break

        # 模式4: 数值查询 ("生命>100的精灵" "物攻最高的")
        if "物攻" in user_query or "生命" in user_query or "速度" in user_query:
            # 尝试识别并做简单的数值查询
            for poke in self.db.pokemon_list:
                name = poke["name"]
                stats = poke.get("stats", {})
                parts.append(f"{name}: {', '.join([f'{k}={v}' for k, v in stats.items()])}")

        if not parts:
            # 默认显示所有精灵概览
            parts.append("所有精灵概览:")
            for poke in self.db.pokemon_list:
                parts.append(self.db.get_pokemon_summary(poke))

        return "\n".join(parts)

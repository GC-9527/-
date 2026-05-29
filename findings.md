# 发现与决策

## 本次任务发现

### 数据源字段分析
- items_all.json: 791条，字段 name/rarity/main_category/sub_category/usage/description/source/icon/version/url
  - main_category: 咕噜球/材料/任务/重要 (5类)
  - rarity: 蓝/紫/橙/绿 (4级)
  - source: 自由文本（"炼金造物获得"、"家园获得"等）
- dungeons_all.json: 16条，字段 name/description/stages_info/drops
  - drops 数组含 name/quantity/rarity/icon
- fruits_all.json: 152条，字段含 name/rarity/main_category/sub_category/usage/source/icon
  - usage 字段含"放入眠枭庇护所后能吸引某种精灵过来栖息"
  - 果实名称与精灵名称有对应关系（如"喵喵果实" -> 精灵"喵喵"）
- furnitures_all.json: 195条，字段含 name/rarity/main_category/sub_category/usage/source/icon
- clothings_all.json: 数据质量差，第一条为 opensearch_desc.php，有效数据不足，暂跳过
- type_relations.json: 完整 18 属性克制矩阵，含 super_effective / not_very_effective

### 技术决策
| 决策 | 理由 |
|------|------|
| Rarity 统一实体 | 跨类型查询"所有紫色物品" |
| Source 文本原样 | 自由文本归一化留给 LLM |
| 服装跳过 | 数据不完整 |
| 保留原 counters 兼容 | 已有查询方法依赖，渐进式迁移 |
| 果实-精灵名称匹配 | usage 文本描述"能吸引某种精灵"，结合果实名称推断 |

## 资源
- 数据目录: data/processed/
- KG 源码: knowledge_graph/__init__.py, knowledge_graph/kg_engine.py
- LLM 层: llm/query_parser.py, llm/chat_engine.py
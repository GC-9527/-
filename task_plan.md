# 任务计划：策略模块三连发

## 目标
基于已完成的知识图谱，新增三个策略模块：队伍构建助手、PvP Meta分析、对战引擎，全部放入 `strategy/` 包。

## 当前阶段
全部完成

## 数据基础
- 精灵: 371只, 18属性, BST 300~920(avg=505)
- 技能: 469种, 4类型(物攻/魔攻/防御/状态), 18属性
- 属性矩阵: 17种属性的克制/被克制（type_relations.json）
- 种族值: stats字典{"生命":"120","速度":"92","物攻":"80","物防":"105","魔攻":"80","魔防":"105"}
- 血统技能: 78种, 每个精灵有bloodline_skill字段(逗号分隔)
- 特性: 174种, 每个精灵有trait/trait_desc

## 各阶段

### 阶段 1：策略模块基础设施
- [x] 创建 `strategy/__init__.py` 包
- [x] 创建 `strategy/type_chart.py` 属性克制矩阵工具（统一入口）
- [x] 创建 `strategy/stats_utils.py` 种族值解析工具
- **状态：** complete

### 阶段 2：队伍构建助手
- [x] `strategy/team_builder.py` - TeamBuilder 类
- **功能：**
  - [x] `build_by_attribute(attr)` - 以属性为核心的队伍构建
  - [x] `build_by_pokemon(name)` - 以某精灵为核心的队伍构建
  - [x] `analyze_type_coverage(team)` - 队伍属性覆盖度分析
  - [x] `suggest_roles(team)` - 自动角色分配（输出/坦克/辅助/高速）
  - [x] `find_coverage_gaps(attr)` - 找出属性短板，推荐补盲精灵
  - [x] `rate_pokemon_role(pokemon)` - 基于种族值评估角色适配度
- **状态：** complete

### 阶段 3：PvP Meta 分析
- [x] `strategy/pvp_meta.py` - PvPMeta 类
- **功能：**
  - [x] `get_tier_list()` - 基于BST的Tier分级（S/A/B/C/D）
  - [x] `get_type_distribution()` - 各属性精灵数量和占比
  - [x] `get_counter_matrix()` - 属性克制热力图
  - [x] `get_top_counters()` - 找出最克制某精灵的counter精灵
  - [x] `get_meta_overview()` - Meta环境总览
  - [x] `get_pokemon_viability(name)` - 单精灵环境可行性评估
- **状态：** complete

### 阶段 4：对战引擎
- [x] `strategy/battle_engine.py` - BattleEngine 类
- **功能：**
  - [x] `calculate_damage(attacker, defender, skill)` - 伤害计算
  - [x] `simulate_1v1(p1_name, p2_name)` - 1v1对战模拟（确定性）
  - [x] `get_ko_turns(attacker, defender)` - 计算击杀所需回合数
  - [x] `get_best_counter(target)` - 找出最佳counter精灵
  - [x] `compare_pokemon(p1, p2)` - 两只精灵的详细对比
- **状态：** complete

### 阶段 5：接入意图解析器与对话引擎
- [x] 更新 `llm/query_parser.py` 添加 TEAM_BUILD_QUERY, PVP_META_QUERY, BATTLE_SIM_QUERY 三个新意图
- [x] 更新 `llm/chat_engine.py` 添加对应格式化方法
- **状态：** complete

### 阶段 6：集成验证
- [x] 运行所有模块验证
- [x] 补充缺失方法
- **状态：** complete

## 关键设计决策
| 决策 | 理由 |
|------|------|
| 伤害公式用固定等级50 | 玩家对战场景等级标准化 |
| 技能power=damage*20 | 原始damage是1-10,映射为20-200合理 |
| 不考虑随机数 | 确定性分析更实用 |
| 对战模拟用回合循环 | 先手杀则胜，简单清晰 |
| 属性矩阵用type_relations.json | 统一数据源 |
| strategy模块独立于KG | 可直接读JSON数据，不依赖KG加载 |

## 文件清单
- [x] `strategy/__init__.py` - 包初始化
- [x] `strategy/type_chart.py` - 属性克制矩阵（76行）
- [x] `strategy/stats_utils.py` - 种族值工具（100行）
- [x] `strategy/team_builder.py` - 队伍构建助手（~550行）
- [x] `strategy/pvp_meta.py` - PvP Meta分析（~320行）
- [x] `strategy/battle_engine.py` - 对战引擎（~514行）

## 修改文件
- [x] `llm/query_parser.py` - 新增3个意图类型 + 战斗/组队/Meta查询逻辑
- [x] `llm/chat_engine.py` - 新增3个格式化分支 + system_prompt更新
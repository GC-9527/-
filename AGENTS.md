# Agent 协作规范

## 项目概述
LLM Wiki 项目 - 基于洛克王国:世界 BWIKI 数据构建的 LLM Wiki 知识问答系统。

## 核心规则

### 1. 不破坏已有功能
之前完成且验证正确的功能，尽量不要修改。新任务只专注于当前需求，避免改动无关模块。

### 2. 编码规范
- 所有注释使用中文，UTF-8 编码
- 生成代码后检查是否有中文乱码，如有则立即修正
- 遵循 PEP 8 代码风格
- 函数保持单一职责
- 使用类型注解（Type Hints）

### 3. 修改函数原则
修改已有函数时，必须先理解原有逻辑，在保留原有功能的基础上进行增量修改，不得随意移除旧逻辑。

### 4. 环境约束
- 操作系统：Windows
- 路径分隔符使用反斜杠 `\` 或 `os.path.join`
- 文件编码统一使用 UTF-8

### 5. 测试与文档
- 除非用户明确要求，否则不编写测试脚本
- 除非用户明确要求，否则不编写项目说明 MD
- AGENTS.md 和规划文件除外

### 6. 代码风格
- 不考虑 fallback 逻辑
- 代码中不使用 emoji
- 优先使用项目已有依赖，避免引入不必要的第三方库

### 技术栈
- Python 3.8+
- requests + BeautifulSoup4（爬虫）
- dashscope（LLM: Qwen系列）
- 知识图谱（Entity-Relation 内存图结构，纯Python实现，无外部依赖）
- Gradio（Web UI）

## 架构原则
- LLM Wiki + 知识图谱双引擎，不使用向量检索/RAG
- **LLM Wiki 引擎** (`llm/`): 结构化数据索引 + 快速查询（精灵详情、属性、技能、种族值排名）
- **知识图谱引擎** (`knowledge_graph/`): 实体-关系图遍历、多跳推理（进化链、属性克制）
- 双引擎按查询类型自动路由: 简单查询用 Wiki, 关系推理用 KG
- 数据流: 爬虫 -> 清洗/结构化 -> (LLM Wiki 索引 + 知识图谱) -> LLM 问答

## 项目模块结构
```
llm/
  wiki_engine.py   - LLMWiki: 数据加载、多维度索引构建、结构化查询
  query_parser.py  - QueryIntentParser: 自然语言意图解析 -> 查询参数
  chat_engine.py   - LLMWikiChatEngine: 整合查询 + LLM 回答生成
knowledge_graph/
  __init__.py      - KnowledgeGraph: Entity/Relation 定义 + 构建逻辑
  kg_engine.py     - KGQueryEngine(查询) + LLMKGEngine(LLM整合)
data_query/
  database.py      - PokemonDatabase: 内存数据库索引
  query_engine.py  - LLMQueryEngine: 旧版查询引擎(兼容保留)
processor/
  cleaner.py       - 数据清洗
  data_storage.py  - 按属性分类存储
  structurer.py    - 文档结构化
  validator.py     - 数据验证
crawler/
  base_crawler.py  - BaseCrawler: HTTP请求 + 567重试 + wikitext获取
  pokemon_crawler.py - PokemonListCrawler + PokemonDetailCrawler + PokemonBatchCrawler
  utils.py         - 解析工具: wikitext解析、stats提取
```

## 错误处理策略（三次失败协议）
1. 第1次：诊断并修复
2. 第2次：换一种方法
3. 第3次：重新思考，搜索解决方案
4. 3次失败后：向用户汇报并请求指导

## 已积累的错误经验
| 错误 | 原因 | 解决方案 |
|------|------|---------|
| UnicodeEncodeError (GBK) | 特殊字符无法用GBK编码 | 替换为文本标签 |
| PowerShell && 语法错误 | PowerShell 5 不支持 && | 使用 ; 分隔命令 |
| BeautifulSoup class_ 选择器不匹配 | CSS类名带空格 | 使用 lambda 函数匹配部分类名 |
| BWIKI 567 Server Error (导致精灵失败) | 请求频率过高触发限流 | 添加 `_fetch_with_retry()` 处理567，带指数退避 |
| 404 被无效重试浪费大量时间 | `_fetch_with_retry` 对所有异常都重试 | 404 直接返回不重试 |
| 精灵数据出现名称重复 | 同一精灵的不同形态(皮肤)有不同URL | 爬虫和KG构建时按名称去重 |
| 空属性精灵(49个) HTML无法提取属性 | wikitext 404且HTML结构不同 | 从同进化家族推断 + 从技能推断（排除通用"普通"技能） |
| 进化链阶段标注混乱(最终形态在最前面) | Wiki原始阶段标注与种族值不一致 | 按种族值递增自动重新分配阶段(I/II/III/最终形态) |
| 47个精灵wikitext全部失败(HTML-FALLBACK) | URL中带形态后缀(如"鸭吉吉（等一等鸭）"), 纯名称查不到wiki页面 | 从URL提取URL编码的页面名(unquote), 作为备选页面名重试 |
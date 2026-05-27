# 任务计划：LLM Wiki - 洛克王国:世界

## 目标
构建一个基于洛克王国:世界 BWIKI 数据的 LLM Wiki 知识问答系统，使用 dashscope + Qwen 系列模型，通过 RAG 方式回答用户关于游戏的问题。

## 当前阶段
阶段 2

## 技术选型
| 组件 | 选型 | 说明 |
|------|------|------|
| LLM | dashscope qwen-plus | Qwen系列，性价比高 |
| Embedding | dashscope text-embedding-v2 | 中文优化文本嵌入 |
| 向量数据库 | ChromaDB | 轻量级，Python原生 |
| 爬虫 | requests + BeautifulSoup4 | BWIKI无需JS渲染 |
| UI | Gradio | 快速构建Web界面 |

## 各阶段

### 阶段 0：项目初始化
- [x] 爬虫可行性测试
- [x] 精灵页面数据结构分析
- [x] 项目技术选型（dashscope + Qwen）
- [x] 项目目录结构创建
- [x] 配置文件（settings.py）
- [x] 基础爬虫类（base_crawler.py）
- [x] AGENTS.md 规范文件
- **状态：** complete

### 阶段 1：爬虫模块开发
- [x] 精灵列表爬虫（PokemonListCrawler - 465个链接）
- [x] 精灵详情爬虫（PokemonDetailCrawler - 属性/数值/技能）
- [x] 存储为结构化 JSON 到 data/processed/
- [x] 批量爬取脚本（scripts/run_crawl.py，支持 --limit --save-raw）
- [x] API Key 改为使用系统环境变量
- [ ] 全量爬取所有精灵数据
- [ ] 补充提取 hp/attack/defense 数值（当前页面动态渲染，需进一步分析）
- **状态：** complete

### 阶段 2：数据处理模块
- [x] 数据清洗器（cleaner.py）- 技能去重、description ✦符号清理、空字段过滤
- [x] 数据结构化（structurer.py）- 精灵概览文本 + 技能详情文档（已生成，保留）
- [x] 数据校验器（validator.py）- 必填字段、stats完整性、属性合法性、stats统计报告
- [x] 输出 rag_documents.json (155个文档: 3概览 + 152技能)
- **状态：** complete

### 阶段 3：LLM Wiki 结构化查询引擎
- [x] 数据加载与索引（内存数据库）
- [ ] 结构化查询接口（按属性、技能、数值等查询）
- [ ] LLM 自然语言查询解析器
- [ ] 问答管道（查询 → 返回答案）
- **状态：** in_progress

### 阶段 4：RAG 问答
- [ ] dashscope Qwen LLM 接入
- [ ] RAG Pipeline
- [ ] Prompt 模板
- **状态：** pending

### 阶段 5：用户界面
- [ ] Gradio Web UI
- [ ] 对话历史
- [ ] 来源引用展示
- **状态：** pending

### 阶段 6：集成测试与优化
- [ ] 端到端测试
- [ ] 检索质量评估
- [ ] 性能优化
- **状态：** pending

## 关键问题
1. DASHSCOPE_API_KEY 如何获取？（阿里云灵积平台 https://dashscope.aliyun.com）
2. 是否需要爬取道具/技能/地图等其他类型数据？（当前阶段先聚焦精灵数据）
3. 增量更新策略？（定期全量重爬 vs 监听Wiki变更）

## 已做决策
| 决策 | 理由 |
|------|------|
| dashscope + Qwen | 用户指定 |
| text-embedding-v2 | dashscope 原生，中文优化 |
| 先爬精灵数据 | 核心数据，量大，结构明确 |
| 阶段0先建结构再细实现 | 确保架构清晰 |

## 遇到的错误
| 错误 | 尝试次数 | 解决方案 |
|------|---------|---------|
| BeautifulSoup class_ 选择器不匹配 | 1 | 改用lambda匹配部分类名 |
| 爬取到非精灵链接 | 2 | 添加关键词过滤+去重 |

## 备注
- 数据源：https://wiki.biligame.com/rocom/
- 精灵数量：约465+只
- 后续可扩展：技能图鉴、道具图鉴、地图等

# 洛克王国:世界 - LLM Wiki (百事通)

一个基于结构化数据查询 + LLM 生成回答的游戏知识库系统。

## 特色亮点

### 新技术架构：LLM Wiki

与传统的向量检索（RAG）不同，本项目采用**结构化数据 + LLM**的创新架构：

```
用户问题 
   ↓
意图解析 (Query Intent Parser)
   ↓
结构化查询 (LLM Wiki Engine)
   ↓
结果格式化
   ↓
LLM 回答生成
```

**优势：**
- 无需向量检索，直接查询准确数据
- 查询可解释、可调试
- 支持多跳复杂查询
- 响应速度快

## 项目功能

### 数据爬取
- **精灵数据**：属性、技能、种族值、进化阶段
- **道具数据**：稀有度、分类、用途、获取方式
- **副本数据**：关卡信息、掉落物品
- **家具数据**：类型、稀有度
- **精灵果实数据**：类型、用途
- **服装数据**：着装部位、稀有度

### Web UI
- 洛克王国图书馆风格界面
- 支持智能问答模式
- 支持直接查询模式
- 响应式设计，适配移动端

### 查询能力
- 按名称查询精灵/道具/副本/家具/服装
- 按属性/稀有度/类型/部位分类查询
- 种族值排名查询
- 掉落物品查询
- 数据统计

## 快速开始

### 环境要求
- Python 3.8+
- Flask
- BeautifulSoup4
- DashScope (可选，用于LLM功能)

### 安装依赖

```bash
cd LLM_Wiki
pip install flask beautifulsoup4
```

### 运行服务

```bash
cd web_ui
python app.py
```

然后在浏览器中打开：`http://127.0.0.1:5000`

## 项目结构

```
LLM_Wiki/
├── config/
│   └── settings.py          # 配置文件
├── crawler/
│   ├── base_crawler.py      # 爬虫基类
│   ├── item_crawler.py      # 道具爬虫
│   ├── skill_crawler.py     # 技能爬虫
│   ├── fruit_crawler.py     # 精灵果实爬虫
│   ├── furniture_crawler.py # 家具爬虫
│   ├── clothing_crawler.py  # 服装爬虫
│   └── utils.py             # 爬虫工具
├── data/
│   ├── Wiki/                # Obsidian Wiki格式
│   └── processed/           # JSON结构化数据
├── llm/
│   ├── wiki_engine.py       # LLM Wiki引擎
│   ├── query_parser.py      # 查询意图解析
│   └── chat_engine.py       # 对话引擎
├── knowledge_graph/         # 知识图谱模块
├── data_query/
│   └── database.py          # 数据查询接口
├── web_ui/
│   ├── app.py               # Flask后端
│   └── templates/
│       └── index.html       # 前端界面
└── README.md                # 本文件
```

## 使用示例

### 查询精灵
```
迪莫的属性是什么？
火属性有哪些精灵？
生命最高的5个精灵
```

### 查询副本
```
皇家双巫团有什么掉落？
什么副本掉魔力果？
```

### 查询道具
```
稀有度橙色的道具有哪些？
```

## 技术栈

- **后端**：Python / Flask
- **前端**：HTML / CSS / JavaScript
- **数据处理**：BeautifulSoup4
- **LLM**：阿里云百炼 (DashScope)
- **知识库**：Obsidian Wiki 格式

## 数据统计

- 精灵：371个
- 道具：791个
- 副本：16个
- 家具：195个
- 精灵果实：152个
- 服装：30个

## 许可证

MIT License

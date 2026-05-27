"""
项目配置文件 - LLM Wiki
使用 dashscope (Qwen系列) 作为 LLM 和 Embedding 模型
"""

import os

# ===== 项目路径配置 =====
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw")
PROCESSED_DATA_DIR = os.path.join(DATA_DIR, "processed")
VECTOR_DATA_DIR = os.path.join(DATA_DIR, "vector")

# ===== BWIKI 配置 =====
WIKI_BASE_URL = "https://wiki.biligame.com/rocom/"
WIKI_GAME_NAME = "rocom"
WIKI_INDEX_URL = WIKI_BASE_URL + "%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4"  # 精灵图鉴

# ===== 爬虫配置 =====
CRAWL_DELAY = 2  # 请求间隔（秒），避免被反爬
CRAWL_TIMEOUT = 15  # 请求超时（秒）
CRAWL_RETRY = 3  # 重试次数
CRAWL_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# ===== DashScope AI 模型配置 =====
# API Key: 从系统环境变量获取
DASHSCOPE_API_KEY = os.environ["DASHSCOPE_API_KEY"]

# LLM 模型（Qwen系列）
LLM_MODEL = "qwen-plus"  # 可选: qwen-plus, qwen-max, qwen-turbo

# Embedding 模型（文本向量化）
EMBEDDING_MODEL = "text-embedding-v2"  # dashscope 文本嵌入模型

# LLM 参数
LLM_TEMPERATURE = 0.3  # 温度，越低越确定性
LLM_MAX_TOKENS = 2048  # 最大输出 token 数

# ===== 向量数据库配置 =====
CHROMA_PERSIST_DIR = os.path.join(VECTOR_DATA_DIR, "chroma")
CHROMA_COLLECTION_NAME = "rocom_wiki"

# 文本分块配置
CHUNK_SIZE = 512  # 每个文本块的最大字符数
CHUNK_OVERLAP = 64  # 文本块之间的重叠字符数

# ===== RAG 配置 =====
RETRIEVAL_TOP_K = 5  # 检索返回的 top-k 文档数
RAG_SYSTEM_PROMPT = """你是一个洛克王国:世界的游戏百科助手。
请根据提供的Wiki资料回答用户的问题。
如果资料中没有相关信息，请如实告知用户，不要编造内容。

以下是与问题相关的资料：
{context}

请用中文回答，回答要准确、简洁。"""
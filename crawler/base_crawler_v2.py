"""
增强版基础爬虫 - 支持 SMW API 批量查询和模块化数据爬取
提供 BaseCrawlerV2 和 SMWListCrawler 两个核心类
"""
import time
import json
import requests
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Optional, Iterator, Callable
from urllib.parse import quote

try:
    from config.settings import (
        CRAWL_DELAY, CRAWL_TIMEOUT, CRAWL_HEADERS, WIKI_BASE_URL,
        PROCESSED_DATA_DIR, WIKI_INDEX_URL,
    )
    from crawler.base_crawler import BaseCrawler
except ImportError:
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config.settings import (
        CRAWL_DELAY, CRAWL_TIMEOUT, CRAWL_HEADERS, WIKI_BASE_URL,
        PROCESSED_DATA_DIR, WIKI_INDEX_URL,
    )
    from crawler.base_crawler import BaseCrawler


class SMWListCrawler:
    """基于 Semantic MediaWiki API 的列表爬取器
    
    通过 ?action=ask 接口获取分类下的所有页面列表。
    适用于道具图鉴、技能图鉴等基于 SMW 分类的页面集合。
    
    用法:
        crawler = SMWListCrawler(base_crawler)
        items = list(crawler.fetch_all_pages("[[分类:道具]]"))
        # items = [{"name": "...", "url": "...", "fulltext": "..."}, ...]
    """
    
    API_ENDPOINT = "/api.php"
    PAGE_SIZE = 50  # SMW API 每页返回数
    SMW_DELAY = 2.0  # SMW API 请求间隔(秒), 避免 BWIKI 限流
    
    def __init__(self, base_crawler: BaseCrawler):
        self.bc = base_crawler
        self.base_url = base_crawler.base_url.rstrip("/")
        self._last_smw_call = 0
    
    def _smw_rate_limit(self):
        """SMW API 专用限速 - 确保两次请求之间的最小间隔"""
        elapsed = time.time() - self._last_smw_call
        if elapsed < self.SMW_DELAY:
            time.sleep(self.SMW_DELAY - elapsed)
        self._last_smw_call = time.time()
    
    def _build_api_url(self, query: str, offset: int = 0) -> str:
        """构建 SMW ask API URL"""
        params = f"action=ask&query={quote(query)}&format=json&offset={offset}"
        return f"{self.base_url}{self.API_ENDPOINT}?{params}"
    
    def fetch_page_list(self, query: str, offset: int = 0, smw_retries: int = 5) -> Dict:
        """获取一页结果
        
        Args:
            query: SMW 查询表达式，如 "[[分类:道具]]"
            offset: 偏移量
            smw_retries: SMW 限流重试次数
        
        Returns:
            API 返回的 JSON 字典，含 results 和 query-continue-offset
        """
        url = self._build_api_url(query, offset)
        
        for attempt in range(smw_retries + 1):
            self._smw_rate_limit()
            try:
                response = self.bc._fetch_with_retry(url)
                return response.json()
            except requests.RequestException as e:
                if "567" in str(e) and attempt < smw_retries:
                    wait = 3 * (2 ** attempt)
                    print(f"[SMW] 567 限流, 第{attempt+1}次SMW重试, 等待{wait:.0f}秒...")
                    time.sleep(wait)
                    continue
                raise
            except Exception as e:
                print(f"[SMW] JSON 解析失败: {e}, URL={url}")
                return {"query": {"results": {}}}
        
        return {"query": {"results": {}}}
    
    def fetch_all_pages(self, query: str, max_pages: int = 2000) -> Iterator[Dict]:
        """分页获取分类下所有页面
        
        Args:
            query: SMW 查询表达式
            max_pages: 最大爬取数量
        
        Yields:
            {"name": 页面名称(str), "url": 完整URL(str)} 的字典
        """
        offset = 0
        fetched = 0
        
        while fetched < max_pages:
            data = self.fetch_page_list(query, offset)
            results = data.get("query", {}).get("results", {})
            
            if not results:
                break
            
            for page_id, item in results.items():
                yield {
                    "name": item.get("fulltext", page_id),
                    "url": item.get("fullurl", ""),
                }
                fetched += 1
                if fetched >= max_pages:
                    break
            
            # 检查是否有下一页
            continue_offset = data.get("query-continue-offset")
            if continue_offset is None:
                break
            offset = continue_offset
        
        print(f"[SMW] 查询 '{query}' 完成，共获取 {fetched} 个页面")
    
    def fetch_page_list_with_props(self, query: str, props: List[str],
                                    offset: int = 0) -> Dict:
        """获取带属性的页面列表
        
        Args:
            query: SMW 查询表达式
            props: 属性名列表，如 ["物品序号", "稀有度"]
            offset: 偏移量
        """
        # 追加属性参数
        prop_params = "".join(f"|?{prop}" for prop in props)
        encoded_query = quote(query + prop_params)
        url = f"{self.base_url}{self.API_ENDPOINT}?action=ask&query={encoded_query}&format=json&offset={offset}"
        self.bc._rate_limit()
        response = self.bc._fetch_with_retry(url)
        return response.json()


class ModuleCrawler(ABC):
    """可扩展的模块化爬虫基类
    
    每个数据板块（道具/技能/任务等）继承此类，实现自己的爬取逻辑。
    子类只需实现:
        - module_name: 模块名
        - output_file: 输出文件名
        - extract_pages(): 获取页面列表
        - parse_page(name, url): 解析单个页面
    
    用法:
        class ItemCrawler(ModuleCrawler):
            module_name = "item"
            output_file = "items_all.json"
            
            def extract_pages(self) -> List[Dict]:
                return list(self.list_crawler.fetch_all_pages("[[分类:道具]]"))
            
            def parse_page(self, name: str, url: str) -> Optional[Dict]:
                ...
    """
    
    # 子类必须定义
    module_name: str = ""
    output_file: str = ""
    
    def __init__(self, base_crawler: BaseCrawler, data_dir: Path = None):
        self.bc = base_crawler
        self.list_crawler = SMWListCrawler(base_crawler)
        self.data_dir = data_dir or Path(PROCESSED_DATA_DIR)
        self._crawled_names: set = set()
        self._pages_cache: List[Dict] = None  # 缓存页面列表
        
        # 确保输出目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    @abstractmethod
    def extract_pages(self) -> List[Dict]:
        """获取所有待爬取页面的列表
        
        Returns:
            [{"name": "...", "url": "..."}, ...]
        """
        ...
    
    @abstractmethod
    def parse_page(self, name: str, url: str) -> Optional[Dict]:
        """解析单个页面，提取结构化数据
        
        Args:
            name: 页面名称
            url: 页面完整URL
        
        Returns:
            结构化数据字典，或 None（解析失败）
        """
        ...
    
    # ---- 公共方法 ----
    
    def load_existing(self) -> List[Dict]:
        """加载已爬取的数据（用于断点续爬）"""
        output_path = self.data_dir / self.output_file
        if output_path.exists():
            try:
                with open(output_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._crawled_names = {d.get("name", "") for d in data}
                print(f"  [{self.module_name}] 加载已爬取数据: {len(data)} 条")
                return data
            except Exception as e:
                print(f"  [{self.module_name}] 加载已有数据失败: {e}")
        return []
    
    def get_pages(self, use_cache: bool = True) -> List[Dict]:
        """获取页面列表（带缓存，避免重复 SMW API 调用被限流）"""
        if use_cache and self._pages_cache is not None:
            print(f"  [{self.module_name}] 使用缓存的页面列表: {len(self._pages_cache)} 个")
            return self._pages_cache
        self._pages_cache = self.extract_pages()
        return self._pages_cache
    
    def crawl(self, resume: bool = True) -> List[Dict]:
        """执行全量爬取
        
        Args:
            resume: 是否启用断点续爬
        
        Returns:
            所有爬取的结构化数据列表
        """
        # 步骤1: 获取页面列表 (带缓存)
        print(f"\n[{self.module_name}] 步骤1: 获取页面列表...")
        pages = self.get_pages(use_cache=True)
        print(f"[{self.module_name}] 共 {len(pages)} 个页面待爬取")
        
        # 步骤2: 断点续爬
        existing = self.load_existing() if resume else []
        if self._crawled_names:
            pages = [p for p in pages if p["name"] not in self._crawled_names]
            print(f"[{self.module_name}] 断点续爬: 还需爬取 {len(pages)} 个页面")
        
        # 步骤3: 逐个爬取
        results = existing.copy()
        for i, page in enumerate(pages):
            name = page["name"]
            url = page["url"]
            print(f"  [{self.module_name}] ({i+1}/{len(pages)}) {name}")
            
            try:
                data = self.parse_page(name, url)
                if data:
                    results.append(data)
                    print(f"      [OK] {name}")
                else:
                    print(f"      [SKIP] {name} 解析为空")
            except Exception as e:
                print(f"      [FAIL] {name}: {e}")
            
            # 每10条自动保存
            if (i + 1) % 10 == 0:
                self._autosave(results)
        
        # 步骤4: 最终保存
        self._autosave(results)
        print(f"\n[{self.module_name}] 爬取完成! 共 {len(results)} 条数据")
        return results
    
    def _autosave(self, results: List[Dict]):
        """自动保存到文件"""
        output_path = self.data_dir / self.output_file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    
    def get_progress(self) -> Dict:
        """获取爬取进度统计（使用缓存避免重复 API 调用）"""
        existing = self.load_existing()
        pages = self.get_pages(use_cache=True)
        return {
            "module": self.module_name,
            "total": len(pages),
            "crawled": len(existing),
            "remaining": len(pages) - len(existing),
        }
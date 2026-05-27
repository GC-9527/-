"""
基础爬虫类 - 提供通用的页面爬取、重试、速率限制功能
"""

import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib.parse import quote
from bs4 import BeautifulSoup

try:
    from config.settings import (
        CRAWL_DELAY,
        CRAWL_TIMEOUT,
        CRAWL_RETRY,
        CRAWL_HEADERS,
        WIKI_BASE_URL,
    )
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config.settings import (
        CRAWL_DELAY,
        CRAWL_TIMEOUT,
        CRAWL_RETRY,
        CRAWL_HEADERS,
        WIKI_BASE_URL,
    )


class BaseCrawler:
    """基础爬虫类，封装通用爬取逻辑"""

    def __init__(self, base_url: str = None, delay: float = None):
        self.base_url = base_url or WIKI_BASE_URL
        self.delay = delay if delay is not None else CRAWL_DELAY
        self.last_request_time = 0.0
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """创建带重试机制的 requests Session"""
        session = requests.Session()
        session.headers.update(CRAWL_HEADERS)

        # 配置重试策略 (429/500/502/503/504)
        retry_strategy = Retry(
            total=2,
            backoff_factor=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def _rate_limit(self):
        """速率限制：确保两次请求之间有足够的间隔"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self.last_request_time = time.time()

    def _fetch_with_retry(self, url: str, max_retries: int = 3, base_delay: float = 3.0) -> requests.Response:
        """带手动重试的页面请求，处理 567 等非标准限流状态码

        Args:
            url: 请求URL
            max_retries: 最大重试次数
            base_delay: 基础延迟（秒），每次重试翻倍

        Returns:
            requests.Response 对象

        Raises:
            requests.RequestException: 所有重试都失败时抛出
        """
        last_error = None
        for attempt in range(max_retries + 1):
            self._rate_limit()
            try:
                response = self.session.get(url, timeout=CRAWL_TIMEOUT)
                # 567 是 BWIKI 的限流状态码，需要等待后重试
                if response.status_code == 567:
                    wait = base_delay * (2 ** attempt)
                    print(f"      [RETRY] 567 限流, 第{attempt+1}次重试, 等待{wait:.0f}秒...")
                    if attempt >= max_retries:
                        raise requests.RequestException(
                            f"请求 {url} 返回 567 状态码, 已达最大重试次数({max_retries})"
                        )
                    time.sleep(wait)
                    continue
                # 404 表示页面不存在，直接返回，不重试
                if response.status_code == 404:
                    response.encoding = "utf-8"
                    return response
                response.raise_for_status()
                response.encoding = "utf-8"
                return response
            except requests.RequestException as e:
                last_error = e
                # 404 不重试
                if getattr(e, 'response', None) is not None and e.response.status_code == 404:
                    raise
                if attempt < max_retries:
                    wait = base_delay * (2 ** attempt)
                    print(f"      [RETRY] 请求失败: {e}, 第{attempt+1}次重试, 等待{wait:.0f}秒...")
                    time.sleep(wait)
        raise last_error

    def fetch_page(self, url: str) -> str:
        """爬取页面HTML内容

        Args:
            url: 页面URL（完整URL或相对于base_url的路径）

        Returns:
            页面的HTML字符串（UTF-8编码）

        Raises:
            requests.RequestException: 请求失败时抛出
        """
        # 如果传入的是相对路径，拼接完整URL
        if not url.startswith("http"):
            if url.startswith("/"):
                url = self.base_url.rstrip("/") + url
            else:
                url = self.base_url + url

        response = self._fetch_with_retry(url)
        return response.text

    def fetch_soup(self, url: str) -> BeautifulSoup:
        """爬取页面并返回 BeautifulSoup 对象

        Args:
            url: 页面URL

        Returns:
            BeautifulSoup 解析后的对象
        """
        html = self.fetch_page(url)
        return BeautifulSoup(html, "html.parser")

    def fetch_wikitext(self, page_name: str) -> str:
        """通过 MediaWiki API 获取页面的原始 wikitext

        使用 ?action=raw 端点，避免 HTML 渲染中丢失数据（如 JS 动态填充的 stats）

        Args:
            page_name: 页面名称（如 "迪莫"），不需要 URL 编码

        Returns:
            页面的原始 wikitext 字符串
        """
        encoded_name = quote(page_name)
        url = f"{self.base_url}index.php?title={encoded_name}&action=raw"
        response = self._fetch_with_retry(url)
        return response.text

    def safe_extract(self, element, default: str = "") -> str:
        """安全地从 BeautifulSoup 元素中提取文本

        Args:
            element: BeautifulSoup 元素或 None
            default: 默认返回值

        Returns:
            提取的文本，去除首尾空白
        """
        if element is None:
            return default
        return element.get_text(strip=True)
"""家具图鉴爬虫模块 - 基于 ModuleCrawler 的可扩展架构

支持:
  - 全量爬取 BWIKI 家具图鉴中的所有家具
  - 两种页面列表获取方式: SMW API / HTML 链接提取
  - wikitext 解析提取完整家具信息
  - 断点续爬
"""
import re
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import unquote

from crawler.base_crawler import BaseCrawler
from crawler.base_crawler_v2 import ModuleCrawler, SMWListCrawler
from crawler.utils import parse_wikitext_furniture_info, extract_links_from_local_html


# 家具 SMW 查询: 所有分类为"家具"的页面
FURNITURE_QUERY = "[[分类:家具]]"

# 家具图鉴页面 URL
FURNITURE_INDEX_URL = "https://wiki.biligame.com/rocom/%E5%AE%B6%E5%85%B7%E5%9B%BE%E9%89%B4"


class FurnitureCrawler(ModuleCrawler):
    """家具图鉴爬虫

    用法:
        from crawler.base_crawler import BaseCrawler
        bc = BaseCrawler()
        crawler = FurnitureCrawler(bc)
        furnitures = crawler.crawl(resume=True)
        # furnitures 保存到 data/processed/furnitures_all.json
    """

    module_name = "furniture"
    output_file = "furnitures_all.json"

    def extract_pages(self) -> List[Dict]:
        """获取所有家具页面列表

        优先级: 本地HTML > 在线HTML > SMW API
        """
        # 方法1: 优先尝试本地 HTML（避免触发限流）
        local_html_path = Path(__file__).parent.parent / "data" / "Wiki" / "Raw" / "家具图鉴.html"
        if local_html_path.exists():
            print(f"  [{self.module_name}] 尝试从本地 HTML 提取...")
            pages = extract_links_from_local_html(str(local_html_path), verbose=True)
            if pages:
                print(f"  [{self.module_name}] 本地 HTML 提取到 {len(pages)} 个家具页面")
                return pages

        # 方法2: 在线 HTML 链接提取
        print(f"  [{self.module_name}] 尝试从在线 HTML 提取...")
        html_pages = self._extract_pages_from_html()
        if html_pages:
            print(f"  [{self.module_name}] 在线 HTML 提取到 {len(html_pages)} 个家具页面")
            return html_pages

        # 方法3: SMW API
        print(f"  [{self.module_name}] 尝试 SMW API 获取页面列表...")
        smw_pages = list(self.list_crawler.fetch_all_pages(
            FURNITURE_QUERY, max_pages=100
        ))
        print(f"  [{self.module_name}] SMW API 获取到 {len(smw_pages)} 个家具页面")
        return smw_pages

    def _extract_pages_from_html(self) -> List[Dict]:
        """从家具图鉴 HTML 页面提取所有家具链接

        解析 HTML 中的 <a> 标签，提取家具页面 URL 和名称。
        """
        print(f"  [{self.module_name}] 获取家具图鉴 HTML: {FURNITURE_INDEX_URL}")
        try:
            html = self.bc.fetch_page(FURNITURE_INDEX_URL)
        except Exception as e:
            print(f"  [{self.module_name}] HTML 获取失败: {e}")
            return []

        # 提取所有指向 /rocom/ 的链接
        link_pattern = re.compile(
            r'href="/rocom/([^"]+)"[^>]*title="([^"]+)"'
        )
        matches = link_pattern.findall(html)

        pages = []
        seen = set()
        for href_part, title in matches:
            # 跳过非家具页面: 特殊页面/MediaWiki/模板等
            skip_keywords = [
                "分类:", "模板:", "Template:", "特殊:", "文件:", "MediaWiki:",
                "家具图鉴", "index.php", "widget:", "Widget:", "Gadget",
            ]
            if any(skip in href_part or skip in title for skip in skip_keywords):
                continue

            url = f"https://wiki.biligame.com/rocom/{href_part}"
            name = unquote(href_part)

            if url not in seen:
                seen.add(url)
                pages.append({"name": name, "url": url})

        print(f"  [{self.module_name}] HTML 提取到 {len(pages)} 个家具页面")
        return pages

    def parse_page(self, name: str, url: str) -> Optional[Dict]:
        """解析单个家具页面的 wikitext

        先尝试通过 URL 提取页面名称获取 wikitext,
        失败则尝试直接用家具名称获取。
        """
        # 从 URL 提取页面名
        try:
            url_path = url.split("/rocom/")[-1] if "/rocom/" in url else name
            url_page_name = unquote(url_path)
        except Exception:
            url_page_name = name

        # 尝试获取 wikitext (先用 URL 提取名，再用原始名)
        wikitext = None
        for try_name in [url_page_name, name]:
            try:
                wikitext = self.bc.fetch_wikitext(try_name)
                if wikitext:
                    break
            except Exception:
                continue

        if not wikitext:
            # wikitext 获取失败，返回最小信息
            return {
                "name": name,
                "url": url,
                "raw_name": name,
            }

        # 解析 wikitext 中的 {{家具信息}} 模板
        info = parse_wikitext_furniture_info(wikitext, verbose=True)

        # 确保基础字段存在
        info["url"] = url
        info["raw_name"] = name  # 保留原始页面名

        # 如果 wikitext 中没有名称字段，使用 URL 提取的名称
        if not info.get("name"):
            info["name"] = name

        return info


# 方便外部直接导入和使用的工厂函数
def create_furniture_crawler() -> FurnitureCrawler:
    """创建家具爬虫实例"""
    bc = BaseCrawler()
    return FurnitureCrawler(bc)


if __name__ == "__main__":
    # 独立运行爬虫
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    resume = "--no-resume" not in sys.argv
    crawler = create_furniture_crawler()

    # 显示进度
    progress = crawler.get_progress()
    print(f"家具爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")

    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n爬取完成! 共 {len(results)} 个家具")

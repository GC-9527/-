"""道具图鉴爬虫模块 - 基于 ModuleCrawler 的可扩展架构

支持:
  - 全量爬取 BWIKI 道具图鉴中的所有道具
  - 两种页面列表获取方式: SMW API / HTML 链接提取
  - wikitext 解析提取完整道具信息
  - 按分类过滤和统计
  - 断点续爬
"""
import re
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import unquote

from crawler.base_crawler import BaseCrawler
from crawler.base_crawler_v2 import ModuleCrawler, SMWListCrawler
from crawler.utils import parse_wikitext_item_info


# 道具 SMW 查询: 所有分类为"道具"的页面
ITEM_QUERY = "[[分类:道具]]"

# 道具图鉴页面 URL
ITEM_INDEX_URL = "https://wiki.biligame.com/rocom/%E9%81%93%E5%85%B7%E5%9B%BE%E9%89%B4"

# 道具主分类 (对应道具图鉴页面的筛选标签)
ITEM_CATEGORIES = ["咕噜球", "材料", "重要", "任务"]


class ItemCrawler(ModuleCrawler):
    """道具图鉴爬虫

    用法:
        from crawler.base_crawler import BaseCrawler
        bc = BaseCrawler()
        crawler = ItemCrawler(bc)
        items = crawler.crawl(resume=True)
        # items 保存到 data/processed/items_all.json
    """

    module_name = "item"
    output_file = "items_all.json"

    def extract_pages(self) -> List[Dict]:
        """获取所有道具页面列表
        
        优先使用 SMW API，如果 SMW API 分页异常则使用 HTML 链接提取
        """
        print(f"  [{self.module_name}] 尝试 SMW API 获取页面列表...")
        
        # 方法1: SMW API (获取前100个，检测是否有重复)
        smw_pages = list(self.list_crawler.fetch_all_pages(
            ITEM_QUERY, max_pages=100
        ))
        
        # 检测 SMW 分页是否循环 (前50个和后50个完全相同的比例)
        if len(smw_pages) >= 100:
            first_50 = {p["url"] for p in smw_pages[:50]}
            last_50 = {p["url"] for p in smw_pages[50:100]}
            overlap = len(first_50 & last_50)
            if overlap > 25:  # 超过50%重复 -> SMW 分页异常
                print(f"  [{self.module_name}] SMW 分页循环 (重复率 {overlap}/50), 改用 HTML 链接提取...")
                return self._extract_pages_from_html()
        
        print(f"  [{self.module_name}] SMW API 获取到 {len(smw_pages)} 个道具页面")
        return smw_pages
    
    def _extract_pages_from_html(self) -> List[Dict]:
        """从道具图鉴 HTML 页面提取所有道具链接
        
        解析 HTML 中的 <a> 标签，提取道具页面 URL 和名称。
        """
        print(f"  [{self.module_name}] 获取道具图鉴 HTML: {ITEM_INDEX_URL}")
        try:
            html = self.bc.fetch_page(ITEM_INDEX_URL)
        except Exception as e:
            print(f"  [{self.module_name}] HTML 获取失败: {e}")
            return []
        
        # 提取所有指向 /rocom/ 的链接
        link_pattern = re.compile(
            r'href="(/rocom/[^"]+)"[^>]*title="([^"]+)"'
        )
        matches = link_pattern.findall(html)
        
        pages = []
        seen = set()
        for href, title in matches:
            # 跳过非道具页面: 特殊页面/MediaWiki/模板等
            skip_patterns = [
                "分类:", "模板:", "Template:", "特殊:", "文件:", "MediaWiki:",
                "%E9%81%93%E5%85%B7%E5%9B%BE%E9%89%B4",  # 道具图鉴自己
                "index.php", "widget:", "Widget:", "Gadget",
            ]
            if any(skip in href for skip in skip_patterns):
                continue
            
            url = f"https://wiki.biligame.com{href}"
            name = unquote(href.split("/rocom/")[-1]) if "/rocom/" in href else title
            
            if url not in seen:
                seen.add(url)
                pages.append({"name": name, "url": url})
        
        print(f"  [{self.module_name}] HTML 提取到 {len(pages)} 个道具页面")
        return pages

    def parse_page(self, name: str, url: str) -> Optional[Dict]:
        """解析单个道具页面的 wikitext

        先尝试通过 URL 提取页面名称获取 wikitext,
        失败则尝试直接用道具名称获取。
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

        # 解析 wikitext 中的 {{物品信息}} 模板
        info = parse_wikitext_item_info(wikitext, verbose=True)

        # 确保基础字段存在
        info["url"] = url
        info["raw_name"] = name  # 保留原始页面名

        # 如果 wikitext 中没有名称字段，使用 URL 提取的名称
        if not info.get("name"):
            info["name"] = name

        return info

    def get_by_category(self, category: str) -> List[Dict]:
        """按主分类过滤道具

        Args:
            category: 主分类名 (咕噜球/材料/重要/任务)
        """
        items = self.load_existing()
        return [i for i in items if i.get("main_category") == category]

    def get_category_stats(self) -> Dict[str, int]:
        """获取各分类统计"""
        items = self.load_existing()
        stats = {}
        for cat in ITEM_CATEGORIES:
            stats[cat] = sum(1 for i in items if i.get("main_category") == cat)
        # 未分类的
        stats["其他"] = sum(
            1 for i in items
            if i.get("main_category") not in ITEM_CATEGORIES
        )
        return stats


# 方便外部直接导入和使用的工厂函数
def create_item_crawler() -> ItemCrawler:
    """创建道具爬虫实例"""
    bc = BaseCrawler()
    return ItemCrawler(bc)


if __name__ == "__main__":
    # 独立运行爬虫
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    resume = "--no-resume" not in sys.argv
    crawler = create_item_crawler()

    # 显示进度
    progress = crawler.get_progress()
    print(f"道具爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")

    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n爬取完成! 共 {len(results)} 个道具")

        # 分类统计
        stats = crawler.get_category_stats()
        print("\n分类统计:")
        for cat, count in stats.items():
            print(f"  {cat}: {count}")
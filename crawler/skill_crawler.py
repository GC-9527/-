"""技能图鉴爬虫模块 - 基于 ModuleCrawler 的可扩展架构

支持:
  - 全量爬取 BWIKI 技能图鉴中的所有技能
  - SMW API / HTML 链接提取双方案获取页面列表
  - wikitext 解析提取完整技能信息
  - 按属性和类别过滤和统计
  - 断点续爬
"""
import re
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import unquote

from crawler.base_crawler import BaseCrawler
from crawler.base_crawler_v2 import ModuleCrawler
from crawler.utils import parse_wikitext_skill_info


# 技能 SMW 查询: 所有分类为"技能"的页面
SKILL_QUERY = "[[分类:技能]]"

# 技能图鉴页面 URL
SKILL_INDEX_URL = "https://wiki.biligame.com/rocom/%E6%8A%80%E8%83%BD%E5%9B%BE%E9%89%B4"

# 技能类别 (对应技能图鉴页面的筛选标签)
SKILL_CATEGORIES = ["物攻", "魔攻", "防御", "状态"]

# 技能属性列表 (19种)
SKILL_ATTRIBUTES = [
    "普通", "草", "火", "水", "光", "地", "冰", "龙",
    "电", "毒", "虫", "武", "翼", "萌", "幽", "恶", "机械", "幻",
]


class SkillCrawler(ModuleCrawler):
    """技能图鉴爬虫

    用法:
        from crawler.base_crawler import BaseCrawler
        bc = BaseCrawler()
        crawler = SkillCrawler(bc)
        skills = crawler.crawl(resume=True)
        # skills 保存到 data/processed/skills_all.json
    """

    module_name = "skill"
    output_file = "skills_all.json"

    def extract_pages(self) -> List[Dict]:
        """获取所有技能页面列表

        优先使用 SMW API，如果 SMW API 分页异常则使用 HTML 链接提取
        """
        print(f"  [{self.module_name}] 尝试 SMW API 获取页面列表...")

        # 方法1: SMW API (获取前100个，检测是否有重复)
        smw_pages = list(self.list_crawler.fetch_all_pages(
            SKILL_QUERY, max_pages=100
        ))

        # 检测 SMW 分页是否循环 (前50个和后50个完全相同的比例)
        if len(smw_pages) >= 100:
            first_50 = {p["url"] for p in smw_pages[:50]}
            last_50 = {p["url"] for p in smw_pages[50:100]}
            overlap = len(first_50 & last_50)
            if overlap > 25:  # 超过50%重复 -> SMW 分页异常
                print(f"  [{self.module_name}] SMW 分页循环 (重复率 {overlap}/50), 改用 HTML 链接提取...")
                return self._extract_pages_from_html()

        print(f"  [{self.module_name}] SMW API 获取到 {len(smw_pages)} 个技能页面")
        return smw_pages

    def _extract_pages_from_html(self) -> List[Dict]:
        """从技能图鉴 HTML 页面提取所有技能链接

        解析 HTML 中的 <a> 标签，提取技能页面 URL 和名称。
        """
        print(f"  [{self.module_name}] 获取技能图鉴 HTML: {SKILL_INDEX_URL}")
        try:
            html = self.bc.fetch_page(SKILL_INDEX_URL)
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
            # 跳过非技能页面: 特殊页面/MediaWiki/模板/分类等
            skip_patterns = [
                "分类:", "模板:", "Template:", "特殊:", "文件:", "MediaWiki:",
                "%E6%8A%80%E8%83%BD%E5%9B%BE%E9%89%B4",  # 技能图鉴自己
                "index.php", "widget:", "Widget:", "Gadget",
            ]
            if any(skip in href for skip in skip_patterns):
                continue

            url = f"https://wiki.biligame.com{href}"
            name = unquote(href.split("/rocom/")[-1]) if "/rocom/" in href else title

            if url not in seen:
                seen.add(url)
                pages.append({"name": name, "url": url})

        print(f"  [{self.module_name}] HTML 提取到 {len(pages)} 个技能页面")
        return pages

    def parse_page(self, name: str, url: str) -> Optional[Dict]:
        """解析单个技能页面的 wikitext

        先尝试通过 URL 提取页面名称获取 wikitext,
        失败则尝试直接用技能名称获取。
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

        # 解析 wikitext 中的 {{技能信息}} 模板
        info = parse_wikitext_skill_info(wikitext, verbose=True)

        # 确保基础字段存在
        info["url"] = url
        info["raw_name"] = name  # 保留原始页面名

        # 如果 wikitext 中没有名称字段，使用 URL 提取的名称
        if not info.get("name"):
            info["name"] = name

        return info

    def get_by_category(self, category: str) -> List[Dict]:
        """按技能类别过滤

        Args:
            category: 技能类别 (物攻/魔攻/防御/状态)
        """
        skills = self.load_existing()
        return [s for s in skills if s.get("category") == category]

    def get_by_attribute(self, attribute: str) -> List[Dict]:
        """按属性过滤技能

        Args:
            attribute: 属性名 (普通/草/火/水/...)
        """
        skills = self.load_existing()
        return [s for s in skills if s.get("attribute") == attribute]

    def get_category_stats(self) -> Dict[str, int]:
        """获取各技能类别统计"""
        skills = self.load_existing()
        stats = {}
        for cat in SKILL_CATEGORIES:
            stats[cat] = sum(1 for s in skills if s.get("category") == cat)
        stats["其他"] = sum(
            1 for s in skills
            if s.get("category") not in SKILL_CATEGORIES
        )
        return stats

    def get_attribute_stats(self) -> Dict[str, int]:
        """获取各属性统计"""
        skills = self.load_existing()
        stats = {}
        for attr in SKILL_ATTRIBUTES:
            count = sum(1 for s in skills if s.get("attribute") == attr)
            if count > 0:
                stats[attr] = count
        stats["其他"] = sum(
            1 for s in skills
            if s.get("attribute") not in SKILL_ATTRIBUTES
        )
        return stats


# 方便外部直接导入和使用的工厂函数
def create_skill_crawler() -> SkillCrawler:
    """创建技能爬虫实例"""
    bc = BaseCrawler()
    return SkillCrawler(bc)


if __name__ == "__main__":
    # 独立运行爬虫
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    resume = "--no-resume" not in sys.argv
    crawler = create_skill_crawler()

    # 显示进度
    progress = crawler.get_progress()
    print(f"技能爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")

    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n爬取完成! 共 {len(results)} 个技能")

        # 分类统计
        stats = crawler.get_category_stats()
        print("\n类别统计:")
        for cat, count in stats.items():
            print(f"  {cat}: {count}")
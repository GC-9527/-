
"""检查wikitext里的进化信息"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_graph import load_and_build_kg
from config.settings import PROJECT_ROOT
import requests
from crawler.base_crawler import BaseCrawler

crawler = BaseCrawler()

# 检查几个精灵的wikitext
pokemon_names = ["喵喵", "喵呜", "魔力猫"]
pokemon_urls = [
    "https://wiki.biligame.com/rocom/%E5%96%B%E5%96%B",
    "https://wiki.biligame.com/rocom/%E5%96%B%E5%91%9C",
    "https://wiki.biligame.com/rocom/%E9%AD%94%E5%8A%9B%E7%8C%AB"
]

for name, url in zip(pokemon_names, pokemon_urls):
    print("\n" + "="*60)
    print(f"检查精灵: {name}")
    print("="*60)
    
    raw_url = url + "?action=raw"
    try:
        wikitext = crawler.fetch_wikitext(url)
        print(f"\nWikitext前1000字符:\n")
        print(wikitext[:1000])
    except Exception as e:
        print(f"获取失败: {e}")

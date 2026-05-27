"""统一爬取服装、家具、精灵果实数据

运行所有三个爬虫模块，支持单独或批量爬取
"""
import sys
from pathlib import Path

# 确保可以导入项目模块
sys.path.insert(0, str(Path(__file__).parent))

from crawler.clothing_crawler import create_clothing_crawler
from crawler.furniture_crawler import create_furniture_crawler
from crawler.fruit_crawler import create_fruit_crawler


def crawl_clothing(resume=True):
    """爬取服装数据"""
    print("\n" + "="*60)
    print("开始爬取服装数据".center(60))
    print("="*60)
    crawler = create_clothing_crawler()
    progress = crawler.get_progress()
    print(f"服装爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")
    
    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n服装爬取完成! 共 {len(results)} 个服装")
    else:
        print("\n服装数据已完整，无需爬取")
    print("="*60 + "\n")


def crawl_furniture(resume=True):
    """爬取家具数据"""
    print("\n" + "="*60)
    print("开始爬取家具数据".center(60))
    print("="*60)
    crawler = create_furniture_crawler()
    progress = crawler.get_progress()
    print(f"家具爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")
    
    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n家具爬取完成! 共 {len(results)} 个家具")
    else:
        print("\n家具数据已完整，无需爬取")
    print("="*60 + "\n")


def crawl_fruit(resume=True):
    """爬取精灵果实数据"""
    print("\n" + "="*60)
    print("开始爬取精灵果实数据".center(60))
    print("="*60)
    crawler = create_fruit_crawler()
    progress = crawler.get_progress()
    print(f"精灵果实爬虫进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")
    
    if progress["remaining"] > 0:
        results = crawler.crawl(resume=resume)
        print(f"\n精灵果实爬取完成! 共 {len(results)} 个精灵果实")
    else:
        print("\n精灵果实数据已完整，无需爬取")
    print("="*60 + "\n")


def crawl_all(resume=True):
    """爬取所有三类数据"""
    print("\n" + "="*60)
    print("开始批量爬取服装、家具、精灵果实数据".center(60))
    print("="*60)
    
    crawl_clothing(resume)
    crawl_furniture(resume)
    crawl_fruit(resume)
    
    print("\n" + "="*60)
    print("所有数据爬取完成!".center(60))
    print("="*60)


if __name__ == "__main__":
    resume = "--no-resume" not in sys.argv
    
    if len(sys.argv) > 1:
        # 支持单独指定爬取类型
        target = sys.argv[1].lower()
        
        if target == "clothing":
            crawl_clothing(resume)
        elif target == "furniture":
            crawl_furniture(resume)
        elif target == "fruit":
            crawl_fruit(resume)
        elif target == "all":
            crawl_all(resume)
        else:
            print(f"未知参数: {sys.argv[1]}")
            print("用法:")
            print("  python crawl_all_items.py [all|clothing|furniture|fruit] [--no-resume]")
    else:
        # 默认爬取所有
        crawl_all(resume)

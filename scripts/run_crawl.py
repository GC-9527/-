"""
批量爬取脚本 - 爬取精灵图鉴中所有精灵的详细数据
用法:
    python scripts/run_crawl.py              # 爬取全部精灵（断点续爬）
    python scripts/run_crawl.py --limit 5    # 测试模式：只爬取前5只
    python scripts/run_crawl.py --save-raw   # 同时保存原始HTML
    python scripts/run_crawl.py --no-resume  # 重新爬取，不使用断点续爬
"""

import sys
import os
import argparse

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.pokemon_crawler import PokemonBatchCrawler


def main():
    parser = argparse.ArgumentParser(description="批量爬取精灵数据")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="限制爬取数量（用于测试），默认爬取全部",
    )
    parser.add_argument(
        "--save-raw",
        action="store_true",
        help="同时保存原始HTML文件",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=None,
        help="请求间隔（秒），默认使用配置文件中的值",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="不使用断点续爬，重新开始爬取",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("洛克王国:世界 - 精灵数据批量爬虫")
    print("=" * 60)

    batch_crawler = PokemonBatchCrawler(delay=args.delay)
    all_pokemon = batch_crawler.crawl_all(
        save_raw=args.save_raw,
        limit=args.limit,
        resume=not args.no_resume,
    )

    print("\n" + "=" * 60)
    print("爬取完成!")
    print(f"共爬取 {len(all_pokemon)} 只精灵的数据")
    print("=" * 60)


if __name__ == "__main__":
    main()
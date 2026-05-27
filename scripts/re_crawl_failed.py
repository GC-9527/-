"""重新爬取失败的精灵 - 从图鉴页重新获取列表并对比已有数据"""
import sys
import json
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.base_crawler import BaseCrawler
from crawler.pokemon_crawler import PokemonListCrawler, PokemonDetailCrawler
from processor.data_storage import save_all
from config.settings import PROJECT_ROOT, WIKI_INDEX_URL


def re_crawl():
    data_dir = Path(PROJECT_ROOT) / "data" / "processed"

    # 步骤1: 重新获取完整精灵列表（465个链接）
    print("步骤1: 获取完整精灵列表...")
    base = BaseCrawler(delay=3.0)
    list_crawler = PokemonListCrawler(base)
    all_links = list_crawler.extract_pokemon_links(WIKI_INDEX_URL)
    print(f"  图鉴页共 {len(all_links)} 个精灵\n")

    # 步骤2: 加载已有数据
    all_file = data_dir / "pokemon_all.json"
    existing = []
    if all_file.exists():
        with open(all_file, "r", encoding="utf-8") as f:
            existing = json.load(f)
    print(f"步骤2: 已有 {len(existing)} 个精灵数据")

    # 去重（按URL和名称）
    existing_urls = {p["url"] for p in existing}
    existing_names = {p["name"] for p in existing}
    to_crawl = [(name, url) for name, url in all_links if url not in existing_urls and name not in existing_names]
    print(f"  需要重爬: {len(to_crawl)} 个\n")

    if not to_crawl:
        print("所有精灵已爬取完毕！")
        return

    # 步骤3: 开始重爬
    print(f"步骤3: 开始重爬 {len(to_crawl)} 个精灵（间隔 3s + 567 重试）...\n")
    detail_crawler = PokemonDetailCrawler(base)
    new_pokemon = []
    failed = []
    success = 0

    for i, (name, url) in enumerate(to_crawl, 1):
        print(f"[{i}/{len(to_crawl)}] {name}")
        try:
            info = detail_crawler.crawl(name, url)
            if info.get("stats") or info.get("skills"):
                new_pokemon.append(info)
                success += 1
            else:
                failed.append({"name": name, "url": url, "error": "数据不完整"})
        except Exception as e:
            failed.append({"name": name, "url": url, "error": str(e)})
            print(f"  [FAIL] {e}")

        # 每10个保存
        if i % 10 == 0:
            all_data = existing + new_pokemon
            save_all(all_data, failed)

    # 最终保存
    all_data = existing + new_pokemon
    save_all(all_data, failed)

    print(f"\n{'='*60}")
    print(f"重爬完成! 成功: {success}/{len(to_crawl)}")
    print(f"总计精灵: {len(all_data)}")
    print(f"{'='*60}")


if __name__ == "__main__":
    re_crawl()
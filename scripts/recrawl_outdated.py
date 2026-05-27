import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.pokemon_crawler import PokemonDetailCrawler
from crawler.base_crawler import BaseCrawler
from config.settings import PROCESSED_DATA_DIR
from processor.data_storage import save_all

def main():
    print("="*70)
    print("重新爬取过期精灵数据")
    print("="*70)

    # 1. 读取现有的完整数据
    pokemon_all_path = Path(PROCESSED_DATA_DIR) / "pokemon_all.json"
    with open(pokemon_all_path, "r", encoding="utf-8") as f:
        existing_pokemon = json.load(f)
    print(f"现有精灵: {len(existing_pokemon)} 个")

    # 2. 读取过期精灵列表
    outdated_path = Path(PROCESSED_DATA_DIR) / "pokemon_outdated.json"
    with open(outdated_path, "r", encoding="utf-8") as f:
        outdated = json.load(f)
    print(f"需要重新爬取: {len(outdated)} 个")

    # 3. 创建爬虫
    base_crawler = BaseCrawler()
    crawler = PokemonDetailCrawler(base_crawler)
    failed = []

    # 4. 重新爬取
    print(f"\n开始重新爬取...")
    updated_count = 0
    for i, target in enumerate(outdated, 1):
        print(f"\n[{i}/{len(outdated)}] 正在爬取: {target['name']}")
        try:
            data = crawler.crawl(target["name"], target["url"])
            if data:
                # 更新现有数据
                for j, p in enumerate(existing_pokemon):
                    if p["name"] == data["name"]:
                        existing_pokemon[j] = data
                        updated_count += 1
                        print(f"  [OK] 更新成功")
                        break
            else:
                failed.append(target)
                print(f"  [FAIL] 爬取失败")
        except Exception as e:
            failed.append(target)
            print(f"  [ERROR] {e}")

    # 5. 保存更新后的数据
    print(f"\n{'='*70}")
    print(f"爬取完成: 更新 {updated_count} 个, 失败 {len(failed)} 个")
    print(f"{'='*70}")

    save_all(existing_pokemon, failed)

    print(f"\n数据已保存!")

if __name__ == "__main__":
    main()

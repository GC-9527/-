"""============================================================================
  技能图鉴全量爬取脚本
  使用 ModuleCrawler 架构爬取 BWIKI 所有技能基本信息
  支持断点续爬，每20条自动保存
  ============================================================================"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.base_crawler import BaseCrawler
from crawler.skill_crawler import SkillCrawler


def main():
    print("=" * 60)
    print("  技能图鉴全量爬取")
    print("=" * 60)

    bc = BaseCrawler()
    crawler = SkillCrawler(bc)

    # 显示进度
    progress = crawler.get_progress()
    print(f"\n当前进度: {progress['crawled']}/{progress['total']} "
          f"(剩余 {progress['remaining']})")

    if progress["remaining"] == 0:
        print("\n所有技能已爬取完成! 无需重复爬取。")
        return

    # 执行爬取
    print(f"\n开始爬取 {progress['remaining']} 个技能...")
    print(f"提示: 每10条自动保存，可随时 Ctrl+C 中断后恢复\n")

    results = crawler.crawl(resume=True)

    # 输出统计
    print("\n" + "=" * 60)
    print("  爬取完成! 统计信息")
    print("=" * 60)
    print(f"  总计: {len(results)} 个技能")

    # 类别统计
    cat_stats = crawler.get_category_stats()
    print(f"\n  技能类别分布:")
    for cat, count in cat_stats.items():
        pct = count / len(results) * 100 if results else 0
        print(f"    {cat}: {count} ({pct:.1f}%)")

    # 属性统计 (Top 10)
    attr_stats = crawler.get_attribute_stats()
    print(f"\n  属性分布 (Top 10):")
    top_attrs = sorted(attr_stats.items(), key=lambda x: -x[1])[:10]
    for attr, count in top_attrs:
        print(f"    {attr}: {count}")

    # 字段完整率
    fields = ["name", "attribute", "category", "power", "energy_cost",
              "effect", "description", "version"]
    print(f"\n  字段完整率:")
    for field in fields:
        count = sum(1 for r in results if r.get(field))
        pct = count / len(results) * 100 if results else 0
        print(f"    {field}: {count}/{len(results)} ({pct:.1f}%)")

    print(f"\n数据已保存到: {crawler.data_dir / crawler.output_file}")


if __name__ == "__main__":
    main()
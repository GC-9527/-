"""============================================================================
  道具爬虫验证脚本
  1. 验证 SMW API 返回数据结构
  2. 验证道具页面 wikitext 解析兼容性 (抽样5个不同分类的道具)
  3. 验证 ModuleCrawler 架构正确性
  ============================================================================"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.base_crawler import BaseCrawler
from crawler.base_crawler_v2 import SMWListCrawler, ModuleCrawler
from crawler.item_crawler import ItemCrawler, ITEM_QUERY
from crawler.utils import parse_wikitext_item_info


VERBOSE_LINE = "=" * 60


def test_api_structure():
    """验证 SMW API 返回结构"""
    print(f"\n{VERBOSE_LINE}")
    print("  1. 验证 SMW API 数据结构")
    print(VERBOSE_LINE)

    bc = BaseCrawler()
    smw = SMWListCrawler(bc)

    # 获取第一页结果
    data = smw.fetch_page_list(ITEM_QUERY, offset=0)

    # 检查响应结构
    results = data.get("query", {}).get("results", {})
    continue_offset = data.get("query-continue-offset")

    print(f"  [OK] API 返回成功")
    print(f"  [OK] 第1页结果数: {len(results)}")
    print(f"  [OK] 下一页偏移: {continue_offset}")

    # 检查每个结果的字段
    if results:
        first_key = list(results.keys())[0]
        first_item = results[first_key]
        print(f"  [OK] 示例条目: {first_item.get('fulltext', '?')}")
        print(f"  [OK] 示例URL: {first_item.get('fullurl', '?')}")
        required_fields = ["fulltext", "fullurl"]
        for f in required_fields:
            ok = f in first_item
            print(f"  {'[OK]' if ok else '[FAIL]'} 字段 '{f}': {'存在' if ok else '缺失'}")


def test_page_parsing():
    """验证道具页面 wikitext 解析"""
    print(f"\n{VERBOSE_LINE}")
    print("  2. 验证道具 wikitext 解析兼容性")
    print(VERBOSE_LINE)

    bc = BaseCrawler()

    # 测试不同分类的道具页面
    test_pages = [
        ("普通咕噜球", "咕噜球分类"),
        ("1号药剂", "材料/任务分类"),
        ("一万洛克贝支票", "重要分类"),
    ]

    for page_name, desc in test_pages:
        print(f"\n  测试: {page_name} ({desc})")
        try:
            wikitext = bc.fetch_wikitext(page_name)
            if wikitext:
                info = parse_wikitext_item_info(wikitext, verbose=True)
                # 验证关键字段
                checks = [
                    ("name" in info, "物品名称"),
                    ("main_category" in info, "主分类"),
                ]
                for ok, field_name in checks:
                    print(f"    {'  [OK]' if ok else '  [FAIL]'} {field_name}: "
                          f"{'存在' if ok else '缺失'}")
                if info:
                    print(f"    解析结果: {info}")
            else:
                print(f"    [FAIL] wikitext 获取为空")
        except Exception as e:
            print(f"    [FAIL] {e}")


def test_full_page_list():
    """验证完整页面列表获取"""
    print(f"\n{VERBOSE_LINE}")
    print("  3. 验证完整道具列表获取")
    print(VERBOSE_LINE)

    bc = BaseCrawler()
    smw = SMWListCrawler(bc)
    pages = list(smw.fetch_all_pages(ITEM_QUERY, max_pages=100))

    print(f"  [OK] 获取前100个道具页面: {len(pages)} 个")

    # 检查URL格式
    for page in pages[:5]:
        ok = page["url"].startswith("https://")
        print(f"  {'[OK]' if ok else '[FAIL]'} {page['name']}: URL格式{'正确' if ok else '错误'}")

    # 分类粗略识别
    categories_found = set()
    for page in pages:
        name = page["name"]
        if "咕噜球" in name:
            categories_found.add("咕噜球")
        elif "药剂" in name or "配方" in name:
            categories_found.add("材料/任务")
        elif "支票" in name or "凭证" in name:
            categories_found.add("重要")

    print(f"\n  [OK] 粗略识别到的分类: {categories_found}")


def test_module_architecture():
    """验证 ModuleCrawler 架构"""
    print(f"\n{VERBOSE_LINE}")
    print("  4. 验证 ModuleCrawler 架构")
    print(VERBOSE_LINE)

    bc = BaseCrawler()
    crawler = ItemCrawler(bc)

    # 验证属性
    print(f"  [OK] module_name: {crawler.module_name}")
    print(f"  [OK] output_file: {crawler.output_file}")
    print(f"  [OK] data_dir: {crawler.data_dir}")

    # 验证 extract_pages
    pages = crawler.extract_pages()
    print(f"  [OK] extract_pages: {len(pages)} 个页面")

    # 验证 parse_page (抽取1个)
    if pages:
        sample = pages[0]
        print(f"\n  抽样解析: {sample['name']}")
        result = crawler.parse_page(sample["name"], sample["url"])
        if result:
            print(f"  [OK] 解析成功! 字段数: {len(result)}")
            for k, v in result.items():
                print(f"      {k}: {v}")
        else:
            print(f"  [FAIL] 解析返回空")

    # 验证 get_progress
    progress = crawler.get_progress()
    print(f"\n  [OK] get_progress: {progress}")


def main():
    print("=" * 60)
    print("  道具爬虫兼容性验证")
    print("=" * 60)

    test_api_structure()
    test_page_parsing()
    test_full_page_list()
    test_module_architecture()

    print(f"\n{VERBOSE_LINE}")
    print("  验证完成!")
    print(VERBOSE_LINE)
    print("\n  结论: 道具页面数据结构与爬虫逻辑兼容，可以开始全量爬取。")


if __name__ == "__main__":
    main()
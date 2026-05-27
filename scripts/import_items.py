"""============================================================================
  道具数据导入脚本
  - 检查重复数据
  - 合并新道具数据
  - 保存到数据库
============================================================================="""
import json
import sys
from pathlib import Path
from typing import List, Dict, Tuple, Set

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import PROCESSED_DATA_DIR
from processor.data_storage import save_json


def load_items(file_path: Path) -> List[Dict]:
    """从文件加载道具数据"""
    if not file_path.exists():
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_duplicates(items: List[Dict]) -> Tuple[List[Dict], List[Dict], Dict[str, int]]:
    """查找重复数据

    Returns:
        (unique_items, duplicates, duplicate_stats)
    """
    seen_names: Set[str] = set()
    seen_urls: Set[str] = set()
    unique_items: List[Dict] = []
    duplicates: List[Dict] = []
    duplicate_stats: Dict[str, int] = {
        "name_duplicate": 0,
        "url_duplicate": 0,
        "total": 0
    }

    for item in items:
        name = item.get("name", "")
        url = item.get("url", "")
        is_duplicate = False

        # 按名称检查重复
        if name and name in seen_names:
            duplicate_stats["name_duplicate"] += 1
            is_duplicate = True

        # 按 URL 检查重复
        if url and url in seen_urls:
            duplicate_stats["url_duplicate"] += 1
            is_duplicate = True

        if is_duplicate:
            duplicate_stats["total"] += 1
            duplicates.append(item)
        else:
            if name:
                seen_names.add(name)
            if url:
                seen_urls.add(url)
            unique_items.append(item)

    return unique_items, duplicates, duplicate_stats


def merge_items(existing: List[Dict], new_items: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    """合并现有道具和新道具，避免重复

    Returns:
        (merged_items, skipped_duplicates)
    """
    existing_names = {item.get("name", "") for item in existing}
    existing_urls = {item.get("url", "") for item in existing}

    merged = existing.copy()
    skipped = []

    for item in new_items:
        name = item.get("name", "")
        url = item.get("url", "")

        if name in existing_names or url in existing_urls:
            skipped.append(item)
        else:
            merged.append(item)
            if name:
                existing_names.add(name)
            if url:
                existing_urls.add(url)

    return merged, skipped


def display_item_stats(items: List[Dict], title: str = "道具统计"):
    """显示道具数据统计"""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")
    print(f"  总计: {len(items)} 个道具")

    # 分类统计
    categories: Dict[str, int] = {}
    rarities: Dict[str, int] = {}

    for item in items:
        cat = item.get("main_category", "未知")
        rarity = item.get("rarity", "未知")
        categories[cat] = categories.get(cat, 0) + 1
        rarities[rarity] = rarities.get(rarity, 0) + 1

    print(f"\n  分类分布:")
    for cat, count in sorted(categories.items()):
        print(f"    {cat}: {count}")

    print(f"\n  稀有度分布:")
    for rarity, count in sorted(rarities.items()):
        print(f"    {rarity}: {count}")


def main():
    data_dir = Path(PROCESSED_DATA_DIR)
    items_file = data_dir / "items_all.json"
    backup_file = data_dir / "items_all_backup.json"

    print("=" * 60)
    print("  道具数据导入工具")
    print("=" * 60)

    # 1. 加载现有数据
    print(f"\n[1/5] 加载现有道具数据...")
    existing_items = load_items(items_file)
    print(f"  现有: {len(existing_items)} 个道具")

    # 2. 检查现有数据中的重复
    print(f"\n[2/5] 检查现有数据重复...")
    unique_existing, existing_duplicates, existing_dup_stats = find_duplicates(existing_items)

    if existing_dup_stats["total"] > 0:
        print(f"  发现 {existing_dup_stats['total']} 个重复项:")
        print(f"    - 名称重复: {existing_dup_stats['name_duplicate']}")
        print(f"    - URL 重复: {existing_dup_stats['url_duplicate']}")

        # 备份原数据
        print(f"  备份原数据到: {backup_file.name}")
        save_json(existing_items, backup_file)

        # 去重保存
        print(f"  去重后: {len(unique_existing)} 个道具")
        save_json(unique_existing, items_file)
        existing_items = unique_existing
    else:
        print(f"  现有数据无重复")

    # 3. 显示现有数据统计
    display_item_stats(existing_items, "现有道具统计")

    # 4. 确认是否需要导入新数据
    print(f"\n{'=' * 60}")
    print(f"  导入完成")
    print(f"{'=' * 60}")
    print(f"\n  数据已保存到: {items_file}")

    # 5. 加载 ItemDatabase 验证
    print(f"\n[验证] 加载 ItemDatabase 测试...")
    from data_query.database import ItemDatabase
    db = ItemDatabase(data_dir.parent)
    db.load_from_file(items_file)

    # 测试查询
    if db.item_list:
        sample_name = db.item_list[0].get("name", "")
        sample_item = db.get_item_by_name(sample_name)
        if sample_item:
            print(f"  测试查询 '{sample_name}': 成功")
            print(f"\n{db.get_item_summary(sample_item)}")

    print("\n" + "=" * 60)
    print("  所有操作完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()

"""
数据存储工具 - 按属性分类存储精灵数据
"""
import json
import os
import time
from pathlib import Path
from typing import List, Dict, Any

try:
    from config.settings import PROCESSED_DATA_DIR
except ImportError:
    # 项目根目录相对路径
    PROJECT_ROOT = Path(__file__).parent.parent
    PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"


def ensure_dir(path: Path) -> None:
    """确保目录存在，不存在则创建"""
    path.mkdir(parents=True, exist_ok=True)


def save_json(data: Any, file_path: Path, indent: int = 2, ensure_ascii: bool = False) -> None:
    """保存数据为 JSON 文件

    Args:
        data: 要保存的数据
        file_path: 保存路径
        indent: JSON 缩进
        ensure_ascii: 是否确保 ASCII（False 允许中文）
    """
    ensure_dir(file_path.parent)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=ensure_ascii, indent=indent)


def save_all_pokemon(all_pokemon: List[Dict]) -> None:
    """保存所有精灵的完整数据

    Args:
        all_pokemon: 所有精灵的数据列表
    """
    data_dir = Path(PROCESSED_DATA_DIR)
    save_json(all_pokemon, data_dir / "pokemon_all.json")
    print(f"[OK] 保存完整数据: pokemon_all.json ({len(all_pokemon)} 个精灵)")


def save_pokemon_index(all_pokemon: List[Dict]) -> None:
    """保存精灵索引（仅包含名称和 URL）

    Args:
        all_pokemon: 所有精灵的数据列表
    """
    index = [
        {
            "name": p["name"],
            "url": p["url"]
        }
        for p in all_pokemon
    ]
    data_dir = Path(PROCESSED_DATA_DIR)
    save_json(index, data_dir / "pokemon_index.json")
    print(f"[OK] 保存精灵索引: pokemon_index.json")


def save_stats_summary(all_pokemon: List[Dict]) -> None:
    """保存所有精灵的属性值汇总

    Args:
        all_pokemon: 所有精灵的数据列表
    """
    summary = {}
    for p in all_pokemon:
        if "stats" in p:
            summary[p["name"]] = p["stats"]
    data_dir = Path(PROCESSED_DATA_DIR)
    save_json(summary, data_dir / "stats_summary.json")
    print(f"[OK] 保存属性值汇总: stats_summary.json")


def group_pokemon_by_attribute(all_pokemon: List[Dict]) -> Dict[str, List[Dict]]:
    """按属性对精灵进行分组

    Args:
        all_pokemon: 所有精灵的数据列表

    Returns:
        {属性名: [精灵列表]} 的字典
    """
    groups: Dict[str, List[Dict]] = {}
    unknown_attr_name = "未知属性"

    for p in all_pokemon:
        attr = p.get("attribute", unknown_attr_name)
        if attr not in groups:
            groups[attr] = []
        groups[attr].append(p)

    return groups


def save_by_attribute(all_pokemon: List[Dict], verbose: bool = True) -> None:
    """按属性分类存储精灵数据

    会在 data/processed/attributes/ 目录下生成各个属性的 JSON 文件

    Args:
        all_pokemon: 所有精灵的数据列表
        verbose: 是否打印日志
    """
    if verbose:
        print(f"[INFO] 开始按属性分类保存...")
    
    start_total = time.time()
    data_dir = Path(PROCESSED_DATA_DIR)
    attr_dir = data_dir / "attributes"

    # 步骤1：分组
    start_group = time.time()
    groups = group_pokemon_by_attribute(all_pokemon)
    group_time = time.time() - start_group
    if verbose:
        print(f"[INFO] 分组完成: 共 {len(groups)} 个属性 (耗时: {group_time:.3f}s)")

    # 步骤2：逐个属性保存
    total_written = 0
    start_save = time.time()

    for attr_name, pokemon_list in groups.items():
        # 安全文件名
        safe_name = attr_name.replace("/", "_").replace("\\", "_")
        file_path = attr_dir / f"{safe_name}.json"

        # 属性文件数据格式
        file_data = {
            "attribute": attr_name,
            "count": len(pokemon_list),
            "pokemon": pokemon_list
        }

        # 保存该属性文件
        write_start = time.time()
        save_json(file_data, file_path)
        write_time = time.time() - write_start
        
        total_written += 1
        
        if verbose:
            print(f"[OK] [{total_written}/{len(groups)}] 按属性保存: {safe_name}.json ({len(pokemon_list)} 个精灵, 写入耗时: {write_time:.3f}s)")

    # 总耗时统计
    total_time = time.time() - start_total
    save_time = time.time() - start_save
    if verbose:
        print(f"[INFO] 按属性保存完成: 总计 {len(groups)} 个文件, 保存耗时: {save_time:.3f}s, 总耗时: {total_time:.3f}s")


def save_failed_pokemon(failed_list: List[Dict]) -> None:
    """保存爬取失败的精灵列表

    Args:
        failed_list: 失败的精灵列表
    """
    if not failed_list:
        return

    data_dir = Path(PROCESSED_DATA_DIR)
    save_json(failed_list, data_dir / "pokemon_failed.json")
    print(f"[WARN] 保存失败精灵: pokemon_failed.json ({len(failed_list)} 个)")


def save_all_items(all_items: List[Dict], category_name: str = "items") -> None:
    """保存所有物品类数据（服装、家具、果实等）

    Args:
        all_items: 所有物品的数据列表
        category_name: 分类名称（用于日志输出）
    """
    data_dir = Path(PROCESSED_DATA_DIR)
    file_name = f"{category_name}_all.json"
    save_json(all_items, data_dir / file_name)
    print(f"[OK] 保存完整数据: {file_name} ({len(all_items)} 个{category_name})")


def save_clothings(all_clothings: List[Dict]) -> None:
    """保存所有服装数据

    Args:
        all_clothings: 所有服装的数据列表
    """
    save_all_items(all_clothings, "clothings")


def save_furnitures(all_furnitures: List[Dict]) -> None:
    """保存所有家具数据

    Args:
        all_furnitures: 所有家具的数据列表
    """
    save_all_items(all_furnitures, "furnitures")


def save_fruits(all_fruits: List[Dict]) -> None:
    """保存所有精灵果实数据

    Args:
        all_fruits: 所有精灵果实的数据列表
    """
    save_all_items(all_fruits, "fruits")


def save_all(all_pokemon: List[Dict], failed_list: List[Dict] = None) -> None:
    """统一保存所有数据

    Args:
        all_pokemon: 成功的精灵列表
        failed_list: 失败的精灵列表
    """
    if failed_list is None:
        failed_list = []

    print(f"\n[INFO] ========== 开始保存所有数据 ==========")
    start_total = time.time()

    save_all_pokemon(all_pokemon)
    save_pokemon_index(all_pokemon)
    save_stats_summary(all_pokemon)
    save_by_attribute(all_pokemon)

    if failed_list:
        save_failed_pokemon(failed_list)

    total_time = time.time() - start_total
    print(f"[INFO] ========== 所有数据保存完成! 总耗时: {total_time:.3f}s ==========")

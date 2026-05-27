"""
数据同步脚本 - 同步服装、家具、果实数据到游戏数据库

这个脚本负责：
1. 加载服装、家具、果实数据
2. 验证数据完整性
3. 提供数据查询功能
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data_query.database import (
    FurnitureDatabase, FruitDatabase, ClothingDatabase
)


def sync_all_data():
    """同步所有数据到数据库"""
    print("=" * 80)
    print("洛克王国：世界 - 游戏数据同步")
    print("=" * 80)
    
    data_dir = PROJECT_ROOT / "data"
    
    # 1. 同步家具数据
    print("\n[1/3] 同步家具数据...")
    furniture_db = FurnitureDatabase(data_dir)
    furniture_db.load_from_file()
    print(f"[OK] 家具数据加载完成！共 {len(furniture_db.furniture_list)} 个家具")
    
    # 2. 同步精灵果实数据
    print("\n[2/3] 同步精灵果实数据...")
    fruit_db = FruitDatabase(data_dir)
    fruit_db.load_from_file()
    print(f"[OK] 精灵果实数据加载完成！共 {len(fruit_db.fruit_list)} 个精灵果实")
    
    # 3. 同步服装数据
    print("\n[3/3] 同步服装数据...")
    clothing_db = ClothingDatabase(data_dir)
    clothing_db.load_from_file()
    print(f"[OK] 服装数据加载完成！共 {len(clothing_db.clothing_list)} 个服装")
    
    return furniture_db, fruit_db, clothing_db


def demo_data_query(furniture_db, fruit_db, clothing_db):
    """演示数据查询功能"""
    print("\n" + "=" * 80)
    print("数据查询演示")
    print("=" * 80)
    
    # 演示家具查询
    print("\n【家具数据查询】")
    print(f"稀有度列表: {furniture_db.get_all_rarities()}")
    if furniture_db.furniture_list:
        first_furniture = furniture_db.furniture_list[0]
        print(f"\n第一个家具详情:")
        print(furniture_db.get_furniture_summary(first_furniture))
    
    # 演示精灵果实查询
    print("\n【精灵果实数据查询】")
    print(f"稀有度列表: {fruit_db.get_all_rarities()}")
    if fruit_db.fruit_list:
        first_fruit = fruit_db.fruit_list[0]
        print(f"\n第一个精灵果实详情:")
        print(fruit_db.get_fruit_summary(first_fruit))
    
    # 演示服装查询
    print("\n【服装数据查询】")
    print(f"稀有度列表: {clothing_db.get_all_rarities()}")
    if clothing_db.clothing_list:
        first_clothing = clothing_db.clothing_list[0]
        print(f"\n第一个服装详情:")
        print(clothing_db.get_clothing_summary(first_clothing))


def main():
    """主函数"""
    furniture_db, fruit_db, clothing_db = sync_all_data()
    
    # 演示查询功能
    demo_data_query(furniture_db, fruit_db, clothing_db)
    
    print("\n" + "=" * 80)
    print("[OK] 数据同步完成！")
    print("=" * 80)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

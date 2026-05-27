"""
洛克王国:世界 LLM Wiki - 项目启动脚本
自动检查并更新数据，启动知识库系统
"""

import sys
import os
from pathlib import Path
import json
from typing import Optional

# 确保项目根目录在路径中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

print("=" * 80)
print("洛克王国:世界 LLM Wiki 启动")
print("=" * 80)


def check_data_files(data_dir: Path) -> dict:
    """检查数据文件是否存在"""
    print("\n[检查数据文件]")
    
    data_status = {
        "pokemon_all": (data_dir / "processed" / "pokemon_all.json").exists(),
        "items_all": (data_dir / "processed" / "items_all.json").exists(),
        "type_relations": (data_dir / "processed" / "type_relations.json").exists(),
        "type_matrix": (data_dir / "processed" / "type_matrix.json").exists(),
    }
    
    print(f"  - 精灵数据: {'✓' if data_status['pokemon_all'] else '✗'}")
    print(f"  - 道具数据: {'✓' if data_status['items_all'] else '✗'}")
    print(f"  - 属性克制: {'✓' if data_status['type_relations'] else '✗'}")
    print(f"  - 克制矩阵: {'✓' if data_status['type_matrix'] else '✗'}")
    
    return data_status


def check_wiki_files(data_dir: Path) -> bool:
    """检查Obsidian Wiki文件是否存在"""
    print("\n[检查Obsidian Wiki]")
    
    wiki_dir = data_dir / "Wiki"
    entity_dir = wiki_dir / "entity"
    concept_dir = wiki_dir / "concept"
    
    wiki_exists = wiki_dir.exists()
    entity_exists = entity_dir.exists()
    concept_exists = concept_dir.exists()
    
    print(f"  - Wiki目录: {'✓' if wiki_exists else '✗'}")
    print(f"  - 实体目录: {'✓' if entity_exists else '✗'}")
    print(f"  - 概念目录: {'✓' if concept_exists else '✗'}")
    
    return wiki_exists and entity_exists and concept_exists


def load_data_info(data_dir: Path) -> dict:
    """加载数据文件信息"""
    print("\n[加载数据信息]")
    
    info = {}
    
    # 精灵数据
    pokemon_file = data_dir / "processed" / "pokemon_all.json"
    if pokemon_file.exists():
        with open(pokemon_file, 'r', encoding='utf-8') as f:
            pokemon_data = json.load(f)
            info['pokemon_count'] = len(pokemon_data)
            print(f"  - 精灵: {len(pokemon_data)} 只")
    
    # 道具数据
    items_file = data_dir / "processed" / "items_all.json"
    if items_file.exists():
        with open(items_file, 'r', encoding='utf-8') as f:
            items_data = json.load(f)
            info['items_count'] = len(items_data)
            print(f"  - 道具: {len(items_data)} 个")
    
    # 属性克制数据
    types_file = data_dir / "processed" / "type_relations.json"
    if types_file.exists():
        with open(types_file, 'r', encoding='utf-8') as f:
            types_data = json.load(f)
            info['types_count'] = len(types_data)
            print(f"  - 属性: {len(types_data)} 种")
    
    return info


def initialize_databases(data_dir: Path):
    """初始化所有数据库"""
    print("\n[初始化数据库]")
    
    try:
        from data_query.database import (
            PokemonDatabase,
            ItemDatabase,
            TypeRelationDatabase
        )
        
        # 初始化精灵数据库
        print("  - 精灵数据库...", end='')
        pokemon_db = PokemonDatabase(data_dir)
        pokemon_db.load_from_file()
        print("  ✓ 完成")
        
        # 初始化道具数据库
        print("  - 道具数据库...", end='')
        item_db = ItemDatabase(data_dir)
        item_db.load_from_file()
        print("  ✓ 完成")
        
        # 初始化属性克制数据库
        print("  - 属性克制数据库...", end='')
        type_db = TypeRelationDatabase(data_dir)
        type_db.load_from_file()
        print("  ✓ 完成")
        
        print("\n所有数据库初始化完成！")
        return (pokemon_db, item_db, type_db)
        
    except Exception as e:
        print(f"\n  ✗ 错误: {e}")
        import traceback
        traceback.print_exc()
        return (None, None, None)


def show_menu(data_status: dict, data_info: dict):
    """显示操作菜单"""
    print("\n" + "=" * 80)
    print("操作菜单")
    print("=" * 80)
    
    print("\n1. 查看数据统计")
    print("2. 启动知识库查询系统")
    print("3. 重新生成Obsidian Wiki")
    print("4. 退出")
    
    print("\n数据状态:")
    if 'pokemon_count' in data_info:
        print(f"  - 精灵: {data_info['pokemon_count']} 只")
    if 'items_count' in data_info:
        print(f"  - 道具: {data_info['items_count']} 个")
    if 'types_count' in data_info:
        print(f"  - 属性: {data_info['types_count']} 种")
    
    choice = input("\n请选择操作 (1-4): ").strip()
    return choice


def view_data_statistics(data_dir: Path, pokemon_db, item_db, type_db):
    """查看数据统计"""
    print("\n" + "=" * 80)
    print("数据统计")
    print("=" * 80)
    
    # 精灵统计
    if pokemon_db:
        print("\n[精灵统计]")
        print(f"  总数: {len(pokemon_db.pokemon_list)} 只")
        
        # 属性统计
        attr_stats = {}
        for poke in pokemon_db.pokemon_list:
            attr = poke.get('attribute', '未知')
            attr_stats[attr] = attr_stats.get(attr, 0) + 1
        
        print(f"  属性分布:")
        for attr, count in sorted(attr_stats.items()):
            print(f"    {attr}: {count} 只")
    
    # 道具统计
    if item_db:
        print("\n[道具统计]")
        print(f"  总数: {len(item_db.item_list)} 个")
        
        # 分类统计
        cat_stats = {}
        for item in item_db.item_list:
            cat = item.get('main_category', '未知')
            cat_stats[cat] = cat_stats.get(cat, 0) + 1
        
        print(f"  分类分布:")
        for cat, count in sorted(cat_stats.items()):
            print(f"    {cat}: {count} 个")
    
    # 属性克制统计
    if type_db:
        print("\n[属性统计]")
        print(f"  总数: {len(type_db.type_relations)} 种")
        print(f"  属性列表: {type_db.get_all_types()}")


def regenerate_wiki(data_dir: Path):
    """重新生成Obsidian Wiki"""
    print("\n" + "=" * 80)
    print("重新生成Obsidian Wiki")
    print("=" * 80)
    
    try:
        # 调用之前的构建脚本
        from scripts import build_obsidian_wiki
        print("\n调用构建脚本...")
        # 注意：这里我们需要直接调用构建脚本的主函数
        # 假设 build_obsidian_wiki 有一个 main 函数
        print("\n请手动运行: python scripts/build_obsidian_wiki.py")
        
    except Exception as e:
        print(f"\n错误: {e}")


def main():
    """主函数"""
    data_dir = PROJECT_ROOT / "data"
    
    # 检查数据文件
    data_status = check_data_files(data_dir)
    check_wiki_files(data_dir)
    
    # 加载数据信息
    data_info = load_data_info(data_dir)
    
    # 初始化数据库
    pokemon_db, item_db, type_db = initialize_databases(data_dir)
    
    # 主循环
    while True:
        choice = show_menu(data_status, data_info)
        
        if choice == '1':
            view_data_statistics(data_dir, pokemon_db, item_db, type_db)
        
        elif choice == '2':
            print("\n知识库查询系统还在开发中...")
            print("\n提示: 你可以用Obsidian打开 data/Wiki 目录查看知识库！")
        
        elif choice == '3':
            regenerate_wiki(data_dir)
        
        elif choice == '4':
            print("\n感谢使用！再见！")
            break
        
        else:
            print("\n无效选择，请重试！")
        
        input("\n按回车键继续...")


if __name__ == "__main__":
    main()

"""
洛克王国:世界 LLM Wiki - 项目初始化和数据检查脚本
非交互模式，用于自动检查和初始化数据
"""

import sys
import os
from pathlib import Path
import json

# 确保项目根目录在路径中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

print("=" * 80)
print("洛克王国:世界 LLM Wiki - 初始化")
print("=" * 80)


def check_and_initialize():
    """检查并初始化所有数据"""
    data_dir = PROJECT_ROOT / "data"
    
    # 检查数据文件
    print("\n[1/4] 检查数据文件...")
    data_files = {
        "pokemon_all": data_dir / "processed" / "pokemon_all.json",
        "items_all": data_dir / "processed" / "items_all.json",
        "type_relations": data_dir / "processed" / "type_relations.json",
        "type_matrix": data_dir / "processed" / "type_matrix.json",
    }
    
    all_ok = True
    for name, filepath in data_files.items():
        if filepath.exists():
            print(f"  [OK] {name}")
        else:
            print(f"  [MISSING] {name}")
            all_ok = False
    
    # 初始化数据库
    print("\n[2/4] 初始化数据库...")
    try:
        from data_query.database import (
            PokemonDatabase,
            ItemDatabase,
            TypeRelationDatabase
        )
        
        pokemon_db = PokemonDatabase(data_dir)
        pokemon_db.load_from_file()
        
        item_db = ItemDatabase(data_dir)
        item_db.load_from_file()
        
        type_db = TypeRelationDatabase(data_dir)
        type_db.load_from_file()
        
        print("  [OK] 数据库初始化成功")
        
        # 打印统计信息
        print("\n[3/4] 数据统计...")
        print(f"  精灵: {len(pokemon_db.pokemon_list)} 只")
        print(f"  道具: {len(item_db.item_list)} 个")
        print(f"  属性: {len(type_db.type_relations)} 种")
        
    except Exception as e:
        print(f"  ✗ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 检查Obsidian Wiki
    print("\n[4/4] 检查Obsidian Wiki...")
    wiki_dir = data_dir / "Wiki"
    if wiki_dir.exists() and (wiki_dir / "entity").exists() and (wiki_dir / "concept").exists():
        print("  [OK] Obsidian Wiki 已就绪")
    else:
        print("  [WARN] Obsidian Wiki 需要重新生成")
        print("  提示: 运行 scripts/build_obsidian_wiki.py 生成Wiki")
    
    print("\n" + "=" * 80)
    print("初始化完成！")
    print("=" * 80)
    print("\n快速开始:")
    print("  - 查看Obsidian知识库: 用Obsidian打开 data/Wiki")
    print("  - 重新生成Wiki: python scripts/build_obsidian_wiki.py")
    print("  - 查看项目结构: python start_project.py (交互式菜单)")
    
    return True


if __name__ == "__main__":
    check_and_initialize()

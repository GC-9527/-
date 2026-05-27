import json
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from processor.data_storage import save_by_attribute, save_json

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"
ATTR_DIR = DATA_DIR / "attributes"

def main():
    print("="*60)
    print("修复属性分类文件")
    print("="*60)

    # 1. 读取完整数据
    with open(POKE_ALL, "r", encoding="utf-8") as f:
        pokes = json.load(f)
    print(f"读取到 {len(pokes)} 个精灵")

    # 2. 删除旧的属性文件
    print(f"\n删除旧的属性文件...")
    if ATTR_DIR.exists():
        for f in ATTR_DIR.glob("*.json"):
            try:
                f.unlink()
                print(f"  删除: {f.name}")
            except Exception as e:
                print(f"  [WARN] 无法删除 {f.name}: {e}")

    # 3. 重新生成属性文件
    print(f"\n重新生成属性分类文件...")
    save_by_attribute(pokes, verbose=True)

    print("\n" + "="*60)
    print("属性文件修复完成!")
    print("="*60)

if __name__ == "__main__":
    main()

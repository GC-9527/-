"""cleanup temporary wikitext files"""
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
target_names = ["布瓜蝌", "上岸蛙", "火红尾"]

for name in target_names:
    safe_name = name.replace("/", "_")
    file = DATA_DIR / f"wikitext_{safe_name}.txt"
    if file.exists():
        try:
            file.unlink()
            print(f"删除: {file}")
        except:
            print(f"删除失败: {file}")
    else:
        print(f"不存在: {file}")

print("\n完成!")

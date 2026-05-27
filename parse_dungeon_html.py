"""
解析副本图鉴HTML并生成JSON数据
"""

import json
from pathlib import Path

from crawler.utils import parse_dungeon_html


def main():
    print("=" * 60)
    print("解析副本图鉴HTML")
    print("=" * 60)
    
    # 数据目录
    data_dir = Path(__file__).parent / "data"
    raw_dir = data_dir / "Wiki" / "Raw"
    processed_dir = data_dir / "processed"
    
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    # 副本HTML文件路径
    html_path = raw_dir / "副本图鉴.html"
    
    if not html_path.exists():
        print(f"[ERROR] HTML文件不存在: {html_path}")
        return
    
    print(f"[INFO] 读取HTML文件: {html_path}")
    
    # 解析HTML
    dungeons = parse_dungeon_html(str(html_path), verbose=True)
    
    # 保存JSON
    output_path = processed_dir / "dungeons_all.json"
    
    output_data = {
        "dungeons": dungeons,
        "total_count": len(dungeons),
        "source": "副本图鉴.html"
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print("=" * 60)
    print(f"[SUCCESS] 副本数据已保存到: {output_path}")
    print(f"          共 {len(dungeons)} 个副本")
    print("=" * 60)
    
    # 打印前3个副本的摘要
    print("\n前3个副本的摘要:")
    for i, d in enumerate(dungeons[:3], 1):
        print(f"  {i}. {d['name']} ({d['total_stages']}关) - {len(d['drops'])}个掉落")


if __name__ == "__main__":
    main()

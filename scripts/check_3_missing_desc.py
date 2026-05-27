"""检查最后3个缺少description的精灵: 布瓜蝌、上岸蛙、火红尾"""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.base_crawler import BaseCrawler

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"

# 先查看数据中的现有信息
with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)

target_names = ["布瓜蝌", "上岸蛙", "火红尾"]
targets = []
for p in pokes:
    if p["name"] in target_names:
        targets.append(p)
        print("="*60)
        print(f"精灵: {p['name']}")
        print("="*60)
        for k, v in p.items():
            if k != "skills":
                print(f"  {k}: {v}")
        print(f"  skills: {len(p.get('skills', []))} 个技能")
        print()

# 现在访问它们的wiki页面获取wikitext
base = BaseCrawler()

for target in targets:
    name = target["name"]
    url = target["url"]
    print("="*60)
    print(f"检查 {name}: {url}")
    print("="*60)
    
    # 从URL提取页面名尝试
    try:
        url_path = url.split("/rocom/")[-1] if "/rocom/" in url else ""
        url_page_name = __import__("urllib.parse").parse.unquote(url_path)
        print(f"URL页面名: {url_page_name}")
    except:
        url_page_name = name
    
    # 尝试获取wikitext
    for try_name in [name, url_page_name]:
        try:
            print(f"\n尝试获取wikitext: {try_name}")
            wikitext = base.fetch_wikitext(try_name)
            print(f"成功获取，长度: {len(wikitext)}")
            
            # 保存wikitext到文件
            safe_name = name.replace("/", "_")
            save_path = DATA_DIR / f"wikitext_{safe_name}.txt"
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(wikitext)
            print(f"已保存到: {save_path}")
            
            # 简单检查description相关内容
            if "description" in wikitext or "描述" in wikitext or "简介" in wikitext:
                print(f"✓ 发现description相关内容!")
            else:
                print(f"✗ 未发现明显description关键词")
            
            break  # 成功就跳出
        except Exception as e:
            print(f"失败: {e}")
            continue

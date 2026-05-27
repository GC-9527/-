"""清理重复精灵（保留第一个URL的条目）"""
import json

with open('data/processed/pokemon_all.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"清理前: {len(data)} 个")

seen_names = set()
cleaned = []
dups = []
for p in data:
    name = p['name']
    if name in seen_names:
        dups.append(name)
    else:
        seen_names.add(name)
        cleaned.append(p)

print(f"移除重复: {len(dups)} 个")
if dups:
    from collections import Counter
    for name, count in Counter(dups).most_common(10):
        print(f"  {name}: {count}次重复")

with open('data/processed/pokemon_all.json', 'w', encoding='utf-8') as f:
    json.dump(cleaned, f, ensure_ascii=False, indent=2)

print(f"清理后: {len(cleaned)} 个")
print("已保存")
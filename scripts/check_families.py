"""检查进化家族"""
import json
from collections import defaultdict

data = json.load(open('data/processed/pokemon_all.json', 'r', encoding='utf-8'))

by_base = defaultdict(list)
for p in data:
    base = p.get('base_form', p['name'])
    by_base[base].append((p['name'], p.get('stage', '?')))

for base, members in by_base.items():
    if len(members) > 1:
        chain = [f"{name}({stage})" for name, stage in members]
        print(f"家族 [{base}]: {' -> '.join(chain)}")
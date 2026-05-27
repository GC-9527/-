import json
d = json.load(open('data/processed/pokemon_all.json', 'r', encoding='utf-8'))

# 检查鸭吉吉的重复
yaji = [p for p in d if p['name'] == '鸭吉吉']
print(f'鸭吉吉 共{len(yaji)}条:')
for p in yaji:
    print(f'  url={p["url"]}')

# 检查晶石蜗
jingshi = [p for p in d if p['name'] == '晶石蜗']
print(f'晶石蜗 共{len(jingshi)}条:')
for p in jingshi:
    print(f'  url={p["url"]}')
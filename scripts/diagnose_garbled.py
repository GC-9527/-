"""诊断 furnitures_all.json 和 pokemon_all.json 的乱码问题"""
import json
import sys
from pathlib import Path

DATA_DIR = Path(r"c:\Users\初号机驾驶员\Desktop\AI大模型应用第22期\LLM_Wiki\data\processed")

print("=" * 60)
print("1. 诊断 furnitures_all.json")
print("=" * 60)

with open(DATA_DIR / "furnitures_all.json", "r", encoding="utf-8") as f:
    furniture_data = json.load(f)

print(f"总数: {len(furniture_data)}")

# 检查乱码模式
garbled_count = 0
clean_count = 0
for d in furniture_data[:20]:
    name = d.get("name", "")
    has_non_ascii = any(ord(c) > 127 for c in name)
    print(f"  name={repr(name[:30])}  rarity={d.get('rarity','')}  source={repr(d.get('source','')[:30])}")
    # 检测典型GBK乱码特征：包含不可见控制字符或大量西欧字符
    if any(0x80 <= ord(c) < 0xA0 for c in name):
        garbled_count += 1

# 检查实际编码：用GBK重新编码再看
test_name = furniture_data[0].get("name", "")
print(f"\n编码分析-第一条name:")
print(f"  utf-8 bytes: {test_name.encode('utf-8')[:30].hex()}")
try:
    fixed = test_name.encode("latin-1").decode("gbk")
    print(f"  修复后: {fixed}")
except:
    print(f"  latin-1->gbk 失败")

test_name2 = furniture_data[1].get("name", "")
print(f"  第二条 utf-8 bytes: {test_name2.encode('utf-8')[:30].hex()}")
try:
    fixed2 = test_name2.encode("latin-1").decode("gbk")
    print(f"  第二条修复后: {fixed2}")
except Exception as e:
    print(f"  第二条修复失败: {e}")

print()
print("=" * 60)
print("2. 诊断 pokemon_all.json")
print("=" * 60)

with open(DATA_DIR / "pokemon_all.json", "r", encoding="utf-8") as f:
    pokemon_data = json.load(f)

print(f"总数: {len(pokemon_data)}")

# 检查第一个精灵的各字段
d = pokemon_data[0]
name = d.get("name", "")
print(f"\n精灵名: {name} (clean: {all(ord(c) < 128 or ord(c) > 0x4e00 for c in name if ord(c) > 127)})")

for field in ["attribute", "trait", "description", "source", "bloodline", "evolution_stage"]:
    val = d.get(field, "")
    if val:
        print(f"  {field}: {repr(val[:60])}")

# 检查技能名
if "skills" in d:
    print(f"\n技能 ({len(d['skills'])}个):")
    for s in d["skills"][:5]:
        sname = s.get("name", "")
        print(f"  name={repr(sname[:30])}  type={s.get('type','')}")

# 检查所有精灵的name是否正常
print(f"\n检查所有精灵名的乱码情况:")
garbled_pokes = 0
for d in pokemon_data:
    name = d.get("name", "")
    has_chinese = any('\u4e00' <= c <= '\u9fff' for c in name)
    has_garble = any(0x80 <= ord(c) < 0xA0 for c in name) or any(0xC0 <= ord(c) <= 0xFF for c in name)
    if has_garble and not has_chinese:
        garbled_pokes += 1

print(f"  总精灵: {len(pokemon_data)}")
print(f"  包含中文: {sum(1 for d in pokemon_data if any('\u4e00' <= c <= '\u9fff' for c in d.get('name','')))}")
print(f"  疑似乱码: {garbled_pokes}")

# 检查属性、特性字段是否乱码
print(f"\n属性字段分析:")
attrs = set()
for d in pokemon_data:
    attr = d.get("attribute", "")
    if attr:
        attrs.add(attr)
print(f"  唯一属性值: {len(attrs)}")
for a in sorted(attrs):
    has_chinese = any('\u4e00' <= c <= '\u9fff' for c in a)
    has_cjk = any(ord(c) > 0x2000 for c in a)
    print(f"    {a} (中文:{has_chinese} 宽字符:{has_cjk})")

print(f"\n特性字段分析:")
traits = set()
for d in pokemon_data:
    trait = d.get("trait", "")
    if trait:
        for t in trait.split(","):
            traits.add(t.strip())
print(f"  唯一特性: {len(traits)}")
for t in sorted(traits)[:15]:
    has_chinese = any('\u4e00' <= c <= '\u9fff' for c in t)
    print(f"    {repr(t[:20])}")

print()
print("=" * 60)
print("3. 编码修复试验")
print("=" * 60)

# 测试多种修复方案
test_str = furniture_data[0].get("name", "")
print(f"原始: {repr(test_str)}")
print(f"原始bytes (utf-8): {test_str.encode('utf-8').hex()}")

# 方案1: latin-1 -> gbk
try:
    r1 = test_str.encode("latin-1").decode("gbk")
    print(f"方案1 (latin-1->gbk): {r1}")
except Exception as e:
    print(f"方案1 失败: {e}")

# 方案2: 直接gbk解码
try:
    r2 = test_str.encode("utf-8").decode("gbk", errors="ignore")
    print(f"方案2 (utf8bytes->gbk): {r2}")
except Exception as e:
    print(f"方案2 失败: {e}")

# 方案3: cp1252 -> gbk
try:
    r3 = test_str.encode("cp1252").decode("gbk")
    print(f"方案3 (cp1252->gbk): {r3}")
except Exception as e:
    print(f"方案3 失败: {e}")

# 方案4: raw bytes反转
try:
    r4 = test_str.encode("raw_unicode_escape").decode("gbk", errors="ignore")
    print(f"方案4 (raw_unicode_escape->gbk): {r4}")
except Exception as e:
    print(f"方案4 失败: {e}")
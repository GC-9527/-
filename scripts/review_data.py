import json
from pathlib import Path
from collections import Counter, defaultdict
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

DATA_DIR = Path(__file__).parent.parent / "data" / "processed"
POKE_ALL = DATA_DIR / "pokemon_all.json"
POKE_INDEX = DATA_DIR / "pokemon_index.json"
POKE_FAILED = DATA_DIR / "pokemon_failed.json"
ATTRIBUTES_DIR = DATA_DIR / "attributes"

def print_sep(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def ok(msg):
    print(f"[OK] {msg}")

def warn(msg):
    print(f"[WARN] {msg}")

def err(msg):
    print(f"[ERROR] {msg}")

# 1. 读取数据
print_sep("1. 读取所有数据文件")

with open(POKE_ALL, "r", encoding="utf-8") as f:
    pokes = json.load(f)
print(f"pokemon_all.json: {len(pokes)} 个精灵")

with open(POKE_INDEX, "r", encoding="utf-8") as f:
    index = json.load(f)
print(f"pokemon_index.json: {len(index)} 个索引条目")

with open(POKE_FAILED, "r", encoding="utf-8") as f:
    failed = json.load(f)
print(f"pokemon_failed.json: {len(failed)} 个失败记录")

# 2. 检查文件完整性 - 属性目录
print_sep("2. 检查属性分类目录")
attr_files = list(ATTRIBUTES_DIR.glob("*.json"))
print(f"属性目录共有 {len(attr_files)} 个文件")

strange_files = []
for f in attr_files:
    if not f.stem or len(f.stem) == 0:
        strange_files.append(f.name)
        warn(f"发现奇怪文件名: {f.name}")

for f in attr_files:
    if f.stem and len(f.stem) > 0:
        try:
            with open(f, "r", encoding="utf-8") as f_obj:
                data = json.load(f_obj)
                print(f"  {f.stem}.json: {len(data)} 个精灵")
        except Exception as e:
            err(f"读取 {f.name} 失败: {e}")

# 3. 检查 pokemon_all 的重复值
print_sep("3. 检查 pokemon_all 中的重复值")

# 检查名称重复
names = [p["name"] for p in pokes]
name_counter = Counter(names)
duplicate_names = {k: v for k, v in name_counter.items() if v > 1}
if duplicate_names:
    warn(f"发现名称重复: {len(duplicate_names)} 个")
    for name, cnt in duplicate_names.items():
        print(f"  {name}: 重复 {cnt} 次")
else:
    ok("名称无重复")

# 检查 URL 重复
urls = [p["url"] for p in pokes]
url_counter = Counter(urls)
duplicate_urls = {k: v for k, v in url_counter.items() if v > 1}
if duplicate_urls:
    warn(f"\n发现 URL 重复: {len(duplicate_urls)} 个")
    for url, cnt in list(duplicate_urls.items())[:5]:
        print(f"  {url}: 重复 {cnt} 次")
else:
    ok("URL 无重复")

# 4. 检查空值和缺失字段
print_sep("4. 检查空值和缺失字段")

required_fields = ["name", "url"]
for field in required_fields:
    missing = sum(1 for p in pokes if field not in p or not p[field])
    if missing:
        warn(f"{field}: 缺失 {missing} 个")
    else:
        ok(f"{field}: 完整")

optional_fields = ["attribute", "stage", "base_form", "trait", "trait_desc", "description", "stats", "bloodline_skill", "evolution"]
for field in optional_fields:
    missing_or_empty = sum(1 for p in pokes if field not in p or not p[field])
    print(f"  {field}: 缺失/空值 {missing_or_empty}/{len(pokes)} ({100*missing_or_empty/len(pokes):.1f}%)")

# 5. 检查技能数据完整性
print_sep("5. 检查技能数据完整性")
total_skills = 0
empty_skills = 0
for p in pokes:
    skills = p.get("skills", [])
    total_skills += len(skills)
    if not skills:
        empty_skills += 1

print(f"  技能总数: {total_skills}")
print(f"  缺失技能的精灵: {empty_skills}/{len(pokes)}")

# 检查技能字段完整性
if pokes[0].get("skills"):
    sample_skill = pokes[0]["skills"][0]
    print(f"\n技能字段示例: {list(sample_skill.keys())}")
    skill_fields = ["name", "url", "attribute", "power", "pp", "type", "accuracy", "description"]
    for field in skill_fields:
        missing_skill = sum(1 for p in pokes for s in p.get("skills", []) if field not in s or not s[field])
        print(f"  技能.{field}: 缺失/空值 {missing_skill}/{total_skills}")

# 6. 检查 stats 数据
print_sep("6. 检查种族值数据")
total_pokes_with_stats = 0
for p in pokes:
    stats = p.get("stats", {})
    if stats:
        total_pokes_with_stats += 1

print(f"  有完整 stats 的精灵: {total_pokes_with_stats}/{len(pokes)}")

# 7. 与属性分类文件交叉验证
print_sep("7. 与属性分类文件交叉验证")
all_attr_pokes_in_files = []
for f in attr_files:
    if f.stem and len(f.stem) > 0:
        try:
            with open(f, "r", encoding="utf-8") as f_obj:
                data = json.load(f_obj)
                # 属性文件格式是 {"attribute": "...", "count": ..., "pokemon": [...]}
                if isinstance(data, dict) and "pokemon" in data:
                    all_attr_pokes_in_files.extend(data["pokemon"])
                else:
                    all_attr_pokes_in_files.extend(data)
        except Exception as e:
            warn(f"读取属性文件 {f.name} 失败: {e}")

all_attr_pokes_in_files_names = {p["name"] for p in all_attr_pokes_in_files}
all_names_in_poke_all = {p["name"] for p in pokes}
missing_from_files = all_names_in_poke_all - all_attr_pokes_in_files_names
extra_in_files = all_attr_pokes_in_files_names - all_names_in_poke_all

print(f"  pokemon_all 中的精灵: {len(all_names_in_poke_all)}")
print(f"  属性分类文件中的精灵: {len(all_attr_pokes_in_files_names)}")

if missing_from_files:
    warn(f"pokemon_all 中有但属性文件没有: {len(missing_from_files)}")
if extra_in_files:
    warn(f"属性文件中有但 pokemon_all 没有: {len(extra_in_files)}")

# 8. 输出发现的问题汇总
print_sep("8. 问题汇总")
issues = []

if strange_files:
    issues.append(f"奇怪文件: {', '.join(strange_files)}")
if duplicate_names:
    issues.append(f"重复名称: {len(duplicate_names)}")
if duplicate_urls:
    issues.append(f"重复 URL: {len(duplicate_urls)}")
if missing_from_files:
    issues.append(f"属性文件缺失精灵: {len(missing_from_files)}")

if issues:
    for issue in issues:
        warn(issue)
else:
    ok("未发现严重问题")

print("\n审查完成！")

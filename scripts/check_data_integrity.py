"""检查清洗前后的数据完整性"""
import json
from pathlib import Path

data_dir = Path(__file__).parent.parent / "data" / "processed"

raw = json.load(open(data_dir / "pokemon_all.json", "r", encoding="utf-8"))
docs = json.load(open(data_dir / "rag_documents.json", "r", encoding="utf-8"))

ov_docs = [d for d in docs if d["metadata"]["type"] == "pokemon_overview"]
sk_docs = [d for d in docs if d["metadata"]["type"] == "skill"]

print("=" * 60)
print("数据完整性检查报告")
print("=" * 60)

# === 检查1: 数量对比 ===
print("\n[检查1] 文档数量:")
print(f"  原始精灵: {len(raw)}")
print(f"  概览文档: {len(ov_docs)}")
print(f"  技能文档: {len(sk_docs)}")
assert len(ov_docs) == len(raw), "概览文档数不等于精灵数!"
print("  [OK] 数量匹配")

# === 检查2: 精灵概览 vs 原始数据 ===
print("\n[检查2] 概览文档数据对比:")
for i, p in enumerate(raw):
    ov = ov_docs[i]
    text = ov["text"]
    issues = []

    # 名称
    if p["name"] not in text:
        issues.append(f"缺少名称: {p['name']}")

    # 属性
    attr = p.get("attribute", "")
    if attr and attr not in text:
        issues.append(f"缺少属性: {attr}")

    # stats
    stats = p.get("stats", {})
    for k, v in stats.items():
        if v not in text:
            issues.append(f"缺少属性值 {k}={v}")

    # trait
    trait = p.get("trait", "")
    if trait and trait not in text:
        issues.append(f"缺少特性: {trait}")

    if issues:
        print(f"  [FAIL] {p['name']}: {'; '.join(issues)}")
    else:
        print(f"  [OK] {p['name']}: 全部关键字段存在")

# === 检查3: 技能数量对比 ===
print("\n[检查3] 技能数量对比 (去重后):")
for p in raw:
    poke_name = p["name"]
    raw_count = len(p.get("skills", []))
    raw_unique = len(set(s["name"] for s in p.get("skills", [])))
    doc_count = len([d for d in sk_docs if d["metadata"]["pokemon_name"] == poke_name])
    print(f"  {poke_name}: 原始={raw_count} (去重={raw_unique}) | 文档={doc_count}")
    if doc_count != raw_unique:
        print(f"    [WARN] 数量不匹配! raw_unique={raw_unique} doc={doc_count}")

# === 检查4: 技能描述清理验证 ===
print("\n[检查4] 技能描述清理验证:")
still_has_symbol = 0
for doc in sk_docs:
    text = doc["text"]
    if "✦" in text:
        still_has_symbol += 1
        print(f"  [WARN] 仍有✦符号: {doc['metadata']['skill_name']}")
if still_has_symbol == 0:
    print(f"  [OK] 所有 {len(sk_docs)} 个技能文档中无特殊符号残留")

empty_desc = sum(1 for d in sk_docs if d["text"].endswith("效果: "))
print(f"  空描述技能数: {empty_desc}")
if empty_desc > 0:
    print("  [WARN] 存在空描述的技能")

# === 检查5: 遗漏字段检查 ===
print("\n[检查5] 原始数据中存在但概览文档遗漏的字段:")
raw_fields = set()
for p in raw:
    raw_fields.update(p.keys())
raw_fields.discard("skills")  # 技能单独处理

overview_fields_in_text = set()
for ov in ov_docs:
    for line in ov["text"].split("\n"):
        if ": " in line:
            field = line.split(": ")[0]
            overview_fields_in_text.add(field)

field_map = {
    "name": "精灵名称", "attribute": "主属性", "stats": "属性值",
    "trait": "特性", "trait_desc": "特性效果", "evolution": "进化条件",
    "stage": "进化阶段", "description": "精灵描述", "acquire": "获得方式",
    "height": "体型", "weight": "体重", "bloodline_skill": None,  # 未加入概览
    "url": None, "pokemon_type": None,
}
for field in raw_fields:
    if field in field_map:
        text_field = field_map[field]
        if text_field is None:
            print(f"  [INFO] '{field}' 未纳入概览文本 (不在RAG检索需要范围)")
        elif text_field not in overview_fields_in_text:
            print(f"  [MISS] '{field}' -> '{text_field}' 未出现在任何概览中")

# === 检查6: 技能metadata完整性 ===
print("\n[检查6] 技能文档metadata完整性:")
sample = sk_docs[0]
required = ["type", "pokemon_name", "pokemon_attribute", "skill_name", "skill_attribute", "skill_type", "damage"]
for field in required:
    present = all(field in d["metadata"] for d in sk_docs)
    if present:
        print(f"  [OK] {field}: 所有文档都有")
    else:
        missing = [d["id"] for d in sk_docs if field not in d["metadata"]]
        print(f"  [MISS] {field}: 缺少 {len(missing)} 个: {missing[:3]}...")

print("\n" + "=" * 60)
print("检查完成")
print("=" * 60)
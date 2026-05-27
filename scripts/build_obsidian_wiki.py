"""============================================================================
  Obsidian Wiki 知识库自动构建脚本

  数据源:
    - data/processed/pokemon_all.json  (371 精灵)
    - data/processed/items_all.json    (791 道具)
    - data/processed/skills_clean.json (503 技能)

  生成结构:
    Wiki/
    ├── entity/
    │   ├── 精灵/      (371 个 md)
    │   ├── 道具/      (791 个 md)
    │   └── 技能/      (503+ 个 md)
    ├── concept/
    │   ├── 属性/      (18 个 md)
    │   ├── 精灵阶段/  (4 个 md)
    │   ├── 技能类型/  (4 个 md)
    │   ├── 道具分类/  (4 个 md)
    │   ├── 道具子分类/(34 个 md)
    │   └── 稀有度/    (4 个 md)
    ├── index.md
    ├── Raw/           (BWIKI HTML 原文)
    └── .obsidian/     (配置文件)

  [[]] 链接逻辑:
    - entity ↔ entity: 进化关系, 技能精灵关联
    - entity ↔ concept: 属性归属, 分类归属, 稀有度归属
    - concept 包含所有关联 entity 的反向链接列表
============================================================================"""
import json
import shutil
from pathlib import Path
from typing import Dict, List, Set, Tuple
from collections import defaultdict
import re


# =========================== 配置 ===========================

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
WIKI_DIR = PROJECT_ROOT / "data" / "Wiki"
CRAWLER_OUTPUT = PROJECT_ROOT / "crawler_output"

POKEMON_FILE = DATA_DIR / "pokemon_all.json"
ITEMS_FILE = DATA_DIR / "items_all.json"
SKILLS_FILE = DATA_DIR / "skills_clean.json"


def safe_filename(name: str) -> str:
    """将名称转换为安全的文件名 (Windows 兼容)"""
    illegal_chars = r'[<>:"/\\|?*\x00-\x1f]'
    safe = re.sub(illegal_chars, '_', name)
    safe = safe.strip('. ')
    if len(safe) > 120:
        safe = safe[:120]
    return safe


def make_md_link(path: str, label: str = None, heading: str = None) -> str:
    """生成 Obsidian [[]] 或 [[path#heading|label]] 链接"""
    target = path.strip()
    if heading:
        return f"[[{target}#{heading}|{label or target}]]"
    return f"[[{target}]]"


# =========================== 实体构建 ===========================

def build_pokemon_entities(pokemon_list: List[Dict], entity_dir: Path) -> Dict[str, Dict]:
    """为每个精灵生成 entity/精灵/{name}.md"""
    poke_entity_dir = entity_dir / "精灵"
    poke_entity_dir.mkdir(parents=True, exist_ok=True)
    pokemon_index: Dict[str, Dict] = {}

    print(f"\n[精灵实体] 生成 {len(pokemon_list)} 个 md 文件...")

    for i, poke in enumerate(pokemon_list):
        name = poke.get("name", "")
        if not name:
            continue

        lines = [f"# {name}", ""]

        attr = poke.get("attribute", "")
        stage = poke.get("stage", "")
        description = poke.get("description", "")
        height = poke.get("height", "")

        lines.append("## 基本属性")
        lines.append("")
        lines.append("| 属性 | 值 |")
        lines.append("|------|----|")

        if attr:
            attr_link = make_md_link(f"concept/属性/{attr}")
            lines.append(f"| 属性 | {attr_link} |")
        if stage:
            stage_link = make_md_link(f"concept/精灵阶段/{stage}")
            lines.append(f"| 阶段 | {stage_link} |")
        if height:
            lines.append(f"| 身高 | {height} |")
        if description:
            lines.append(f"| 描述 | {description} |")

        lines.append("")

        evolution = poke.get("evolution", "")
        evolution_targets = []
        if evolution and evolution != "无法进化":
            lines.append("## 进化关系")
            lines.append("")
            evo_parts = re.split(r'[,，、\s]+', evolution)
            for part in evo_parts:
                part = part.strip()
                if part and not any(kw in part for kw in ["无法", "无", "未", "未知"]):
                    evo_link = make_md_link(f"entity/精灵/{part}")
                    lines.append(f"- 进化: {evo_link}")
                    evolution_targets.append(part)
            lines.append("")

        skills = poke.get("skills", [])
        skill_names = []
        if skills:
            lines.append("## 技能")
            lines.append("")
            lines.append("| 技能 | 类型 | 属性 | 威力 |")
            lines.append("|------|------|------|------|")
            for sk in skills[:30]:
                sk_name = sk.get("name", "")
                sk_type = sk.get("type", "")
                sk_attr = sk.get("attribute", "")
                sk_damage = sk.get("damage", "")

                sk_link = make_md_link(f"entity/技能/{sk_name}") if sk_name else "-"
                sk_type_link = make_md_link(f"concept/技能类型/{sk_type}") if sk_type else "-"

                lines.append(f"| {sk_link} | {sk_type_link} | {sk_attr} | {sk_damage} |")
                if sk_name:
                    skill_names.append(sk_name)

            if len(skills) > 30:
                lines.append(f"| ... | 共 {len(skills)} 个技能 | ... | ... |")
            lines.append("")

        bloodline = poke.get("bloodline_skill", {})
        if bloodline and isinstance(bloodline, dict) and bloodline.get("name"):
            bs_name = bloodline.get("name", "")
            lines.append("## 血脉技能")
            lines.append("")
            if bs_name:
                lines.append(f"- [[entity/技能/{bs_name}]]")
            if bloodline.get("description"):
                lines.append(f"  - 描述: {bloodline['description']}")
            lines.append("")

        lines.append("---")
        lines.append(f"*原始数据页面: [{name}]({poke.get('url', '')})*")

        filename = safe_filename(name)
        filepath = poke_entity_dir / f"{filename}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

        pokemon_index[name] = {
            "attr": attr,
            "stage": stage,
            "skills": skill_names,
            "evolution_targets": evolution_targets,
        }

        if (i + 1) % 100 == 0:
            print(f"  [{i+1}/{len(pokemon_list)}] 精灵已处理...")

    print(f"  完成: {len(pokemon_index)} 个精灵 md 已生成")
    return pokemon_index


def build_item_entities(items_list: List[Dict], entity_dir: Path) -> Dict[str, Dict]:
    """为每个道具生成 entity/道具/{name}.md"""
    item_entity_dir = entity_dir / "道具"
    item_entity_dir.mkdir(parents=True, exist_ok=True)
    item_index: Dict[str, Dict] = {}

    print(f"\n[道具实体] 生成 {len(items_list)} 个 md 文件...")

    for i, item in enumerate(items_list):
        name = item.get("name", "")
        if not name:
            continue

        main_cat = item.get("main_category", "")
        sub_cat = item.get("sub_category", "")
        rarity = item.get("rarity", "")
        usage = item.get("usage", "")
        description = item.get("description", "")
        source = item.get("source", "")

        lines = [f"# {name}", ""]
        lines.append("## 基本信息")
        lines.append("")
        lines.append("| 属性 | 值 |")
        lines.append("|------|----|")

        if rarity:
            lines.append(f"| 稀有度 | [[concept/稀有度/{rarity}]] |")
        if main_cat:
            lines.append(f"| 主分类 | [[concept/道具分类/{main_cat}]] |")
        if sub_cat:
            lines.append(f"| 子分类 | [[concept/道具子分类/{sub_cat}]] |")
        if usage:
            lines.append(f"| 用途 | {usage} |")
        if description:
            lines.append(f"| 描述 | {description} |")
        if source:
            lines.append(f"| 获取方式 | {source} |")

        lines.append("")
        lines.append("---")
        lines.append(f"*原始数据页面: [{name}]({item.get('url', '')})*")

        filename = safe_filename(name)
        filepath = item_entity_dir / f"{filename}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

        item_index[name] = {
            "main_category": main_cat,
            "sub_category": sub_cat,
            "rarity": rarity,
        }

        if (i + 1) % 200 == 0:
            print(f"  [{i+1}/{len(items_list)}] 道具已处理...")

    print(f"  完成: {len(item_index)} 个道具 md 已生成")
    return item_index


def build_skill_entities(pokemon_list: List[Dict],
                         pokemon_index: Dict[str, Dict],
                         entity_dir: Path) -> Dict[str, Dict]:
    """从技能数据和精灵数据构建技能实体"""
    skill_entity_dir = entity_dir / "技能"
    skill_entity_dir.mkdir(parents=True, exist_ok=True)

    skill_data_by_name: Dict[str, Dict] = {}
    
    if SKILLS_FILE.exists():
        print(f"\n[技能实体] 加载技能数据: {SKILLS_FILE}")
        skills = json.loads(SKILLS_FILE.read_text(encoding='utf-8'))
        for sk in skills:
            name = sk.get("name", "")
            if not name:
                continue
            skill_data_by_name[name] = {
                "category": sk.get("category", ""),
                "attribute": sk.get("attribute", ""),
                "energy_cost": sk.get("energy_cost", ""),
                "power": sk.get("power", ""),
                "effect": sk.get("effect", ""),
                "description": sk.get("description", ""),
                "version": sk.get("version", ""),
                "pokemons": [],
                "url": sk.get("url", ""),
            }

    for poke in pokemon_list:
        poke_name = poke.get("name", "")
        seen_skills = set()
        for sk in poke.get("skills", []):
            sk_name = sk.get("name", "")
            if not sk_name:
                continue
            if sk_name in seen_skills:
                continue
            seen_skills.add(sk_name)
            
            if sk_name in skill_data_by_name:
                skill_data_by_name[sk_name]["pokemons"].append(poke_name)
            else:
                skill_data_by_name[sk_name] = {
                    "category": sk.get("type", ""),
                    "attribute": sk.get("attribute", ""),
                    "energy_cost": "",
                    "power": sk.get("damage", ""),
                    "effect": "",
                    "description": sk.get("description", ""),
                    "version": "",
                    "pokemons": [poke_name],
                    "url": "",
                }

    print(f"\n[技能实体] 生成 {len(skill_data_by_name)} 个 md 文件...")

    for i, (sk_name, sk_info) in enumerate(skill_data_by_name.items()):
        sk_cat = sk_info["category"]
        sk_attr = sk_info["attribute"]
        sk_energy = sk_info["energy_cost"]
        sk_pwr = sk_info["power"]
        sk_effect = sk_info["effect"]
        sk_desc = sk_info["description"]
        sk_ver = sk_info["version"]
        pokemons = sk_info["pokemons"]
        sk_url = sk_info.get("url", "")

        lines = [f"# {sk_name}", ""]
        lines.append("## 技能信息")
        lines.append("")
        lines.append("| 属性 | 值 |")
        lines.append("|------|----|")
        
        if sk_attr:
            lines.append(f"| 属性 | [[concept/属性/{sk_attr}]] |")
        if sk_cat:
            lines.append(f"| 类别 | [[concept/技能类型/{sk_cat}]] |")
        if sk_energy:
            lines.append(f"| 耗能 | {sk_energy} |")
        if sk_pwr:
            lines.append(f"| 威力 | {sk_pwr} |")
        if sk_effect:
            lines.append(f"| 效果 | {sk_effect} |")
        if sk_desc:
            lines.append(f"| 描述 | {sk_desc} |")
        if sk_ver:
            lines.append(f"| 版本 | {sk_ver} |")

        lines.append("")
        
        if pokemons:
            lines.append(f"## 拥有此技能的精灵 ({len(pokemons)})")
            lines.append("")
            for pn in sorted(pokemons)[:50]:
                lines.append(f"- [[entity/精灵/{pn}]]")
            if len(pokemons) > 50:
                lines.append(f"- ...共 {len(pokemons)} 个精灵")
            lines.append("")

        lines.append("---")
        if sk_url:
            lines.append(f"*原始数据页面: [{sk_name}]({sk_url})*")

        filename = safe_filename(sk_name)
        filepath = skill_entity_dir / f"{filename}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

        if (i + 1) % 100 == 0:
            print(f"  [{i+1}/{len(skill_data_by_name)}] 技能已处理...")

    print(f"  完成: {len(skill_data_by_name)} 个技能 md 已生成")
    return skill_data_by_name


# =========================== 概念构建 ===========================

def build_attribute_concepts(pokemon_index: Dict[str, Dict], concept_dir: Path):
    """生成 concept/属性/{attr}.md"""
    attr_dir = concept_dir / "属性"
    attr_dir.mkdir(parents=True, exist_ok=True)

    attr_pokemons: Dict[str, List[str]] = defaultdict(list)
    for name, info in pokemon_index.items():
        a = info.get("attr", "")
        if a:
            attr_pokemons[a].append(name)

    print(f"\n[概念-属性] 生成 {len(attr_pokemons)} 个 md 文件...")
    for attr, pokemons in sorted(attr_pokemons.items()):
        lines = [
            f"# {attr}属性",
            "",
            f"共有 {len(pokemons)} 个 {attr}属性精灵。",
            "",
            "## 精灵列表",
            "",
        ]
        for pn in sorted(pokemons):
            lines.append(f"- [[entity/精灵/{pn}]]")

        filepath = attr_dir / f"{attr}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(attr_pokemons)} 个属性概念")


def build_stage_concepts(pokemon_index: Dict[str, Dict], concept_dir: Path):
    """生成 concept/精灵阶段/{stage}.md"""
    stage_dir = concept_dir / "精灵阶段"
    stage_dir.mkdir(parents=True, exist_ok=True)

    stage_pokemons: Dict[str, List[str]] = defaultdict(list)
    for name, info in pokemon_index.items():
        s = info.get("stage", "")
        if s:
            stage_pokemons[s].append(name)

    print(f"\n[概念-精灵阶段] 生成 {len(stage_pokemons)} 个 md 文件...")
    for stage, pokemons in sorted(stage_pokemons.items()):
        lines = [
            f"# {stage}",
            "",
            f"共有 {len(pokemons)} 个 {stage}精灵。",
            "",
            "## 精灵列表",
            "",
        ]
        for pn in sorted(pokemons):
            lines.append(f"- [[entity/精灵/{pn}]]")

        filepath = stage_dir / f"{stage}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(stage_pokemons)} 个阶段概念")


def build_skill_type_concepts(skill_data: Dict[str, Dict], concept_dir: Path):
    """生成 concept/技能类型/{type}.md"""
    type_dir = concept_dir / "技能类型"
    type_dir.mkdir(parents=True, exist_ok=True)

    type_skills: Dict[str, List[str]] = defaultdict(list)
    for name, info in skill_data.items():
        t = info.get("category", "")
        if not t:
            t = info.get("type", "")
        if t:
            type_skills[t].append(name)

    print(f"\n[概念-技能类型] 生成 {len(type_skills)} 个 md 文件...")
    for stype, skills in sorted(type_skills.items()):
        lines = [
            f"# {stype}技能",
            "",
            f"共有 {len(skills)} 个 {stype}技能。",
            "",
            "## 技能列表",
            "",
        ]
        for sn in sorted(skills):
            lines.append(f"- [[entity/技能/{sn}]]")

        filepath = type_dir / f"{stype}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(type_skills)} 个技能类型概念")


def build_item_category_concepts(item_index: Dict[str, Dict], concept_dir: Path):
    """生成 concept/道具分类/{cat}.md"""
    cat_dir = concept_dir / "道具分类"
    cat_dir.mkdir(parents=True, exist_ok=True)

    cat_items: Dict[str, List[str]] = defaultdict(list)
    for name, info in item_index.items():
        c = info.get("main_category", "")
        if c:
            cat_items[c].append(name)

    print(f"\n[概念-道具分类] 生成 {len(cat_items)} 个 md 文件...")
    for cat, items in sorted(cat_items.items()):
        lines = [
            f"# {cat}",
            "",
            f"共有 {len(items)} 个 {cat}类道具。",
            "",
            "## 道具列表",
            "",
        ]
        for iname in sorted(items):
            lines.append(f"- [[entity/道具/{iname}]]")

        filepath = cat_dir / f"{cat}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(cat_items)} 个道具分类概念")


def build_item_subcategory_concepts(item_index: Dict[str, Dict], concept_dir: Path):
    """生成 concept/道具子分类/{sub_cat}.md"""
    sub_dir = concept_dir / "道具子分类"
    sub_dir.mkdir(parents=True, exist_ok=True)

    sub_items: Dict[str, List[str]] = defaultdict(list)
    for name, info in item_index.items():
        s = info.get("sub_category", "")
        if s:
            sub_items[s].append(name)

    print(f"\n[概念-道具子分类] 生成 {len(sub_items)} 个 md 文件...")
    for sub, items in sorted(sub_items.items()):
        lines = [
            f"# {sub}",
            "",
            f"共有 {len(items)} 个 {sub}道具。",
            "",
            "## 道具列表",
            "",
        ]
        for iname in sorted(items):
            lines.append(f"- [[entity/道具/{iname}]]")

        filename = safe_filename(sub)
        filepath = sub_dir / f"{filename}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(sub_items)} 个道具子分类概念")


def build_rarity_concepts(item_index: Dict[str, Dict], concept_dir: Path):
    """生成 concept/稀有度/{rarity}.md"""
    rar_dir = concept_dir / "稀有度"
    rar_dir.mkdir(parents=True, exist_ok=True)

    rar_items: Dict[str, List[str]] = defaultdict(list)
    for name, info in item_index.items():
        r = info.get("rarity", "")
        if r:
            rar_items[r].append(name)

    print(f"\n[概念-稀有度] 生成 {len(rar_items)} 个 md 文件...")
    for rar, items in sorted(rar_items.items()):
        lines = [
            f"# {rar}稀有度",
            "",
            f"共有 {len(items)} 个 {rar}稀有度道具。",
            "",
            "## 道具列表",
            "",
        ]
        for iname in sorted(items):
            lines.append(f"- [[entity/道具/{iname}]]")

        filepath = rar_dir / f"{rar}.md"
        filepath.write_text("\n".join(lines), encoding="utf-8")

    print(f"  完成: {len(rar_items)} 个稀有度概念")


# =========================== 索引页 ===========================

def build_index(pokemon_index: Dict, item_index: Dict,
                skill_data: Dict, wiki_dir: Path):
    """生成 index.md 作为知识库总入口"""
    print("\n[索引页] 生成 index.md...")

    attr_pokemons = defaultdict(list)
    stage_pokemons = defaultdict(list)
    for name, info in pokemon_index.items():
        a = info.get("attr", "")
        s = info.get("stage", "")
        if a:
            attr_pokemons[a].append(name)
        if s:
            stage_pokemons[s].append(name)

    cat_items = defaultdict(list)
    for name, info in item_index.items():
        c = info.get("main_category", "")
        if c:
            cat_items[c].append(name)

    type_skills = defaultdict(list)
    for name, info in skill_data.items():
        t = info.get("category", "")
        if not t:
            t = info.get("type", "")
        if t:
            type_skills[t].append(name)

    lines = [
        "# 洛克王国：世界 - 知识库",
        "",
        "> 本知识库基于 BWIKI 数据自动生成，支持 Obsidian 双向链接。",
        "",
        f"**数据统计**: {len(pokemon_index)} 精灵 | {len(item_index)} 道具 | {len(skill_data)} 技能",
        "",
        "---",
        "",
        "## 目录",
        "",
        "### [[精灵]]",
        f"共 {len(pokemon_index)} 个精灵，分布在 {len(attr_pokemons)} 种属性中。",
        "",
        "**按属性浏览:**",
    ]

    for attr in sorted(attr_pokemons.keys()):
        count = len(attr_pokemons[attr])
        lines.append(f"- [[concept/属性/{attr}|{attr}属性]] ({count})")

    lines.extend([
        "",
        "**按阶段浏览:**",
    ])
    for stage in sorted(stage_pokemons.keys()):
        count = len(stage_pokemons[stage])
        lines.append(f"- [[concept/精灵阶段/{stage}]] ({count})")

    lines.extend([
        "",
        "---",
        "",
        "### [[道具]]",
        f"共 {len(item_index)} 个道具，分为 {len(cat_items)} 大类。",
        "",
        "**按分类浏览:**",
    ])
    for cat in sorted(cat_items.keys()):
        count = len(cat_items[cat])
        lines.append(f"- [[concept/道具分类/{cat}]] ({count})")

    lines.extend([
        "",
        "---",
        "",
        "### [[技能]]",
        f"共 {len(skill_data)} 种技能，分为 {len(type_skills)} 种类型。",
        "",
        "**按类型浏览:**",
    ])
    for st in sorted(type_skills.keys()):
        count = len(type_skills[st])
        lines.append(f"- [[concept/技能类型/{st}]] ({count})")

    lines.extend([
        "",
        "---",
        "",
        "*自动生成于 Obsidian Wiki 构建脚本*",
    ])

    filepath = wiki_dir / "index.md"
    filepath.write_text("\n".join(lines), encoding="utf-8")
    print("  index.md 已生成")


# =========================== Raw 数据 ===========================

def copy_raw_data(wiki_dir: Path):
    """将爬虫输出目录中的原始 HTML 复制到 Raw/ 目录"""
    raw_dir = wiki_dir / "Raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    if not CRAWLER_OUTPUT.exists():
        print(f"\n[Raw数据] 爬虫输出目录不存在: {CRAWLER_OUTPUT}, 跳过")
        return

    html_files = list(CRAWLER_OUTPUT.glob("*.html"))
    if not html_files:
        print(f"\n[Raw数据] 没有 HTML 文件可复制, 跳过")
        return

    print(f"\n[Raw数据] 复制 {len(html_files)} 个 HTML 文件...")
    copied = 0
    for f in html_files:
        dest = raw_dir / f.name
        if not dest.exists():
            shutil.copy2(f, dest)
            copied += 1

    print(f"  完成: 复制了 {copied} 个新文件, "
          f"跳过了 {len(html_files) - copied} 个已存在文件")


# =========================== Obsidian 配置 ===========================

def build_obsidian_config(wiki_dir: Path, pokemon_index: Dict,
                          item_index: Dict, skill_data: Dict):
    """生成 .obsidian/ 配置目录"""
    obsidian_dir = wiki_dir / ".obsidian"
    obsidian_dir.mkdir(parents=True, exist_ok=True)

    # workspace.json
    workspace = {
        "main": {
            "id": str(id("main")),
            "type": "split",
            "children": [
                {
                    "id": str(id("left")),
                    "type": "tabs",
                    "children": [
                        {"id": str(id("graph")),
                         "type": "graph",
                         "state": {
                             "type": "local"
                         }}
                    ]
                }
            ],
            "direction": "horizontal"
        },
        "active": str(id("left")),
        "lastOpenFiles": [
            "index.md"
        ],
        "pinned": []
    }
    (obsidian_dir / "workspace.json").write_text(
        json.dumps(workspace, ensure_ascii=False, indent=2), encoding="utf-8")

    # graph.json
    graph = {
        "collapse-filter": True,
        "search": "",
        "showTags": False,
        "showAttachments": False,
        "hideUnresolved": False,
        "showOrphans": True,
        "collapse-color-groups": True,
        "colorGroups": [
            {"query": "path:entity/精灵", "color": {"a": 1, "rgb": 5749504}},
            {"query": "path:entity/道具", "color": {"a": 1, "rgb": 14731480}},
            {"query": "path:entity/技能", "color": {"a": 1, "rgb": 16744448}},
            {"query": "path:concept", "color": {"a": 1, "rgb": 6306096}},
        ],
        "collapse-display": True,
        "showArrow": False,
        "textFadeMultiplier": 0,
        "nodeSizeMultiplier": 1,
        "lineSizeMultiplier": 1,
        "collapse-forces": True,
        "centerStrength": 0.518713248970312,
        "repelStrength": 10,
        "linkStrength": 1,
        "linkDistance": 250,
        "scale": 1,
        "close": True
    }
    (obsidian_dir / "graph.json").write_text(
        json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")

    # app.json
    app_config = {
        "alwaysUpdateLinks": True,
        "attachmentFolderPath": "./attachments",
        "newFileLocation": "current",
        "newLinkFormat": "absolute",
        "useMarkdownLinks": False,
        "showUnsupportedFiles": True,
        "promptDelete": False,
    }
    (obsidian_dir / "app.json").write_text(
        json.dumps(app_config, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n[Obsidian配置] .obsidian/ 配置文件已生成")


# =========================== 主流程 ===========================

def main():
    print("=" * 60)
    print("  Obsidian Wiki 知识库构建")
    print("=" * 60)

    # 1. 加载数据
    print("\n[1/5] 加载数据...")
    pokemon_list = json.loads(POKEMON_FILE.read_text(encoding="utf-8"))
    items_list = json.loads(ITEMS_FILE.read_text(encoding="utf-8"))
    print(f"  精灵: {len(pokemon_list)} 条")
    print(f"  道具: {len(items_list)} 条")

    # 2. 创建目录结构
    print("\n[2/5] 创建目录结构...")
    entity_dir = WIKI_DIR / "entity"
    concept_dir = WIKI_DIR / "concept"
    WIKI_DIR.mkdir(parents=True, exist_ok=True)
    entity_dir.mkdir(parents=True, exist_ok=True)
    concept_dir.mkdir(parents=True, exist_ok=True)
    print("  目录已创建")

    # 3. 构建实体
    print("\n[3/5] 构建实体 md 文件...")
    pokemon_index = build_pokemon_entities(pokemon_list, entity_dir)
    item_index = build_item_entities(items_list, entity_dir)
    skill_data = build_skill_entities(pokemon_list, pokemon_index, entity_dir)

    # 4. 构建概念
    print("\n[4/5] 构建概念 md 文件...")
    build_attribute_concepts(pokemon_index, concept_dir)
    build_stage_concepts(pokemon_index, concept_dir)
    build_skill_type_concepts(skill_data, concept_dir)
    build_item_category_concepts(item_index, concept_dir)
    build_item_subcategory_concepts(item_index, concept_dir)
    build_rarity_concepts(item_index, concept_dir)

    # 5. 生成索引和配置
    print("\n[5/5] 生成索引和配置...")
    build_index(pokemon_index, item_index, skill_data, WIKI_DIR)
    copy_raw_data(WIKI_DIR)
    build_obsidian_config(WIKI_DIR, pokemon_index, item_index, skill_data)

    # 统计
    print("\n" + "=" * 60)
    print("  构建完成! 统计")
    print("=" * 60)
    entity_counts = {
        d: len(list((entity_dir / d).glob("*.md")))
        for d in ["精灵", "道具", "技能"]
    }
    concept_counts = {
        d: len(list((concept_dir / d).glob("*.md")))
        for d in ["属性", "精灵阶段", "技能类型", "道具分类", "道具子分类", "稀有度"]
    }

    total_entity = sum(entity_counts.values())
    total_concept = sum(concept_counts.values())

    print(f"\n  实体文件: {total_entity}")
    for k, v in entity_counts.items():
        print(f"    entity/{k}: {v}")

    print(f"\n  概念文件: {total_concept}")
    for k, v in concept_counts.items():
        print(f"    concept/{k}: {v}")

    print(f"\n  Wiki 目录: {WIKI_DIR}")
    print(f"  用 Obsidian 打开即可浏览知识图谱!")


if __name__ == "__main__":
    main()

"""
爬虫工具函数 - URL处理、文件名安全化、数据去重、wikitext解析等
"""

import re
from typing import Dict, Optional, List
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


def safe_filename(text: str) -> str:
    """将文本转换为安全的文件名（去除Windows不允许的字符）

    Args:
        text: 原始文本（如精灵名称）

    Returns:
        安全的文件名
    """
    # Windows 文件名不允许的字符: \ / : * ? " < > |
    invalid_chars = r'[\\/:*?"<>|]'
    safe = re.sub(invalid_chars, "_", text)
    # 去除首尾空格和点号
    safe = safe.strip(" .")
    # 限制长度
    if len(safe) > 100:
        safe = safe[:100]
    return safe


def resolve_url(href: str, base_url: str) -> str:
    """将相对URL解析为完整URL

    Args:
        href: 链接的href属性值
        base_url: 基础URL

    Returns:
        完整的URL字符串，如果无效则返回空字符串
    """
    if not href:
        return ""

    if href.startswith("javascript:"):
        return ""

    if href.startswith("http://") or href.startswith("https://"):
        return href

    if href.startswith("/"):
        return urljoin(base_url, href)

    return ""


def is_valid_pokemon_link(text: str) -> bool:
    """判断链接文本是否可能是精灵页面

    Args:
        text: 链接显示文本

    Returns:
        True 表示可能是精灵链接
    """
    if not text or len(text) < 2:
        return False

    # 排除非精灵页面
    exclude_keywords = [
        "图鉴", "筛选", "首页", "WIKI", "工具", "计算器",
        "攻略", "帮助", "道具", "技能", "家具", "服装",
        "地区", "副本", "邮件", "地图", "阵容", "任务",
        "随机", "CC BY-NC-SA", "首页", "工具", "攻略",
        "创建新页面", "编辑帮助", "个人设置", "上传文件",
        "测试页面", "配置菜单栏", "配置全局CSS", "配置全局JS",
        "配置整站通告", "配置小组件", "最近更改", "文件列表",
        "特殊页面", "分类索引", "随机页面", "刷新当前页缓存",
    ]

    return not any(keyword in text for keyword in exclude_keywords)


def extract_sprite_stats(soup: BeautifulSoup, verbose: bool = True) -> Dict[str, str]:
    """从 BWIKI 精灵页面提取 6 项属性数值

    封装好的可复用工具，用于从 BeautifulSoup 提取精灵属性：
      - 生命 (health)
      - 速度 (speed)
      - 物攻 (physical-attack)
      - 物防 (physical-defense)
      - 魔攻 (magic-attack)
      - 魔防 (magic-defense)

    Args:
        soup: BeautifulSoup 解析后的对象
        verbose: 是否打印详细日志

    Returns:
        包含所有找到属性的 dict: {属性名: 数值字符串}
    """
    # span id 和对应的中文标签映射
    attr_id_map = {
        "health": "生命",
        "speed": "速度",
        "physical-attack": "物攻",
        "physical-defense": "物防",
        "magic-attack": "魔攻",
        "magic-defense": "魔防",
    }

    stats = {}

    for attr_id, attr_name in attr_id_map.items():
        elem = soup.find("span", id=attr_id)
        if elem:
            value = elem.get_text(strip=True)
            stats[attr_name] = value
            if verbose:
                print(f"      [OK] 提取 {attr_name}: {value}")
        else:
            if verbose:
                print(f"      [FAIL] 未找到 {attr_name} (span id={attr_id})")

    if verbose:
        print(f"      [INFO] stats 完整结果: {stats}")

    return stats


def parse_wikitext_pokemon_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 精灵页面的 wikitext 解析精灵核心信息

    解析 {{精灵信息 ... }} 模板中的所有参数,
    包括属性数值、主属性、特性、进化条件等。
    与 HTML 解析不同, wikitext 中的数据是源数据, 不受 JS 渲染影响。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的精灵信息字典, 包含:
        - attribute: 主属性
        - stats: {生命, 速度, 物攻, 物防, 魔攻, 魔防}
        - trait: 特性
        - trait_desc: 特性描述
        - pokemon_type: 精灵类型
        - stage: 进化阶段
        - evolution: 进化条件
        - description: 精灵描述
        - acquire: 获得方式
        - height/weight: 体型/重量
        - skill_names: 技能名称列表
    """
    # 提取 {{精灵信息 ... }} 模板块
    template_re = re.compile(r'\{\{精灵信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        if verbose:
            print("      [WARN] 未找到 {{精灵信息}} 模板")
        return {}

    template_content = match.group(1)

    # 解析 |key=value 对
    # 策略: 按 | 分割, 每次找到 |key= 或 |key\n= 模式
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        # 查找 |key = value 或 |key=value 模式
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            # 保存上一个参数
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()

            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            # 续行 (多行值)
            if current_key and line.strip():
                current_value.append(line.strip())

    # 保存最后一个参数
    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 结构化输出
    info = {}

    # 主属性
    if '主属性' in raw_params:
        info['attribute'] = raw_params['主属性']

    # 属性数值
    stat_fields = ['生命', '速度', '物攻', '物防', '魔攻', '魔防']
    stats = {}
    for field in stat_fields:
        if field in raw_params:
            value = raw_params[field].strip()
            # 去除可能的备注 (如 <!-- -->)
            value = re.sub(r'<!--.*?-->', '', value).strip()
            stats[field] = value
    if stats:
        info['stats'] = stats

    # 特性 (模板: {{特性|特性名|特性描述}} 或纯文本)
    if '特性' in raw_params:
        trait_raw = raw_params['特性'].strip()
        trait_match = re.match(r'\{\{特性\|(.*?)\|(.*?)\}\}', trait_raw)
        if trait_match:
            info['trait'] = trait_match.group(1).strip()
            info['trait_desc'] = trait_match.group(2).strip()
        else:
            info['trait'] = trait_raw

    # 特性描述
    if '特性描述' in raw_params:
        info['trait_desc'] = raw_params['特性描述'].strip()

    # 精灵类型
    if '精灵类型' in raw_params:
        info['pokemon_type'] = raw_params['精灵类型'].strip()

    # 进化
    if '进化条件' in raw_params:
        info['evolution'] = raw_params['进化条件'].strip()
    if '精灵阶段' in raw_params:
        info['stage'] = raw_params['精灵阶段'].strip()
    if '精灵初阶名称' in raw_params:
        info['base_form'] = raw_params['精灵初阶名称'].strip()

    # 精灵描述
    if '精灵描述' in raw_params:
        info['description'] = raw_params['精灵描述'].strip()

    # 获得方式
    if '获得方式' in raw_params:
        info['acquire'] = raw_params['获得方式'].strip()

    # 体型/重量
    if '体型' in raw_params:
        info['height'] = raw_params['体型'].strip()
    if '体重' in raw_params:
        info['weight'] = raw_params['体重'].strip()

    # 分布
    if '分布地区' in raw_params:
        info['distribution_area'] = raw_params['分布地区'].strip()
    if '分布时间' in raw_params:
        info['distribution_time'] = raw_params['分布时间'].strip()

    # 技能名称列表 (逗号分隔)
    if '技能' in raw_params:
        skill_names = [s.strip() for s in raw_params['技能'].split(',') if s.strip()]
        info['skill_names'] = skill_names

    # 可学技能石
    if '可学技能石' in raw_params:
        stones = [s.strip() for s in raw_params['可学技能石'].split(',') if s.strip()]
        info['learnable_skill_stones'] = stones

    # 血脉技能
    if '血脉技能' in raw_params:
        info['bloodline_skill'] = raw_params['血脉技能'].strip()

    if verbose:
        attr = info.get('attribute', '?')
        stats_count = len(info.get('stats', {}))
        skill_count = len(info.get('skill_names', []))
        print(f"      [WIKITEXT] 属性={attr} stats={stats_count}/6 技能名={skill_count}")

    return info


def parse_wikitext_item_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 道具页面的 wikitext 解析道具核心信息

    解析 {{物品信息 ... }} 模板中的所有参数。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的道具信息字典, 包含:
        - name: 物品名称
        - rarity: 稀有度
        - main_category: 主分类
        - sub_category: 次分类
        - usage: 用途
        - description: 描述
        - source: 来源
        - icon: 图标ID
        - version: 道具版本
    """
    # 提取 {{物品信息 ... }} 模板块
    template_re = re.compile(r'\{\{物品信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        if verbose:
            print("      [WARN] 未找到 {{物品信息}} 模板")
        return {}

    template_content = match.group(1)

    # 按 |key=value 解析参数
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()
            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            if current_key and line.strip():
                current_value.append(line.strip())

    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 字段映射: wikitext字段名 -> 输出字段名
    field_map = {
        '物品名称': 'name',
        '稀有度': 'rarity',
        '主分类': 'main_category',
        '次分类': 'sub_category',
        '用途': 'usage',
        '描述': 'description',
        '来源': 'source',
        'icon': 'icon',
        '道具版本': 'version',
    }

    info = {}
    for raw_key, mapped_key in field_map.items():
        if raw_key in raw_params:
            info[mapped_key] = raw_params[raw_key].strip()

    if verbose:
        name = info.get('name', '?')
        cat = info.get('main_category', '?')
        has_desc = bool(info.get('description'))
        print(f"      [ITEM-WIKITEXT] 名称={name} 分类={cat} 描述={'有' if has_desc else '无'}")

    return info


def parse_wikitext_skill_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 技能页面的 wikitext 解析技能核心信息

    解析 {{技能信息 ... }} 模板中的所有参数。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的技能信息字典, 包含:
        - name: 技能名称
        - attribute: 属性
        - category: 技能类别 (物攻/魔攻/防御/状态)
        - energy_cost: 耗能
        - power: 威力
        - effect: 效果
        - description: 描述
        - version: 技能版本
    """
    # 提取 {{技能信息 ... }} 模板块
    template_re = re.compile(r'\{\{技能信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        if verbose:
            print("      [WARN] 未找到 {{技能信息}} 模板")
        return {}

    template_content = match.group(1)

    # 按 |key=value 解析参数
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()
            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            if current_key and line.strip():
                current_value.append(line.strip())

    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 字段映射: wikitext字段名 -> 输出字段名
    field_map = {
        '技能名称': 'name',
        '属性': 'attribute',
        '技能类别': 'category',
        '耗能': 'energy_cost',
        '威力': 'power',
        '效果': 'effect',
        '描述': 'description',
        '技能版本': 'version',
    }

    info = {}
    for raw_key, mapped_key in field_map.items():
        if raw_key in raw_params:
            info[mapped_key] = raw_params[raw_key].strip()

    if verbose:
        name = info.get('name', '?')
        attr = info.get('attribute', '?')
        cat = info.get('category', '?')
        print(f"      [SKILL-WIKITEXT] 名称={name} 属性={attr} 类别={cat}")

    return info


def parse_wikitext_clothing_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 服装页面的 wikitext 解析服装核心信息

    解析 {{服装信息 ... }} 模板中的所有参数。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的服装信息字典
    """
    # 提取 {{服装信息 ... }} 模板块
    template_re = re.compile(r'\{\{服装信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        # 尝试 {{物品信息}} 模板（有些服装可能使用通用物品模板）
        template_re2 = re.compile(r'\{\{物品信息(.*?)\}\}', re.DOTALL)
        match2 = template_re2.search(wikitext)
        if match2:
            if verbose:
                print("      [INFO] 使用 {{物品信息}} 模板解析服装")
            return parse_wikitext_item_info(wikitext, verbose)
        if verbose:
            print("      [WARN] 未找到 {{服装信息}} 或 {{物品信息}} 模板")
        return {}

    template_content = match.group(1)

    # 按 |key=value 解析参数
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()
            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            if current_key and line.strip():
                current_value.append(line.strip())

    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 字段映射: wikitext字段名 -> 输出字段名
    field_map = {
        '服装名称': 'name',
        '名称': 'name',
        '稀有度': 'rarity',
        '部位': 'position',
        '获取方式': 'acquire',
        '描述': 'description',
        '来源': 'source',
        'icon': 'icon',
        '价格': 'price',
        '版本': 'version',
    }

    info = {}
    for raw_key, mapped_key in field_map.items():
        if raw_key in raw_params:
            info[mapped_key] = raw_params[raw_key].strip()

    if verbose:
        name = info.get('name', '?')
        pos = info.get('position', '?')
        has_desc = bool(info.get('description'))
        print(f"      [CLOTHING-WIKITEXT] 名称={name} 部位={pos} 描述={'有' if has_desc else '无'}")

    return info


def parse_wikitext_furniture_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 家具页面的 wikitext 解析家具核心信息

    解析 {{家具信息 ... }} 模板中的所有参数。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的家具信息字典
    """
    # 提取 {{家具信息 ... }} 模板块
    template_re = re.compile(r'\{\{家具信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        # 尝试 {{物品信息}} 模板（有些家具可能使用通用物品模板）
        template_re2 = re.compile(r'\{\{物品信息(.*?)\}\}', re.DOTALL)
        match2 = template_re2.search(wikitext)
        if match2:
            if verbose:
                print("      [INFO] 使用 {{物品信息}} 模板解析家具")
            return parse_wikitext_item_info(wikitext, verbose)
        if verbose:
            print("      [WARN] 未找到 {{家具信息}} 或 {{物品信息}} 模板")
        return {}

    template_content = match.group(1)

    # 按 |key=value 解析参数
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()
            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            if current_key and line.strip():
                current_value.append(line.strip())

    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 字段映射: wikitext字段名 -> 输出字段名
    field_map = {
        '家具名称': 'name',
        '名称': 'name',
        '稀有度': 'rarity',
        '类型': 'furniture_type',
        '获取方式': 'acquire',
        '描述': 'description',
        '来源': 'source',
        'icon': 'icon',
        '价格': 'price',
        '版本': 'version',
    }

    info = {}
    for raw_key, mapped_key in field_map.items():
        if raw_key in raw_params:
            info[mapped_key] = raw_params[raw_key].strip()

    if verbose:
        name = info.get('name', '?')
        ftype = info.get('furniture_type', '?')
        has_desc = bool(info.get('description'))
        print(f"      [FURNITURE-WIKITEXT] 名称={name} 类型={ftype} 描述={'有' if has_desc else '无'}")

    return info


def parse_wikitext_fruit_info(wikitext: str, verbose: bool = True) -> Dict:
    """从 BWIKI 精灵果实页面的 wikitext 解析精灵果实核心信息

    解析 {{果实信息 ... }} 或 {{物品信息 ... }} 模板中的所有参数。

    Args:
        wikitext: 原始 wikitext 字符串 (来自 ?action=raw)
        verbose: 是否打印详细日志

    Returns:
        解析后的精灵果实信息字典
    """
    # 提取 {{果实信息 ... }} 或 {{精灵果实信息 ... }} 模板块
    template_re = re.compile(r'\{\{(?:精灵果实|果实)信息(.*?)\}\}', re.DOTALL)
    match = template_re.search(wikitext)

    if not match:
        # 尝试 {{物品信息}} 模板（有些果实可能使用通用物品模板）
        template_re2 = re.compile(r'\{\{物品信息(.*?)\}\}', re.DOTALL)
        match2 = template_re2.search(wikitext)
        if match2:
            if verbose:
                print("      [INFO] 使用 {{物品信息}} 模板解析果实")
            return parse_wikitext_item_info(wikitext, verbose)
        if verbose:
            print("      [WARN] 未找到 {{果实信息}} 或 {{物品信息}} 模板")
        return {}

    template_content = match.group(1)

    # 按 |key=value 解析参数
    raw_params = {}
    current_key = None
    current_value = []

    for line in template_content.split('\n'):
        param_match = re.match(r'^\s*\|\s*([^=]+?)\s*=\s*(.*)', line)

        if param_match:
            if current_key:
                raw_params[current_key] = '\n'.join(current_value).strip()
            current_key = param_match.group(1).strip()
            value = param_match.group(2)
            current_value = [value] if value else []
        else:
            if current_key and line.strip():
                current_value.append(line.strip())

    if current_key:
        raw_params[current_key] = '\n'.join(current_value).strip()

    # 字段映射: wikitext字段名 -> 输出字段名
    field_map = {
        '果实名称': 'name',
        '名称': 'name',
        '稀有度': 'rarity',
        '类型': 'fruit_type',
        '效果': 'effect',
        '获取方式': 'acquire',
        '描述': 'description',
        '来源': 'source',
        'icon': 'icon',
        '价格': 'price',
        '版本': 'version',
    }

    info = {}
    for raw_key, mapped_key in field_map.items():
        if raw_key in raw_params:
            info[mapped_key] = raw_params[raw_key].strip()

    if verbose:
        name = info.get('name', '?')
        ftype = info.get('fruit_type', '?')
        has_desc = bool(info.get('description'))
        print(f"      [FRUIT-WIKITEXT] 名称={name} 类型={ftype} 描述={'有' if has_desc else '无'}")

    return info


def extract_links_from_local_html(html_path: str, skip_keywords: list = None, verbose: bool = True) -> list:
    """从本地保存的 HTML 图鉴页面中提取链接列表

    Args:
        html_path: 本地 HTML 文件路径
        skip_keywords: 要跳过的关键词列表
        verbose: 是否打印日志

    Returns:
        链接列表，每个元素为 {'name': 名称, 'url': 完整URL}
    """
    from pathlib import Path
    from urllib.parse import unquote

    if skip_keywords is None:
        skip_keywords = []
    
    # 默认的跳过关键词
    default_skip = ['分类:', '模板:', '特殊:', '文件:', 'MediaWiki:', 
                   'index.php', 'widget:', '首页', '图鉴', '地图', '工具', '攻略', '其他',
                   '精灵筛选', '精灵蛋筛选', '道具筛选', '技能筛选', '精灵蛋图鉴']
    all_skip = default_skip + skip_keywords

    html_file = Path(html_path)
    if not html_file.exists():
        if verbose:
            print(f"  [HTML-EXTRACT] HTML文件不存在: {html_path}")
        return []

    try:
        html = html_file.read_text(encoding='utf-8')
        soup = BeautifulSoup(html, 'html.parser')
        
        # 找主要内容区域
        content = soup.find('div', id='mw-content-text')
        if not content:
            if verbose:
                print(f"  [HTML-EXTRACT] 未找到 mw-content-text 区域")
            return []
        
        links = content.find_all('a', href=True)
        item_links = []
        seen = set()
        
        for a in links:
            href = a.get('href', '')
            if not href.startswith('/rocom/'):
                continue
                
            href_part = href.replace('/rocom/', '')
            title = a.get('title', '')
            
            # 过滤掉明显的非目标
            if any(skip in href_part or skip in title for skip in all_skip):
                continue
            
            # 跳过文件链接（如 "文件:xxx.png"）
            if href_part.startswith('文件:') or href_part.startswith('%E6%96%87%E4%BB%B6:'):
                continue
            
            # 跳过带冒号的（通常是特殊页面）
            if ':' in href_part and not href_part.startswith('%'):
                continue
                
            url = f'https://wiki.biligame.com{href}'
            name = unquote(href_part)
            
            if url not in seen and name and len(name) > 1:
                seen.add(url)
                item_links.append({'name': name, 'url': url})
        
        if verbose:
            print(f"  [HTML-EXTRACT] 从 {html_file.name} 提取 {len(item_links)} 个链接")
        
        return item_links
    except Exception as e:
        if verbose:
            print(f"  [HTML-EXTRACT] 解析HTML失败: {e}")
        return []


def parse_dungeon_html(html_path: str, verbose: bool = True) -> List[Dict]:
    """从副本图鉴 HTML 文件解析所有副本数据
    
    Args:
        html_path: 本地 HTML 文件路径
        verbose: 是否打印详细日志
        
    Returns:
        副本列表，每个副本包含 name, description, stages, drops 等字段
    """
    from pathlib import Path
    
    html_file = Path(html_path)
    if not html_file.exists():
        if verbose:
            print(f"  [DUNGEON-PARSE] HTML文件不存在: {html_path}")
        return []
    
    try:
        html = html_file.read_text(encoding='utf-8')
        soup = BeautifulSoup(html, 'html.parser')
        
        dungeons = []
        
        # 找到所有副本卡片
        cards = soup.find_all('div', class_='rocom_dungeon_card')
        
        if verbose:
            print(f"  [DUNGEON-PARSE] 找到 {len(cards)} 个副本卡片")
        
        for idx, card in enumerate(cards, 1):
            try:
                # 副本名称
                name_elem = card.find('p', class_='rocom_dungeon_card_title_name')
                name = name_elem.get_text(strip=True) if name_elem else ''
                
                # 副本描述
                desc_elem = card.find('div', class_='rocom_dungeon_card_text')
                description = ''
                if desc_elem:
                    desc_p = desc_elem.find('p')
                    if desc_p:
                        description = desc_p.get_text(strip=True)
                
                # 关卡信息 (如 "0/2")
                stages_info = ''
                stages_elem = card.find('div', class_='rocom_dungeon_card_logo_box')
                if stages_elem:
                    span = stages_elem.find('span')
                    if span:
                        stages_info = span.get_text(strip=True)
                
                # 解析关卡数量
                total_stages = 0
                completed_stages = 0
                if stages_info and '/' in stages_info:
                    parts = stages_info.split('/')
                    if len(parts) == 2:
                        try:
                            completed_stages = int(parts[0])
                            total_stages = int(parts[1])
                        except ValueError:
                            pass
                
                # 解析掉落物品
                drops = []
                spirit_icon_div = card.find('div', class_='rocom_dungeon_card_spirit_icon')
                if spirit_icon_div:
                    prop_boxes = spirit_icon_div.find_all('div', class_='rocom_general_prop_box')
                    
                    for prop_box in prop_boxes:
                        try:
                            # 物品图片和名称
                            img_tags = prop_box.find_all('img')
                            item_icon = ''
                            item_name = ''
                            for img in img_tags:
                                alt = img.get('alt', '')
                                src = img.get('src', '')
                                if alt and alt != '物品 背景.png':
                                    item_name = alt
                                    item_icon = src
                                elif src and not item_icon:
                                    item_icon = src
                            
                            # 物品数量
                            quantity = 1
                            overlay = prop_box.find('div', class_='rocom_general_prop_overlay')
                            if overlay:
                                q_text = overlay.get_text(strip=True)
                                try:
                                    quantity = int(q_text)
                                except ValueError:
                                    pass
                            
                            # 稀有度 (从边框颜色判断)
                            rarity = '普通'
                            rare_div = prop_box.find('div', class_='rocom_general_prop_rare')
                            if rare_div:
                                style = rare_div.get('style', '')
                                if 'rgb(239,160,18)' in style:
                                    rarity = '稀有'
                                elif 'rgb(127,77,255)' in style:
                                    rarity = '史诗'
                                elif 'rgb(66,167,204)' in style:
                                    rarity = '普通'
                            
                            if item_name:
                                drops.append({
                                    'name': item_name,
                                    'quantity': quantity,
                                    'rarity': rarity,
                                    'icon': item_icon
                                })
                        except Exception as e:
                            if verbose:
                                print(f"    [WARN] 解析掉落物品失败: {e}")
                
                dungeon_data = {
                    'name': name,
                    'description': description,
                    'stages_info': stages_info,
                    'total_stages': total_stages,
                    'completed_stages': completed_stages,
                    'drops': drops
                }
                
                dungeons.append(dungeon_data)
                
                if verbose:
                    print(f"  [{idx}/{len(cards)}] 解析副本: {name} ({len(drops)}个掉落)")
                    
            except Exception as e:
                if verbose:
                    print(f"  [ERROR] 解析第 {idx} 个副本失败: {e}")
        
        if verbose:
            print(f"  [DUNGEON-PARSE] 完成! 共解析 {len(dungeons)} 个副本")
        
        return dungeons
        
    except Exception as e:
        if verbose:
            print(f"  [DUNGEON-PARSE] 解析HTML失败: {e}")
        return []
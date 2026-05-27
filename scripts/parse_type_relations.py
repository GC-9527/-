"""
解析从 rocokingdomworld 网站获取的属性克制数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

RAW_DIR = Path('data/Wiki/Raw')
OUTPUT_DIR = Path('data/processed')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 属性名称对应关系
PROPERTY_MAP = {
    '普通': 'normal',
    '草': 'grass',
    '火': 'fire',
    '水': 'water',
    '光': 'light',
    '地': 'ground',
    '冰': 'ice',
    '龙': 'dragon',
    '电': 'electric',
    '毒': 'poison',
    '虫': 'bug',
    '武': 'fighting',
    '翼': 'flying',
    '萌': 'fairy',
    '幽': 'ghost',
    '恶': 'dark',
    '机械': 'steel',
    '幻': 'psychic'
}

# 反向映射
PROPERTY_MAP_REVERSE = {v: k for k, v in PROPERTY_MAP.items()}

def parse_type_relations():
    """解析属性克制关系"""
    print("=" * 70)
    print("解析属性克制数据...")
    print("=" * 70)
    
    html_file = RAW_DIR / 'rocokingdomworld_region_3.html'
    
    if not html_file.exists():
        print(f"错误: 文件不存在 - {html_file}")
        return None
    
    html = html_file.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')
    
    type_data = []
    
    # 找到所有的 article 元素
    articles = soup.find_all('article', class_='toon-card')
    print(f'\n找到 {len(articles)} 个属性卡片')
    
    for article in articles:
        # 获取属性名称
        type_pill = article.find('span', class_='type-pill')
        if not type_pill:
            continue
        
        type_name_cn = type_pill.text.strip()
        type_name_en = PROPERTY_MAP.get(type_name_cn, type_name_cn)
        
        # 获取精灵数量
        count_div = article.find('div', class_='text-sm text-ink-muted')
        count_text = count_div.text.strip() if count_div else ''
        count_match = re.search(r'(\d+)\s*只', count_text)
        pokemon_count = int(count_match.group(1)) if count_match else 0
        
        # 获取克制关系
        super_effective = []
        not_very_effective = []
        
        # 查找克制和被克制部分
        sections = article.find_all('div', class_='space-y-2')
        if sections:
            section = sections[0]
            
            # 克制部分
            super_div = section.find(string='克制')
            if super_div:
                parent = super_div.parent
                pill_container = parent.find_next('div', class_='flex flex-wrap')
                if pill_container:
                    for pill in pill_container.find_all('span', class_='type-pill'):
                        se_name = pill.text.strip()
                        if se_name and se_name != '无':
                            super_effective.append(se_name)
            
            # 被克制部分
            not_div = section.find(string='被克制')
            if not_div:
                parent = not_div.parent
                pill_container = parent.find_next('div', class_='flex flex-wrap')
                if pill_container:
                    for pill in pill_container.find_all('span', class_='type-pill'):
                        nve_name = pill.text.strip()
                        if nve_name:
                            not_very_effective.append(nve_name)
        
        # 构建数据
        type_info = {
            'name_cn': type_name_cn,
            'name_en': type_name_en,
            'pokemon_count': pokemon_count,
            'super_effective': super_effective,  # 克制（我方攻击方）
            'super_effective_en': [PROPERTY_MAP.get(t, t) for t in super_effective],
            'not_very_effective': not_very_effective,  # 被克制（我方被攻击）
            'not_very_effective_en': [PROPERTY_MAP.get(t, t) for t in not_very_effective]
        }
        
        type_data.append(type_info)
        
        # 打印
        print(f'\n{type_name_cn} ({pokemon_count}只):')
        print(f'  克制: {", ".join(super_effective) if super_effective else "无"}')
        print(f'  被克制: {", ".join(not_very_effective) if not_very_effective else "无"}')
    
    # 保存完整数据
    output_file = OUTPUT_DIR / 'type_relations.json'
    output_file.write_text(json.dumps(type_data, ensure_ascii=False, indent=2), encoding='utf-8')
    
    print(f'\n' + '=' * 70)
    print(f'数据已保存到: {output_file}')
    print(f'总共 {len(type_data)} 个属性')
    print('=' * 70)
    
    return type_data


def build_relation_matrix(type_data):
    """构建属性克制矩阵"""
    print('\n' + '=' * 70)
    print('构建属性克制矩阵...')
    print('=' * 70)
    
    if not type_data:
        return None
    
    # 获取所有属性名称
    types = [t['name_cn'] for t in type_data]
    
    # 构建矩阵
    matrix = {}
    for attack_type in type_data:
        attack_name = attack_type['name_cn']
        matrix[attack_name] = {}
        
        for defend_type in type_data:
            defend_name = defend_type['name_cn']
            relation = 1.0  # 默认是1x
            
            # 检查克制关系
            if defend_name in attack_type['super_effective']:
                relation = 2.0  # 克制是2x
            
            matrix[attack_name][defend_name] = relation
    
    # 保存矩阵
    matrix_file = OUTPUT_DIR / 'type_matrix.json'
    matrix_data = {
        'types': types,
        'matrix': matrix,
        'source': 'rocokingdomworld.org'
    }
    matrix_file.write_text(json.dumps(matrix_data, ensure_ascii=False, indent=2), encoding='utf-8')
    
    print(f'克制矩阵已保存到: {matrix_file}')
    
    # 打印一个简化版
    print('\n' + '-' * 70)
    print('克制矩阵预览 (行=攻击方, 列=防御方):')
    print('-' * 70)
    
    # 打印表头
    header = ' ' * 8 + ''.join(f'{t[:2]:4}' for t in types[:8])
    print(header)
    
    # 打印前8行
    for attack_type in types[:8]:
        row = f'{attack_type[:6]:8}'
        for defend_type in types[:8]:
            val = matrix[attack_type][defend_type]
            if val == 2:
                row += f' 2x '
            elif val == 0.5:
                row += f'½x '
            else:
                row += f' 1x '
        print(row)
    
    return matrix_data


def update_obsidian_wiki(type_data):
    """更新Obsidian知识库中的属性克制数据"""
    print('\n' + '=' * 70)
    print('更新Obsidian知识库...')
    print('=' * 70)
    
    if not type_data:
        return
    
    wiki_dir = Path('data/Wiki')
    wiki_dir.mkdir(parents=True, exist_ok=True)
    
    concepts_dir = wiki_dir / 'concept'
    concepts_dir.mkdir(parents=True, exist_ok=True)
    
    types_dir = concepts_dir / '属性'
    types_dir.mkdir(parents=True, exist_ok=True)
    
    # 为每个属性创建页面
    for type_info in type_data:
        type_name = type_info['name_cn']
        
        # 构建内容
        content = []
        content.append(f'# {type_name}')
        content.append('')
        content.append(f'类型:: {type_name}')
        content.append(f'属性:: 洛克王国世界')
        content.append('')
        
        if type_info['super_effective']:
            content.append(f'## 克制')
            content.append('')
            for se in type_info['super_effective']:
                content.append(f'- [[属性/{se}]]')
            content.append('')
        
        if type_info['not_very_effective']:
            content.append(f'## 被克制')
            content.append('')
            for nve in type_info['not_very_effective']:
                content.append(f'- [[属性/{nve}]]')
            content.append('')
        
        content.append(f'## 精灵数量')
        content.append(f'- {type_info["pokemon_count"]} 只')
        content.append('')
        
        content.append('---')
        content.append('')
        content.append('*数据来源: rocokingdomworld.org*')
        
        # 保存文件
        type_file = types_dir / f'{type_name}.md'
        type_file.write_text('\n'.join(content), encoding='utf-8')
    
    # 创建属性总览页面
    overview_content = []
    overview_content.append('# 属性总览')
    overview_content.append('')
    overview_content.append('## 属性列表')
    overview_content.append('')
    for type_info in type_data:
        name = type_info['name_cn']
        overview_content.append(f'- [[属性/{name}]] ({type_info["pokemon_count"]}只)')
    overview_content.append('')
    overview_content.append('---')
    overview_content.append('')
    overview_content.append('*数据来源: rocokingdomworld.org*')
    
    overview_file = concepts_dir / '属性.md'
    overview_file.write_text('\n'.join(overview_content), encoding='utf-8')
    
    print(f'属性页面已创建在: {types_dir}')


if __name__ == '__main__':
    # 解析
    type_data = parse_type_relations()
    
    if type_data:
        # 构建矩阵
        build_relation_matrix(type_data)
        
        # 更新Obsidian
        update_obsidian_wiki(type_data)
        
        print('\n' + '=' * 70)
        print('属性克制数据解析完成！')
        print('=' * 70)

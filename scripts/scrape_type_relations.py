"""
尝试爬取属性克制数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from bs4 import BeautifulSoup
import json
from pathlib import Path

crawler = BaseCrawler()

# 属性克制页面URL
url = 'https://wiki.biligame.com/rocom/%E5%B1%AC%E6%80%A7%E5%88%BB%E5%88%B6'
print(f'正在访问: {url}')

try:
    # 获取页面HTML
    html = crawler.fetch_page(url)
    print(f'获取成功，页面长度: {len(html)}')
    
    # 解析页面
    soup = BeautifulSoup(html, 'html.parser')
    
    # 查找内容区域
    content_div = soup.find('div', id='mw-content-text') or soup.find('div', id='content')
    
    if not content_div:
        print('未找到内容区域')
        sys.exit(1)
    
    # 查找所有表格
    tables = content_div.find_all('table')
    print(f'找到 {len(tables)} 个表格')
    
    type_relations = {}
    
    # 解析每个表格
    for table_idx, table in enumerate(tables):
        print(f'\n解析表格 {table_idx + 1}:')
        
        # 查找表头
        headers = []
        header_row = table.find('tr')
        if header_row:
            header_cells = header_row.find_all(['th', 'td'])
            headers = [cell.get_text(strip=True) for cell in header_cells]
            print(f'  表头: {headers}')
        
        # 查找数据行
        rows = table.find_all('tr')
        print(f'  找到 {len(rows)} 行数据')
        
        # 解析数据
        for row_idx, row in enumerate(rows[1:], 1):  # 跳过表头
            cells = row.find_all(['td', 'th'])
            row_data = [cell.get_text(strip=True) for cell in cells]
            
            if len(row_data) >= 2:
                attack_type = row_data[0]
                
                # 如果第一列看起来是属性类型
                if attack_type and len(attack_type) <= 5 and any(c not in '0123456789.×÷+-*/' for c in attack_type):
                    print(f'    行 {row_idx}: {row_data}')
                    
                    if attack_type not in type_relations:
                        type_relations[attack_type] = {}
                    
                    # 尝试解析克制关系
                    for col_idx, cell_text in enumerate(row_data[1:], 1):
                        if col_idx - 1 < len(headers[1:]):
                            defend_type = headers[col_idx]
                            relation = cell_text
                            
                            if relation:
                                type_relations[attack_type][defend_type] = relation
    
    # 保存原始数据
    raw_output = Path('data/processed/type_relations_raw.json')
    raw_output.parent.mkdir(exist_ok=True)
    raw_output.write_text(json.dumps(type_relations, ensure_ascii=False, indent=2), encoding='utf-8')
    
    print(f'\n属性克制数据已保存到: {raw_output}')
    print(f'找到 {len(type_relations)} 个属性的克制关系')
    
    # 显示部分数据
    print('\n数据示例:')
    for attack_type, defends in list(type_relations.items())[:5]:
        print(f'  {attack_type}:')
        for defend_type, relation in list(defends.items())[:3]:
            print(f'    → {defend_type}: {relation}')

except Exception as e:
    print(f'出错: {e}')
    import traceback
    traceback.print_exc()

"""
详细检查rocokingdomworld网站的内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from bs4 import BeautifulSoup
import re

raw_dir = Path('data/Wiki/Raw')

print('='*60)
print(' 详细检查 rocokingdomworld 网站')
print('='*60)

# 检查属性克制页面
html_file = raw_dir / 'rocokingdomworld_1.html'
if html_file.exists():
    html = html_file.read_text(encoding='utf-8')
    soup = BeautifulSoup(html, 'html.parser')
    
    print(f'\n--- 属性克制页面 ---')
    
    # 查找表格
    tables = soup.find_all('table')
    print(f'找到 {len(tables)} 个表格')
    
    for i, table in enumerate(tables, 1):
        print(f'\n  表格 {i}:')
        
        # 查看表头
        header_rows = table.find_all('tr')
        if header_rows:
            first_row = header_rows[0]
            headers = [cell.get_text(strip=True) for cell in first_row.find_all(['td', 'th'])]
            print(f'    表头: {headers}')
        
        # 查看前几行
        for j, row in enumerate(header_rows[:5], 1):
            cells = [cell.get_text(strip=True)[:20] for cell in row.find_all(['td', 'th'])]
            print(f'    行 {j}: {cells}')
    
    # 查找所有链接
    print(f'\n--- 所有可爬取页面 ---')
    all_links = soup.find_all('a', href=True)
    
    # 收集可能的数据页面
    data_pages = {}
    for link in all_links:
        href = link['href']
        text = link.get_text(strip=True)
        
        if href and text and len(text) > 0:
            # 完整化链接
            if href.startswith('/'):
                href = 'https://rocokingdomworld.org' + href
            
            data_pages[text] = href
    
    # 按类型分类
    print(f'找到 {len(data_pages)} 个不同的页面链接 (分类列出):')
    
    page_types = {
        '精灵图鉴': [k for k in data_pages if '精灵' in k or 'pokedex' in k],
        '属性克制': [k for k in data_pages if '属性' in k or 'type' in k],
        '道具': [k for k in data_pages if '道具' in k or 'item' in k],
        '强度榜': [k for k in data_pages if '强度' in k or 'tier' in k],
        '地图': [k for k in data_pages if '地图' in k or 'map' in k],
        '计算器': [k for k in data_pages if '计算' in k or 'calculator' in k],
        '孵蛋': [k for k in data_pages if '孵蛋' in k or 'egg' in k],
        '商人': [k for k in data_pages if '商人' in k or 'merchant' in k],
        '活动': [k for k in data_pages if '活动' in k or 'event' in k],
    }
    
    for type_name, pages in page_types.items():
        if pages:
            print(f'\n  {type_name}:')
            for page in pages[:5]:
                print(f'    - {page}: {data_pages[page]}')

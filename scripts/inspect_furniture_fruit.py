"""
查看家具、服装、果实图鉴页面的具体内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from bs4 import BeautifulSoup

raw_dir = Path('data/Wiki/Raw')

pages = [
    ('家具图鉴', '家具图鉴.html'),
    ('服装图鉴', '服装图鉴.html'),
    ('精灵果实图鉴', '精灵果实图鉴.html'),
]

print('='*60)
print(' 查看页面具体内容')
print('='*60)

for page_name, filename in pages:
    filepath = raw_dir / filename
    if filepath.exists():
        html = filepath.read_text(encoding='utf-8')
        soup = BeautifulSoup(html, 'html.parser')
        
        print(f'\n\n--- {page_name} ---')
        print('='*60)
        
        content_div = soup.find(id='mw-content-text')
        if content_div:
            # 查看表格内容
            tables = content_div.find_all('table')
            print(f'\n找到 {len(tables)} 个表格:')
            
            for i, table in enumerate(tables, 1):
                print(f'\n  表格 {i}:')
                
                # 查看表头
                header_rows = table.find_all('tr', limit=2)
                for row in header_rows:
                    cells = [cell.get_text(strip=True) for cell in row.find_all(['td', 'th'])]
                    print(f'    {cells}')
                
                # 查看前几行数据
                data_rows = table.find_all('tr')[2:5]
                if data_rows:
                    print(f'\n    数据示例:')
                    for row in data_rows:
                        cells = [cell.get_text(strip=True) for cell in row.find_all(['td', 'th'])]
                        print(f'    {cells}')
            
            # 查看链接
            links = content_div.find_all('a', href=True)
            wiki_links = []
            for link in links:
                href = link['href']
                if href.startswith('/rocom/') and 'index.php' not in href:
                    text = link.get_text(strip=True)
                    if text and len(text) > 0:
                        wiki_links.append((text, href))
            
            if wiki_links:
                print(f'\n找到 {len(wiki_links)} 个WIKI内部链接 (前20个):')
                for text, href in wiki_links[:20]:
                    print(f'  - {text}: {href}')

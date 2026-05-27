"""
检查一些可能有内容的其他数据页面
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from bs4 import BeautifulSoup
from pathlib import Path
import re

def safe_filename(name):
    illegal_chars = r'[<>:"/\\|?*\x00-\x1f]'
    safe = re.sub(illegal_chars, '_', name)
    safe = safe.strip('. ')
    if len(safe) > 120:
        safe = safe[:120]
    return safe

crawler = BaseCrawler()

pages_to_check = [
    ('地区图鉴', 'https://wiki.biligame.com/rocom/%E5%9C%B0%E5%8C%BA%E5%9B%BE%E9%89%B4'),
    ('副本图鉴', 'https://wiki.biligame.com/rocom/%E5%89%AF%E6%9C%AC%E5%9B%BE%E9%89%B4'),
    ('家具图鉴', 'https://wiki.biligame.com/rocom/%E5%AE%B6%E5%85%B7%E5%9B%BE%E9%89%B4'),
    ('服装图鉴', 'https://wiki.biligame.com/rocom/%E6%9C%8D%E8%A3%85%E5%9B%BE%E9%89%B4'),
    ('精灵蛋图鉴', 'https://wiki.biligame.com/rocom/%E7%B2%BE%E7%81%B5%E5%89%B%8B%E5%9B%BE%E9%89%B4'),
    ('精灵果实图鉴', 'https://wiki.biligame.com/rocom/%E7%B2%BE%E7%81%B5%E6%9E%9C%E5%AE%9E%E5%9B%BE%E9%89%B4'),
    ('任务一览', 'https://wiki.biligame.com/rocom/%E4%BB%BB%E5%8A%A1%E4%B8%80%E8%A7%88'),
    ('升级经验表', 'https://wiki.biligame.com/rocom/%E5%8D%87%E7%BA%A7%E7%BB%8F%E9%AA%8C%E8%A1%A8'),
]

raw_dir = Path('data/Wiki/Raw')
raw_dir.mkdir(parents=True, exist_ok=True)

print('='*60)
print(' 检查其他数据页面')
print('='*60)

available_pages = []

for page_name, url in pages_to_check:
    print(f'\n--- 检查: {page_name} ---')
    try:
        html = crawler.fetch_page(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        # 保存HTML
        safe_name = safe_filename(page_name) + '.html'
        (raw_dir / safe_name).write_text(html, encoding='utf-8')
        
        content_div = soup.find(id='mw-content-text')
        if content_div:
            text = content_div.get_text()
            
            # 判断页面是否有内容
            if '此页面目前没有内容' in text:
                print(f'  页面内容为空')
            else:
                # 检查是否有链接或表格
                links = content_div.find_all('a', href=True)
                tables = content_div.find_all('table')
                print(f'  有内容')
                print(f'     - 文本长度: {len(text)} 字符')
                print(f'     - 链接数量: {len(links)}')
                print(f'     - 表格数量: {len(tables)}')
                
                available_pages.append((page_name, url, links, tables))
        else:
            print(f'  未找到内容区域')
    except Exception as e:
        print(f'  错误: {e}')

# 总结
print('\n' + '='*60)
print(' 数据可用性总结')
print('='*60)
print(f'\n有内容的页面 ({len(available_pages)}):')
for page_name, url, links, tables in available_pages:
    print(f'   - {page_name}: {len(links)}个链接, {len(tables)}个表格')

all_pages = len(pages_to_check)
empty_pages = all_pages - len(available_pages)
print(f'\n空页面: {empty_pages}/{all_pages}')

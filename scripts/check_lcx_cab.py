"""
检查新网站 https://wiki.lcx.cab/lk/index.php 的内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from bs4 import BeautifulSoup
from pathlib import Path

url = 'https://wiki.lcx.cab/lk/index.php'

print('='*60)
print(f' 访问: {url}')
print('='*60)

try:
    # 访问网站
    response = requests.get(url, timeout=30)
    response.encoding = 'utf-8'
    
    print(f'\n状态码: {response.status_code}')
    print(f'内容长度: {len(response.text)} 字符')
    
    # 保存HTML
    raw_dir = Path('data/Wiki/Raw')
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / 'lcx_cab_homepage.html').write_text(response.text, encoding='utf-8')
    print(f'HTML已保存到: data/Wiki/Raw/lcx_cab_homepage.html')
    
    # 解析页面
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 查看标题
    title = soup.find('title')
    if title:
        print(f'\n网站标题: {title.get_text(strip=True)}')
    
    # 查看导航栏
    print(f'\n--- 导航链接 ---')
    nav_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        text = link.get_text(strip=True)
        
        if text and len(text) > 0 and 'javascript' not in href:
            nav_links.append((text, href))
    
    print(f'找到 {len(nav_links)} 个链接 (前50个):')
    for i, (text, href) in enumerate(nav_links[:50], 1):
        print(f'  {i:2d}. {text:<20} -&gt; {href}')
    
    # 查找表格
    print(f'\n--- 表格 ---')
    tables = soup.find_all('table')
    print(f'找到 {len(tables)} 个表格')
    
    for i, table in enumerate(tables[:3], 1):
        print(f'\n  表格 {i}:')
        rows = table.find_all('tr')
        for row in rows[:3]:
            cells = [cell.get_text(strip=True)[:20] for cell in row.find_all(['td', 'th'])]
            print(f'    {cells}')
    
    # 查找页面主体内容
    print(f'\n--- 页面主体内容预览 ---')
    main_content = soup.find(['body', 'main', 'div'])
    if main_content:
        text = main_content.get_text()
        print(text[:2000])
    
except Exception as e:
    print(f'\n错误: {e}')
    import traceback
    traceback.print_exc()

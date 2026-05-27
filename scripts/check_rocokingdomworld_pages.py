"""
检查rocokingdomworld网站的具体页面内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from bs4 import BeautifulSoup
from pathlib import Path
import time
import json

print('='*60)
print(' 检查 rocokingdomworld 具体页面')
print('='*60)

pages_to_check = [
    ('属性克制', 'https://rocokingdomworld.org/zh/types'),
    ('精灵图鉴', 'https://rocokingdomworld.org/zh/pokedex'),
    ('道具', 'https://rocokingdomworld.org/zh/items'),
    ('强度榜', 'https://rocokingdomworld.org/zh/tier-list'),
]

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
}

raw_dir = Path('data/Wiki/Raw')
raw_dir.mkdir(parents=True, exist_ok=True)

for name, url in pages_to_check:
    print(f'\n--- {name}: {url} ---')
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.encoding = 'utf-8'
        
        print(f'状态码: {response.status_code}')
        
        # 保存HTML
        filename = f'rocokingdomworld_{name}.html'
        (raw_dir / filename).write_text(response.text, encoding='utf-8')
        print(f'已保存到: {filename}')
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 查找是否有表格
        tables = soup.find_all('table')
        print(f'找到 {len(tables)} 个表格')
        
        # 查找页面文本
        text = soup.get_text()
        print(f'文本长度: {len(text)} 字符')
        
        # 查看前2000字符
        print(f'\n内容预览 (前1500字符):')
        print(text[:1500])
        
        # 查找所有链接
        links = soup.find_all('a', href=True)
        print(f'\n找到 {len(links)} 个链接 (前20个):')
        for link in links[:20]:
            href = link['href']
            if href and href.startswith('/'):
                href = 'https://rocokingdomworld.org' + href
            text = link.get_text(strip=True)
            if text:
                print(f'  - {text[:30]}: {href}')
        
    except Exception as e:
        print(f'错误: {e}')
    
    time.sleep(1)

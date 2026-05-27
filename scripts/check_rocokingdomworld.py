"""
检查新网站 https://rocokingdomworld.org/zh/types/ 的内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from bs4 import BeautifulSoup
from pathlib import Path
import time

print('='*60)
print(' 访问: https://rocokingdomworld.org/zh/types/')
print('='*60)

urls_to_check = [
    'https://rocokingdomworld.org/zh/types/',
    'https://rocokingdomworld.org/zh/',
]

raw_dir = Path('data/Wiki/Raw')
raw_dir.mkdir(parents=True, exist_ok=True)

for i, url in enumerate(urls_to_check, 1):
    print(f'\n--- 检查 {i}/{len(urls_to_check)}: {url}')
    try:
        # 添加请求头，模拟浏览器
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.encoding = 'utf-8'
        
        print(f'状态码: {response.status_code}')
        print(f'内容长度: {len(response.text)} 字符')
        
        # 保存HTML
        filename = f'rocokingdomworld_{i}.html'
        (raw_dir / filename).write_text(response.text, encoding='utf-8')
        print(f'HTML已保存到: data/Wiki/Raw/{filename}')
        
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
        for j, (text, href) in enumerate(nav_links[:50], 1):
            print(f'  {j:2d}. {text[:30]:<30} -> {href}')
        
        # 查找表格
        print(f'\n--- 表格 ---')
        tables = soup.find_all('table')
        print(f'找到 {len(tables)} 个表格')
        
        for j, table in enumerate(tables[:3], 1):
            print(f'\n  表格 {j}:')
            rows = table.find_all('tr')
            for row in rows[:3]:
                cells = [cell.get_text(strip=True)[:20] for cell in row.find_all(['td', 'th'])]
                print(f'    {cells}')
        
        # 查找页面主体内容
        print(f'\n--- 页面主体内容预览 ---')
        text = soup.get_text()
        print(text[:3000])
        
    except Exception as e:
        print(f'\n错误: {e}')
        import traceback
        traceback.print_exc()
    
    time.sleep(1)

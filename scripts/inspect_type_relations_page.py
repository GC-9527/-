"""
查看属性克制页面HTML内容
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from bs4 import BeautifulSoup
from pathlib import Path

crawler = BaseCrawler()

# 属性克制页面URL
url = 'https://wiki.biligame.com/rocom/%E5%B1%AC%E6%80%A7%E5%88%BB%E5%88%B6'
print(f'正在访问: {url}')

try:
    # 获取页面HTML
    html = crawler.fetch_page(url)
    print(f'获取成功，页面长度: {len(html)}')
    
    # 保存HTML到Raw文件夹
    raw_dir = Path('data/Wiki/Raw')
    raw_dir.mkdir(parents=True, exist_ok=True)
    html_file = raw_dir / '属性克制.html'
    html_file.write_text(html, encoding='utf-8')
    print(f'HTML已保存到: {html_file}')
    
    # 解析页面
    soup = BeautifulSoup(html, 'html.parser')
    
    # 查看页面所有文本内容的前10000个字符
    print(f'\n页面文本内容预览 (前5000字符):')
    print(soup.get_text()[:5000])
    
    # 查找所有表格
    print(f'\n查找所有可能的表格元素:')
    tables = soup.find_all('table')
    print(f'  找到 {len(tables)} 个 <table> 元素')
    
    # 查找所有div，可能有表格样式的div
    divs = soup.find_all('div')
    print(f'  找到 {len(divs)} 个 <div> 元素')
    
    # 查找特定class的元素
    for class_name in ['table', 'wikitable', 'relation', 'type', 'matrix', 'grid']:
        elements = soup.find_all(class_=lambda x: x and class_name.lower() in str(x).lower())
        if elements:
            print(f'  找到 {len(elements)} 个包含 "{class_name}" 的元素')
    
    # 查找所有可能的属性关键词
    attr_keywords = ['属性', '克制', '抵抗', '无效', '倍', '普通', '火', '水', '电', '草', '冰', '龙', '恶', '虫', '毒', '机械', '光', '暗', '地', '岩', '翼', '幻', '幽', '武', '萌']
    
    print(f'\n查找属性关键词:')
    text = soup.get_text()
    for keyword in attr_keywords:
        count = text.count(keyword)
        if count > 0:
            print(f'  "{keyword}": {count}次')

except Exception as e:
    print(f'出错: {e}')
    import traceback
    traceback.print_exc()

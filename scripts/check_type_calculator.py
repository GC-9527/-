"""
尝试访问克制计算器页面
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from bs4 import BeautifulSoup
from pathlib import Path

crawler = BaseCrawler()

# 克制计算器页面
url = 'https://wiki.biligame.com/rocom/%E5%85%8B%E5%88%B6%E8%AE%A1%E7%AE%97%E5%99%A8'
print(f'正在访问: {url}')

try:
    html = crawler.fetch_page(url)
    print(f'获取成功，页面长度: {len(html)}')
    
    # 保存HTML
    raw_dir = Path('data/Wiki/Raw')
    raw_dir.mkdir(parents=True, exist_ok=True)
    html_file = raw_dir / '克制计算器.html'
    html_file.write_text(html, encoding='utf-8')
    print(f'HTML已保存到: {html_file}')
    
    # 解析页面
    soup = BeautifulSoup(html, 'html.parser')
    
    # 查找内容
    content_div = soup.find(id='mw-content-text')
    if content_div:
        print(f'\n找到内容区域，长度: {len(str(content_div))}')
        
        # 查找表格
        tables = content_div.find_all('table')
        print(f'找到 {len(tables)} 个表格')
        
        # 查找脚本或数据
        scripts = content_div.find_all('script')
        print(f'找到 {len(scripts)} 个脚本')
        
        # 查看文本内容
        text = content_div.get_text()
        print(f'\n内容区域文本预览 (前2000字符):')
        print(text[:2000])
    else:
        print('未找到内容区域')
        
except Exception as e:
    print(f'出错: {e}')
    import traceback
    traceback.print_exc()

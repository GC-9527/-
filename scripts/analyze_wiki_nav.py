"""
查看WIKI首页的导航，分析还有哪些数据可以爬取
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from bs4 import BeautifulSoup
from pathlib import Path

crawler = BaseCrawler()

# WIKI首页
url = 'https://wiki.biligame.com/rocom/%E9%A6%96%E9%A1%B5'
print(f'正在访问: {url}')

try:
    html = crawler.fetch_page(url)
    print(f'获取成功，页面长度: {len(html)}')
    
    # 保存HTML
    raw_dir = Path('data/Wiki/Raw')
    raw_dir.mkdir(parents=True, exist_ok=True)
    html_file = raw_dir / 'WIKI首页.html'
    html_file.write_text(html, encoding='utf-8')
    print(f'HTML已保存到: {html_file}')
    
    # 解析页面
    soup = BeautifulSoup(html, 'html.parser')
    
    print('\n' + '='*60)
    print(' WIKI导航栏页面列表')
    print('='*60)
    
    # 查找所有导航链接
    all_links = soup.find_all('a', href=True)
    
    # 筛选出WIKI内部页面
    wiki_links = []
    for link in all_links:
        href = link['href']
        if href.startswith('/rocom/') and 'index.php' not in href and 'load.php' not in href:
            text = link.get_text(strip=True)
            if text and len(text) > 0 and text != '首页' and text != 'WIKI主页':
                wiki_links.append((text, href))
    
    # 去重并按路径分类
    seen = set()
    unique_links = []
    for text, href in wiki_links:
        if href not in seen:
            seen.add(href)
            unique_links.append((text, href))
    
    print(f'\n找到 {len(unique_links)} 个不同的WIKI内部页面链接:')
    
    # 按链接分类分组
    categories = {}
    for text, href in unique_links:
        parts = href.strip('/').split('/')
        if len(parts) > 1:
            page_name = parts[-1]
            categories.setdefault(page_name, []).append(text)
    
    # 显示
    for i, (page_name, texts) in enumerate(sorted(categories.items()), 1):
        print(f'\n{i}. {page_name}')
        for text in texts[:3]:
            print(f'   - {text}')
        if len(texts) > 3:
            print(f'   ...还有 {len(texts)-3} 个')
    
    # 检查已爬取 vs 未爬取
    print('\n' + '='*60)
    print(' 数据爬取状态')
    print('='*60)
    
    already_crawled = [
        '精灵图鉴', '精灵筛选',
        '道具图鉴', '道具筛选',
        '技能图鉴', '技能石图鉴', '技能筛选'
    ]
    
    maybe_crawlable = []
    for page_name, texts in categories.items():
        has_crawled = any(kw in page_name or any(kw in t for t in texts) for kw in already_crawled)
        if not has_crawled:
            maybe_crawlable.append((page_name, texts))
    
    print(f'\n✅ 已爬取:')
    for page in ['精灵图鉴', '道具图鉴', '技能图鉴']:
        print(f'   - {page}')
    
    print(f'\n🔍 可能可爬取（需检查）:')
    for i, (page_name, texts) in enumerate(maybe_crawlable, 1):
        main_text = ', '.join(texts[:2])
        print(f'   {i}. {page_name} ({main_text})')
    
except Exception as e:
    print(f'出错: {e}')
    import traceback
    traceback.print_exc()

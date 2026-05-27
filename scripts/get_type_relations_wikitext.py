"""
尝试获取属性克制页面的wikitext并解析
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.base_crawler import BaseCrawler
from pathlib import Path
import json

crawler = BaseCrawler()

print('尝试获取属性克制页面的wikitext')

try:
    # 获取wikitext
    wikitext = crawler.fetch_wikitext('属性克制')
    
    # 保存wikitext
    raw_dir = Path('data/Wiki/Raw')
    raw_dir.mkdir(parents=True, exist_ok=True)
    wikitext_file = raw_dir / '属性克制.wikitext'
    wikitext_file.write_text(wikitext, encoding='utf-8')
    print(f'Wikitext已保存到: {wikitext_file}')
    print(f'长度: {len(wikitext)} 字符')
    
    # 显示wikitext前3000字符
    print(f'\nWikitext内容预览 (前3000字符):')
    print(wikitext[:3000])
    
except Exception as e:
    print(f'获取wikitext出错: {e}')
    import traceback
    traceback.print_exc()
    
    # 尝试其他方式获取页面数据
    print('\n尝试其他方式...')

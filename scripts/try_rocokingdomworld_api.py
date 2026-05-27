"""
尝试访问rocokingdomworld网站的API
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import json
from pathlib import Path

base_url = 'https://rocokingdomworld.org'
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
}

print('='*60)
print(' 尝试访问 rocokingdomworld 可能的 API')
print('='*60)

# 尝试一些常见的 API 路径
api_paths = [
    '/api/types',
    '/api/pokemon',
    '/api/pokedex',
    '/api/items',
    '/data/types.json',
    '/data/pokedex.json',
    '/data/items.json',
    '/_data/types.json',
    '/_data/pokedex.json',
    '/_data/items.json',
]

raw_dir = Path('data/Wiki/Raw')
raw_dir.mkdir(parents=True, exist_ok=True)

for path in api_paths:
    url = base_url + path
    print(f'\n尝试: {url}')
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f'状态码: {response.status_code}')
        
        if response.status_code == 200:
            # 尝试解析 JSON
            try:
                data = response.json()
                print(f'  ✅ 有效 JSON! 类型: {type(data).__name__}')
                
                # 保存数据
                filename = f'rocokingdomworld{path.replace("/", "_")}'
                (raw_dir / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
                print(f'  已保存到: {filename}')
                
                # 显示预览
                if isinstance(data, dict):
                    print(f'  键: {list(data.keys())[:15]}')
                elif isinstance(data, list):
                    print(f'  长度: {len(data)}, 第一项: {type(data[0]).__name__}')
                    if len(data) > 0:
                        print(f'  第一个项预览: {str(data[0])[:200]}')
                
            except Exception as e:
                print(f'  无法解析为 JSON: {e}')
                print(f'  内容长度: {len(response.text)} 字符')
                print(f'  内容预览: {response.text[:200]}')
        
        else:
            print(f'  跳过 (非200状态码)')
        
    except Exception as e:
        print(f'  错误: {e}')

print('\n' + '='*60)
print(' 检查静态资源')
print('='*60)

# 检查 HTML 中引用的 JS 和 CSS 文件
html_file = raw_dir / 'rocokingdomworld_属性克制.html'
if html_file.exists():
    html = html_file.read_text(encoding='utf-8')
    # 查找 JS 文件
    import re
    js_files = re.findall(r'/assets/[^"<>]*\.js', html)
    css_files = re.findall(r'/assets/[^"<>]*\.css', html)
    
    print(f'\n找到 {len(js_files)} 个 JS 文件, {len(css_files)} 个 CSS 文件')
    print('\n前 5 个 JS 文件:')
    for js in js_files[:5]:
        print(f'  - {base_url}{js}')

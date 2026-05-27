"""
查找rocokingdomworld网站中的内联数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
import re
import json

raw_dir = Path('data/Wiki/Raw')

print('='*60)
print(' 查找 rocokingdomworld 内联数据')
print('='*60)

# 检查各个页面
for filename in [
    'rocokingdomworld_属性克制.html',
    'rocokingdomworld_精灵图鉴.html',
    'rocokingdomworld_道具.html',
    'rocokingdomworld_强度榜.html',
]:
    filepath = raw_dir / filename
    if filepath.exists():
        print(f'\n--- 检查 {filename} ---')
        html = filepath.read_text(encoding='utf-8')
        
        # 查找 script 标签中的 JSON 数据
        script_pattern = re.compile(r'&lt;script[^&gt;]*&gt;(.*?)&lt;/script&gt;', re.DOTALL)
        scripts = script_pattern.findall(html)
        
        print(f'找到 {len(scripts)} 个 script 标签')
        
        for i, script in enumerate(scripts[:5]):
            # 查找 JSON 数据
            json_pattern = re.compile(r'(\{[^{}]*"[^"]*"[^{}]*\})')
            jsons = json_pattern.findall(script)
            
            if jsons:
                print(f'  Script {i}: 找到 {len(jsons)} 个可能的 JSON')
                
                # 尝试解析
                for j, json_str in enumerate(jsons[:3]):
                    try:
                        data = json.loads(json_str)
                        print(f'    JSON {j}: 有效! 类型: {type(data).__name__}')
                        if isinstance(data, dict):
                            print(f'      键: {list(data.keys())[:10]}')
                        elif isinstance(data, list):
                            print(f'      长度: {len(data)}, 第一项: {type(data[0]).__name__}')
                    except:
                        pass
        
        # 查找特定的数据变量
        patterns = [
            r'(data|props|payload)["\s]*[:=]["\s]*(\{)',
            r'window\.["\w]*["\s]*[:=]["\s]*(\{)',
            r'__NUXT__|__DATA__|__INITIAL_STATE__',
        ]
        
        for pattern in patterns:
            if re.search(pattern, html):
                print(f'  发现匹配模式: {pattern}')

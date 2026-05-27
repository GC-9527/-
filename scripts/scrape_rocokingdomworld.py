"""
使用 Playwright 爬取 rocokingdomworld 网站的属性克制数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from pathlib import Path
import time

# 确保 playwright 被安装
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("正在安装 playwright...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
    from playwright.sync_api import sync_playwright

BASE_URL = 'https://rocokingdomworld.org/zh'
OUTPUT_DIR = Path('data/processed')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR = Path('data/Wiki/Raw')
RAW_DIR.mkdir(parents=True, exist_ok=True)

def scrape_type_relations():
    """爬取属性克制数据"""
    print("=" * 70)
    print("爬取属性克制数据...")
    print("=" * 70)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        url = f'{BASE_URL}/types'
        print(f'\n正在访问: {url}')
        
        try:
            page.goto(url, timeout=30000)
            page.wait_for_load_state('networkidle', timeout=30000)
            
            # 保存完整 HTML
            html = page.content()
            (RAW_DIR / 'rocokingdomworld_types_full.html').write_text(html, encoding='utf-8')
            print('完整 HTML 已保存')
            
            # 保存截图
            page.screenshot(path=str(RAW_DIR / 'rocokingdomworld_types.png'))
            print('截图已保存')
            
            # 获取所有文本
            text = page.text_content('body')
            print(f'\n页面文本长度: {len(text)} 字符')
            print('\n' + '-' * 70)
            print(text[:2000])
            print('-' * 70)
            
            # 尝试查找表格或数据区域
            print('\n尝试查找数据...')
            
            # 获取所有 div 和 table
            all_elements = page.query_selector_all('div, table')
            print(f'找到 {len(all_elements)} 个元素')
            
            # 尝试查找包含属性名称的元素
            types_found = []
            
            # 常见属性名称
            property_names = ['普通', '火', '水', '电', '草', '冰', '龙', '恶', '虫', '毒', 
                             '机械', '光', '暗', '地', '岩', '翼', '幻', '幽', '武', '萌']
            
            # 查找可能的数据区域
            possible_data_regions = []
            for element in all_elements[:50]:  # 只检查前50个
                text = element.text_content()
                if text:
                    # 检查是否包含属性名称
                    found = [name for name in property_names if name in text]
                    if len(found) >= 3:
                        html_content = element.inner_html()
                        possible_data_regions.append({
                            'text': text,
                            'html': html_content,
                            'found_types': found
                        })
            
            print(f'\n找到 {len(possible_data_regions)} 个可能包含数据的区域')
            
            # 保存找到的数据区域
            if possible_data_regions:
                for i, region in enumerate(possible_data_regions):
                    print(f'\n区域 {i}:')
                    print(f'  包含属性: {region["found_types"]}')
                    print(f'  文本长度: {len(region["text"])}')
                    print(f'  文本预览: {region["text"][:300]}')
                    
                    # 保存
                    region_file = RAW_DIR / f'rocokingdomworld_region_{i}.html'
                    region_file.write_text(region['html'], encoding='utf-8')
                    print(f'  已保存到: {region_file}')
            
            # 尝试查找所有链接到的精灵页面
            links = page.query_selector_all('a[href]')
            print(f'\n找到 {len(links)} 个链接')
            
            pokemon_links = []
            for link in links:
                href = link.get_attribute('href')
                text = link.text_content()
                if href and '/pokedex/' in href and text:
                    pokemon_links.append({
                        'name': text,
                        'url': href if href.startswith('http') else f'https://rocokingdomworld.org{href}'
                    })
            
            print(f'  找到 {len(pokemon_links)} 个精灵链接')
            if pokemon_links:
                print(f'  前10个: {[p["name"] for p in pokemon_links[:10]]}')
                
                # 保存精灵链接
                pokemon_file = OUTPUT_DIR / 'rocokingdomworld_pokemon_links.json'
                pokemon_file.write_text(json.dumps(pokemon_links, ensure_ascii=False, indent=2), encoding='utf-8')
                print(f'  已保存精灵链接到: {pokemon_file}')
            
            # 最后尝试获取整个页面的内容
            print('\n' + '=' * 70)
            print('获取完整页面内容...')
            
            full_content = {
                'url': url,
                'title': page.title(),
                'html': html,
                'text': text,
                'screenshot': str(RAW_DIR / 'rocokingdomworld_types.png')
            }
            
            full_file = OUTPUT_DIR / 'rocokingdomworld_types_full.json'
            full_file.write_text(json.dumps(full_content, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'完整内容已保存到: {full_file}')
            
            print('\n' + '=' * 70)
            print('页面标题:', page.title())
            
            # 尝试查找所有可能的JSON数据
            print('\n查找可能的数据...')
            
            # 获取所有内联脚本
            all_scripts = page.query_selector_all('script')
            print(f'找到 {len(all_scripts)} 个脚本标签')
            
            for i, script in enumerate(all_scripts):
                content = script.inner_html()
                if len(content) > 100:
                    print(f'\n脚本 {i} (长度: {len(content)}):')
                    print(content[:300])
                    
                    # 尝试查找 JSON
                    if '{' in content or '[' in content:
                        script_file = RAW_DIR / f'rocokingdomworld_script_{i}.js'
                        script_file.write_text(content, encoding='utf-8')
                        print(f'已保存到: {script_file}')
            
        except Exception as e:
            print(f'\n错误: {e}')
            import traceback
            traceback.print_exc()
        
        finally:
            browser.close()
        
        print('\n' + '=' * 70)
        print('属性克制页面爬取完成')
        print('=' * 70)


def scrape_pokedex():
    """爬取精灵图鉴（可选）"""
    print("\n" + "=" * 70)
    print("爬取精灵图鉴...")
    print("=" * 70)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        url = f'{BASE_URL}/pokedex'
        print(f'\n正在访问: {url}')
        
        try:
            page.goto(url, timeout=30000)
            page.wait_for_load_state('networkidle', timeout=30000)
            
            # 保存
            html = page.content()
            (RAW_DIR / 'rocokingdomworld_pokedex_full.html').write_text(html, encoding='utf-8')
            
            text = page.text_content('body')
            print(f'页面文本长度: {len(text)}')
            print(text[:1500])
            
        except Exception as e:
            print(f'错误: {e}')
            import traceback
            traceback.print_exc()
        
        finally:
            browser.close()


if __name__ == '__main__':
    print("=" * 70)
    print("Roco Kingdom World 网站数据爬取")
    print("=" * 70)
    
    # 爬取属性克制
    scrape_type_relations()
    
    # 询问是否爬取精灵图鉴
    # scrape_pokedex()
    
    print("\n" + "=" * 70)
    print("所有任务完成!")
    print("=" * 70)

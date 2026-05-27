"""
简单的爬虫脚本 - 测试爬取 BWIKI 数据
"""

import requests
from bs4 import BeautifulSoup
import time
import os
import json
from urllib.parse import urljoin, urlparse


def extract_pokemon_info(soup):
    """从精灵页面中提取关键信息"""
    info = {}
    
    # 提取精灵名称（从标题）
    title = soup.title.string if soup.title else "未知精灵"
    info['name'] = title.split(' - ')[0] if ' - ' in title else title
    
    # 提取精灵属性
    # 查找属性相关的元素
    attr_elements = soup.find_all(class_='rocom_sprite_temp_attributes_text')
    for elem in attr_elements:
        if '精灵属性' in elem.get_text():
            # 查找附近的属性图标
            parent = elem.parent
            if parent:
                attr_img = parent.find('img', alt=lambda x: x and '属性' in x)
                if attr_img:
                    # 从 alt 属性中提取属性名
                    alt_text = attr_img.get('alt', '')
                    # 格式: "图标 宠物 属性 X.png"
                    if '属性' in alt_text:
                        parts = alt_text.split('属性 ')
                        if len(parts) > 1:
                            info['attribute'] = parts[1].replace('.png', '')
    
    # 如果没有找到，尝试从技能的属性图标中推断
    if 'attribute' not in info:
        skill_attr = soup.find('img', class_='rocom_sprite_skill_attr')
        if skill_attr:
            alt_text = skill_attr.get('alt', '')
            if '属性' in alt_text:
                parts = alt_text.split('属性 ')
                if len(parts) > 1:
                    info['attribute'] = parts[1].replace('.png', '')
    
    # 提取速度（和其他属性）
    speed_elem = soup.find('span', id='speed')
    if speed_elem:
        info['speed'] = speed_elem.get_text(strip=True)
    
    # 提取其他属性（精力、攻击、防御、魔攻、魔抗）
    attr_ids = ['hp', 'attack', 'defense', 'magic-attack', 'magic-defense', 'speed']
    attr_names = ['精力', '攻击', '防御', '魔攻', '魔抗', '速度']
    
    stats = {}
    for attr_id, attr_name in zip(attr_ids, attr_names):
        elem = soup.find('span', id=attr_id)
        if elem:
            stats[attr_name] = elem.get_text(strip=True)
    
    if stats:
        info['stats'] = stats
    
    # 提取技能信息
    skills = []
    # 查找技能卡片
    skill_boxes = soup.find_all(class_='rocom_sprite_skill_box')
    for box in skill_boxes:
        skill = {}
        
        # 技能名称
        name_elem = box.find(class_='rocom_sprite_skillName')
        if name_elem:
            skill['name'] = name_elem.get_text(strip=True)
        
        # 技能伤害（威力）
        damage_elem = box.find(class_='rocom_sprite_skillDamage')
        if damage_elem:
            skill['damage'] = damage_elem.get_text(strip=True)
        
        # 技能类型
        type_elem = box.find(class_='rocom_sprite_skillType')
        if type_elem:
            skill['type'] = type_elem.get_text(strip=True)
        
        # 技能描述
        content_elem = box.find(class_='rocom_sprite_skillContent')
        if content_elem:
            skill['description'] = content_elem.get_text(strip=True)
        
        # 技能属性
        attr_img = box.find('img', class_='rocom_sprite_skill_attr')
        if attr_img:
            alt_text = attr_img.get('alt', '')
            if '属性' in alt_text:
                parts = alt_text.split('属性 ')
                if len(parts) > 1:
                    skill['attribute'] = parts[1].replace('.png', '')
        
        if skill:
            skills.append(skill)
    
    if skills:
        info['skills'] = skills
    
    return info


def test_crawl():
    """测试爬取 BWIKI 的一些页面"""
    
    # 基础 URL
    base_url = "https://wiki.biligame.com/rocom/"
    
    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), "crawler_output")
    os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 60)
    print("开始测试爬取 BWIKI")
    print("=" * 60)
    
    # 设置 headers
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    # 先爬取精灵图鉴页面
    pokedex_url = "https://wiki.biligame.com/rocom/%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4"
    print(f"\n[1/3] 爬取精灵图鉴页面: {pokedex_url}")
    
    try:
        response = requests.get(pokedex_url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'
        
        # 保存精灵图鉴 HTML
        pokedex_path = os.path.join(output_dir, "pokedex.html")
        with open(pokedex_path, 'w', encoding='utf-8') as f:
            f.write(response.text)
        print(f"   [OK] 精灵图鉴已保存到: {pokedex_path}")
        
        # 解析精灵图鉴页面
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string if soup.title else "无标题"
        print(f"   页面标题: {title}")
        
        # 找精灵链接
        print(f"\n[2/3] 解析精灵链接:")
        
        # 专门找精灵卡片的链接
        pokemon_links = []
        seen_urls = set()
        
        # 方法1：找所有包含 "rocom_prop_name" 类的元素中的链接
        prop_name_elements = soup.find_all(class_=lambda x: x and 'rocom_prop_name' in x)
        
        for elem in prop_name_elements:
            link = elem.find('a', href=True)
            if not link:
                continue
                
            href = link['href']
            text = link.get_text(strip=True)
            
            # 跳过 javascript 链接和空链接
            if href.startswith('javascript:') or not text:
                continue
                
            # 排除导航链接（包含关键词）
            exclude_keywords = ["图鉴", "筛选", "首页", "WIKI", "工具", "计算器", "攻略", "帮助", "道具", "技能", "家具", "服装", "地区", "副本", "邮件", "地图", "阵容", "任务", "随机"]
            if any(keyword in text for keyword in exclude_keywords):
                continue
                
            # 排除编号链接（NO.xxx）
            if text.startswith('NO.'):
                continue
                
            # 构建完整 URL
            if href.startswith('http://') or href.startswith('https://'):
                full_url = href
            elif href.startswith('/'):
                full_url = urljoin(base_url, href)
            else:
                continue
                
            # 去重
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
                
            pokemon_links.append((text, full_url))
        
        # 如果方法1没找到，尝试方法2：从所有链接中找看起来像精灵页面的
        if not pokemon_links:
            print(f"   方法1未找到，尝试方法2...")
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                href = link['href']
                text = link.get_text(strip=True)
                
                # 跳过 javascript 链接和空链接
                if href.startswith('javascript:') or not text:
                    continue
                
                # 排除导航链接
                exclude_keywords = ["图鉴", "筛选", "首页", "WIKI", "工具", "计算器", "攻略", "帮助", "道具", "技能", "家具", "服装", "地区", "副本", "邮件", "地图", "阵容", "任务", "随机", "CC BY-NC-SA", "首页", "工具", "攻略"]
                if any(keyword in text for keyword in exclude_keywords):
                    continue
                
                # 排除太短的文本（不是精灵名称）
                if len(text) < 2:
                    continue
                
                # 排除编号链接
                if text.startswith('NO.'):
                    continue
                
                # 构建完整 URL
                if href.startswith('http://') or href.startswith('https://'):
                    full_url = href
                elif href.startswith('/'):
                    full_url = urljoin(base_url, href)
                else:
                    continue
                
                # 去重
                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)
                
                pokemon_links.append((text, full_url))
        
        print(f"   找到 {len(pokemon_links)} 个精灵链接")
        
        # 保存链接到文件
        links_path = os.path.join(output_dir, "pokemon_links.txt")
        with open(links_path, 'w', encoding='utf-8') as f:
            for text, url in pokemon_links:
                f.write(f"{text}: {url}\n")
        print(f"   [OK] 精灵链接已保存到: {links_path}")
        
        # 显示前10个精灵
        for i, (text, url) in enumerate(pokemon_links[:10]):
            print(f"   {i+1}. {text}: {url}")
        
        # 尝试爬取一个精灵页面并提取信息
        if pokemon_links:
            print(f"\n[3/3] 尝试爬取第一个精灵页面...")
            pokemon_text, pokemon_url = pokemon_links[0]
            print(f"   精灵: {pokemon_text} - {pokemon_url}")
            
            try:
                poke_response = requests.get(pokemon_url, headers=headers, timeout=10)
                poke_response.raise_for_status()
                poke_response.encoding = 'utf-8'
                
                poke_path = os.path.join(output_dir, f"{pokemon_text}.html")
                with open(poke_path, 'w', encoding='utf-8') as f:
                    f.write(poke_response.text)
                print(f"   [OK] 精灵页面已保存到: {poke_path}")
                
                # 解析精灵页面并提取信息
                poke_soup = BeautifulSoup(poke_response.text, 'html.parser')
                poke_title = poke_soup.title.string if poke_soup.title else "无标题"
                print(f"   精灵页面标题: {poke_title}")
                
                # 提取精灵信息
                pokemon_info = extract_pokemon_info(poke_soup)
                print(f"\n   提取到的精灵信息:")
                print(f"   名称: {pokemon_info.get('name', '未知')}")
                print(f"   属性: {pokemon_info.get('attribute', '未知')}")
                
                if 'stats' in pokemon_info:
                    print(f"   属性值:")
                    for stat_name, stat_value in pokemon_info['stats'].items():
                        print(f"     {stat_name}: {stat_value}")
                
                if 'skills' in pokemon_info:
                    print(f"   技能 ({len(pokemon_info['skills'])}个):")
                    for i, skill in enumerate(pokemon_info['skills'][:5]):
                        skill_name = skill.get('name', '未知')
                        skill_damage = skill.get('damage', '未知')
                        skill_type = skill.get('type', '未知')
                        print(f"     {i+1}. {skill_name} - {skill_type} - 威力: {skill_damage}")
                
                # 保存提取的信息到 JSON 文件
                info_path = os.path.join(output_dir, f"{pokemon_text}_info.json")
                with open(info_path, 'w', encoding='utf-8') as f:
                    json.dump(pokemon_info, f, ensure_ascii=False, indent=2)
                print(f"\n   [OK] 精灵信息已保存到: {info_path}")
                
            except Exception as e:
                print(f"   [FAIL] 爬取精灵页面失败: {e}")
                import traceback
                traceback.print_exc()
        
        print("\n" + "=" * 60)
        print("测试爬取完成！")
        print(f"输出目录: {output_dir}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n[FAIL] 爬取失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_crawl()

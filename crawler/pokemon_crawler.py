"""
精灵爬虫模块 - 从精灵图鉴页面提取精灵列表，并爬取每只精灵的详细信息
"""

import json
import os
from typing import List, Dict, Optional, Tuple
from urllib.parse import urljoin, unquote

from crawler.base_crawler import BaseCrawler
from crawler.utils import (
    safe_filename, resolve_url, is_valid_pokemon_link,
    extract_sprite_stats, parse_wikitext_pokemon_info,
)
from processor.data_storage import save_all

try:
    from config.settings import WIKI_BASE_URL, PROCESSED_DATA_DIR, RAW_DATA_DIR
except ImportError:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config.settings import WIKI_BASE_URL, PROCESSED_DATA_DIR, RAW_DATA_DIR


class PokemonListCrawler:
    """精灵列表爬虫 - 从精灵图鉴页面提取所有精灵链接"""

    def __init__(self, crawler: BaseCrawler):
        self.crawler = crawler

    def extract_pokemon_links(self, index_url: str) -> List[Tuple[str, str]]:
        """从精灵图鉴页面提取所有精灵名称和链接

        Args:
            index_url: 精灵图鉴页面URL

        Returns:
            [(精灵名称, 完整URL), ...] 列表，已去重
        """
        soup = self.crawler.fetch_soup(index_url)
        pokemon_links = []
        seen_urls = set()

        # 方法1：通过 rocom_prop_name 类定位精灵卡片
        prop_name_elements = soup.find_all(
            class_=lambda x: x and "rocom_prop_name" in x
        )

        for elem in prop_name_elements:
            link = elem.find("a", href=True)
            if not link:
                continue

            href = link["href"]
            text = link.get_text(strip=True)

            # 跳过 javascript 链接和编号
            if href.startswith("javascript:") or text.startswith("NO."):
                continue

            if not is_valid_pokemon_link(text):
                continue

            full_url = resolve_url(href, WIKI_BASE_URL)
            if not full_url:
                continue

            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)

            pokemon_links.append((text, full_url))

        # 方法2：如果方法1没找到，回退到遍历所有链接
        if not pokemon_links:
            print("   [回退] 方法1未找到，尝试遍历所有链接...")
            all_links = soup.find_all("a", href=True)
            for link in all_links:
                href = link["href"]
                text = link.get_text(strip=True)

                if href.startswith("javascript:") or len(text) < 2:
                    continue
                if text.startswith("NO."):
                    continue
                if not is_valid_pokemon_link(text):
                    continue

                full_url = resolve_url(href, WIKI_BASE_URL)
                if not full_url:
                    continue

                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)

                pokemon_links.append((text, full_url))

        return pokemon_links


class PokemonDetailCrawler:
    """精灵详情爬虫 - 爬取单只精灵的详细信息

    数据来源:
      - wikitext (?action=raw) → stats/attribute/trait/evolution 等核心数据 (准确)
      - HTML → skills 详情 (伤害/类型/描述, wikitext 中没有)
    """

    def __init__(self, crawler: BaseCrawler):
        self.crawler = crawler

    def crawl(self, name: str, url: str) -> Dict:
        """爬取单只精灵的详细信息

        Args:
            name: 精灵名称
            url: 精灵页面URL

        Returns:
            精灵信息字典，包含 name、attribute、stats、trait、skills 等字段
        """
        info = {"name": name, "url": url}

        # 先获取 HTML (技能详情总是需要)
        soup = self.crawler.fetch_soup(url)

        # 数据源 1: wikitext (核心数据, 不受 JS 影响)
        wiki_ok = False
        wikitext_names_to_try = [name]

        # 如果 URL 中包含形态后缀(如 "鸭吉吉（等一等鸭）")，提取页面名作为备选
        try:
            url_path = url.split("/rocom/")[-1] if "/rocom/" in url else ""
            url_page_name = unquote(url_path)
            if url_page_name and url_page_name != name:
                wikitext_names_to_try.append(url_page_name)
        except Exception:
            pass

        for try_name in wikitext_names_to_try:
            try:
                wikitext = self.crawler.fetch_wikitext(try_name)
                wiki_info = parse_wikitext_pokemon_info(wikitext, verbose=False)

                if wiki_info and 'attribute' in wiki_info:
                    wiki_ok = True
                    info['attribute'] = wiki_info.get('attribute', '')
                    if 'stats' in wiki_info:
                        info['stats'] = wiki_info['stats']
                    if 'trait' in wiki_info:
                        info['trait'] = wiki_info['trait']
                    if 'trait_desc' in wiki_info:
                        info['trait_desc'] = wiki_info['trait_desc']
                    if 'evolution' in wiki_info:
                        info['evolution'] = wiki_info['evolution']
                    if 'stage' in wiki_info:
                        info['stage'] = wiki_info['stage']
                    if 'description' in wiki_info:
                        info['description'] = wiki_info['description']
                    if 'acquire' in wiki_info:
                        info['acquire'] = wiki_info['acquire']
                    if 'height' in wiki_info:
                        info['height'] = wiki_info['height']
                    if 'weight' in wiki_info:
                        info['weight'] = wiki_info['weight']
                    if 'bloodline_skill' in wiki_info:
                        info['bloodline_skill'] = wiki_info['bloodline_skill']
                    if 'base_form' in wiki_info:
                        info['base_form'] = wiki_info['base_form']

                    print(f"      [WIKITEXT] 页面名={try_name} 属性={wiki_info.get('attribute', '?')} stats={len(wiki_info.get('stats', {}))}/6 技能名={len(wiki_info.get('skill_names', []))}")
                    break  # 成功，跳出循环
            except Exception as e:
                continue  # 尝试下一个名称

        # 回退: wikitext 失败时, 用 HTML 提取 stats 和 attribute
        if not wiki_ok:
            print(f"      [HTML-FALLBACK] wikitext 不可用, 使用 HTML 解析")
            info['attribute'] = self._extract_attribute_html(soup) or ''
            info['stats'] = self._extract_stats_html(soup)

        # 数据源 2: HTML (技能详情, 伤害/类型/描述)
        try:
            skills = self._extract_skills(soup)
            info['skills'] = skills
        except Exception as e:
            print(f"      [HTML-SKILLS-FAIL] {e}")
            info['skills'] = []

        return info

    def _extract_attribute_html(self, soup) -> Optional[str]:
        """从 HTML 提取主属性 (回退方案)"""
        attr_text_elems = soup.find_all(
            class_="rocom_sprite_temp_attributes_text"
        )
        for elem in attr_text_elems:
            if "精灵属性" in elem.get_text():
                parent = elem.parent
                if parent:
                    attr_img = parent.find(
                        "img",
                        alt=lambda x: x and "属性" in x,
                    )
                    if attr_img:
                        alt_text = attr_img.get("alt", "")
                        parts = alt_text.split("属性 ")
                        if len(parts) > 1:
                            return parts[1].replace(".png", "")
        return None

    def _extract_stats_html(self, soup) -> Dict[str, str]:
        """从 HTML 提取属性值 (回退方案, 可能获取到默认值)"""
        return extract_sprite_stats(soup, verbose=False)

    def _extract_skills(self, soup) -> List[Dict]:
        """提取精灵的技能列表"""
        skills = []
        skill_boxes = soup.find_all(class_="rocom_sprite_skill_box")

        for box in skill_boxes:
            skill = {}

            # 技能名称
            name_elem = box.find(class_="rocom_sprite_skillName")
            if name_elem:
                skill["name"] = name_elem.get_text(strip=True)

            # 技能威力
            damage_elem = box.find(class_="rocom_sprite_skillDamage")
            if damage_elem:
                skill["damage"] = damage_elem.get_text(strip=True)

            # 技能类型（物攻/魔攻/防御/状态）
            type_elem = box.find(class_="rocom_sprite_skillType")
            if type_elem:
                skill["type"] = type_elem.get_text(strip=True)

            # 技能描述
            content_elem = box.find(class_="rocom_sprite_skillContent")
            if content_elem:
                skill["description"] = content_elem.get_text(strip=True)

            # 技能属性
            attr_img = box.find("img", class_="rocom_sprite_skill_attr")
            if attr_img:
                alt_text = attr_img.get("alt", "")
                parts = alt_text.split("属性 ")
                if len(parts) > 1:
                    skill["attribute"] = parts[1].replace(".png", "")

            if skill:
                skills.append(skill)

        return skills


class PokemonBatchCrawler:
    """批量精灵爬虫 - 爬取所有精灵数据并保存"""

    def __init__(self, delay: float = None):
        self.crawler = BaseCrawler(delay=delay)
        self.list_crawler = PokemonListCrawler(self.crawler)
        self.detail_crawler = PokemonDetailCrawler(self.crawler)

    def crawl_all(
        self,
        index_url: str = None,
        save_raw: bool = False,
        limit: int = None,
        resume: bool = True,
    ) -> List[Dict]:
        """批量爬取所有精灵数据

        Args:
            index_url: 精灵图鉴页面URL，默认使用配置中的地址
            save_raw: 是否保存原始HTML
            limit: 限制爬取数量（用于测试），None表示全部爬取
            resume: 是否断点续爬（跳过已爬取的）

        Returns:
            所有精灵信息的列表
        """
        if index_url is None:
            index_url = WIKI_BASE_URL + "%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4"

        os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
        if save_raw:
            os.makedirs(RAW_DATA_DIR, exist_ok=True)

        # 步骤1：提取精灵列表
        print(f"\n[步骤1] 从图鉴页面提取精灵链接...")
        print(f"   URL: {index_url}")
        pokemon_links = self.list_crawler.extract_pokemon_links(index_url)
        print(f"   找到 {len(pokemon_links)} 只精灵")

        if limit:
            pokemon_links = pokemon_links[:limit]
            print(f"   [测试模式] 仅爬取前 {limit} 只")

        # 步骤1.5：断点续爬 - 加载已爬取的精灵
        crawled_names = set()
        if resume:
            pokemon_all_path = os.path.join(PROCESSED_DATA_DIR, "pokemon_all.json")
            if os.path.exists(pokemon_all_path):
                try:
                    with open(pokemon_all_path, "r", encoding="utf-8") as f:
                        existing = json.load(f)
                    crawled_names = set(p["name"] for p in existing)
                    print(f"   [断点续爬] 已加载 {len(crawled_names)} 个已爬取精灵（按名称去重）")
                except Exception as e:
                    print(f"   [WARN] 无法加载已爬取数据: {e}")

        # 步骤2：逐只爬取详情
        print(f"\n[步骤2] 爬取精灵详情...")
        all_pokemon = []
        failed = []

        # 如果是续爬，加载已有数据
        if resume and crawled_names:
            try:
                pokemon_all_path = os.path.join(PROCESSED_DATA_DIR, "pokemon_all.json")
                if os.path.exists(pokemon_all_path):
                    with open(pokemon_all_path, "r", encoding="utf-8") as f:
                        all_pokemon = json.load(f)
            except Exception:
                pass

        for i, (name, url) in enumerate(pokemon_links):
            # 断点续爬：跳过已爬取的
            if name in crawled_names:
                print(f"   [{i+1}/{len(pokemon_links)}] {name} ... [跳过，已爬取]")
                continue

            try:
                print(f"   [{i+1}/{len(pokemon_links)}] {name} ... ", end="", flush=True)
                info = self.detail_crawler.crawl(name, url)

                # 保存原始HTML（可选）
                if save_raw:
                    safe_name = safe_filename(name)
                    raw_path = os.path.join(RAW_DATA_DIR, f"{safe_name}.html")
                    html = self.crawler.fetch_page(url)
                    with open(raw_path, "w", encoding="utf-8") as f:
                        f.write(html)

                all_pokemon.append(info)

                skill_count = len(info.get("skills", []))
                print(f"[OK] 属性={info.get('attribute', '?')} 技能={skill_count}")

                # 每10个精灵保存一次（断点续爬保护）
                if (i + 1) % 10 == 0:
                    print(f"\n[INFO] 每10个精灵自动保存中...")
                    save_all(all_pokemon, failed)
                    print(f"[INFO] 自动保存完成，继续爬取...\n")

            except Exception as e:
                print(f"[FAIL] {e}")
                failed.append({"name": name, "url": url, "error": str(e)})

        # 步骤3：保存结果（避免和刚好是10倍数时重复）
        last_auto_save = len(all_pokemon) % 10 == 0 and len(all_pokemon) > 0
        if not last_auto_save or failed:
            print(f"\n[步骤3] 保存最终数据...")
            save_all(all_pokemon, failed)

        print(f"\n   成功: {len(all_pokemon)} / 总计: {len(pokemon_links)}")
        if failed:
            print(f"   失败: {len(failed)} 只")

        return all_pokemon
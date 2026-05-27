# 发现与决策

## 需求
- 构建 LLM Wiki 问答系统，基于洛克王国:世界 BWIKI
- LLM 使用 dashscope Qwen 系列
- 支持精灵、技能、道具等多维度知识问答

## 研究发现

### BWIKI 站点结构
- URL格式：`https://wiki.biligame.com/rocom/<URL编码的页面名>`
- 基于 MediaWiki，页面结构统一，静态HTML即可爬取

### 精灵图鉴页面
- URL: `https://wiki.biligame.com/rocom/%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4`
- 精灵数量: 465 个
- 链接提取方式: 通过 `class*="rocom_prop_name"` 定位

### 精灵详情页面结构
- 属性: `rocom_sprite_temp_attributes_text`
- 属性值: `<span id="hp|attack|defense|magic-attack|magic-defense|speed">`
- 技能卡片: `rocom_sprite_skill_box`
  - 技能名: `rocom_sprite_skillName`
  - 威力: `rocom_sprite_skillDamage`
  - 类型: `rocom_sprite_skillType`
  - 描述: `rocom_sprite_skillContent`
- 属性系别: 18种（普通/光/火/水/草/电/冰/地/幻/恶/幽/龙/武/虫/萌/翼/毒/机械）

### dashscope API 调研
- 文档: https://help.aliyun.com/zh/model-studio/
- qwen-plus: 性价比之选，适合RAG场景
- text-embedding-v2: 1024维向量，中文优化
- 安装: `pip install dashscope`

## 技术决策
| 决策 | 理由 |
|------|------|
| Python 主语言 | 生态成熟 |
| requests + BS4 | BWIKI无需JS渲染 |
| JSON 中间格式 | LLM友好，易于版本控制 |
| ChromaDB | 轻量级，Python原生 |
| dashscope Qwen | 用户指定，中文能力强 |
| 模块化架构 | 爬虫/处理/检索/RAG 四层分离 |

## 遇到的问题
| 问题 | 解决方案 |
|------|---------|
| class_="new_page_link" 无法直接匹配 | 用lambda匹配 class*="rocom_prop_name" |
| 属性值提取不完整 | 需检查span id映射（hp/attack/defense/magic-attack/magic-defense/speed） |

## 资源
- BWIKI: https://wiki.biligame.com/rocom/
- dashscope文档: https://help.aliyun.com/zh/model-studio/
- ChromaDB文档: https://docs.trychroma.com/

---
*每执行2次查看/浏览器/搜索操作后更新此文件*
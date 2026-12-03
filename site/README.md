# 迷乱奇境 · 机制手册（网站）

一个纯静态网站，用解包数据讲解 Dota 2 活动模式「迷乱奇境 / Midway of Madness」的机制。
包含游戏内真实图标（纪念品 177、英雄 30、首领 7、技能 83），纪念品为**中文描述 + 详细参数**，并可**点击英雄查看其技能详情**。

## 如何打开

**方式一（最简单）**：直接用浏览器打开 `index.html`。

**方式二（推荐）**：在本目录起静态服务：

```bash
cd site
python3 -m http.server 8099
# 浏览器访问 http://127.0.0.1:8099
```

## 主要交互

- **点击任意英雄** → 弹出详情：头像 + 该英雄在本模式中重做/使用的技能（图标、中文名、描述，改动处高亮）。
- **纪念品**：搜索、按标签筛选；点击卡片展开完整效果与详细参数。

## 文件说明

| 文件 | 作用 |
|---|---|
| `index.html` | 页面结构 |
| `style.css` | 深色主题与响应式 |
| `app.js` | 交互：英雄详情弹窗、纪念品搜索筛选、章节滚动等 |
| `data.js` | 178 件纪念品（中英名 / 价格 / 标签 / 中文描述 / 详细参数 / 图标） |
| `data_heroes.js` | 英雄详情（技能名/描述/图标、专属纪念品） |
| `assets/relics/` `assets/heroes/` `assets/bosses/` `assets/abilities/` | 解码自游戏的真实图标 |

## 数据与图片再生成

- 纪念品数据：`../tools/build_site_data.py`
- 英雄详情数据：`../tools/build_hero_data.py`
- 纪念品/英雄/首领图标：`../tools/extract_images.py`
- 技能图标 + 斯拉克头像：`../tools/extract_hero_assets.py`

图片链路：用 `vpk` 库从 pak 抽取 `.vtex_c`，再调用 ValveResourceFormat 的 `Source2Viewer-CLI` 解码为 PNG。

```bash
python3 ../tools/build_site_data.py
python3 ../tools/build_hero_data.py
VRF=/path/to/Source2Viewer-CLI python3 ../tools/extract_images.py
VRF=/path/to/Source2Viewer-CLI python3 ../tools/extract_hero_assets.py
```

## 说明

本页为个人研究用途的非官方页面；数值为实测，流程与初始英雄数量等为游戏内文本与官方/社区资料互证（推断）。

# cosmicchaos —— Dota 2「迷乱奇境 / Midway of Madness」解包资料

本目录整理自本机 Dota 2 客户端（Steam AppID 730，`game/dota_addons/dark_carnival` 插件 + `pak01` 本地化）的**游戏文件**，用于理解 2026-12-03 上线的新活动模式：

- 中文名：**迷乱奇境**
- 英文名：**Midway of Madness**（游戏模式 ID = 15）
- 所属活动：**暗黑狂欢 · 最终幕「混乱寰宇 / Cosmic Chaos」**
- 类型：**四人合作 PvE 肉鸽（roguelite）**，玩法血统接近《阿哈利姆的天地迷宫 / Aghanim's Labyrinth》

## 🌐 在线站点（GitHub Pages）

**https://feng-yifan.github.io/cosmicchaos/**

> 说明：仅分析本机已安装游戏中的**数据与文本**（数值配置、脚本、本地化字符串），不含任何反编译的逻辑代码；模式主流程编排编译在 `libserver.so`/`libclient.so` 中，不在散装文件里，本文的「流程」结论以数据 + 官方/社区资料互证。

## 目录结构

```
cosmicchaos/
├── README.md                     ← 本文件：索引与速览
├── analysis/                     ← 分析结论（简体中文）
│   ├── 00-来源与解包方法.md
│   ├── 01-玩法总览与核心循环.md
│   ├── 02-英雄与角色.md
│   ├── 03-敌人与首领.md
│   ├── 04-纪念品与遗物.md
│   ├── 05-强化与物品构建.md
│   ├── 06-关卡-小游戏-陷阱.md
│   └── 07-成长经济与难度.md
├── raw/                          ← 解包/复制的原始内容
│   ├── localization/             ← 从 pak 提取的中英文完整字符串表
│   │   ├── dark_carnival_game_mode_english.txt
│   │   └── dark_carnival_game_mode_schinese.txt
│   ├── npc/                      ← 插件散装数据文件（KeyValues）
│   │   ├── herolist.txt / npc_heroes_custom.txt
│   │   ├── npc_units_custom.txt
│   │   ├── npc_items_relics.txt / npc_items_souvenir_affixes.txt
│   │   ├── npc_items_affixes.txt / npc_items_custom.txt
│   │   ├── npc_abilities_event_rounds.txt / npc_abilities_custom.txt
│   │   └── addoninfo.txt
│   ├── vscripts/                 ← 插件 Lua 脚本（陷阱房 / AI / 触发器等）
│   └── derived/                  ← 由原始数据抽取的清单（英雄/遗物等）
└── tools/
    └── extract_vpk.py            ← 可复现的本地化提取脚本
```

## 关键数字速览

| 项目 | 数值 / 说明 | 来源 |
|---|---|---|
| 可选英雄 | 29 名（仅改技能，不改属性）；另有完整技能的隐藏英雄 `slark` | `herolist.txt` / `npc_heroes_custom.txt` |
| 遗物（纪念品） | 178 件（176 可用）（`item_dark_carnival_relic_*`） | `npc_items_relics.txt` |
| 难度阶梯 | 6 档：Clown→Joker→Jester→Harlequin→Puppet King→Insanity | 本地化 `AscensionName_*` |
| 关卡 | 3 大关 × 3 房 + 2 场杂耍 + 终章 + 安可 | 本地化 `RoundName_*` |
| 最终首领 | 木偶王 Cogliacci（150000 HP，7 技能），可二阶段变身 | `npc_units_custom.txt` |
| 局外货币 | 齿轮 Cogs（解锁英雄 / 提升升级点上限） | 本地化 `DOTA_DarkCarnivalBlessings_*` |
| 核心系统 | 遗物 Souvenir + 强化 Augment（可镶嵌，普通/稀有/传奇/邪异四档稀有度） | 本地化 + `npc_items_affixes*` |

## 复现解包

散装数据（`game/dota_addons/dark_carnival/`）可直接复制；本地化字符串表需从 `pak01` 提取：

```bash
cd tools
python3 -m venv venv && ./venv/bin/pip install vpk
./venv/bin/python extract_vpk.py
```

游戏安装路径见脚本顶部 `GAME_ROOT`，按本机实际位置调整即可。

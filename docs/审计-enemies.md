# 迷乱奇境网站「敌人」模块审计报告

> 审计日期：2026-12-04
> 审计范围：`site/index.html` 的 `#enemies` 区、`site/app.js` 的 `renderEnemyAccordion` / `openEnemy` / `BOSSES` / `renderBosses`、`site/data_enemies.js`、生成器 `tools/build_enemy_data.py`；对照 `raw/npc/npc_units_custom.txt` 与 `raw/npc/npc_abilities_*.txt`。
> 依据文档：`docs/机制模型与数据字典.md`（§0、§6、§9）、`docs/机制对抗复核.md`（C.7、C.11、B.1）。
> 原则：只读审计，**只依据解包 KV 字段与本地化字符串**；每条结论标注 **【实测】/【推断】/【存疑】**。本报告不改代码、不改数据、不提交。
> 说明：报告中的行号对应审计时点的文件版本。

---

## 0. 结论摘要（先看这里）

| 编号 | 严重度 | 结论 | 证据强度 |
|---|---|---|---|
| P0-1 | **高** | 敌人六分类**完全是启发式推断**（关键词 + 血量规则），不是游戏字段；网站把「小兵/首领/机关…」当作品类事实展示，**无任何「推断」标注**。 | 【实测】源码 + 【推断】性质 |
| P0-2 | **高** | 图鉴把**非敌人/内部单位/任务目标物**混入「敌人」：公告员 `announcer_cogliacci` 被当首领（HP 150000）、Aghanim 晶体/长矛被当首领、Sven 护盾子体被当小兵、护送/守护 VIP 与目标点被当小兵/机关。 | 【实测】 |
| P1-3 | **中** | **魔法抗性整列缺失**：106/128 单位有 `MagicalResistance` 字段（Cogliacci 35、Roshan 55、公告员 99…），网站只显示物理护甲。 | 【实测】 |
| P1-4 | **中** | **无普攻单位被误示**：63 个单位 `AttackCapabilities=DOTA_UNIT_CAP_NO_ATTACK`，网站仍按 `AttackDamageMin/Max` 显示「攻击 X–Y」；Cogliacci 显示「0 – 0」而非「无普攻」。 | 【实测】 |
| P1-5 | **中** | **技能图标大量缺失，根因可修复**：`build_enemy_data.py` 从不读取 KV 的 `AbilityTextureName`，只用技能 id 猜 pak 文件名；Aghanim **8/8** 技能、Cogliacci 已挂载的 unicycle/impalement/box/spotlight/wheel 等技能都明确写了 `AbilityTextureName`，网站却全部无图标。 | 【实测】 |
| P1-6 | **中** | **技能名称/描述大量回退原始 id**：129 条技能中 71 条名称为裸 id、85 条无描述；Cogliacci 9 个技能、Aghanim 8 个技能**全部**是裸 id 且无描述。 | 【实测】 |
| P1-7 | **中** | **Cogliacci「7 技能」与数据不符**：单位块实际挂载 9 个可用技能，技能文件另有 1 个（弱男药剂）**未挂到单位**；网站硬编码「7 技能」。 | 【实测】 |
| P1-8 | **中** | **「七类威胁」文案错误**：前端 `ENEMY_CATS` 只有 **6** 类。 | 【实测】 |
| P1-9 | **中** | 技能「属性」表 **878/952（92%）标签是英文内部字段名**，且混入大量特效/调参字段（如 `whip fx hand height`、`gravity`、`home leash radius`）。 | 【实测】 |
| P2-10 | 低 | 34 个单位名为英文回退（`vase`、`treasure chest`、`building airlock indicator`…）。 | 【实测】 |
| P2-11 | 低 | 敌人区**无分类筛选、无排序**；搜索只匹配名称/分类/技能名，不匹配 key 与描述。 | 【实测】 |
| P2-12 | 低 | `BOSSES`/Boss 聚光灯为 app.js 与 index.html 的**硬编码**，与 `data_enemies.js` 双源，当前数值一致但易漂移。 | 【实测】 |
| P2-13 | 低 | 缺失值（HP—、攻击—、"无可用数值"）无统一图例；单位本身无简介/来源关卡。 | 【实测】 |

**一句话总结**：敌人模块的**数值抓取基本可信**（`StatusHealth/AttackDamage/ArmorPhysical` 等直接来自 KV，抽查与文件一致），但**分类是纯启发式且被当事实展示**、**混入了非敌人条目**、**抗性与技能元数据大面积缺失/未本地化**。优化重心应放在「分类去伪存真 + 补真实字段 + 缺失显式化」，而不是继续加条目。

---

## 1. 数据基线与实现定位（实测）

### 1.1 数据规模
`site/data_enemies.js` 由 `tools/build_enemy_data.py` 自动生成，当前含 **128 个去重单位**（KV 顶层块 129 个，`npc_dota_dark_carnival_funhouse_event_npc_oracle_tarot` 重复 2 块已合并）。

| 分类 | 单位数 | 有技能单位 | 技能行数 | 技能未命名 | 技能无描述 | 技能无图标 |
|---|---:|---:|---:|---:|---:|---:|
| 首领 | 13 | 10 | 54 | 33 | 35 | 34 |
| 精英 | 15 | 14 | 36 | 13 | 22 | 19 |
| 小兵 | 31 | 20 | 25 | 17 | 20 | 20 |
| 机关 | 20 | 6 | 8 | 7 | 7 | 5 |
| 召唤物 | 30 | 5 | 6 | 1 | 1 | 0 |
| 事件NPC | 19 | 0 | 0 | — | — | — |
| **合计** | **128** | **55** | **129** | **71** | **85** | **78** |

全站技能属性行 **952 行**，其中中文标签仅 **74 行（7.8%）**，**878 行为英文内部字段名**。

### 1.2 生成链路（关键实现）
- 单位字段：`FIELD_NAMES` 只取 `StatusHealth / AttackDamageMin / AttackDamageMax / ArmorPhysical / MovementSpeed / AttackRange / Level`（`tools/build_enemy_data.py:142-145`）。
  → **未采集** `MagicalResistance`、`StatusMana`、`AttackCapabilities`、`StatusHealthRegen`、`IsBossCreature`、`ConsideredHero`（仅用于分类，未输出到数据）。
- 分类：`classify()`（`tools/build_enemy_data.py:297-313`），规则见 §2 P0-1。
- 技能名：`ability_name()` 取本地化 token，取不到**回退为原始 id**（`510-518`）。
- 技能描述：`ability_desc()` 取 `..._description` token，取不到返回空串（`570-583`）。
- 技能图标：`find_icon_pak()` 只用**技能 id** 去 pak `spellicons/` 的 basename 做精确/包含匹配（`602-613`），**完全不读 `AbilityTextureName`**。
- 前端：分类常量 `ENEMY_CATS`（`site/app.js:201-202`）、手风琴 `renderEnemyAccordion`（`208-284`）、弹窗 `openEnemy`（`292-323`）、技能卡 `buildAbilityCard`（`871-914`）。

---

## 2. 问题清单（按严重度，附证据）

### P0-1【高】分类是启发式推断，网站当作事实展示

**判定：分类不是游戏字段，是推断。** 依据：

1. `tools/build_enemy_data.py:297-313` 的 `classify()` 完全靠规则：
   ```python
   if "funhouse_event_npc" in k or "event_npc" in k: return "事件NPC"
   if d.get("IsBossCreature") == "1" or "boss" in k or "roshan" in k or k.endswith("automaton"):
       return "首领"
   if any(s in k for s in MECH_KEYS): return "机关"
   if any(s in k for s in SUMMON_KEYS): return "召唤物"
   if any(s in k for s in ELITE_KEYS): return "精英"
   if d.get("ConsideredHero") == "1" and to_int(d.get("StatusHealth")) >= 10000: return "精英"
   return "小兵"
   ```
   其中 `MECH_KEYS/SUMMON_KEYS/ELITE_KEYS` 都是手写关键词表（`119-140`）。
2. `docs/机制模型与数据字典.md:111` **已明确承认**：「分类：首领/精英/小兵/机关/召唤物/事件NPC（**推断**，基于 key 与血量启发式，非官方字段）」。
3. `docs/机制对抗复核.md:109` 早就指出「名字/类名带 AghsFort/Aghanim」「有定义无引用」都不能单作判据——分类同理。

**网站的问题**：`site/app.js:201-202` 直接把 `cat` 渲染成带 emoji 的徽章（🎭首领/💀精英/🤡小兵…），`index.html:150` 写「七类威胁构成战斗关的血肉」，**读者会把「首领/精英/小兵」当成游戏官方分档**，而它只是生成器按关键词猜的。**未标注【推断】**。

**可复现的误分（实测）**：
| 单位 | 实际是什么 | 网站分类 | 误分原因 |
|---|---|---|---|
| `npc_dota_announcer_cogliacci` | **公告员**，`Model=invisiblebox`（隐形盒），0 技能 | **首领**（HP 150000） | 块内 `IsBossCreature=1`，命中 `IsBossCreature` 规则；`raw/npc/npc_units_custom.txt:10713` |
| `npc_dota_boss_aghanim_crystal` | Aghanim 的**晶体子对象**，HP 10，Level 0，无技能 | **首领** | key 含 `boss`；`npc_units_custom.txt:7861` |
| `npc_dota_boss_aghanim_spear` | Aghanim 的**长矛子对象**，`BaseClass=npc_dota_base_additive`，HP 10 | **首领** | key 含 `boss`；`npc_units_custom.txt:7933` |
| `npc_dota_dark_carnival_sven_automaton_warcry_orbit_shield` | Sven 自动机的**护盾子体**，HP 8 | **小兵** | 无任何关键词，落默认「小兵」；`npc_units_custom.txt:2875` |
| `npc_dota_creature_bonus_chicken` | 奖励金鸡（`Bonus Chicken`），HP 1，掉落金袋 | **小兵** | 落默认「小兵」；`npc_units_custom.txt:8` |

**建议的标注方式**（具体）：
- 生成器为每条数据输出分类依据字段，如 `catSource: "heuristic"` + `catRule: "IsBossCreature"/"key:boss"/"keyword:goblin"/"default"`。
- 前端徽章文案改为「首领 · 推断」或在区块顶部加 legend：「分类为按 key/血量启发式推断，非游戏字段」；tooltip 展示具体命中规则。
- 更强的做法（推荐）：分类改为**双轴**——「战斗定位」（用真实字段 `IsBossCreature`、`ConsideredHero`、`AttackCapabilities` 推出，标注字段名）＋「职能标签」（启用关键词表，明标推断）。

---

### P0-2【高】非敌人/内部单位/任务目标物混入「敌人图鉴」

**判定（实测条目 + 推断用途）**：以下单位被收进「敌人」区，但它们不是「要打的敌人」或根本是内部对象：

| 单位 key | 网站分类 | 实际性质 | 判定 |
|---|---|---|---|
| `npc_dota_announcer_cogliacci` | 首领 | 隐形公告员（`models/development/invisiblebox.vmdl`） | 【实测】非战斗内部单位 |
| `npc_dota_boss_aghanim_crystal` / `_spear` | 首领 | Boss 的可击毁子对象（HP 10、`npc_dota_base_additive`） | 【实测】子对象 |
| `npc_dota_dark_carnival_sven_automaton_warcry_orbit_shield` | 小兵 | 自动机护盾子体（HP 8） | 【实测】子对象 |
| `npc_dota_dark_carnival_escort_vip` / `defend_vip` | 小兵 | **护送/守护的友方 VIP**（目标单位） | 【推断】按命名 |
| `npc_dota_dark_carnival_escort_waypoints` | 小兵 | 护送**路径点**标记 | 【推断】按命名 |
| `npc_dota_dark_carnival_retrieval_object` / `channel_outpost` / `press_button` / `rescue_prison` / `capture_point` / `zealot_mound` | 机关/小兵 | 任务**目标物/开关/占领点** | 【推断】按命名 |
| `npc_dota_building_airlock_indicator` | 机关 | 空气闸**指示器**（无 HP） | 【推断】按命名 |
| `npc_dota_breathe_fire_trap` / `npc_dota_dc_tesla_coil` | 机关 | 陷阱/机关单位，是否启用见 `docs/机制对抗复核.md` C.7 **存疑** | 【存疑】 |
| `npc_dota_muerta_revenant_dc`、`npc_dota_dc_gyrocopter_wingman`、`npc_dota_dc_gyrocopter_barrage_turret`、`npc_dota_dc_marci_courier`、`npc_dota_dc_ursa_cub`、`npc_dota_side_gunner_dc` | 召唤物 | 名称对应**本模式可选英雄**（`herolist.txt` 含 muerta/gyrocopter/marci/ursa），疑为**玩家召唤物**而非敌人 | 【推断】key + herolist |

**额外事实**：**`TeamName` 不能用来判敌我**——例如 `npc_dota_clown_melee_creep` 等明显敌人 `TeamName=DOTA_TEAM_GOODGUYS`（41 个单位标 GOODGUYS，含大量小丑杂兵）。因此「敌人」本身不是一个可在单位表里直接读到的事实，必须靠**引用关系（遭遇/事件调度）**判定，而生成器目前**无任何引用/归属字段**。

**建议**：给数据加 `kind`（`combatEnemy / summon / objective / internal`）并默认**只在图鉴展示 `combatEnemy`**；`summon` 注明召唤者；`objective/internal` 移到独立「目标物/NPC」区或直接不展示。至少把上表「实测非敌人」的 4 条（公告员 + Aghanim 晶体/长矛 + Sven 护盾子体）从敌人列表移除。

---

### P1-3【中】魔法抗性整列缺失

**【实测】** 128 个单位中 **106 个**定义了 `MagicalResistance`，但 `FIELD_NAMES`（`build_enemy_data.py:142-145`）未采集，弹窗 `openEnemy` 的六项属性（`site/app.js:300-305`：生命/攻击/护甲/移速/攻击距离/等级）也**没有魔法抗性**。

高价值实例（实测数值）：Cogliacci 35、Aghanim 35、Cosmic Roshan 55、Axe 自动机 35、Lich/Tidehunter/Pugna/Morphling/Sven 自动机 30、公告员 99。缺失直接导致「抗性」维度不可查——对「肉盾/魔法免疫」判断很关键。

**建议**：生成器增 `mr`（`MagicalResistance`），弹窗加「魔法抗性」项；缺失显示 `—` 并计入图例。

### P1-4【中】「无普攻」单位仍显示攻击伤害

**【实测】** 63/128 单位 `AttackCapabilities=DOTA_UNIT_CAP_NO_ATTACK`，但网站只按 `dmgMin/dmgMax` 显示「攻击 X – Y」：
- Cogliacci `AttackDamageMin/Max=0` → 弹窗显示「攻击 0 – 0」，实为 `DOTA_UNIT_CAP_NO_ATTACK`（**无普攻**），真实攻击来自技能。
- `npc_dota_ranged_clown` 显示「250 – 275」、`npc_dota_giga_melee_clown`「3350 – 3800」，但二者均为 `NO_ATTACK`——这些数值是技能/机制伤害，不是普攻，标签「攻击」会误导。
- 反向：`npc_dota_lich_automaton` 移速 0（悬浮 Boss），显示「0」也缺说明。

**建议**：采集 `AttackCapabilities`，输出 `attackType: none/melee/ranged`；`none` 时卡片与弹窗显示「无普攻」，伤害字段改名「技能/机制伤害」或不显示。

### P1-5【中】技能图标缺失，根因是未用 `AbilityTextureName`

**【实测根因】** `build_enemy_data.py:602-613` 的 `find_icon_pak()` 仅用技能 id 猜 pak 文件名，**从不读取 KV 字段 `AbilityTextureName`**（全文件搜索无此字段引用）。而多个技能文件明确给出图标名：
- `raw/npc/npc_abilities_custom.txt` 出现 **161 次** `AbilityTextureName`；`npc_abilities_cogliacci_boss.txt` **7 次**。
- 例：`dark_carnival_aghanim_staff_beams` → `AbilityTextureName "aghanim_staff_beams"`；`dark_carnival_aghanim_crystal_attack` → `"ancient_apparition_ice_blast"`；Cogliacci 的 unicycle/impalement/box/spotlight/wheel/weak_man 均有 `ringmaster_*` 图标名。
- 结果：**Aghanim 8 个技能、Cogliacci 9 个技能图标全空**（数据中 `icon=""`），全站 129 条技能仅 51 条有图标。

**建议**：`find_icon_pak` 优先取 KV 的 `AbilityTextureName`（`ringmaster_spotlight` 等）→ 再回退 id 匹配；可显著补齐图标，属低风险修复。

### P1-6【中】技能名称/描述大量回退原始 id

**【实测】** 129 条技能：**71 条名称为裸 id**（`dark_carnival_...`）、**85 条无描述**、78 条无图标。头部 Boss 尤其严重：
- `npc_dota_boss_cogliacci` 9 个技能：**全部** `n==id`、**全部**无描述、**全部**无图标（如弹窗只显示 `dark_carnival_cogliacci_whip` + 一串英文字段数值）。
- `npc_dota_boss_aghanim` 8 个技能：同样全裸。
- `npc_dota_cosmic_roshan` 2 个技能仅 1 个有中文名。

原因：本地化文件无这些 Boss 技能 token（`grep cogliacci` 在 `dark_carnival_game_mode_schinese.txt` 仅 6 处，且非 `dota_tooltip_ability_*`），生成器回退成裸 id，前端 `buildAbilityCard` 对 `hero:false` 无描述时**不渲染占位**（`site/app.js:886-888`），于是弹窗只剩「标签 + 英文数值」。

**建议**：
1. 无本地化时名称至少美化为「去 `dark_carnival_`/`_dc` 前缀、下划线转空格」，或显示「原文 id」标签；
2. 描述缺失显式显示「暂无描述」，不要静默留白；
3. 优先补 Boss 技能的中文名/描述（人工或社区资料），这是两个招牌 Boss 的可读性瓶颈。

### P1-7【中】Cogliacci「7 技能」与数据不符

**【实测】**
- `npc_dota_boss_cogliacci` 单位块（`raw/npc/npc_units_custom.txt:2132` 起）挂载 `Ability1..11`，扣除 `no_health_bar`/`absolute_no_cc` 两个占位 → **9 个可用技能**：whip、unicycle_move、wheel_of_wonder、spotlight、the_box_summons、passive、impalement_arts、bounce_attack、transformation。
- 但 `raw/npc/npc_abilities_cogliacci_boss.txt:403` 另有 `dark_carnival_cogliacci_weak_man_tonic`（弱男药剂），**未出现在单位 AbilityN 中**，因此 `data_enemies.js` 里查不到它。
- 网站 `site/index.html:166` 硬编码「150000 HP · **7 技能**」，聚光灯 chips（`index.html:171-179`）列了 7 项，其中「弱男药剂」在弹窗技能列表里**并不存在**；同时漏了 `bounce_attack`、`transformation`。

即：**同一个 Boss 出现「7（文案）/ 9（数据）/ 10（技能文件定义）」三个数**，且文案点名的技能在详情里找不到。

**建议**：技能数由数据派生；要么把 `weak_man_tonic` 等「文件定义但未挂到单位」的技能补挂并标 `source: abilityFile`，要么从聚光灯 chips 移除；chips 文案与技能列表同源。

### P1-8【中】「七类威胁」文案错误

**【实测】** `site/index.html:150`：「**七类**威胁构成战斗关的血肉」；而 `site/app.js:201` `ENEMY_CATS` 仅 **6** 类（首领/精英/小兵/机关/召唤物/事件NPC），`data_enemies.js` 实际也只有 6 类。**改为「六类」**（或按去伪存真后的分组数）。

### P1-9【中】技能「属性」表噪声大、且标签基本是英文

**【实测】**
- 952 条属性行里 **878 条标签为英文内部字段名**（92%），如 `total gold`、`speed gain per bag drop`、`whip fx hand height`。
- 属性表把大量**特效/内部调参**当「属性」展示。以 Cogliacci whip 为例：`start width / end width / damage / whips per phase / **whip fx hand height** / **whip interval** / **crack duration** / **crack initial time**`——后四项是表现/时序调参，不是玩家关心的数值。
- 也混入 `gravity`、`home leash radius`、`box slot search step`、`bounce gravity` 等。

**建议**：
1. 建立**玩家向字段白名单/黑名单**（过滤含 `fx/visual/interval/duration/delay/height/width/gravity/step/leash/search` 等且非核心机制者），或前端折叠为「其他内部参数」；
2. 关键字段（伤害/半径/冷却/层数/最大数量）优先置顶并给中文标签；
3. 英文回退标签至少在 UI 上标注「字段名（未本地化）」，不冒充中文。

### P2-10【低】单位名英文回退

**【实测】** 34 个单位名为英文回退（本地化无 token），例如：`npc_dota_vase → "vase"`、`npc_treasure_chest → "treasure chest"`、`npc_dota_building_airlock_indicator → "building airlock indicator"`、`npc_dota_boss_aghanim_crystal → "boss aghanim crystal"`、`npc_dota_cogliacci_bounce_ball → "cogliacci bounce ball"`。部分可接受（专有名词），部分明显是未翻译 key。

**建议**：回退时美化并加「原文」标记；能补中文的补中文（尤其 Aghanim 晶体/长矛、机关物件）。

### P2-11【低】筛选/排序/搜索能力弱

**【实测】** 敌人区只有名称搜索框（`index.html:187`），无分类筛选、无排序；`match()` 只匹配 `n + cat + 技能名`（`app.js:226-231`），不匹配 `key` 与技能描述。相比纪念品/装备区有丰富的标签筛选，敌人区明显偏弱。

**建议**：加分类 chips 筛选、按 HP/名称/等级排序、「有技能/无技能」「有普攻/无普攻」「含缺失数据」开关；搜索纳入 `key` 与描述。

### P2-12【低】Boss 数据双源、易漂移

**【实测】** `site/app.js:17-25` 的 `BOSSES`（7 台自动机，HP 硬编码 40000/35000/…）与 `renderBosses`（`125-135`）、`index.html:162-181` 的聚光灯文案（150000、7 技能）均**独立于 `data_enemies.js`**。当前抽查数值与 KV 一致（Axe 40000、Lich 35000、Sven 33000、Morphling 30000、Tidehunter 15000、Pugna 12500、Life Stealer 8500、Cogliacci 150000 全部等于 `StatusHealth`），但「7 技能」已漂移，说明双源迟早出错。

**建议**：Boss 卡片与聚光灯从 `ENEMY_DATA`/单一常量表派生数值和技能数；页面上「机制」文案可保留人工撰写，但**数值与技能计数必须来自数据**。

### P2-13【低】缺失值无图例、单位无简介/来源

**【实测】** `openEnemy` 把 `null` 显示为 `—`、无 params 显示「无可用数值」（`buildAbilityCard:885`），但全页无图例说明；单位级无 `desc`/lore；也没有「出现在哪个关卡」的链接（`analysis/03` 有 combat 主题名，但数据未建映射）。

**建议**：加缺失值图例；可选增「所属关卡/遭遇」字段（需从 `enc.txt` 建立映射，属新增数据工作）。

---

## 3. 对齐用户四个审查点的逐项回答

### 3.1 分类是「启发式推断」还是真实字段？网站是否把推断当事实？应如何标注？
- **是启发式推断，不是真实字段。**【实测】`build_enemy_data.py:297-313` 全规则化；`docs/机制模型与数据字典.md:111` 自认「推断」。
- **网站把推断当事实**：徽章直接显示「首领/精英/小兵…」+ emoji，无「推断」字样（`app.js:201-202, 236, 241`；`index.html:150`）。
- **应如何标注**：见 P0-1 建议——数据加 `catSource/catRule`，UI 徽章加「推断」或顶部 legend，tooltip 展示命中规则；并优先用真实字段（`IsBossCreature`、`ConsideredHero`、`AttackCapabilities`）做「战斗定位」轴，关键词只做「职能标签」。

### 3.2 抗性/护甲/血量/技能数值是否有误读或缺失？图标/描述来源与缺失处理？
- **血量 `StatusHealth`**：采集正确，抽查与 KV 一致（Cogliacci 150000、Roshan 999999、Axe 40000…）；4 个无 HP 的目标物显示 `—`。✅
- **护甲 `ArmorPhysical`**：采集正确（Cogliacci 65、Roshan 55…），12 个缺失显示 `—`。✅
- **抗性 `MagicalResistance`**：**整列缺失**（106/128 有值）。❌ 见 P1-3。
- **技能数值 `AbilityValues`**：数值本身抓取正确（抽查 whip 2100–3100、spotlight 31–41%、wheel 20×4、impalement 4×8 与 `analysis/03` 一致），但**属性标签 92% 英文、且混入内部调参字段**（P1-9）；`NO_ATTACK` 单位伤害展示有歧义（P1-4）。
- **图标来源**：应取 `AbilityTextureName`，现只用 id 猜 pak → 大量假缺失（P1-5）。
- **描述来源**：`dota_tooltip_ability_*_description`，Boss 技能无 token → 空，且前端静默留白（P1-6）。
- **缺失处理**：数值缺失有「无可用数值」（较好）；**描述缺失无占位**、图标缺失用首字母占位、名称缺失回退裸 id——三类缺失处理不一致（P1-6）。

### 3.3 是否有「天地迷宫残留」单位或错误条目？Aghanim/Cogliacci/Boss 是否真实？
- **天地迷宫（AghsFort）残留单位：基本没有。**【实测】全 `npc_units_custom.txt` 仅在 `npc_dota_explosive_barrel`（`raw/npc/npc_units_custom.txt:396`）引用 `aghsfort_explosive_barrel`，而 `docs/机制对抗复核.md:114` 明确此为**真实在用**，非残留。没有 AghsFort 命名的敌人单位。
- **存疑条目**：`npc_dota_breathe_fire_trap`、`npc_dota_dc_tesla_coil` 等陷阱/机关单位是否启用，`docs/机制对抗复核.md:258-265`（C.7）判为**存疑**；网站把它们当普通「机关」展示，应标「存疑/未验证」。
- **错误条目**：见 P0-2（公告员、Aghanim 晶体/长矛、Sven 护盾子体、任务目标物、疑玩家召唤物）。
- **Aghanim 真实吗？**【实测】**真实**：`raw/npc/npc_units_custom.txt:7746` 有 `npc_dota_boss_aghanim`（HP 150000、8 技能、`IsBossCreature=1`），`docs/机制对抗复核.md:284-287`（C.11）亦确认 `combat_15_aghanim` 真实参与，**不是残留**。
- **Cogliacci 真实吗？**【实测】**真实**：`npc_units_custom.txt:2132` `npc_dota_boss_cogliacci`（HP 150000、9 可用技能、含 `transformation` 变身二阶段）。
- **Boss 真实吗？** 自动机 7 台全部 `IsBossCreature=1`（`raw/npc/npc_units_custom.txt` 各自块），Cosmic Roshan（HP 999999）真实存在。**均真实。**

### 3.4 展示优化（信息层级 / 缺失标注 / 排序筛选 / 弹窗结构化）
- **信息层级**：当前「类别 → 卡片(图标/名/徽章/HP) → 弹窗(6 属性 + 技能)」结构基本合理；问题在**顶层分类是推断**且**混入非敌人**。建议顶层先分「真正的敌人 / 召唤物 / 目标物与 NPC（可选查看）」，敌人内部再按「战斗定位」轴。
- **缺失标注**：统一图例（`—`=无该字段、「无普攻」、「暂无描述」、「无图标/占位」、「原文 id/未本地化」）。
- **排序/筛选**：加分类 chips、HP/名称排序、「有技能/无普攻/含缺失」过滤（见 P2-11）。
- **弹窗结构化**：建议三段式——① 基础属性（生命/物理护甲/**魔法抗性**/移速/攻击距离/等级）；② 攻击（攻击类型 melee/ranged/**无普攻** + 伤害）；③ 技能卡（图标 + 名称 + 描述 + 关键属性 + 来源标注：本地化命中/原文 id/无描述）。并在标题处显示「分类：首领（推断，依据 IsBossCreature）」与「数据来源：npc_units_custom.txt」。

---

## 4. 优化建议（具体到字段/文案，按优先级）

### 4.1 数据管道 `tools/build_enemy_data.py`（建议改）
1. **补真实字段**：`FIELD_NAMES` 增 `mr: MagicalResistance`、`mana: StatusMana`、`attackType: AttackCapabilities`；可选 `hpRegen: StatusHealthRegen`。
2. **分类去伪存真**：`classify()` 返回值改为 `(cat, catRule, catSource)`；新增 `kind`（`combatEnemy/summon/objective/internal`）。至少：
   - 排除 `announcer_*`、`*_crystal`、`*_spear`、`*_orbit_shield` 等内部/子对象；
   - 把 `escort_vip/defend_vip/escort_waypoints/retrieval_object/channel_outpost/press_button/rescue_prison/capture_point/zealot_mound/building_airlock_indicator` 归为 `objective`；
   - 按引用（遭遇/调度）或召唤者字段判 `summon` 归属。
3. **技能图标**：`find_icon_pak()` 先取 `AbilityTextureName`（需从技能块读取该字段），再回退 id 匹配。
4. **技能名回退美化**：无本地化时 `display` → 去前缀 + 下划线转空格，并输出 `nameFallback: true`。
5. **属性字段筛选**：建立 `GAMEPLAY_PARAM_WHITELIST` / `INTERNAL_PARAM_PATTERN`（滤 `fx|visual|interval|duration|delay|height|width|gravity|step|leash|search|scale|animation|speed_pct` 等非核心项），或输出分组 `keyParams` / `otherParams`。
6. **补挂未挂载技能**：对 Boss，若技能文件（如 `npc_abilities_cogliacci_boss.txt`）定义而单位块未引用（如 `weak_man_tonic`），输出到 `abilitiesExtra` 并标 `source:"abilityFile"`（可选，需确认是否实际释放）。
7. **输出统计**：生成时打印「分类计数 / 技能命名率 / 描述率 / 图标率 / 抗性覆盖率」，便于回归。

### 4.2 前端 `site/app.js` + `site/index.html`（建议改）
1. **敌人区顶部**加 legend：「分类为按 key/血量启发式**推断**，非游戏字段；点击查看判定依据」。
2. **分类徽章**文案或样式区分推断（如「首领·推断」），tooltip 显示 `catRule`。
3. **筛选/排序**：`ENEMY_CATS` chips（单选/多选）+ 排序（HP↓/名称）+ 过滤（有技能/无普攻/含缺失）。
4. **卡片**：`NO_ATTACK` 显示「无普攻」；HP 缺失显示「未知」（配图例）。
5. **弹窗结构化**（`openEnemy`）：按 §3.4 三段式重排；增「魔法抗性」「攻击类型」；技能卡对 `d` 为空显示「暂无描述」、对 `n==id` 显示「原文 id」标记。
6. **Boss 数据单源**：`BOSSES` 与聚光灯的 HP/技能数改为从 `ENEMY_DATA`/统一常量派生；`index.html:166` 的技能数改为动态。
7. **可选**：单位卡片/弹窗加「所属关卡/遭遇」链接（需 4.1 新增映射）。

### 4.3 文案修正清单（逐条前后对照）
| 位置 | 现文案 | 建议文案/动作 |
|---|---|---|
| `index.html:150` | 「**七类**威胁构成战斗关的血肉」 | 「**六类**威胁…」或改「多类威胁」 |
| `index.html:166` | 「…150000 HP · **7 技能**」 | 「…150000 HP · **9 技能**（另有 1 个技能未挂载：弱男药剂）」或按实际技能数动态生成 |
| `index.html:171-179` | chips 含「弱男药剂」，但弹窗无该技能 | 补挂 `weak_man_tonic` 后保留；否则移除该 chip；并补 `bounce_attack`/`transformation` |
| `index.html:154` | 「小丑杂兵…血量从 40 到 **33000** 跨度极大」 | 33000 属**精英**（`giga_melee_clown`）；小兵区间应另述，避免跨类混淆 |
| `index.html:159` | 「**宇宙肉山** HP 999999」 | 与数据单位名「永恒之神肉·山」统一，或标注别名 |
| `index.html:162-181` | 聚光灯把「阿哈利姆」描述为可选强敌（正确） | 需在首领列表移除 `aghanim_crystal/spear` 子对象，避免与 Aghanim 本体混淆 |
| 首领徽章 | 「首领」（当作事实） | 「首领 · 推断」或加 legend |

---

## 5. 证据清单（可复现）

- **生成器规则**：`tools/build_enemy_data.py:142-145`（字段白名单，无 `MagicalResistance`/`AttackCapabilities`）、`119-140`（关键词表）、`297-313`（`classify`）、`510-518`（名称回退 id）、`570-583`（描述空回退）、`602-613`（图标仅按 id 猜，未读 `AbilityTextureName`）、`533-550`（属性不过滤内部字段）。
- **前端**：`site/app.js:201-202`（`ENEMY_CATS`=6）、`208-284`（手风琴/搜索）、`292-323`（`openEnemy` 六属性）、`871-914`（`buildAbilityCard`）、`17-25`（`BOSSES` 硬编码）、`125-135`（`renderBosses`）；`site/index.html:146-191`（敌人区，含 150「七类」、166「7 技能」、154「33000」）。
- **KV 实例**：`raw/npc/npc_units_custom.txt:2132`（Cogliacci，Ability1-11，HP 150000，`ArmorPhysical 65`）、`:7746`（Aghanim，8 技能）、`:7861/:7933`（Aghanim 晶体/长矛子对象，HP 10、`npc_dota_base_additive`）、`:10713`（公告员，`invisiblebox`，`IsBossCreature=1`）、`:2875`（Sven 护盾子体，HP 8）、`:8`（奖励金鸡）。
- **技能图标字段**：`raw/npc/npc_abilities_custom.txt` 161 处 `AbilityTextureName`（如 `dark_carnival_aghanim_staff_beams → aghanim_staff_beams`）；`raw/npc/npc_abilities_cogliacci_boss.txt:403`（`dark_carnival_cogliacci_weak_man_tonic` 存在但未挂到单位）。
- **本地化**：`raw/localization/dark_carnival_game_mode_schinese.txt` 中对 `cogliacci` 仅 6 处、无 `dota_tooltip_ability_*` → 技能名回退裸 id。
- **文档交叉**：`docs/机制模型与数据字典.md:111`（分类为推断）、`:15/72`（推断不当事实的既有教训）；`docs/机制对抗复核.md:109`（前缀不可作判据）、`:258-265`（C.7 陷阱存疑）、`:284-287`（C.11 Aghanim 真实）。

**统计复算方式**（本次审计所用）：解析 `site/data_enemies.js` 的 `window.ENEMY_DATA`，按 `cat` 分组统计；用 `tools/build_enemy_data.parse_units` 读 `npc_units_custom.txt` 复核字段。结果：128 单位、6 分类、129 技能行、44 有描述、51 有图标、952 属性行/74 中文标签、106/128 有 `MagicalResistance`、63/128 `NO_ATTACK`、34 英文回退名。

---

## 6. 未决 / 存疑项
- **`breathe_fire_trap`、`dc_tesla_coil` 等机关是否在正式地图启用**：`docs/机制对抗复核.md` C.7 判「存疑」，本报告不改变该结论；网站应标「存疑」而非默认展示为已确认机关。【存疑】
- **召唤物归属（玩家英雄 vs 敌人）**：Muerta/Gyrocopter/Marci/Ursa 召唤物判为玩家方的结论来自「key 名 + `herolist.txt`」，**未做引用级验证**。【推断】需核对遭遇/技能施放来源确认。
- **`weak_man_tonic` 是否实际释放**：技能文件已定义但未挂到单位 `AbilityN`，是否由 `transformation` 或其他机制动态施放，需实机验证。【推断】
- **单位级描述/所属关卡**：数据层未建映射，属新增数据工作，不在本次只读审计范围。

> 本报告为只读审计产物，仅新增本文件，未修改任何代码、数据，亦未提交。

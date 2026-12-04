# 网站「关卡节奏 / 杂耍 / 欢乐屋 / 塔罗」模块审计与优化建议

> 审计日期：2026-12-04 17:50（CST）
> 审计对象：`site/index.html` #levels 区块（329–359 行）、`site/app.js`（`EVENT_NPCS`/`renderEventNpcs`/`renderTarot`/`renderAugments`）、`site/data_tarot.js`、`site/data_augments.js`（`eventNpcs`）。
> 依据文档：`docs/机制对抗复核.md`（C.3 塔罗 / C.4 欢乐屋 / C.5 可破坏物 / C.7 陷阱存疑 / D.4）、`docs/机制模型与数据字典.md`（§1/§7/§11/§12）、`analysis/06-关卡-小游戏-陷阱.md`。
> 一手证据：`raw/npc/npc_units_custom.txt`、`raw/npc/npc_abilities_event_rounds.txt`、`raw/npc/npc_items_affixes_event_npcs.txt`、`raw/localization/dark_carnival_game_mode_{english,schinese}.txt`、解包 `game_mode` 回合表（`/tmp/poolout/gm.txt` 的 `m_vecRoundNameLocTokens`）与遭遇表（`/tmp/poolout/enc.txt`）。
> 说明：本报告为**只读审计**，未修改任何代码或数据、未提交。全文按【实测】【推断】【存疑】标注证据强度。

---

## 0. 结论摘要

| 审查点 | 判定 | 一句话 |
|---|---|---|
| ① 陷阱房文案 | **通过（实测）** | 已如实降为「无独立遭遇 · 是否使用存疑」，不再断言「全是残留」也不当作机制；仅建议清理一句历史自述、并把「AghsFort 命名=遗留」再软化一层。 |
| ② 杂耍 / 欢乐屋NPC / 可破坏物 | **部分问题** | 杂耍、可破坏物证据充分（实测）；但欢乐屋 NPC 名单为 app.js 硬编码 18 条，实际有 **20 个** `funhouse_event_npc_*` 单位，**缺 `door_prize`（门奖）与 `souvenir_dealer`**，且与 `crumpy_souvenir` 的角色被合并；`data_augments.js` 的 `eventNpcs` 有一处描述数值与源字段不符。 |
| ③ 塔罗 22 张 | **基本通过（实测）** | 15 张有效果、7 张空，展示与数据完全对应，空者标「缺失」而非编造；但区块说明「每张为增益＋代价的限时效果、数值随难度/阶段变化」属**过度概括【推断】**，需改写。 |
| ④ 关卡骨架 | **通过（实测）** | `stepper` 15 个节点与 `game_mode` 回合表逐项一致（3 阶段×3 战斗+终章、Sideshow1/2、GrandFinale、Encore）；仅「开场」非计分回合、第三关终章即「盛大终场」两处宜补注。 |
| ⑤ 展示优化 | 见第 5 节 | 以「证据徽标 + 数据驱动 + 缺项补全 + 口径区分」四条为主线。 |

---

## 1. 审查点①：陷阱房文案

### 现状
`site/index.html` 346–351 行，`#levels` 内「⚠️ 陷阱房（无独立遭遇 · 是否使用存疑）」：

- 标题已带「无独立遭遇 · 是否使用存疑」；
- 正文：「本模式没有『独立的陷阱房遭遇』。遭遇表 44+ 项全是 `arena_*` 战斗场地 + 小游戏 + 首领……地图 prefab 无陷阱房 prefab。」
- 次段：「`scripts/vscripts/traps/*.lua`（火焰/尖刺/摆锤/箭矢/喷毒）多数用 **DarkCarnival** 命名空间，另有 `maps/fire_traps.vpk` 存在但**未被任何遭遇/竞技场引用**；引擎侧 `CDOTA_Modifier_AghsFort_TrapRoom_*` 属天地迷宫遗留。**整体判定：可能未使用（存疑），不能确认为正式机制，也不宜断言『全是残留』。**」

### 证据
- 【实测】`game_mode` 回合表 `m_vecRoundNameLocTokens`（`/tmp/poolout/gm.txt` 54–70 行）共 15 项，无任何 trap 回合；`enc.txt` 中 `trap` 出现 **0 次**（`grep -ci trap`）。与「无独立陷阱房遭遇」一致。
- 【实测】本地化 `DarkCarnival_RoundName_*`（`dark_carnival_game_mode_english.txt` 153–167 行）同样只有 Stage/Sideshow/GrandFinale/Encore，无 trap。
- 【实测】`raw/vscripts/traps/*.lua` 与 `abilities/traps/*.lua` 分属两套命名空间（前者 DarkCarnival 音效、后者 `GameRules.Aghanim`）——与复核 C.7 一致。
- 【存疑】「地图 prefab 无陷阱房 prefab」——该依据仅在《机制模型与数据字典》§11 出现，本报告未在解包 `enc.txt` 中直接复现「prefab」层，属**二手结论**。

### 判定
**通过。** 文案已按 C.7 的结论降级为「无独立遭遇 / 存疑」，没有再把陷阱房当正式机制，也没有断言「全是天地迷宫残留」，措辞与证据一致。

### 待改进（均为低风险、非阻断）
1. **【推断】`CDOTA_Modifier_AghsFort_TrapRoom_*` 直接说「属天地迷宫遗留」偏强。** 复核 B.1 明确「名字带 `AghsFort` 不能单独作残留判据」。建议改为「引擎侧存在 `CDOTA_Modifier_AghsFort_TrapRoom_*` 等 AghsFort 命名类，是否启用存疑」，与全文口径统一。
2. **清理过程性自述。** 350 行「（早前据残留脚本写成……后又断言……现按证据降为存疑。）」是**历史改动叙述**，不属于最终状态，读者不需要。「写入准则」要求只呈现最终状态，建议删除或移入变更日志。
3. **【存疑】「prefab 无陷阱房」补出处或删。** 若无法在解包数据复现，建议改成「遭遇/回合表内无陷阱项（回合表 15 项、遭遇表 `trap` 0 次）」，用可复现证据替代。

---

## 2. 审查点②：杂耍 / 欢乐屋 NPC / 可破坏物

### 2.1 杂耍小游戏——真实（实测，通过）

**证据**
- 【实测】`npc_abilities_event_rounds.txt` 共 12 个 `dark_carnival_*` 技能块，覆盖：走钢丝（`tight_rope_jump/shield/dagger_thrower`）、独轮车（`unicycle_race_track`）、滚球（`rolling_globe_arena/mad_dash`）、人体炮弹（`hero_cannonball_arena/fire`）、神秘箱（`mystery_box_arena/open`）、大帐篷乱斗（`player_battle_arena`）、奖励鸡（`bonus_chicken`）。
- 【实测】`enc.txt` 含 8 个 `bonus_*` 遭遇：`bonus_tight_rope / bonus_unicycle_race / bonus_rolling_globe / bonus_hero_cannonball / bonus_mystery_box / bonus_player_battle / bonus_chicken(_simple)`，与 D.4「真实（bonus_* 遭遇 + 专用竞技场）」一致。
- 【实测】「死亡不计生命」有本地化原文：`DarkCarnival_Tutorial_EventRoundLives` = "Deaths in Sideshow stages do not count towards your lives."（`..._english.txt` 85 行）。

**结论**：`#levels` 336–344 行的 6 张小游戏卡与数据一致，无把推断当事实。**通过。**

**提示（非错误）**：回合表里「Sideshow」只有 **2 场**（`Sideshow1`、`Sideshow2`），而页面列 **6 种玩法**。两者是「场次」与「玩法种类」不同维度，建议在标题旁补一句「共 2 场，每场从下列玩法中抽取」，避免读者误以为有 6 场。

### 2.2 欢乐屋事件 NPC——名单与数据不一致（实测，需修）

**证据**
- 【实测】`npc_units_custom.txt` 中 `npc_dota_dark_carnival_funhouse_event_npc_*` 单位共 **20 个**：`augment_smith, augment_tuner, bashy, crumpy_souvenir, ditto, door_prize, doozy, egg_keeper, funhouse_shopkeeper, life_broker, ogre_magi, oracle_tarot, rubick, scrappy, scroll_dealer, souvenir_dealer, splashy, tonko, tubby, zappy`。（复核 C.4 记为 19 个，实际单位表为 20 个，多出 `souvenir_dealer`。）
- 【实测】`site/app.js` 的 `EVENT_NPCS`（36–55 行）为**硬编码 18 条**，与 20 个单位对不上：
  - **缺 `door_prize`**：显示名 "Crumpy"、正文 "Choose your free souvenir!"，且关卡目标 `DarkCarnival_StageObjective_ClaimDoorPrize`="Claim your door prize"——它是**通关门奖（免费纪念品）**入口，与「纪念品商」是不同角色。
  - **缺 `souvenir_dealer`**：单位存在，无独立 `:n` 名（疑似与 Crumpy 系同源）。
  - **角色合并**：站点单条「克伦皮 Crumpy 纪念品商」实际覆盖了 `door_prize`（门奖）与 `crumpy_souvenir`（商人）两个单位（二者显示名都叫 "Crumpy"）。
- 【实测】站点其余名与本地化 `:n` 对齐：`funhouse_shopkeeper`=Automaton Bristleback（自动机刚背）、`scroll_dealer`=Pogo（波戈）、`ogre_magi`=Fortuna（福图娜）、`tonko`=Keeno（基诺）、`egg_keeper`=Eggmund（蛋蛋）、`life_broker`=Asmodeal（阿斯莫德）、`scrappy`=Recycleseus（回收商）、`augment_smith`=Shifty（希夫提）、`augment_tuner`=Smitty（史密提）等——「回收商 Recycleseus」并不多余，正是 `scrappy` 的显示名。
- 【实测】各 NPC 功能描述有据：`npc_items_affixes_event_npcs.txt`（20 块）给出「长大/缩小（Tubby）、冷却↔作用范围（tonko）、玻璃大炮（Bashy）、三维互换（Splashy `SplashyAttributeGain/Loss`）、商店折扣（life_broker）」等实际词缀。

**结论**：**名单口径不全（18 vs 20）、把门奖与商人合并**，且名单写在 `app.js` 里而非由 `npc_units_custom.txt` 生成，存在持续漂移风险。功能描述本身基本属实（实测）。

### 2.3 可破坏物 / 宝箱——真实，但 #levels 未收录且有一处推断

**证据**
- 【实测】可破坏物单位齐全：`npc_dota_crate`（木箱）、`npc_dota_bottle`/vase、`npc_treasure_chest`（宝箱）、`npc_dota_explosive_barrel`（爆桶，`Ability1=aghsfort_explosive_barrel`）、`npc_dota_pie_catapult`（馅饼投石车）、`npc_dota_dark_carnival_elite_chest`（精英宝箱）。
- 【实测】`m_vecBreakableDrops`（`gm.txt` 440 行起）只含 `item_dark_carnival_health_potion`（权重 2）/`item_dark_carnival_mana_potion`（权重 3）——无装备，印证「无中立装备掉落」。
- 【实测】精英宝箱奖励权重 `m_mapEliteChestRewardWeights`（`gm.txt` 968–976 行）= Gold 55 / Tome 15 / GoldAndAffix 15 / GoldAndLife 15，**无装备项**。

**问题**
- 【推断】`#enemies` 区块「机关物件 …… 宝箱（内藏陷阱）」（`index.html` 156 行）**无数据依据**：`npc_treasure_chest` 的 `Ability1=treasure_chest` 在 addon 的技能文件中未定义（引擎侧），解包数据看不到「陷阱」逻辑；精英宝箱是**奖励箱**而非陷阱箱。建议改为「宝箱（打开给金币 / 属性书 / 命 / 强化）」，或删「内藏陷阱」。
- `#levels` 章节未收录「可破坏物 / 宝箱」内容（C.5 审查项）；若希望「关卡节奏」覆盖机关，可补一小卡（见第 5 节）。

### 2.4 `data_augments.js` 的 `eventNpcs`——真实（20 卡），有 1 处数值描述错误（实测）

**证据**
- 【实测】`eventNpcs` 共 20 张卡，与 `npc_items_affixes_event_npcs.txt` 的 20 块一致；`counts.rawBlocks.npc_items_affixes_event_npcs = 20`。
- 【实测，错误】对比源字段 `SplashyAttributeGain/Loss`，`splashy_splash_str_int` 源为 **gain=str / loss=int**（应为「+10 力量 −10 智力」），但 `data_augments.js` 的 `desc` 写成「+10 力量 **−10 敏捷**」。同批其余 11 条 splashy 卡均正确，仅此一条错。表现上会与 `splashy_splash_str_agi` 出现两条一模一样的「+10 力量 −10 敏捷」。

**结论**：`eventNpcs` 数据整体真实，但上述 1 条描述与源字段不符，属**生成/映射 bug**（建议核对 `tools/build_augment_data.py` 的 `SplashyAttributeLoss` 解析）。

**口径提醒**：`#levels` 的「欢乐屋事件 NPC」是 **18 条人物名单**（`app.js` 硬编码），`#augments` 的「事件NPC强化」是 **20 张强化卡**（`data_augments.eventNpcs`），二者是两套不同口径的数据，别相互对照数量。

---

## 3. 审查点③：塔罗 22 张

### 现状
- `site/data_tarot.js`：22 条，字段 `{key, zh, en, effect, hasEffect}`。
- `site/app.js` `renderTarot`（182–198 行）：`hasEffect && effect` → 显示效果；否则渲染「效果数据缺失（游戏文本未提供）」并加 `t-eff-missing` 类（`style.css` 231–232 行为灰色斜体）。

### 证据（实测）
- 程序统计：**总数 22，有效果 15，缺失 7**；缺失集合 = `the_high_priestess, the_heirophant, wheel_of_fortune, justice, the_moon, the_sun, the_world`。
- 逐条核对本地化：上述 7 张在 `..._schinese.txt` 无 `_Description` 行、在 `..._english.txt` 为空串 `""`；其余 15 张有完整描述。**与 `data_tarot.js` 完全吻合。**
- 生成逻辑（`tools/build_tarot_data.py` 57–93 行）：将 `{d:...}/{s:...}` 占位符替换为 `X`，`hasEffect=bool(effect)`。故界面显示的「X」是运行时数值占位，不是丢数据。

### 判定
**基本通过（实测）。** 22 张展示、15/7 区分、空者标「缺失」而非编造，符合 D.4「保留，7 张标存疑」的要求。

### 问题与建议
1. **【推断/不准确】区块说明过度概括。** `index.html` 357 行：「每张为『增益＋代价』的限时效果，具体数值随难度/阶段变化。」问题有三：
   - 7/22 根本没有效果文本，故「每张」不成立；
   - 部分效果是**即时**而非「限时/下一关」（如 Death「死亡。获得 X 金钱」、Lovers「失去 X 金钱。其他玩家获得 1 条命」、Hanged Man「获得 1 条命。失去 X 点生命」）；
   - 「数值随难度/阶段变化」无数据支撑（占位符是 `{d:MODIFIER_PROPERTY_*}` 等运行时值，是否随难度/阶段变化未验证）。
   建议改为：「多数为『增益＋代价』，部分作用于下一关；数值由运行时结算（界面以 X 占位）。其中 7 张游戏文本未提供效果说明，标注为缺失。」
2. **X 占位缺图例。** 建议在这段下方加一行小字「X = 运行时按实际结算的数值（游戏文本未写死）」，否则读者会以为数值缺失。
3. **7 张缺失卡可集中说明。** 建议把 7 张的卡面统一加「（游戏文本缺失，是否实装存疑）」的角标，并在区块首行给出「15 有效果 / 7 缺失」，让用户一眼看懂。
4. **命名一致性（提示，非错误）。** `data_tarot.js` 用的是游戏简体本地化名（皇后/隐士/星辰/死亡），`analysis/06` 用的是另一套译名（女皇/隐者/星星/死神）；数据用游戏原文属**实测正确**，仅提示两处文档译名不统一，勿当成站点错误。英文 `The Heirophant` 是游戏自身拼写（key `the_heirophant`），忠实保留即可。

---

## 4. 审查点④：关卡骨架 vs `game_mode` 回合结构

### 现状
- `index.html` 95–106 行 `stepper`：`开场 → 1-1 1-2 1-3 → 第1关·终章 → 杂耍 1 → 2-1 2-2 2-3 → 第2关·终章 → 杂耍 2 → 3-1 3-2 3-3 → 盛大终场 → 安可`。
- 第 93–94 行说明：「3 大关 ×（3 个战斗房 + 1 个终章 Boss），穿插 2 场『杂耍表演』，最后是盛大终场与安可二阶段。」

### 证据（实测）
`/tmp/poolout/gm.txt` 的 `m_vecRoundNameLocTokens`（54–70 行）实际回合顺序，共 **15 个**：

```
Stage1_1, Stage1_2, Stage1_3, Stage1_Finale,
Sideshow1,
Stage2_1, Stage2_2, Stage2_3, Stage2_Finale,
Sideshow2,
Stage3_1, Stage3_2, Stage3_3, GrandFinale, Encore
```

本地化 `DarkCarnival_RoundName_*`（`..._english.txt` 153–167 行）名称一致。逐项对照：`stepper` 的 1-1…3-3、两个「终章」、两个「杂耍」、盛大终场、安可，**与上表一一对齐**；「杂耍 1」位于 Stage1_Finale 之后 / 2-1 之前，与 `Sideshow1` 位置一致；「杂耍 2」同理。

另【实测】安可 = 木偶王二阶段：本地化 `combat_16_cogliacci_transformed` = "The Encore"（`..._english.txt` 371 行），与 `#enemies` 木偶王卡「高难度会变身二阶段『安可』」一致；GrandFinale 对应木偶王 `combat_15_cogliacci`，阿哈利姆为可选强敌。

### 判定
**通过（实测）。** 关卡骨架与 `game_mode` 回合结构一致，无杜撰。

### 待改进
1. **「开场」非计分回合。** 回合表 15 项里没有「开场」，它应指起始房/大厅。建议把首节点标注为「开场（起始房，非计分回合）」。
2. **第三关「终章」= 盛大终场。** 回合表只有 `Stage1_Finale`、`Stage2_Finale`，第三关直接以 `GrandFinale` 收尾（无独立 `Stage3_Finale`）。第 93 行「3 大关 ×（…+1 终章 Boss）……最后是盛大终场」易被读成 4 个 Boss。建议明确「前两关各有一个终章，第三关以盛大终场收尾；之后进入安可（木偶王二阶段）」。
3. **补「共 15 回合」计数**，便于与「3 大关 × 3 战斗 + 2 杂耍 + 终场 + 安可」对应核验。

---

## 5. 展示优化建议（汇总，按优先级）

### P0（事实/一致性，强烈建议）
1. **欢乐屋 NPC 补全并数据驱动。** 由 `npc_units_custom.txt` 的 20 个 `funhouse_event_npc_*` 生成名单（或至少补齐 `door_prize` 门奖、`souvenir_dealer`），把「门奖（免费纪念品）」从「Crumpy 纪念品商」中拆出；`oracle_tarot` 单位显示名在数据里为「算命先生」，站点写「占卜师 Oracle」建议统一。
2. **修 `data_augments.eventNpcs` 的 `splashy_splash_str_int` 描述**（应为「+10 力量 −10 智力」），核对 `build_augment_data.py` 的 `SplashyAttributeLoss` 解析。
3. **改塔罗区块说明**（见 §3 建议 1）：去掉「每张…限时效果、数值随难度/阶段变化」的过度概括，补 X 图例与「15/7」计数。
4. **改「宝箱（内藏陷阱）」** 为「宝箱（给金币/属性书/命/强化）」，或删「内藏陷阱」。

### P1（可读性/口径）
5. **每小节加【实测/推断/存疑】徽标**（与复核 §0 分级同款），让读者一眼识别证据强度；尤其陷阱房已属「存疑」，杂耍/塔罗多数属「实测」，可分别标注数据来源文件。
6. **杂耍「2 场」与「6 种玩法」分离表述**：标题写「Sideshow（共 2 场 / 6 种玩法，死亡不计生命）」。
7. **陷阱房段落瘦身**：删历史自述（350 行），把「prefab 无陷阱房」换成可复现的「回合表 15 项无 trap、遭遇表 `trap` 0 次」；`CDOTA_Modifier_AghsFort_TrapRoom_*` 改为「命名属 AghsFort、是否启用存疑」。
8. **关卡骨架补注**：「开场=起始房（非计分）」「第三关终章=盛大终场」「安可=木偶王二阶段」「共 15 回合」，并与 `DarkCarnival_RoundName_*` 原文名一一对应（可在 tooltip 显示 Stage1_Finale 等）。

### P2（增强）
9. **补一张「可破坏物 / 宝箱」小卡**（放 `#levels` 或 `#enemies`，「机关物件」旁）：说明木箱/花瓶/爆桶/馅饼车/精英宝箱真实存在、可破坏物只掉红药/蓝药、精英宝箱给金币/属性书/命/强化、**无中立装备**——用实测强化「无中立掉落」这一结论。
10. **事件NPC强化卡补「来源 NPC」**：把 `eventNpcs` 的 20 张卡按 key 前缀映射到 NPC（`tiny_*`→Tubby、`tonko_*`→Keeno、`glass_cannon`→Bashy、`splashy_*`→Splashy、`life_broker_*`→Asmodeal、`zappy_*`→Zappy），并在卡上标「由 XX 提供」，解决当前卡面只有「长大/浅溅」等抽象名、读者不知出处的问题。
11. **塔罗缺失卡可加「未实装/待补」区分**（存疑），并把 7 张单独归组或加角标。

---

## 6. 问题清单汇总

| 编号 | 位置 | 现状 | 证据/依据 | 判定 | 建议 | 优先级 |
|---|---|---|---|---|---|---|
| L1 | index.html 346–351 | 陷阱房已降为「无独立遭遇·存疑」 | gm 回合表 15 项无 trap；enc `trap`=0；traps 脚本双命名空间 | 【实测】通过 | 保留主结论 | — |
| L2 | index.html 350 | 「早前…后又…现降为存疑」历史自述 | 写入准则只写最终状态 | 【推断】冗余 | 删除/移入 changelog | P1 |
| L3 | index.html 349 | 「`CDOTA_Modifier_AghsFort_TrapRoom_*` 属天地迷宫遗留」 | 复核 B.1：AghsFort 前缀不可单作判据 | 【存疑】偏强 | 软化为「命名属 AghsFort、是否启用存疑」 | P1 |
| L4 | index.html 348 | 「prefab 无陷阱房 prefab」 | 仅见数据字典 §11，未在一手数据复现 | 【存疑】二手 | 换成回合表/遭遇表可复现证据 | P1 |
| L5 | app.js 36–55 / EVENT_NPCS | 18 条硬编码，实际 20 个单位；缺 door_prize、souvenir_dealer；门奖与商人合并 | `npc_units_custom.txt` 20 个 `funhouse_event_npc_*`；本地化 `:n` 名 | 【实测】缺项 | 数据驱动生成并补门奖 | P0 |
| L6 | index.html 156 / #enemies | 「宝箱（内藏陷阱）」 | `npc_treasure_chest` 无 `treasure_chest` 技能定义；精英宝箱奖励无陷阱项 | 【推断】无据 | 改为奖励箱描述或删除 | P0 |
| L7 | data_augments.js eventNpcs | `splashy_splash_str_int` desc「+10 力量 −10 敏捷」 | 源 `SplashyAttributeGain=str/Loss=int` 应为 −10 智力 | 【实测】错误 | 修生成解析 | P0 |
| L8 | index.html 357 | 「每张为增益＋代价的限时效果、数值随难度/阶段变化」 | 22 张中 7 张空、多张即时效果、占位为运行时值 | 【推断】过度概括 | 改写并加 X 图例 | P0 |
| L9 | index.html 93–94 / 95–106 | 骨架与回合表一致；「开场」与「盛大终场」未注 | gm 15 回合表；`combat_16_cogliacci_transformed`=The Encore | 【实测】通过 | 补「开场=起始房」「第三关终章=盛大终场」「共15回合」 | P1 |
| L10 | data_tarot.js / renderTarot | 22 张、15 效果、7 缺失，空者标「缺失」 | 本地化逐条核对一致 | 【实测】通过 | 保留；补 15/7 计数与缺失角标 | P1 |
| L11 | 全 #levels | 仅陷阱段落标「对抗复核」，其余按事实呈现 | —— | 展示层 | 每小节加【实测/推断/存疑】徽标 | P1 |
| L12 | #levels | 未收录可破坏物/宝箱 | unit/breakable 数据齐全，只掉药水 | 【实测】缺口 | 补一张机关小卡 | P2 |

---

## 7. 附录：证据复现要点

- **回合结构（15 回合）**：`/tmp/poolout/gm.txt` `m_vecRoundNameLocTokens`（54–70 行）；名称 `raw/localization/dark_carnival_game_mode_english.txt` 153–167 行。
- **杂耍**：`raw/npc/npc_abilities_event_rounds.txt` 12 个 `dark_carnival_*` 块；`enc.txt` 8 个 `bonus_*`；死亡不计生命见 `..._english.txt` 85 行。
- **欢乐屋 NPC（20 单位）**：`grep -oE 'npc_dota_dark_carnival_funhouse_event_npc_[a-z_]+' raw/npc/npc_units_custom.txt | sort -u` 得 20 个；显示名见 `..._english.txt` 210/537/540/550/556/572/579/583/596/612/622/666/682/699/706/710/714/727 行；门奖 `DarkCarnival_StageObjective_ClaimDoorPrize`（71 行）与 `door_prize` 正文（538 行）。
- **事件NPC强化**：`raw/npc/npc_items_affixes_event_npcs.txt` 20 块；`splashy_splash_str_int`（385–417 行）`SplashyAttributeGain=str / Loss=int / attribute_amount=10`。
- **可破坏物**：`raw/npc/npc_units_custom.txt` crate(106)/vase(193)/treasure_chest(284)/explosive_barrel(384)/pie_catapult(1147)/elite_chest(3872)；`gm.txt` `m_vecBreakableDrops`（440 行起，仅红/蓝药）、`m_mapEliteChestRewardWeights`（968–976 行，无装备）。
- **塔罗**：`raw/localization/dark_carnival_game_mode_schinese.txt` / `..._english.txt` 467–510 行 `DarkCarnival_Tarot_*`；生成逻辑 `tools/build_tarot_data.py` 57–93 行。

> 本报告只读产出，未修改代码/数据、未提交。

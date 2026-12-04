# 纪念品（Relic / Souvenir）模块审计报告

> 审计对象：`site/index.html` #relics、`site/app.js`（`renderRelics` / `renderTagFilters` / `openRelic` / 英雄详情与配装助手中的纪念品相关）、`site/data.js`（`RELIC_DATA`）、`site/data_augments.js`（`AUGMENT_DATA.souvenirs`）
> 对照依据：`docs/机制对抗复核.md`（C.1 纪念品来源、D.3 纪念品模块）、`docs/机制模型与数据字典.md`（§4 纪念品、§12 勘误）
> 审计方式：只读。程序化解析 `data.js` / `data_augments.js` / `data_item_pools.js` 与 `tools/build_*.py`，核对代码行；未修改任何代码或数据。
> 证据分级：**【实测】**=直接读代码/数据/真实字段得出；**【推断】**=由结构推导、未运行时验证；**【存疑】**=证据冲突或不足。
> 审计日期：2026-12-04。件数基线：`RELIC_DATA` 共 178 件（价格档 3600×40 / 4000×122 / 4400×11 / 5200×5）。

---

## 一、结论摘要（审查点对照）

| # | 审查点 | 判定 | 一句话 | 级别 |
|---|---|---|---|---|
| 1 | 来源文案已否从"中立被动掉落"改写；页内是否仍残留误导 | **部分达标** | 章节说明与详情弹窗已改写为"门奖/Crumpy/限时特惠/英雄纪念品池"；但**英雄详情里的纪念品仍硬编码显示"中立掉落"**（`app.js:971`） | 实测 |
| 2 | 类型标签是否为真实字段、筛选三态是否合理 | **基本达标** | 标签由真实字段生成（非关键词编造），三态筛选逻辑合理；"英雄限定"的排他语义存疑，另有空维度与冗余交互 | 实测+存疑 |
| 3 | RelicHero 6 件是否标注 disruptor/earthshaker 存疑；"专属/相关"推断是否标注 | **未达标** | 6 件中 disruptor/earthshaker 两件**未做"不可选英雄·存疑"标注**（全站无此文案）；且硬绑定被混入"推断·非硬绑定"表述，5 件绑定英雄名根本不展示 | 实测 |
| 4 | 升级信息是否"卡片+多行 effect"、百分比语义正确 | **基本达标，有渲染 bug** | 已按卡片+多行 effect 渲染，百分比分类来自真实字段；但 2 处负值出现"双重负号"（`--8%`） | 实测 |
| 5 | 展示优化建议 | 见 §三 | 给出 P0/P1/P2 具体建议 | — |

---

## 二、问题清单（按审查点）

### 2.1 来源文案（审查点 1）

**已达标（实测）**
- `site/index.html:198` 章节说明已改为"门奖 / Crumpy（纪念品商人）/ 限时特惠 / 英雄纪念品池获得的强力被动（非购买、非中立怪掉落）"。
- `site/app.js:463` 详情弹窗"来源"区已改为"门奖 / Crumpy（纪念品商人）/ 限时特惠 / 英雄纪念品池 获得（非购买、非中立怪掉落）"。
- 二者均属**正向整改**，与《机制对抗复核》D.3 要求一致。

**问题 P1-1【实测】英雄详情仍显示"中立掉落"**
- 位置：`site/app.js:971` → `var metaBits=['中立掉落'];`（英雄详情弹窗 `openHero` 中每个纪念品的 meta 行）。
- 现象：打开任意英雄 → "相关纪念品"卡片底部固定显示"中立掉落"，与章节/详情弹窗已改正的来源文案**互相矛盾**，正是"页内其它地方仍有'中立掉落'误导"的残留点。
- 影响：同一页面两套来源说法，用户会认为纪念品是中立怪掉落；与 `机制对抗复核 C.1`（"中立被动掉落是字段但不是实际来源"）直接冲突。

**问题 P1-2【实测】数据层遗留 `neutralDrop:true` 字段**
- 位置：`site/data.js` 每件 178 件均带 `"neutralDrop":true`（由 `tools/build_site_data.py:308` 写死）；`site/app.js` 全文**未引用** `neutralDrop` 字段（`grep` 无命中）。
- 性质：当前不影响展示，但字段名/取值语义（"中立掉落"）保留在数据里，极易在后续开发中再次被当作来源展示（P1-1 的硬编码 `'中立掉落'` 正是这种误用的具体化）。
- 说明：`ItemIsNeutralPassiveDrop` 是真实 KV 字段（178 件全 1），但它只是"非普通购买物"的标记，**不等于实际来源**（见 C.1）。

**次要【推断】`app.js:1118` 结尾文案**："请结合实战、队友与**掉落**自行取舍" —— "掉落"为泛称，非专指"中立掉落"，可保留；若要彻底统一口径，可改为"实战、队友与商店/来源"。

**建议（针对 2.1）**
1. 【P0】删除或改写 `app.js:971`：去掉 `'中立掉落'`，改为真实来源短语（如"门奖/Crumpy/限时特惠/英雄纪念品池"），或直接复用与 `app.js:463` 相同的来源文案，保证全站单一口径。
2. 【P1】`build_site_data.py:308` 不再输出 `neutralDrop` 字段（或改名 `nonPurchasable:true` 的语义中性字段）；前端若需展示来源，统一走来源文案，不读该布尔值。
3. 【P2】`app.js:1118`"掉落"改为"商店/来源"等中性措辞。

---

### 2.2 类型标签与筛选三态（审查点 2）

**达标：标签确实来自真实字段，非关键词编造（实测）**
- 生成函数 `tools/build_site_data.py:226-236 real_types()` 只读真实字段：`AbilityBehavior`→主动/被动、`RelicHero`→英雄限定、`RelicRestriction`→近战/远程限定、`RelicActivatable`→可主动使用、`RelicDisabled`→已禁用、`RelicExcludeFromDoorPrize`→非门奖。**没有任何"吸血/暴击/控制/弹射"等旧关键词标签**，符合数据字典 §0 的整改要求。
- 实测标签分布（178 件）：`被动 178`、`英雄限定 6`、`近战限定 3`、`远程限定 1`、`已禁用 2`、`非门奖 2`、`可主动使用 2`；`主动 0`。
  - `已禁用` 2 件：`monkeys_paw`、`riftshadow_crystal`（与复核 C.1 一致）。
  - `可主动使用` 2 件：`unicycle`、`shukuchi`。
  - `非门奖` 2 件：`goblins_greed`、`shopkeepers_favor`（与 `RelicExcludeFromDoorPrize` 一致）。
  - 近战/远程 4 件：`side_gunner`(远程)、`nishai_totem`/`admirals_cutlass`/`dark_rift_scythe`(近战)。
- 三态筛选逻辑（`app.js:365-374`）：单击=包含（inc）、再点=排除（exc）、三点=清除；`inc` 为"全部命中"（AND），`exc` 为"命中任一即排除"。**语义合理、无逻辑错误**（实测）。

**问题 P2-1【实测】"主动/被动"维度中"主动"恒为空**
- 真实 `AbilityBehavior` 178 件**全部含 `PASSIVE`**（170 纯 PASSIVE、1 件 +AURA、8 件 +IGNORE_MUTED，`raw/npc/npc_items_relics.txt` 实测），因此 `real_types()` 永远输出"被动"，筛选项里**不会出现"主动"**。
- 这不是数据错误，但用户在"按类型筛选"时找不到"主动"，容易误解筛选缺失。建议将该维度明确表述为"被动（AbilityBehavior）/ 可主动使用（RelicActivatable）"，避免与"主动"混淆。

**问题 P2-2【实测】卡片标签截断与保存态**
- `app.js:398` 卡片只 `r.tags.slice(0,3)` 显示前 3 个标签；当前单件最多 3 个（`side_gunner`：被动/英雄限定/远程限定）故暂无丢失，但属脆弱写法，新增字段后会被截断。详情弹窗 `app.js:421` 显示全量标签（正确）。

**问题 P2-3【实测】"隐藏已禁用"复选框与"已禁用"标签冗余**
- `app.js:386` 有 `hideDisabled` 复选框（`index.html:207`），同时标签系统里又有"已禁用"标签可三态筛选；两者功能重叠、状态可互相矛盾（勾选隐藏后，再点"已禁用"包含筛选结果为空）。建议二选一或联动。

**问题 P2-4【存疑】"英雄限定"= `RelicHero` 的排他语义存疑**
- 站点把 6 件 `RelicHero` 一律标"英雄限定"（隐含"只有该英雄可得/可用"）。但同一套真实数据的英雄纪念品池（`site/data_item_pools.js` 的 `souvenirs` = `m_Souvenirs`、`flex` = `m_FlexSouvenirPool`）中，这 6 件**出现在多个英雄的池里**（程序统计：`side_gunner` 出现在 9 个英雄 `m_Souvenirs`、8 个英雄 `m_FlexSouvenirPool`；`stormcrafters_armor` 7/8），且 **gyrocopter 自己的纪念品池并不含 `side_gunner`**。
- 这说明 `RelicHero`（设计绑定某英雄）与 `m_Souvenirs`（可获得英雄池）是**两个不同维度、且当前证据相互冲突**。在未做运行时验证前，不宜把"英雄限定"表述为"只能该英雄获得"。
- 结论：**标签本身来自真实字段（审查点 2 达标）**，但"C 件限定=排他"的**语义解读存疑**，建议网站区分"设计绑定英雄（RelicHero）"与"可获得英雄池（来源）"两种说法，或仅陈述字段而不引申排他。

**建议（针对 2.2）**
1. 【P1】把类型维度说明改为"被动 / 可主动使用 / 英雄限定 / 近战限定 / 远程限定 / 已禁用 / 非门奖"，并在章节文案注明"没有标记 Passive 之外行为的纪念品，故无'主动'项"。
2. 【P2】`app.js:398` 去掉 `slice(0,3)` 或改为"前 3 + '…'"并可在 hover 显示全部。
3. 【P2】合并"隐藏已禁用"与"已禁用"标签的交互（例如隐藏复选框即等价于排除"已禁用"标签）。
4. 【P1/存疑】"英雄限定"在 UI 上补充字段来源说明（"字段 RelicHero"），**避免**写成"仅此英雄可得"，待运行时校验后再决定是否强化为排他表述。

---

### 2.3 RelicHero 6 件与"专属/相关纪念品"推断标注（审查点 3）

**6 件 `RelicHero` 实测字段（`data.js`）**

| 纪念品 k | 中文 | `hero`（RelicHero→中文） | `bindHero`（描述推断） | `restrict` | tags |
|---|---|---|---|---|---|
| `side_gunner` | 侧翼机枪 | 矮人直升机 | gyrocopter | Ranged | 被动,英雄限定,远程限定 |
| `stormcrafters_armor` | 风暴术师的护甲 | 干扰者 | （空） | — | 被动,英雄限定 |
| `admirals_cutlass` | 海军上将的弯刀 | 昆卡 | （空） | Melee | 被动,英雄限定,近战限定 |
| `mark` | 翔影短刀 | 凯兹 | （空） | — | 被动,英雄限定 |
| `kazurai_katana` | 陆行太刀 | 凯兹 | （空） | — | 被动,英雄限定 |
| `nishai_totem` | 尼沙伊图腾 | 撼地者 | （空） | Melee | 被动,英雄限定,近战限定 |

> 说明：`hero` 由 `RelicHero` 映射而来（`build_site_data.py:304`）；`bindHero` 是由描述文本关键词推断（`detect_bind`）。6 件里**只有 `side_gunner` 的 `bindHero` 被填上**，其余 5 件 `bindHero` 为空。`HERO_DATA`（30 键，含隐藏英雄 slark）中**不含 `disruptor`、`earthshaker`**（实测），即复核 C.1 所述"绑定到本模式不可选英雄"。

**问题 P3-1【实测】disruptor / earthshaker 两件未做"不可选英雄·存疑"标注**
- 全站检索无任何"不可选英雄""存疑/可能残留"字样用于纪念品。`stormcrafters_armor`（干扰者）、`nishai_totem`（撼地者）仅显示"英雄限定"，未提示其绑定英雄在本模式不可选。**与 D.3 明确要求不符。**

**问题 P3-2【实测】5 件 `RelicHero` 的绑定英雄名在详情弹窗中根本不展示**
- `openRelic`（`app.js:463-464`）的"相关（推断）"行**只在 `r.bindHero` 为真时渲染**。因此 `stormcrafters_armor`/`nishai_totem`/`admirals_cutlass`/`mark`/`kazurai_katana` 这 5 件（`bindHero` 为空）在详情里**既无英雄名，也无任何绑定说明**；用户只看到"英雄限定"标签却不知道限定给谁。`hero` 字段虽存有正确英雄名，却未被使用。

**问题 P3-3【实测】硬绑定被误标成"推断·非游戏硬绑定"（表述矛盾）**
- 英雄详情弹窗标题：`app.js:929` "相关纪念品（据技能描述推断，非游戏硬绑定）"；配装助手：`app.js:1058` "相关纪念品（据技能描述推断）"。
- 但 `openHero` 的筛选 `app.js:923-926` 与 `renderPlannerFor` 的 `app.js:1054-1057` 是"有 `bindHero` 用 `bindHero`，否则回退 `r.hero===中文名`"，会把 **`RelicHero` 硬绑定的 6 件也纳入**。于是：
  - `side_gunner` 在矮人直升机详情里被标成"推断·非游戏硬绑定"，而卡片上又标"英雄限定"——**同一件既"硬限定"又"非硬绑定"，自相矛盾**。
  - `admirals_cutlass`/`mark`/`kazurai_katana` 通过 `r.hero===中文名` 回退，进入昆卡/凯兹详情，同样被误标"推断·非硬绑定"。
  - `stormcrafters_armor`（干扰者）/`nishai_totem`（撼地者）因英雄不可选，任何英雄详情里都不出现，**彻底不可见**。

**问题 P3-4【存疑】绑定英雄 vs 池成员冲突**：同 §2.2 P2-4。

**建议（针对 2.3）**
1. 【P0】在纪念品详情与卡片上，对 `stormcrafters_armor`(disruptor)、`nishai_totem`(earthshaker) 增加显式标注："绑定英雄 干扰者/撼地者 —— 本模式 29 名可选英雄中不含该英雄，存疑/可能为旧框架残留"（数据侧可维护一张"可选英雄集合"用于判定）。
2. 【P0】`openRelic` 补一段"绑定英雄（RelicHero）"：直接展示 `r.hero`（当该件 `tags` 含"英雄限定"时），不要再依赖 `bindHero`；并对上述两件附"不可选·存疑"。
3. 【P1】区分两种关系：
   - **硬绑定**（`hero`/RelicHero）：标"英雄绑定（字段 RelicHero）：<英雄>"，不加"推断/非硬绑定"。
   - **推断相关**（`bindHero`）：标"相关（推断，据描述，非硬绑定）"。
   两者在数据里分开存储、前端分开渲染，避免"英雄限定"与"非游戏硬绑定"同时出现。
4. 【P1】英雄详情/配装助手分组标题按上述两类拆分（例如"英雄绑定纪念品"与"相关纪念品（推断）"），不再用一句"据技能描述推断"覆盖全部。
5. 【P2/存疑】在 UI 上注明"英雄限定"仅来自 `RelicHero` 字段定义，不宣称"只能该英雄获得"，待池数据语义核实再定。

---

### 2.4 升级信息（纪念品强化，审查点 4）

**达标：已按"卡片 + 多行 effect"展示（实测）**
- 详情弹窗 `openRelic`（`app.js:436-452`）优先读 `AUGMENT_DATA.souvenirs[k].cards`：每张卡一个小标题（`c.name||c.key`），卡内 `<table>` 逐行渲染 `effects[]`，列为"项目 / 1级 / 2级 / 3级 / 4级"。**符合 C.6.3/D.2"一条强化=一张卡、卡内多行效果"的要求**。
- 数据实测：`AUGMENT_DATA.souvenirs` 174 个键，`cards` 合计 **227 张**、`effects` 合计 **336 行**，其中**多行卡片 99 张**（同一卡 ≥2 行效果已正确聚合，未被拆成多张卡）。旧 `data_augments.js` "按字段平铺"的问题在纪念品侧已修复（同时仍保留 `augments` 平铺数组作兼容回退，`app.js:453-458`）。
- 英雄详情（`app.js:949-960`）同样优先用 `sv.cards` 渲染多行效果，与主弹窗一致。

**达标：百分比语义来自真实字段（实测）**
- `augKind`（`app.js:69`）用 `kind` 区分 `pct`/`pct_reduce`/`flat`；而 `kind` 由 `tools/build_augment_data.py:234-243,261-302` 生成，其中 `pct_reduce` **来自纪念品真实字段 `affix_percent_reduction=1`**（`classify_kind` 依据 `pct_reduce_fields()` 解析 KV），**不是纯关键词猜测**。`augVal`（`app.js:72`）按 kind 加 `%` / `-` 前缀。整体语义方向正确。

**问题 P4-1【实测】双重负号渲染 bug（2 处）**
- `augVal` 对 `pct_reduce` 一律输出 `"-"+v+"%"`（`app.js:72`）。当底层值本身已是负数时出现 `"--8%"`：
  - `moon_glaive`（月刃）`damage_reduction_percent` v=`[0,0,-8,-10]` → 显示 **`--8%` / `--10%`**；
  - `spare_coil`（备用线圈）`attack_rate` v=`[0,0,-10,-20]` → 显示 **`--10%` / `--20%`**。
- 实测 `pct_reduce` 共 11 个 effect，其中 2 个为负值（即上述两处）。其余 9 个为正（如 `sidegunner_fire_rate [15,20]` 正常显示 `-15%/-20%`）。
- 影响：数值失真且观感错误；`moon_glaive` 的语义是"每次弹跳伤害损失 8%/10%"，`spare_coil` 是攻击间隔降低 10%/20%。

**观察 P4-2【实测】4 件纪念品无强化数据**
- `souvenirs` 174 键 vs 纪念品 178 件，缺 4 件：`resounding_gong`、`warped_saw`、`riftshadow_crystal`、`monkeys_paw`（后两者已禁用）。详情弹窗显示"无强化条目"，逻辑正确；建议对可见的 `resounding_gong`/`warped_saw` 明确"该纪念品暂无强化条目（数据缺省）"，避免用户以为是 bug。

**观察 P4-3【推断】卡片名"A + B"拼接**
- `summarize_name`（`build_augment_data.py`）把卡内各效果标签用" + "拼成卡名（如"溅射范围 + %溅射伤害"），卡内又逐行列出同样两行，标题与内容略重复、且标签过长。属可读性问题，非错误。

**建议（针对 2.4）**
1. 【P0】修 `augVal`：`pct_reduce` 输出绝对值或按符号处理，避免 `--`；建议 `return (v<0?"":"-")+Math.abs(v)+"%"`（并明确"降低 X%"的文案），使 `moon_glaive` 显示 `-8%/-10%`（或"损失 8%/10%"）。
2. 【P1】`pct_reduce` 的字段语义补一句说明（如"百分比降低类：数值表示按比例减少"，配合 `%` 无`--`），并在 `augSuffix` 避免与标签自带 `%` 重复（现出现"%每次弹跳伤害损失（百分比降低）"的叠加）。
3. 【P2】卡片名改为取"卡 key 的语义短名"或首字段名，避免"A + B"重复堆叠；或标题只显示主效果。
4. 【P2】对 4 件无强化数据的纪念品加"数据缺省"提示，区分"本就无强化"与"缺数据"。

---

## 三、展示优化建议（审查点 5，按优先级）

### P0（正确性，建议本轮修复）
1. **去掉英雄详情"中立掉落"**（`app.js:971`），统一为真实来源，与 `app.js:463` 一致。
2. **补全 RelicHero 语义展示**：
   - `openRelic` 增加"英雄绑定（RelicHero）：<`r.hero`>"（当含"英雄限定"标签时）；
   - `stormcrafters_armor`(disruptor)、`nishai_totem`(earthshaker) 明确标"绑定英雄不可选，存疑/可能残留"（数据字典/复核 D.3 要求）。
3. **修复 `pct_reduce` 双重负号**（`app.js:72`），修正 `moon_glaive`/`spare_coil` 数值显示。

### P1（语义与一致性）
4. **拆分"硬绑定 vs 推断"**：`hero`(RelicHero) 与 `bindHero`(推断) 在前端分开渲染、分开措辞；英雄详情/配装助手分组标题分别标"英雄绑定纪念品"与"相关纪念品（推断）"，不再用一句"据技能描述推断，非游戏硬绑定"覆盖全部（`app.js:929`、`app.js:1058`）。
5. **统一来源口径**：`build_site_data.py:308` 移除/改名 `neutralDrop` 字段；前端不读该布尔值。
6. **类型维度文案**：说明"无主动行为纪念品，故无'主动'项"；把"可主动使用"与"主动"区分清楚。
7. **合并冗余交互**："隐藏已禁用"复选框与"已禁用"标签二选一或联动。

### P2（可读性/健壮性）
8. **卡片标签**：去掉 `slice(0,3)` 或加"…"提示（`app.js:398`）。
9. **卡片名**：纪念品强化卡标题避免"A + B"重复（§2.4 P4-3）。
10. **无强化数据提示**：4 件加"数据缺省"说明。
11. **来源聚合（存疑，暂缓）**：可在详情"来源"区展示"哪些英雄的纪念品池含该件"（数据来自 `data_item_pools.js` 的 `souvenirs`/`flex`）。**但当前池数据与 `RelicHero` 语义冲突**（§2.2 P2-4：`side_gunner` 出现在 9 个英雄 `m_Souvenirs`、gyrocopter 自身反而没有），**须先复核 `m_Souvenirs`/`m_FlexSouvenirPool` 语义与 `RelicHero` 的关系**，再决定是否上线，避免误导。
12. **搜索范围**：`renderRelics` 搜索覆盖 `zh/en/desc/tags`（`app.js:390`），可考虑纳入 `hero` 名（便于"按英雄找纪念品"），但需与推断标注保持一致。

---

## 四、证据与复现

- **数据统计（`site/data.js` `RELIC_DATA`，node 解析）**
  - 件数 178；价格档 3600×40 / 4000×122 / 4400×11 / 5200×5。
  - 标签：被动 178、英雄限定 6、近战限定 3、远程限定 1、已禁用 2、非门奖 2、可主动使用 2、主动 0。
  - `bindHero` 非空 120 件；`hero` 非空 125 件；`neutralDrop:true` 178 件。
- **真实字段来源**：`tools/build_site_data.py` `parse_relics()`（读 `RelicDisabled/RelicHero/RelicRestriction/RelicActivatable/RelicExcludeFromDoorPrize/AbilityBehavior`）、`real_types()`(226-236)。`AbilityBehavior` 在 `raw/npc/npc_items_relics.txt` 中 178 件全含 `PASSIVE`。
- **强化数据统计（`site/data_augments.js`）**：`souvenirs` 174 键 / `cards` 227 张 / `effects` 336 行 / 多行卡 99 张；缺 4 件（`resounding_gong,warped_saw,riftshadow_crystal,monkeys_paw`）；`pct_reduce` 11 个 effect，负值 2 个（`moon_glaive.damage_reduction_percent=-8/-10`、`spare_coil.attack_rate=-10/-20`）。
- **百分比分类来源**：`tools/build_augment_data.py:234-302`（`classify_kind` + `pct_reduce_fields()`，读真实 `affix_percent_reduction`）。
- **可选英雄**：`site/data_heroes.js` 30 键，不含 `disruptor`、`earthshaker`（实测）。
- **英雄纪念品池**：`site/data_item_pools.js`（`souvenirs`=`m_Souvenirs`、`flex`=`m_FlexSouvenirPool`，元素为字符串 key）；`raw/npc/dark_carnival_item_pool.json` 佐证 `side_gunner` 出现在 9 个英雄 `m_Souvenirs`、8 个 `flex`，gyrocopter 自身 `m_Souvenirs` 不含 `side_gunner`（**存疑证据**）。
- **关键代码行**：`app.js:365-374`（三态筛选）、`378-414`（`renderRelics`）、`417-470`（`openRelic`，来源 463、`pct` 渲染 440-452）、`916-995`（`openHero`，标题 929、`中立掉落` 971）、`1029-1121`（`renderPlannerFor`，标题 1058）、`69-73`（`aug*` 辅助）、`build_site_data.py:226-236/304-312`。

> 本报告为只读审计产出，仅新增本文件；未改动任何代码或数据，未提交。

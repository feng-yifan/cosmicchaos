# 英雄（Heroes）模块审计报告

> 审计对象：`site/index.html` 的 `#heroes` 区块（`:132-143`）、`site/app.js`（`renderHeroes` `:106-122`、`buildAbilityCard` `:871-914`、`openHero` `:916-995`、配装相关 `:1039-1121`）、`site/data_heroes.js`（`HERO_DATA`）、`site/data_augments.js`（`AUGMENT_DATA.skills` / `.souvenirs` / `.items`）；交叉核对 `site/data.js`（`RELIC_DATA`）、`site/data_item_pools.js`（`ITEM_POOLS`）、`tools/build_hero_data.py`、`tools/build_augment_data.py`、`tools/build_site_data.py`。
> 对照依据：`docs/机制对抗复核.md`（**C.6 强化成组**、**C.10 隐藏英雄**、C.1 纪念品绑定、D.2 强化模块、D.3 纪念品）、`docs/机制模型与数据字典.md`（§2 英雄系统、§3 强化、§4 纪念品、§9 呈现原则、§10/§12 获取模型与勘误）。
> 审计方式：**只读**。程序化解析上述数据文件（`node` 载入 `window.*` 全局后统计）并逐条核对代码行。**本文件只记录问题与建议，未修改任何站点代码 / data，未 commit。**
> 证据分级：**【实测】**＝直接读代码/数据/真实字段并可复算；**【推断】**＝由结构与字段推导、未运行时验证；**【存疑】**＝证据不足或互相冲突。
> 审计日期：2026-12-04。基线：`HERO_DATA` 共 **30** 个英雄（29 名可选 + 隐藏 Slark）、**201** 个技能项；`AUGMENT_DATA.skills` 覆盖 **29** 个英雄 / **171** 个技能条目 / **519** 张技能强化卡。

---

## 一、结论摘要（先看这里）

| # | 审查点 | 判定 | 一句话 |
|---|---|---|---|
| 1 | 技能改动(`_dc`)/先天/标准数值标注 | **基本达标（实测）** | `changed`（86/201）与 `innate`（29）标记齐全、标准数值有官方 datafeed 回填；**但 42 个技能描述含 `?` 占位（71 处，23/30 英雄）**，用户会看到"附近?范围内"这类残句。 |
| 2 | `可用强化`是否已"卡片(cards)+多行 effect"且正确、分组是否丢失/误拆 | **基本达标，有残留问题（实测）** | **C.6 已真正落地**：数据按 `key` 聚合成 `cards`（519 卡 / 764 平铺行），前端 `augCardHtml`/`augCardEffectsForSkill` 按卡+多行效果渲染，同一技能内**无 key 被拆**。残留：12 张多目标卡"卡名跨目标"过滤后标题过度；1 个 shredder 技能强化因 id 不匹配被误归入"装备强化（通用）"；18 张卡名 / 24 个效果标签含英文残留；493/531 卡无稀有度池；每行冗余"（数值）"后缀。 |
| 3 | 英雄弹窗"相关纪念品"绑定口径（RelicHero 6 件 vs 描述推断）、是否误导 | **口径混淆，有误导（实测+推断+存疑）** | 6 件硬绑定被**统一套进"据技能描述推断，非游戏硬绑定"标题**（把硬绑定降级为推断）；2 件硬绑定指向不可选英雄（earthshaker/disruptor）被**静默丢弃**；所有纪念品 meta 仍硬编码**"中立掉落"**（`app.js:971`），与本页纪念品章节口径矛盾；"相关"≠英雄真实商店纪念品池。 |
| 4 | 展示/交互/信息结构优化、英文残留/占位/口径不一、是否补"该英雄商店候选/可获强化池" | **有较大优化空间** | 卡片/弹窗字段基本齐（头像、中英名、技能徽章、先天、描述、lore、属性、可用强化、纪念品）；**缺"该英雄商店候选（基础/古董）"与"纪念品池（候选，存疑）"**（数据已在 `ITEM_POOLS`）；描述 `?`、参数英文标签、卡名英文为占位/残留；隐藏英雄 Slark 的呈现与模型一致但无强化/池说明。 |

> 一句话总评：**C.6 强化成组与 C.10 隐藏英雄均已按新模型落地（可判达标）**；英雄模块当前最该修的是**描述 `?` 占位**与**纪念品绑定口径（硬绑定被当推断 / 2 件丢失 / "中立掉落"文案）**。

---

## 二、逐条问题清单

### 2.1 审查点 1：数据与模型一致性（技能改动 / 先天 / 标准数值）

**已达标（实测）**
- **改动标记 `changed`**：`tools/build_hero_data.py:511-518` 以"自定义槽 vs 基础槽值不同"判定；`app.js:879` 渲染"改动/重做"或"沿用基础"徽章。实测 201 个技能项中 `changed=true` **86** 个。
- **先天标记 `innate`**：`build_hero_data.py:530-532` 取自官方 datafeed `ability_is_innate`；`app.js:877` 显示先天图标（`assets/ui/innate.png` 存在）。实测 `innate=true` **29** 个，且 `abilities.sort` 把先天置顶（`:578`），与模型 §2 一致。
- **标准数值回填**：`build_hero_data.py:523-529`，自定义 `AbilityValues` 为空时回退官方 datafeed `special_values`（模型 §2【官方】）。实测 201 技能中 **188** 个有 `params`。
- **不改英雄属性**：数据无 BaseAttackTime/属性成长，与模型 §2"英雄属性本体不改"一致；站点未展示基础属性，正确。

**问题 H1-1【实测·高】技能描述含 `?` 占位，用户可见残句**
- 位置：生成逻辑 `tools/build_hero_data.py:376-390 render_html()`，其中 `:385-386` 把 `%token%` 代入，`vals.get(...) is None` 时**直接写 `?`**；调用点 `:545 html = render_html(desc_src, vals)` **只传自定义 `vals`**。
- 根因：`params` 在 `:527-529` 会用官方 datafeed `base_ability_values` 回填，但**描述字符替换没有用同一份回填值**；对未改动技能（`vals` 为空）几乎所有 `%字段%` 都变成 `?`。
- 实测规模：**42 个技能**、**71 个 `?`**，波及 **23/30 英雄**（其中 `changed=false` 38 个、`changed=true` 4 个）。典型：
  - `legion_commander:legion_commander_outfight_them`（迎难而战）："附近**?**范围内的友方英雄……获得**?**秒的护甲加成……数值为**?%**"
  - `hoodwink:hoodwink_sharpshooter`（一箭穿心）："**?**秒后达到最大效果，弩箭在**?**秒后自动发射"
  - `techies:techies_land_mines`（感应地雷）单个技能 5 个 `?`；`invoker:invoker_invoke` 4 个。
- 影响：这是英雄弹窗里最显眼的显示缺陷，直接违反模型 §9.4"缺失数据明确标注、不编造"（`?` 既非标注也非数值）。
- 文件维度：`data_heroes.js` 为单行文件，按技能 id 定位（`data_heroes.js` 第 1 行 `HERO_DATA[...]`）。

**问题 H1-2【实测·低】13 个技能 `params` 为空，显示"标准数值暂缺"**
- 位置：`app.js:880-885`（空则灰字"标准数值暂缺"）。实测 13 个，多为子技能（取消/释放/结束投影等，如 `hoodwink_sharpshooter_release`、`invoker_empty1/2`、`dazzle_through_the_realm`），属合理；但其中 **2 个是 `changed=true`**：`marci_grapple_throw_dc`（扔出）、`windrunner_focusfire_cancel_dc`（集中火力取消），改动了却无数值，建议核对是否漏抽。

**问题 H1-3【实测·低】2 个未改动技能的参数标签为英文**
- `windrunner:windrunner_shackleshot_dc`：`params` 标签 `stun damage amp pct`、`stun damage amp duration`（英文，未本地化），会显示在技能"属性"区。

---

### 2.2 审查点 2：`可用强化`（cards + 多行 effect）与分组完整性 —— C.6 重点

**已达标（实测，判 C.6 已落地）**
- **数据按 `key` 聚合为卡**：`tools/build_augment_data.py:8-9`（一条 affix 块=一张卡）+ `:432-476 add_skill_card()`（`effects:[{field,label,v,kind,target}]`）。实测 `AUGMENT_DATA.skills`：**171** 技能条目、**519** 张不同卡、**764** 条平铺 `augments`（仅供兼容）。
- **前端按卡渲染多行效果**：`app.js:85-97 augCardHtml()`（卡头含卡名+pool，卡内 `aug-rows` 多行）；`app.js:80-84 augCardEffectsForSkill()`（多目标卡按当前技能过滤效果）；`app.js:890-909 buildAbilityCard()` 优先用 `cards`，仅无 `cards` 时回退旧的扁平 `augments`（`:902-908`）。
- **分组未丢失、未被误拆**：程序校验"同一技能内是否存在重复卡 key"→**0**；`skillsOnlyFlatNoCards=0`（没有只剩扁平行的技能）。即 C.6 之前"一条强化被字段拆成多条"的问题**已修复**。
- 冷却+耗蓝成组已合为一张卡：如 `legion_commander_overwhelming_odds_dc` 的卡 `…_AbilityCooldown_AbilityManaCost`，卡内两行"冷却 8/12/16/20"+"魔法消耗 4/6/8/10"（与复核 C.6.1 铁证样例一致）。

**问题 H2-1【实测·中】12 张"多目标"卡：卡名跨目标合并，按技能过滤后标题过度**
- 位置：卡名生成 `tools/build_augment_data.py:245-254 summarize_name()` **把所有效果标签（跨目标）拼成卡名**；显示时 `app.js:80-84` 只保留当前技能的效果行。
- 后果：在某个技能下，卡片标题会列出**属于另一技能**的效果名。实测 12 张多目标卡（`AUGMENT_DATA.skills` 内共 24 处出现，因每卡挂在 2 个目标技能下），典型：
  - `troll_warlord` 卡 `…whirling_axes_range_radius` 名="距离 + 减速持续时间 + 作用范围 + 攻击落空持续时间"，但在 `whirling_axes_ranged` 下只显示前两项，后两项属于 `whirling_axes_melee`；标题与可见行不一致。
  - `kez` 多张"冷却 + 魔法消耗"卡同时挂 `echo_slash`/`falcon_rush` 等。
- 建议：卡名按"当前目标"的 effect 子集重算，或对多目标卡在卡内/标题标注"（同时作用于 N 个技能）"。

**问题 H2-2【实测·中】1 个 shredder 技能强化因 id 不匹配被误归入"装备强化（通用）"**
- 位置：`tools/build_augment_data.py:582-600`：技能目标匹配不到任何英雄技能 id 时（`:595-599`）走 `add_item_card()` 塞进 `A.items`，并记入 `counts.fallbackSkillTargets`。
- 实测：`counts.fallbackSkillTargets=["shredder_twisted_chakram"]`；`AUGMENT_DATA.items` 第 18 项（`items[17]`）即 `item_dark_carnival_affix_shredder_twisted_chakram_range`，卡名 `shredder_twisted_chakram`（纯英文 id），效果字段 `min_target_distance / max_target_distance / max_throw_duration`。
- 根因：`HERO_DATA.shredder.abilities` 的技能 id 是 `shredder_chakram`/`shredder_return_chakram`，而 affix 目标写的是 `shredder_twisted_chakram`（命名不一致），于是被当 "物品强化" 展示在 #augments 的"装备强化（通用）"，**且不会出现在 Shredder 技能弹窗的"可用强化"里**。
- 影响：Shredder 少一条真实技能强化，同时"装备强化（通用）"多出一条英文 id 卡；属分类错误+英文残留。

**问题 H2-3【实测·中】部分卡名/效果标签英文残留或含本地化噪声**
- 实测：**18 张卡名**、**24 个效果 label** 含英文/下划线/噪声。典型：
  - 卡名 `DURATION`（`windrunner_focusfire_dc`）、`radius + 范围 + ricochet radius end`（`muerta_dead_shot`）、`stun damage amp pct + stun damage amp duration`（`windrunner_shackleshot_dc`）、`shredder_twisted_chakram`。
  - Invoker 系标签带 "：n" 噪声与 "%" 前缀，如 `急速冷却持续时间（冰）：n`、`%自身速度变化（雷）：n`（来自本地化 token 未清洗）。
- 建议：在 `build_augment_data.py` 的标签生成/`humanize()`（`:230-231`）后加中文兜底词表，剔除 `：n`、前导 `%`、纯英文；对无中文标签的字段用统一中文映射表。

**问题 H2-4【实测·低】稀有度/池未展示：493/531 卡 `pool=null`**
- `AUGMENT_DATA.skills` 中仅约 38 张卡带 `pool`（Shard/Scepter/Eldritch/Item），其余 493 张为 `null`。复核 C.6.3 要求"稀有度池作为卡级标签"。
- 说明：普通技能强化块本身无 `AffixPool` 字段（池只对特殊块出现），故"缺 pool"部分是数据现实；但站点也未展示模型 §3 的四档稀有度（普通/稀有/传奇/邪异），当前 `#augments` 章节只有图例、没有落到卡上。属"信息缺失"，非数据错误。

**问题 H2-5【实测·低】每行固定追加"（数值）/（百分比）"后缀，冗余**
- 位置：`app.js:69-73 augLabel()/augSuffix()`；实测效果 kind：flat **710**、pct **90**。即几乎每行都显示"护甲（数值）　0.5 / 1.0 / 1.5 / 2.0"这种重复单位。
- 建议：去掉逐行后缀，改为卡级/表头标单位，或仅对 pct/pct_reduce 行加"%"。

---

### 2.3 审查点 3：英雄弹窗"相关纪念品"绑定口径（是否误导）

**模型口径（对照）**：`RelicHero` 是硬字段，仅 **6 件**（`side_gunner→gyrocopter`、`stormcrafters_armor→disruptor`、`admirals_cutlass→kunkka`、`mark→kez`、`kazurai_katana→kez`、`nishai_totem→earthshaker`）；其余绝大部分纪念品"作用英雄/技能"**只能由描述推断（【推断】，非字段）**（复核 C.1 / D.3）。其中 `disruptor`、`earthshaker` **不在 29 名可选英雄**，此 2 件应标"存疑/可能残留"。

**当前实现（实测）**
- `RELIC_DATA` 由 `tools/build_site_data.py` 生成：`parse_relics()` `:144-173`（`:164-165` 读 `RelicHero`），`detect_bind()` `:120-141`（**用描述里出现的英雄技能名**反查英雄，带"2 字中文名单独不采信"的防误判），输出 `:299-312` 的 `hero`（显示名，优先 RelicHero 的中文名，否则用推断英雄名）与 `bindHero`（描述推断 key）。
- 实测分布（178 件）：`tags` 含"英雄限定"**恰好 6 件**（来自 `real_types()` `:226-236`，仅 `RelicHero` 触发）——**6 件硬绑定被正确识别**；`bindHero` 非空 **120 件**（描述推断，含与硬绑定重合的 `side_gunner`）；`hero` 非空 125；无归属（通用）53。
- `openHero`（`app.js:921-926`）筛选：`if(r.bindHero) return r.bindHero===key; return r.hero===d.zh;`——即**优先用推断的 `bindHero`**，无推断时用 `hero`（含硬绑定）兜底。每题英雄约 3-6 件（实测：kez 6、多数 4）。

**问题 H3-1【实测·高】6 件硬绑定被统一降级为"描述推断，非硬绑定"**
- 位置：`app.js:929` 标题固定为 `相关纪念品（据技能描述推断，非游戏硬绑定）`。
- 现象：该标题覆盖**全部**列表项，包含真正的 `RelicHero` 硬绑定。例：打开 `kez`，"翔影短刀 `mark`、陆行太刀 `kazurai_katana`"（**均为 RelicHero 硬绑定**）与 `adepts_talon`（推断）混列在同一"推断"标题下。
- 影响：用户无法区分"游戏硬指定给某英雄"与"描述猜测的协同"，把硬事实当成了软推断，违反模型 §9"推断内容单独标注、不得混入"。
- 缓解现状：硬绑定项带有 `英雄限定` 标签 chip（`app.js:933` 渲染 `r.tags`），可部分识别，但标题与之矛盾。

**问题 H3-2【实测·高】2 件硬绑定指向不可选英雄，被静默丢弃、无"存疑"提示**
- `nishai_totem`（RelicHero=`earthshaker`→显示`hero:"撼地者"`）、`stormcrafters_armor`（RelicHero=`disruptor`→`hero:"干扰者"`）。二者英雄不在 `HERO_DATA`（29 可选无 disruptor/earthshaker），`openHero` 的 `r.hero===d.zh` 永不命中 →**任何英雄弹窗都不显示**，且全站无"绑定不可选英雄·存疑"文案。
- 对照：复核 C.1/D.3 明确要求这 2 件标"绑定到本模式不可选英雄，存疑/可能残留"。
- 实测 `HERO_DATA.relics`（硬绑定名清单）里也查不到可落地展示：如 `kez:["翔影短刀","陆行太刀"]`、`kunkka:["统帅的弯刀"]`、`gyrocopter:["侧翼机枪"]`，而 `disruptor/earthshaker` 无法对应到任何 `HERO_DATA` 键 → 硬绑定信息虽已算出，却**未被英雄弹窗使用**。

**问题 H3-3【实测·高】所有纪念品 meta 仍显示"中立掉落"，与模型及本页口径矛盾**
- 位置：`app.js:971 var metaBits=['中立掉落'];`（`openHero` 内每件纪念品底部 meta 行）。
- 与模型冲突：复核 C.1/D.3 明确"中立被动掉落是字段但不是实际来源，真实来源=门奖/Crumpy/限时特惠/英雄纪念品池"；且本站 `index.html:198` 纪念品章节已改为"非购买、非中立怪掉落"。英雄弹窗仍写"中立掉落"→ **同页两套说法**。（此点与 `docs/审计-relics.md` P1-1 一致，本报告交叉确认。）

**问题 H3-4【实测+存疑·中】"相关纪念品"≠ 英雄真实商店纪念品池；两套数据口径未打通**
- 数据里另有**按英雄的纪念品池**：`site/data_item_pools.js` 的 `ITEM_POOLS`（每英雄 `souvenirs`=`m_Souvenirs` 恒 16 件、`flex`=`m_FlexSouvenirPool` 15-19 件），已在 `#items`「按英雄查看」的"专属纪念品"里渲染（`app.js:588-604`），但**英雄弹窗完全没用**。
- 实测：`ITEM_POOLS` 与弹窗推断集合**没有交集以外的一致性**——29 英雄里 `m_Souvenirs` 与推断集交集约 116 条，另有 **7 条"仅推断"**（不在该英雄池内）：`dazzle:shadow_wave`、`gyrocopter:side_gunner`、`kez:mark`、`kez:kazurai_katana`、`kunkka:admirals_cutlass`、`largo:froglings`、`techies:proximity_mine`。
- **存疑点**：`m_Souvenirs/m_Flex` 池的"按英雄"语义本身与 `RelicHero` 冲突——实测 6 件硬绑定件出现在**大量不相干英雄的池里**（如 `mark` 出现在 `arc_warden`/`windrunner` 的 `m_Souvenirs`，并进入 9 个英雄的 flex 池；`side_gunner` 进入 9+8 个英雄池；而 gyrocopter 自己的池反而不含 `side_gunner`）。这要么说明"池=可被提供的候选表、非专属"，要么抽取口径需运行时再验。
- 结论：**不要把"相关纪念品"当作"该英雄的纪念品池"**；也不宜把 `ITEM_POOLS` 池直接当"专属"（`#items` 的"专属纪念品"标题也偏强）。

**问题 H3-5【推断·低】描述推断存在误配风险**
- `detect_bind()` 以"描述中出现某英雄技能名"判定归属，共 **120 件**被赋 `bindHero`。虽对"2 字中文名单独出现"做了不采信（`:135-136`），但同名技能/通用词仍可能误配；这类结果必须保留【推断】标识，不得升格为事实（当前 UI 已有"推断"字样，方向正确，但需与硬绑定分开）。

---

### 2.4 审查点 4：展示 / 交互 / 信息结构优化

**字段与层级现状（实测）**
- 卡片（`renderHeroes` `app.js:106-122`）：头像/中英名/隐藏 chip（`:112`），无其它字段——作为索引入口足够。
- 弹窗（`openHero` `:916-995`）：portrait + 中英名（`:990-991`）→ 技能卡（徽章/先天/描述/lore/属性/可用强化）→ 相关纪念品（标签/强化技能/基础数值/升级信息/来源）。层级清楚。
- 隐藏英雄 Slark（C.10）：`renderHeroes` 末尾追加 `chip("斯拉克","Slark","slark",true)`（`:115`）+ 章节 callout（`index.html:141`），与复核 C.10"真实存在（待解锁/隐藏），网站描述正确"一致。

**问题 H4-1【实测·中】信息结构缺口：缺"该英雄商店候选 / 纪念品池 / 可获强化汇总"**
- 模型 §10/勘误把"英雄商店候选（`m_Items`/`m_Antiques`）""英雄纪念品池（`m_Souvenirs`/`m_FlexSouvenirPool`）"列为英雄维度可展示信息，数据已在 `ITEM_POOLS` 里齐全（每英雄 items/antiques/souvenirs/flex），但英雄弹窗**不呈现、也不互链**到 `#items` 的按英雄视图。
- 建议：在英雄弹窗加折叠块"该英雄商店候选（基础/古董件数 + 前几件图标，点击跳 `#items` 按英雄视图）"与"纪念品池（**标注候选/存疑**，非'专属'）"；"可获技能强化"给出汇总计数（当前分散在各技能下）。

**问题 H4-2【实测·中】英文残留 / 占位 / 口径不一（汇总）**
- `?` 占位：见 H1-1（42 技能）。
- 纪念品参数标签英文：`RELIC_DATA` 中 **87/178** 件的 `params` 至少有一个英文标签（如 `nishai_totem: aftershock range / body speed`、`admirals_cutlass: cleave starting width`、`tarnhelm` 类 `start radius`），这些会显示在英雄弹窗每个纪念品的"基础数值"区（`app.js:941-948`）。属英文残留。
- 技能参数英文：`windrunner_shackleshot_dc`（H1-3）。
- 强化卡名/标签英文：见 H2-3。
- "中立掉落"口径冲突：见 H3-3。

**问题 H4-3【实测·低】章节计数与实体数口径**
- `index.html:135` 写"29 名英雄，只改技能不改属性"，但网格实际是 29 名可选 + 1 个隐藏 Slark chip（共 30 个入口）。建议文案改为"29 名可选英雄（另含隐藏英雄 Slark）"，避免"29"与实际卡片数不符的困惑。

**问题 H4-4【实测·低】隐藏英雄无强化/无纪念品/无商店池，但无说明**
- `AUGMENT_DATA.skills` 只含 29 个可选英雄，**不含 slark**；`ITEM_POOLS` 也不含 slark。打开 Slark 弹窗：6 个技能有描述/数值（`HERO_DATA.slark`，含天生 `darkcarnival_slark_essence_shift`），但**无任何"可用强化"**、纪念品区显示"暂无专属纪念品"。
- 建议：Slark 弹窗顶部加提示"隐藏/不可选英雄；本数据未提供其强化与商店候选"，避免"该英雄暂无强化"被误读为数据缺失 bug。

**问题 H4-5【实测·低】可访问性 / 交互**
- 弹窗可点背景关闭（`app.js:999`）、ESC 关闭（`:1000`）、chip 可键盘 Enter/Space 打开（`:120`）——良好；但弹窗**无焦点陷阱/焦点归还**，长弹窗滚动时 header 不固定。属可选优化。

---

## 三、优化建议（按优先级，具体到字段/文案/组件）

### P0（必须修，消除误导/残句）
1. **修描述 `?` 占位**（对应 H1-1）：在 `build_hero_data.py` 生成描述前，把官方 datafeed 的 `base_ability_values[display]`（`params` 的 `k→v`）合并进传给 `render_html` 的 `vals`；仍缺的 token 不要写 `?`，改为"（数值缺失）"明确标注或直接省略该定性子句。重生成后复核 42 个受影响技能。
2. **拆分纪念品绑定三口径**（对应 H3-1/H3-2）：`openHero` 的纪念品区改为三组——①**英雄硬绑定（RelicHero）**：用 `r.tags.includes("英雄限定")` 判定，标题"游戏硬绑定"；②**据描述推断**：`bindHero` 且非硬绑定，标题"据技能描述推断（非字段）"；③（可选）**商店候选池（存疑）**：来自 `ITEM_POOLS`，标题注明"候选，非专属/待验证"。
3. **2 件硬绑定标注存疑**（对应 H3-2）：对 `hero` 为 `撼地者`/`干扰者`（即 RelicHero 指向不可选英雄）的纪念品，在硬绑定组显式标"绑定英雄不在本模式可选名单，存疑/可能残留"；不要静默隐藏。
4. **改写"中立掉落"**（对应 H3-3）：删除 `app.js:971` 的 `['中立掉落']`，改为与 `app.js:463`/`index.html:198` 一致的"门奖 / Crumpy / 限时特惠 / 英雄纪念品池"来源文案。

### P1（应修，准确性/一致性）
5. **多目标卡命名按目标拆分**（H2-1）：`build_augment_data.py:245-254` 生成卡名时按 `target` 分组拼名，或前端 `augCardHtml` 在 `options.effects` 过滤后据可见行重算卡名；多目标卡加"（作用于 N 个技能）"标注。
6. **修正 shredder 技能强化误分类**（H2-2）：在 `build_augment_data.py` 的技能目标匹配里，为 `shredder_twisted_chakram` 建立到 `shredder_chakram` 的别名映射，使其归入 Shredder 技能卡，而非丢进 `A.items`；同时清理 `counts.fallbackSkillTargets`。
7. **补齐英文标签**（H1-3/H2-3/H4-2）：建立字段中文映射兜底（覆盖 `stun_damage_amp_pct`、`min_target_distance`、`start radius`、`：n`/前导`%` 清洗）；纪念品参数英文标签优先取逐遗物本地化 token，无则从通用词表补中文。
8. **补"该英雄商店候选 / 纪念品池"入口**（H4-1）：英雄弹窗加折叠区并可跳 `#items` 按英雄视图；纪念品池标"候选（存疑）"，勿写"专属"。
9. **稀有度落到卡上**（H2-4）：为有 `AffixPool` 的卡显示池标签；对无池者按模型 §3 的四档稀有度（若可另行取得）补标，取不到则明确"稀有度未知"。

### P2（可选优化）
10. 去掉每行"（数值）/（百分比）"后缀（H2-5），改卡级表头/单位列。
11. 章节文案"29 名英雄"→"29 名可选（另含隐藏 Slark）"（H4-3）；Slark 弹窗加"隐藏/不可选，无强化与商店候选"提示（H4-4）。
12. 核对 `marci_grapple_throw_dc`、`windrunner_focusfire_cancel_dc` 两个 `changed=true` 却无 `params` 的技能是否漏抽（H1-2）。
13. 弹窗加焦点陷阱与焦点归还（H4-5）。

---

## 四、复核方法与可复算统计（供复现）

- **载入方式**：`node` 中先 `global.window={}`，`eval(fs.readFileSync("site/data_*.js","utf8"))`，再读 `window.HERO_DATA / AUGMENT_DATA / RELIC_DATA / ITEM_POOLS`（四个数据文件均为"注释1行 + 赋值1行"，故按 `key`/`id` 定位，不按行号）。
- **关键统计口径**：
  - `HERO_DATA`：30 英雄、201 技能；`changed` 86、`innate` 29、`params` 空 13、描述含 `?` 42（共 71 个 `?`，changed 4/unchanged 38）、lore 非空 159。
  - `AUGMENT_DATA.skills`：29 英雄、171 技能条目；`cards` 519（不同 key）、`augments` 764（平铺行）；卡出现 531 次（12 张多目标卡挂 2 个技能各一次）；"同一技能内重复 card key"=0；effects kind：flat 710 / pct 90；`pool=null` 493/531；含英文/噪声的卡名 18、效果 label 24。
  - `RELIC_DATA`：178 件；`tags` 含"英雄限定"6（=RelicHero）、`bindHero` 非空 120、`hero` 非空 125、无归属 53；`params` 含英文标签 87/178；`neutralDrop=true` 178/178。
  - `ITEM_POOLS`：29 英雄；每英雄 `souvenirs`=16、`flex`=15–19；不同 souvenirs 169、英雄独有 123；弹窗推断集与池的"仅推断"7 条（`dazzle:shadow_wave`、`gyrocopter:side_gunner`、`kez:mark`、`kez:kazurai_katana`、`kunkka:admirals_cutlass`、`largo:froglings`、`techies:proximity_mine`）。
- **代码对照要点**：`app.js:879/877`（徽章/先天）、`:880-909`（描述/属性/可用强化）、`:69-97`（强化卡工具）、`:921-987`（纪念品绑定与 meta）、`:588-612`（ITEM_POOLS 按英雄视图）；`build_hero_data.py:376-390/523-545`（描述与数值）、`build_augment_data.py:8-9/245-254/432-476/582-600`（成组/命名/回退）、`build_site_data.py:120-141/226-236/299-312`（推断绑定/英雄限定/输出）。

> 本报告为只读产出，未修改任何站点代码或数据、未提交；相关结论如未标【实测】，均为【推断】或【存疑】，可在运行时进一步验证。

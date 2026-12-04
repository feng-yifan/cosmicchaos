# 装备（#items）与强化（#augments）模块审计报告

> 审计日期：2026-12-04
> 审计人：audit-items（只读审计，未改代码 / data，不 commit）
> 审计对象：`site/index.html`（#items、#augments）、`site/app.js`（renderItems / openItem / openPoolItem / renderAugments / 按英雄查看）、`site/data_items.js`（95 件）、`site/data_item_pools.js`（29 英雄）、`site/data_augments.js`
> 参照基准：`docs/机制对抗复核.md`（A 物品三渠道、B 遗留判定、C.6 强化成组、D.1/D.2）、`docs/机制模型与数据字典.md`（含 §12 勘误）
> 方法：直接读取前端源码与据此生成的 `window.*` 数据，用脚本对三份数据文件做字段级统计；对照复核报告结论逐条核验。

## 0. 可信度分级（本报告遵循）

- **【实测】**：直接来自当前 `site/*.js` 数据字段统计、`site/*.html` / `site/app.js` 源码行，可复算。
- **【推断】**：由字段/数值形态推导，未在游戏运行时验证。
- **【存疑】**：证据不足或互相冲突，只能给出待验证方向。

---

## 0.1 结论摘要（先看这里）

| 审查点 | 判定 | 一句话 |
|---|---|---|
| ① 来源标签与 A.5 一致性 / 是否残留"仅 N 英雄""遗留/未使用" / 21 件未验证默认隐藏 | **基本达标，有细节缺口** | 三渠道文案、`未验证`默认隐藏均已正确；"遗留/未使用/残留"误导词已清除；但来源标签缺 A.5 第④类"机制掉落/事件"，"标准商店"口径不统一，卡片徽章"×N"仍有轻读风险。 |
| ② 标准 vs DC 同名分列 / 补收标准限时特惠物品的来源·图标·价格 | **同名分列达标；补收物品仅"名册骨架"** | 宽容之靴/静谧之鞋均已 DC/标准分列并加后缀；27 件标准限时特惠物品**图标齐全、来源正确，但价格全为 0（显示"—"）、属性/描述/配方全空**。 |
| ③ 强化"一卡多行 effect" / 权衡是否被拆散 / 卡名非官方是否标注 | **结构已达标；卡名未标注非官方** | 已按 affix `key` 聚合为卡（519 技能卡 / 227 纪念品卡），多字段"权衡"成组保留；但卡名是字段标签拼接（非官方词缀名），**未加"名称非官方"说明**。 |
| ④ 数值语义（百分比/固定）、合成多套备选、物品强化升级是否清楚 | **总体清楚，存在 2 处渲染缺陷** | 后缀"（数值）/（百分比）/（百分比降低）"清楚，合成多方案、物品强化 25/50/75/100% 均有展示；但 pct_reduce 负值渲染成"--8%"，分数型百分比未 ×100（如 0.05→"0.05%"）。 |
| ⑤ 展示优化 | 见 §4 | 技能强化无顶层检索、标准物品详情空、未验证/标准/池外信息层级可再优化。 |

### 已达标项（先记正向结论，避免误读为"整模块需重做"）
- **三渠道获取文案已改正**【实测】：`site/index.html:219` 已写明"①英雄商店候选池（仅代表该英雄可刷出）②全局限时特惠池（所有英雄）③配方合成（全英雄）"，与复核报告 A.2 / A.5 / D.1-1 一致。
- **无"遗留/未使用/仅 N 英雄可获得"误导**【实测】：`site/index.html` / `site/app.js` 的物品与强化部分已无这些词（仅"陷阱房"章节仍用"残留/存疑"，措辞已降级为存疑，属另一模块，见原文 `index.html:349-350`）。
- **21 件未验证默认隐藏**【实测】：`itemState.showUnverified=false`（`app.js:345`），列表过滤 `if(it.unverified && !itemState.showUnverified) return false`（`app.js:632`）；默认"全部可获得"视图不显示，勾选"显示未验证（21，存疑）"后才出现（`index.html:251`）。21 件名单与复核报告 B.3 **逐项一致**。
- **标准 vs DC 同名分列**【实测】：`item_dc_boots_of_bearing`「宽容之靴（DC改版）」与 `item_boots_of_bearing`「宽容之靴（标准）」分列；`item_dc_tranquil_boots` / `item_tranquil_boots` 同理（数据 zh 后缀加"（DC改版）/（标准）"，无同名 zh 冲突）。
- **强化"一条=一张卡、卡内多行"已落地**【实测】：`data_augments.js` 已改为 `cards[{key,name,pool,targets,effects[]}]`；技能 519 卡 / 764 字段行、纪念品 227 卡 / 336 字段行；多字段卡保留（技能 225 卡、纪念品 99 卡含 ≥2 效果行），多目标卡保留（技能 24 卡），与 C.6 / D.2 一致。
- **合成多套备选清楚**【实测】：`item_dc_trident` 4 方案、`item_dc_vambrace` 3 方案，`openItem` 以"方案 N"分行展示（`app.js:758-769`）。

---

## 1. 装备模块（#items）问题清单

> 数据基线【实测】：`ITEM_DATA` 95 件；来源计数 `英雄商店候选 40 / 可合成 46 / 限时特惠（全英雄） 27 / 标准商店 1`；`未验证 21`（全部 sources 为空）；分类 `古董 49 / 可合成 17 / 商店 1 / 标准物品 28`；DC 命名 41 件、标准命名 54 件；价格 `0` 共 28 件（全部为标准物品）；95 件图标全部存在（0 缺失）。

### IT-01｜标准限时特惠物品只是"名册骨架"，无属性/描述/配方，价格一律 0 显示"—" — 【中】
- **现场【实测】**：28 件「标准物品」**全部** `cost=0`、`stats=[]`、`desc=""`、`recipe=[]`（脚本核验为 100% 成立）。如 `item_blink`（闪烁匕首）、`item_force_staff`、`item_black_king_bar`、`item_boots_of_bearing`（标准）等。
- **表现**：这类物品点开弹窗后，"属性（被动）"=无、"描述"=无、"合成"=「标准商店直接获取（无自定义配方）」（`app.js:771`），而卡片价格 `(it.cost?("¥"+it.cost):"—")` 对 `cost=0` 落入 falsy 分支显示"—"（`app.js:517`）。用户无法区分"未收录"与"免费"。
- **根因【实测】**：`tools/build_item_data.py:337` 补收标准物品时写死 `"cost": 0`；标准物品数值仅存在于官方数据、未并入生成。
- **建议（字段/文案）**：
  1. 价格字段：`cost` 为 0 时不要与"真实 0"混淆——前端改为 `cost>0 ? "¥"+cost : "标准价未收录"`（或 `"官方价"`+`【官方】`标注）；建议在生成时按 `【官方】` Dota 物价补 `cost`。
  2. 详情区：为 28 件标准物品补 `stats`/`desc`（`【官方】` 数据源），或在弹窗顶部加一行固定说明「标准物品：数值与配方以官方数据库为准，本图鉴仅收获取渠道」。
  3. 若短期不补数值，至少在卡片加 `data-incomplete` 标记，避免"无属性"被当成"物品没效果"。

### IT-02｜26 件 DC 物品"升级"区与"获取·等级成长"自相矛盾 — 【中】
- **现场【实测】**：`itemAcquireSection` 的"等级成长"依据 `it.inRoster`（`app.js:724-727`：false 时显示"无等级成长"）；而 `openItem` 的"升级"区依据 `it.upgrade` 是否存在（`app.js:774-786`）。数据里有 **26 件** `upgrade` 文案存在但 `inRoster=false`，同一弹窗内即出现"获取：无等级成长"+"升级：物品强化 25/50/75/100%"。其中 **5 件为非未验证的真实物品**：`item_dc_devils_will`、`item_dc_ofrenda`、`item_necronomicon_4`、`item_dc_conjurers_catalyst`、`item_dc_grove_bow`。
- **根因【实测】**：`tools/build_item_data.py:306` 对**所有 DC 物品**无条件写死 `"upgrade": "可被「物品强化」放大…"`，未区分 `_in_roster`；标准物品分支（`:341`）则正确按 `_in_roster` 控制。
- **建议（字段/文案）**：把 `:306` 的 `upgrade` 改为 `("可被「物品强化」放大…" if _in_roster else "")`，与 `:341` 一致；前端"升级"区在 `it.upgrade` 为空且 `!it.inRoster` 时显示"无（未在 189 件物品强化名册内）"，消除同屏冲突。特别地 `item_dc_devils_will` 的"逐级"来自击杀充能（描述"每级+100伤害"），并非物品强化，应把这类"充能成长"与"物品强化"分栏表述。

### IT-03｜27 件真实英雄池物品未纳入图鉴，只能以"虚拟最小弹窗"展示 — 【中】
- **现场【实测】**：英雄池并集去重 **67 件**，其中 **27 件不在 `ITEM_DATA`**（`item_mjollnir` 雷神之锤、`item_butterfly` 蝴蝶、`item_satanic` 撒旦之邪力、`item_shivas_guard` 希瓦的守护、`item_bloodthorn` 血棘、`item_monkey_king_bar` 金箍棒、`item_bfury` 狂战斧、`item_greater_crit` 代达罗斯之殇、`item_manta` 幻影斧、`item_skadi` 斯嘉蒂之眼… 等成品/古董件）。
- **表现**：`heroPoolCard`（`app.js:521-538`）能用池内 `zh/icon` 出卡，但 `openPoolItem`（`app.js:540-555`）对图鉴未收录项构造 `virt`，详情写"图鉴未收录其详细数值"，无属性/配方/升级。
- **建议（数据/交互）**：优先把 27 件英雄池物品按【官方】数据补入 `ITEM_DATA`（至少含 `stats`/`activeInfo`/`recipe`/`cost`/`icon`）；短期则在"按英雄查看"卡片上打"详情待补"角标，并给 `openPoolItem` 增加"该物品为英雄商店候选，点击可在官方数据库核对数值"的引导。

### IT-04｜未验证物品 `item_dc_ogre_seal_totem` 分类仍为"商店"、带价 1250，与"未验证/存疑"矛盾 — 【低】
- **现场【实测】**：该件同时在 21 件未验证名单内（B.3），但 `category="商店"`、`cost=1250`。其余 20 件未验证物品 `category="古董"`。分类"商店"会让人误以为"可在商店购买"。
- **建议（字段）**：`category` 改为"未验证/疑似古董"或统一置空，`cost` 置 0（未验证不计价）；生成脚本对 `unverified` 项统一覆写分类与价格。

### IT-05｜卡片徽章"英雄商店候选 ×N"仍可能被读成"仅 N 个英雄能拿" — 【低】
- **现场【实测】**：`sourceBadges` 对"英雄商店候选"追加 `×N`（`app.js:502`）；弹窗"获取"区已有"仅代表该英雄可刷出，非全部可获得"（`app.js:692`），但**卡片徽章本身无此限定语**，缩略浏览时易回到旧误读（与复核报告 A.4 指出的"8 英雄"旧误读同源）。
- **建议（文案/交互）**：徽章改为"英雄商店候选 ×8（可刷英雄，非唯一来源）"或加 `title` 悬浮提示"该物品可由下列英雄商店刷出；全局限时特惠/配方对所有英雄开放"。

### IT-06｜来源标签体系与 A.5 有 2 处偏差 — 【低】
- **现状【实测】**：`SOURCE_CLASS`（`app.js:488-494`）含 `英雄商店候选 / 限时特惠（全英雄）/ 可合成 / 标准商店 / 未验证`。
- **偏差**：
  1. **缺 A.5 第④类"机制掉落/事件"**（药水、镶嵌工具、卷轴、技能书、拾取物）。这些是复核报告 B.2(c) 真实物品，当前图鉴完全未收（`data_items.js` 无 potion/socket/scroll/tome 项）。若本图鉴定位"仅装备"，应在文案注明"机制道具/技能书不在本图鉴"；若要收全，需补 A.5 第④类标签。
  2. **"标准商店"非 A.5 类别，且仅 1 件**（`item_tranquil_boots`）。26 件其它标准物品走"限时特惠"、`item_boots_of_bearing`（标准）未标"标准商店/可合成"，同类标准物品来源口径不一致（见 IT-07）。
- **建议**：统一来源枚举为 A.5 五类 + `标准商店` 作为"渠道 0（标准 Dota 商店）"显式定义，并让 `index.html:243-248` 筛选条补一个"标准商店/标准物品"按钮；补机制道具分类或加说明。

### IT-07｜两件"标准鞋"来源标注不对称（boots_of_bearing 未标"可合成/标准商店"） — 【低·存疑】
- **现场【实测】**：`item_tranquil_boots`（标准）来源 = `标准商店`；`item_boots_of_bearing`（标准）来源仅 `限时特惠（全英雄）`，且两者 `recipe=[]`（未标"可合成"）。复核报告 A.4 指出标准 `item_boots_of_bearing` 有标准配方。
- **判定**：标准物品的"配方合成"是否属 DC 的 48 个自定义配方体系，数据层未纳入（标准配方为 base-game），故 "未标可合成"可能是有意，【存疑】。但两件同类标准鞋一个标"标准商店"、一个只标"限时特惠"的不对称需解释。
- **建议**：统一标准物品来源生成规则（凡在 `levels_override` 且有限时特惠则二者皆标；标准商店渠道单独标），并在标准物品弹窗注明"标准配方未纳入 DC 自定义配方表"。

---

## 2. 强化模块（#augments）问题清单

> 数据基线【实测】：`AUGMENT_DATA` 顶层 `skills / items / souvenirs / eventNpcs / counts`；`counts.skillCards=519、souvenirCards=227、itemCards=18、eventNpcCount=20、skillAugments=764、souvenirAugments=336`；`labelSource = loc 746 / generic 183 / hero_param 159 / humanize 9 / relic_param 12`；卡片 `pool` 分布 `null 722 / Shard 20 / Scepter 18 / Item 5 / Eldritch 11`；效果 `kind` 分布 `flat 915 / pct 219 / pct_reduce 11`。

### AUG-01｜11 张"邪异·装备强化"卡 `effects` 为空，只有一句通用描述 — 【中】
- **现场【实测】**：`A.items` 18 卡中 **11 卡 `effects=[]`**（`item_dark_carnival_affix_eldritch_move_speed / attack_damage / spell_amplification / attack_speed / max_health / max_mana / item_gold_cost / strength / agility / intellect / all_stats`），仅 `desc="使用：镶嵌一个邪异的强化。装备了镶嵌的物品后会削弱自己。"`。前端 `augCardHtml` 对空 `effects` 只渲染 名称+pool+desc（`app.js:85-97`），**看不到任何数值或正负面**。
- **根因【实测】**：`tools/build_augment_data.py:53` 注释"邪异强化无 AbilityValues，只有 EldritchModifier"，即数据源本身无 1–4 级数值。
- **建议（文案/字段）**：卡内加占位行"数值：数据未提供（全局属性类邪异词缀）"；或在 11 卡上方汇总说明"邪异装备强化只标注作用属性，具体负面数值由 `EldritchModifier` 决定，解包数据未含 1–4 级数值"。避免"空洞卡片"观感；如能从 `EldritchModifier` 提取正负项则补 `effects`。

### AUG-02｜稀有度口径与卡片实际标签不一致：图例讲"四档稀有度"，卡片只带 `Shard/Scepter/Item/Eldritch` 英文池标签，且 722/776 卡无标签 — 【中】
- **现场【实测】**：`index.html:268-273` 稀有度图例为「普通/稀有/传奇/邪异（Common/Rare/Legendary/Eldritch）」；但每张强化卡只有 `pool` 字段，取值仅 `Shard / Scepter / Item / Eldritch`（原始英文），且 **93%（722/776）为 null**；`AUGMENT_DATA` 内**无 per-card rarity 字段**。`pool` 头渲染 `<span class="aug-pool">Shard</span>`（`app.js:88' / 443`）为英文原文。
- **判定【实测+推断】**：`AffixPool`（C.6.2 / 数据字典 §3）是"池"，与"稀有度（普通/稀有/传奇/邪异）"是两套概念；图例的"普通/稀有/传奇"在卡片数据里根本不存在。
- **建议（字段/文案）**：
  1. 明确区分并在 UI 分开标注："池（Shard/Scepter/Item/Eldritch）"与"稀有度（普通/稀有/传奇/邪异·按抽取概率分档）"两套概念；
  2. 把英文池标签本地化：`Shard→碎片 / Scepter→神杖 / Item→物品 / Eldritch→邪异`（或 `ITEM/Shard` 池中文名），前端 `augCardHtml` 用中文映射而非直出 `card.pool`；
  3. 若无 per-card rarity 数据，图例注明"稀有度为抽取概率分档，卡片按池与来源展示"。

### AUG-03｜`pct_reduce` 负值渲染成双负号"--8%""--10%"（显示缺陷） — 【中】
- **现场【实测】**：`augVal`（`app.js:72`）对 `pct_reduce` 恒为 `return "-"+v+"%"`；当 `v` 本身为负数即得 `"--10%"`。实际触发 2 张卡 4 个值：`伤害·每次弹跳伤害损失` 的 `damage_reduction_percent=[0,0,-8,-10]`、`攻击间隔` 的 `attack_rate=[0,0,-10,-20]`。
- **建议（代码逻辑/文案）**：`pct_reduce` 分支改为 `v>0 ? "-"+v+"%" : String(v)+"%"`（或取绝对值后统一加"降低"字样），并将后缀从"（百分比降低）"改为"（百分比/降低）"以兼容正负。

### AUG-04｜分数型百分比未 ×100：0.05→"0.05%"、0.4→"0.4%"（24 处） — 【中·推断】
- **现场【实测】**：`kind=pct` 中有 **24 个值 ∈ (0,1)**，如 `bonus_mana_as_mana_regen=[0.05,0.1,0.15,0.2]`、`fiery_soul_move_speed_bonus=[0.5,0.75,1,1.25]`、`spell_amp_per_round=[0.4,0.6,0.8,1]`、`bonus_damage_for_range=[0.25,0.5,0.75,1]`；`augVal` 直接 `v+"%"` 输出 "0.05%"。
- **判定【推断】**：Dota KV 常以小数存比例（0.05=5%），若如此则当前显示少乘 100，量级错误。未在运行/官方对照验证，故标推断。
- **建议（生成/前端）**：在 `build_augment_data.py` 的 `classify_kind`/数值生成侧对这类字段归一化（`round(v*100,2)` 存入并保留 `raw`），或前端对 `pct` 且 `|v|<1` 的字段按 ×100 显示并加脚注"原始值 0.05 表示 5%"。需先与解包源核对该字段真实单位再落地。

### AUG-05｜卡名为字段标签拼接，非游戏官方词缀名，未标注 — 【中】
- **现场【实测】**：`summarize_name`（`tools/build_augment_data.py:245-254`）= `" + ".join(标签)`；故卡名如"冷却 + 魔法消耗""每个小兵提供伤害 + 每个英雄提供伤害""%生命临界值 + %状态抗性加成"，为字段摘录拼接，不是游戏内 affix 官方名。445 个不同卡名中此形态占绝大多数。
- **建议（文案）**：在强化图鉴/英雄技能强化/纪念品升级区统一加一行说明：「卡名为字段效果摘要拼接，非游戏官方词缀名」；如能从本地化解出 affix 显示名（`dota_tooltip_ability_item_dark_carnival_affix_*`），优先用官方名、拼接名作副标题。

### AUG-06｜部分卡名/字段标签未本地化（英文原文直出） — 【中】
- **现场【实测】**：`labelSource` 中 `generic 183 + humanize 9 = 192` 条标签非本地化；卡名中 4 个为纯小写拉丁原文：`scepter mark pct`、`max charges`、`support ability hoodwink acorn shot`、`shredder_twisted_chakram`；另有混合英文标签如 `radius + 范围 + ricochet radius end`、`max target distance`、`affix bonus pct`。
- **表现**：`装备强化（通用）` 中 `support ability hoodwink acorn shot` 卡名为英文 slug、字段 `affix bonus pct` 未译；`shredder_twisted_chakram` 卡名是技能 id 原文（应为"伐木机·锯齿飞轮"之类）。
- **建议（生成/文案）**：扩充 `GENERIC_FIELD_LABELS` 覆盖兜底字段；对 `humanize` 兜底（`_`→空格小写）结果做二次中译或至少保留英文时加括号中文；`block_fallback_name` 对 `item_dark_carnival_affix_support_ability_*` 生成"支援强化：<技能中文名>"而非英文 slug。

### AUG-07｜技能强化（519 卡）无顶层图鉴/检索，只藏在英雄详情 — 【低】
- **现场【实测】**：`renderAugments`（`app.js:156-179`）只渲染 `A.items`（装备强化）与 `A.eventNpcs`（事件 NPC 强化）；技能强化仅在"英雄"详情弹窗（`app.js:890-909`）与"配装助手"（`app.js:1078-1104`）逐技能出现。`index.html:307` 已用一句说明"已并入英雄详情"，但用户在"强化"章节**无法按字段/技能搜索 519 张技能强化卡**。
- **建议（交互）**：在 `#augments` 增加"技能强化索引"折叠区或按目标技能/字段关键词搜索；至少给出"共 519 张技能强化卡，见各英雄详情"的总览计数，避免用户以为强化模块只有 18+20 张。

### AUG-08｜`data_augments.js` 同时保留扁平 `augments`（兼容旧读取），体积与维护风险 — 【低】
- **现场【实测】**：文件头注释"一条强化=一张卡(cards)，并保留展平的 augments 兼容旧读取"；前端多处 `cards` 优先、`augments` 兜底（`app.js:453 / 896 / 1094`）。`data_augments.js` 达 440 KB。
- **建议**：确认旧读取已无依赖后删除扁平 `augments`（或构建时开关控制），减小体积并避免"卡/平铺"两套口径再次漂移。

### AUG-09｜少量 souvenir 强化目标未匹配到纪念品/技能 — 【低·存疑】
- **现场【实测】**：`counts.unmatchedSouvenirTargets=["arc_warden_tempest_double_dc","shredder_twisted_chakram"]`、`counts.fallbackSkillTargets=["shredder_twisted_chakram"]`；`shredder_twisted_chakram` 相关卡出现在 `A.items`（`item_dark_carnival_affix_shredder_twisted_chakram_range`）。
- **判定【存疑】**：`shredder`（伐木机）不在 29 名可选英雄时的映射；这些强化被归入"装备强化"而非对应技能，展示位置可能不准。
- **建议**：核对 `shredder_twisted_chakram` 归属（是否应进某英雄技能或标"未归属技能"），并在数据生成处记录未匹配清单供人工复核。

---

## 3. 与复核报告 A.5 / C.6 / D.1 / D.2 逐条对照

| 复核结论 | 网站现状【实测】 | 判定 |
|---|---|---|
| A.5 ①英雄直接提供 → 标"该英雄商店可刷出" | "英雄商店候选 ×N" + 弹窗"仅代表该英雄可刷出" | ✅ 基本一致（徽章措辞见 IT-05） |
| A.5 ②全局限时特惠 → 标"所有英雄·限时特惠" | "限时特惠（全英雄）"共 27 件 | ✅ 一致（27 件名单与 A.2 同量） |
| A.5 ③可合成 → 标"可合成" | "可合成"46 条；trident 4/护腕 3 多方案 | ✅ 一致 |
| A.5 ④机制掉落/事件 | **无该来源、无对应物品** | ⚠ 缺失（IT-06） |
| D.1-1 改写顶部错误文案 | `index.html:219` 已改为三渠道 | ✅ 已改 |
| D.1-2 删除"池外=遗留/未使用"徽章 | 已删，改 `SOURCE_CLASS`+`未验证` | ✅ 已改 |
| D.1-3 补收标准物品 | 补 28 件标准物品，但仅"名册骨架" | ⚠ 部分（IT-01） |
| D.1-4 同名分列 | 宽容之靴/静谧之鞋已分列加后缀 | ✅ 已改 |
| D.1-5 "获取"区分条 | `itemAcquireSection` 分①英雄池/②限时特惠/③可合成/标准商店 | ✅ 基本一致（IT-06） |
| D.1-6 纠正被误标"遗留"的可合成件 | `item_dc_tranquil_boots` 等已为"可合成"、"遗留/未使用"词已清除 | ✅ 已改 |
| C.6 / D.2 一强化=一张卡、卡内多行、池为卡级 | 已按 `key` 聚合 519/227 卡，多字段/多目标保留 | ✅ 已改（AUG-02/05/06 为细节） |
| C.6.4 具体反例 legion_commander_overwhelming_odds_dc | 现为单卡 `name="冷却 + 魔法消耗"`，`effects` 两行 | ✅ 已修 |

---

## 4. 展示优化建议（交互 / 文案 / 字段）

**装备模块**
1. **价格空值语义**：`cost=0` 显示"标准价未收录/官方价"而非"—"（IT-01）。
2. **标准物品详情**：补 `stats/desc/recipe` 或加统一"以官方为准"说明（IT-01）。
3. **筛选条补齐**：`index.html:243-248` 增"标准物品/标准商店"筛选；把"未验证"从仅 checkbox 扩展为可筛选视图（IT-06）。
4. **按英雄查看**：对 27 件图鉴未收录物品打"详情待补"角标；`heroPoolCard` 增加 `title`说明"该英雄商店可刷出（非唯一来源）"（IT-03/IT-05）。
5. **来源徽章**：统一中文短标签 + 悬浮解释；`标准商店` 用与其它徽章一致的视觉（当前 `SOURCE_CLASS` 有 `std` 但筛选条缺）（IT-05/06）。
6. **未验证条目**：`item_dc_ogre_seal_totem` 分类/价格修正；未验证卡片统一"分类：疑似古董（存疑）"（IT-04）。
7. **升级区**：把"物品强化 25/50/75/100%"与"充能成长（如魔鬼意志击杀升级）"拆成两个子块（IT-02）。

**强化模块**
8. **卡名非官方说明**：三处（`#augments` 装备强化区、英雄详情技能强化、纪念品升级）统一加"卡名为字段摘录，非官方词缀名"（AUG-05）。
9. **池标签本地化**：`Shard/Scepter/Item/Eldritch` → 中文，并把"稀有度"与"池"分两栏显示（AUG-02）。
10. **数值语义**：修 `pct_reduce` 负值双负号；分数型百分比 ×100 或加原始值脚注（AUG-03/04）。
11. **邪异卡占位**：11 张空 `effects` 卡补"数值未提供"占位行/汇总说明（AUG-01）。
12. **技能强化索引**：`#augments` 增"技能强化总览/搜索"或计数总览（AUG-07）。
13. **标签本地化**：修 `support ability hoodwink acorn shot`、`shredder_twisted_chakram`、`affix bonus pct`、`max target distance` 等英文直出（AUG-06）。
14. **数据瘦身**：确认无旧依赖后移除扁平 `augments`（AUG-08）。

---

## 5. 存疑 / 需进一步确认（不写入"事实"，供后续验证）

- **【存疑】AUG-04 分数型百分比单位**：需核 `bonus_mana_as_mana_regen`、`fiery_soul_move_speed_bonus` 等字段在解包 KV 中的真实单位（0.05 是否表示 5%），确认后再决定前端 ×100 还是保持。
- **【存疑】AUG-02 稀有度来源**：per-card rarity 是否存在于 `item_rarity.vdata` 且可按 affix key 映射；若不可映射，则图例应与卡片彻底解耦。
- **【存疑】IT-07 标准物品是否属"可合成"**：DC 的 48 个自定义配方是否覆盖标准配方，需核 `npc_items_custom.txt` 的 `ItemResult` 是否含 `item_boots_of_bearing` 等标准产物。
- **【存疑】AUG-09 `shredder_twisted_chakram` 归属**：该技能是否应归属某可选英雄，影响强化卡落位。
- **【存疑】IT-06 机制道具是否需要纳入"装备图鉴"**：取决于产品定位（装备图鉴 vs 全物品图鉴），如纳入需补 A.5 第④类。

---

## 附录：证据与复现

- **前端源码（行号）**：`site/index.html:217-219`（三渠道文案）、`:243-251`（筛选与未验证开关）、`:265-273`（强化稀有度图例）、`:306-311`（强化图鉴容器）；`site/app.js:69-73`（数值语义后缀/取值）、`:85-97`（augCardHtml）、`:156-179`（renderAugments 仅 items+eventNpcs）、`:345`（itemState 默认 showUnverified:false）、`:488-505`（来源徽章）、`:507-519`（itemCard 价格渲染）、`:521-555`（heroPoolCard/openPoolItem 虚拟弹窗）、`:588-648`（按英雄查看/全部图鉴）、`:682-730`（获取区，`:724-727` 等级成长用 inRoster）、`:731-793`（openItem，`:774-786` 升级用 it.upgrade）、`:440-462`（纪念品强化卡与数值说明）、`:890-909`/`:1078-1115`（技能强化逐技能渲染）。
- **数据生成脚本（行号）**：`tools/build_item_data.py:306`（upgrade 硬编码，IT-02 根因）、`:311-343`（补收标准物品，`:337` cost:0，IT-01 根因）、`:217-231`（限时特惠池）；`tools/build_augment_data.py:53`（邪异无 AbilityValues，AUG-01 根因）、`:234-242`（classify_kind，AUG-04 相关）、`:245-254`（summarize_name 卡名拼接，AUG-05 根因）、`:360-398`（标签本地化与 humanize 兜底，AUG-06 相关）、`:403-409`（infer_pool）。
- **数据统计（脚本可复算）**：
  - `ITEM_DATA` 95 件；来源 `英雄商店候选40 / 可合成46 / 限时特惠27 / 标准商店1`；`unverified=21`（sources 全空，名单与复核报告 B.3 逐项相同）；`cost=0` 28 件全为标准物品；`stats/desc/recipe 空` 28 件全为标准物品；图标缺失 0。
  - 英雄池 29 英雄、并集去重 67 件、其中 27 件不在图鉴。
  - `AUGMENT_DATA.counts = {rawBlocks{affixes:535,souvenir:228,eventNpc:20}, skillCards:519, souvenirCards:227, itemCards:18, eventNpcCount:20, skillAugments:764, souvenirAugments:336, labelSource{loc:746,generic:183,hero_param:159,humanize:9,relic_param:12}}`。
  - 卡片 pool：`null 722 / Shard 20 / Scepter 18 / Item 5 / Eldritch 11`；效果 kind：`flat 915 / pct 219 / pct_reduce 11`。
  - `A.items` 18 卡中 11 卡 `effects=[]`（邪异装备强化）；卡名 445 个不同，其中 4 个纯小写拉丁原文。
  - `pct_reduce` 负值 4 个（`damage_reduction_percent`、`attack_rate`）；`pct` 分数型（0<|v|<1）24 个。
- **复现方式**：以 `vm` 加载 `site/data_items.js` / `site/data_item_pools.js` / `site/data_augments.js`（读 `window.ITEM_DATA` / `ITEM_POOLS` / `AUGMENT_DATA`）后按上述字段聚合统计即可复算；本报告只读产出，未修改任何代码或数据、未提交。

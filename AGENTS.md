# cosmicchaos 维护手册（AGENTS.md）

> 适用：本仓库的日常维护与 Dota 2 版本同步。手册描述仓库的最终状态；如与代码/数据冲突，以实际代码/数据为准，并修正本手册。

## 1. 项目定位与数据来源

- 项目：Dota 2 活动模式「迷乱奇境 / Midway of Madness」的资料站与解包资料仓库。
- 线上地址：<https://feng-yifan.github.io/cosmicchaos/>（GitHub Pages 静态站，无后端）。
- 仓库：<https://github.com/feng-yifan/cosmicchaos>。
- 数据来源：本机 Dota 2 客户端（Steam AppID 730）。
  - 插件散装目录：`/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota_addons/dark_carnival/`
  - 主 pak：`/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk`
  - 官方 datafeed 快照：`raw/datafeed/`
- 边界：**只整理数据与文本**（数值配置、本地化字符串、Lua 脚本等）；**不做反编译逻辑代码**——模式主流程在 `libserver.so` / `libclient.so`，不在本仓库。
- 数据可信度分级（详见 `docs/机制模型与数据字典.md` §0；`docs/机制对抗复核.md` §0 另有「存疑」）：
  - 【实测】：直接来自 `raw/npc/*`（KV）或本地化字符串。
  - 【官方】：来自 Dota 2 官方数据接口（如标准物品名、基础技能标准数值）。
  - 【推断】：由描述文本/关键词规则推导（如「某纪念品作用于哪个英雄技能」），**不得冒充游戏自带属性**。
  - 【存疑】：证据不足或互相冲突，不能下确定结论。

## 2. 目录与文件职责

| 路径 | 职责 |
|---|---|
| `README.md` | 人类入口：项目简介、目录结构、复现解包简法。其「关键数字速览」可能滞后，数字以生成物与 `docs/游戏版本与同步记录.md` 为准。 |
| `analysis/` | 8 篇机制分析（`00-来源与解包方法.md` → `07-成长经济与难度.md`）。 |
| `docs/` | 机制与运维文档：`游戏版本与同步记录.md`（**当前版本块**、md5 指纹表、同步历史）、`缓存与部署.md`（缓存失效与 `stamp_cache.py`）、`机制模型与数据字典.md`、`机制对抗复核.md`、`难度解锁分析.md`、`审计-*.md`。 |
| `raw/` | 解包原文（唯一数据源）：`raw/npc/` 插件 KV（`npc_items_relics.txt`、`npc_items_affixes.txt`、`npc_items_souvenir_affixes.txt`、`npc_items_custom.txt`、`npc_abilities_custom.txt`、`npc_abilities_override.txt`、`npc_units_custom.txt`、`npc_heroes_custom.txt`、`herolist.txt` 等）、`raw/localization/`（`dark_carnival_game_mode_*.txt/.vdata`、`addon_*.txt`、`abilities_*.txt`）、`raw/datafeed/`（官方 datafeed）、`raw/derived/`（派生清单）、`raw/vscripts/`（Lua）、`raw/version/changelog.json`。 |
| `site/` | GitHub Pages 站点源：`index.html`、`app.js`、`style.css`、`data*.js`、`build_version.txt`、`asset_hashes.js`、`assets/`、`README.md`。 |
| `tools/` | `build_*.py` 共 7 个构建脚本、`stamp_cache.py`、`extract_vpk.py`、`extract_images.py`、`extract_hero_assets.py`、`self_zh.py`（自译兜底词典）、`deploy.sh`。 |
| `.github/workflows/deploy-pages.yml` | push `main`（或 `workflow_dispatch`）触发：checkout → configure-pages → upload-pages-artifact（`path: site`）→ deploy-pages。 |
| `AGENTS.md` | 本手册。 |

**生成物（勿手改）**：`site/data.js`、`site/data_augments.js`、`site/data_heroes.js`、`site/data_items.js`、`site/data_item_pools.js`、`site/data_enemies.js`、`site/data_tarot.js`、`site/data_changelog.js`、`site/assets/_ability_manifest.tsv`、`site/assets/_item_icon_manifest.tsv` 由 `tools/build_*.py` 生成（文件头有「自动生成/请勿手改」）；`site/asset_hashes.js`、`site/build_version.txt` 与 `site/index.html` 的 cache-bust 块和 `?v=` 由 `tools/stamp_cache.py` 生成/重写。`site/app.js`、`site/style.css`、`site/index.html` 正文、`site/data_hero_order.js` 为手工维护。

## 3. 数据流与重建

```
raw/（解包原文）
  └─ tools/build_*.py → site/data_*.js
  └─ python3 tools/stamp_cache.py → site/asset_hashes.js、site/build_version.txt、site/index.html 的 ?v=
  └─ push main → .github/workflows/deploy-pages.yml → GitHub Pages
```

| 脚本 | 产出 |
|---|---|
| `tools/build_site_data.py` | `site/data.js`（`window.RELIC_DATA`，纪念品） |
| `tools/build_augment_data.py` | `site/data_augments.js`（`window.AUGMENT_DATA`，强化） |
| `tools/build_hero_data.py` | `site/data_heroes.js`（`window.HERO_DATA`）、`site/assets/_ability_manifest.tsv` |
| `tools/build_item_data.py` | `site/data_items.js`（`window.ITEM_DATA`）、`site/data_item_pools.js`（`window.ITEM_POOLS`）、`site/assets/_item_icon_manifest.tsv` |
| `tools/build_enemy_data.py` | `site/data_enemies.js`（`window.ENEMY_DATA`） |
| `tools/build_tarot_data.py` | `site/data_tarot.js`（`window.TAROT_DATA`） |
| `tools/build_changelog.py` | `site/data_changelog.js`（`window.CHANGELOG`，来源 `raw/version/changelog.json`） |
| `tools/stamp_cache.py` | `site/asset_hashes.js`、`site/build_version.txt`，并重写 `site/index.html` 的 cache-bust 块与 `?v=` |
| `tools/extract_vpk.py` | 从主 pak 抽本地化字符串到 `raw/localization/`（需 vpk） |
| `tools/extract_images.py`、`tools/extract_hero_assets.py` | 解码图标 PNG 到 `site/assets/`（需 vpk + VRF） |

**重建顺序（在仓库根执行）**：先跑 7 个 build 脚本，最后跑 `stamp_cache.py`：

```bash
python3 tools/build_site_data.py
python3 tools/build_augment_data.py
python3 tools/build_hero_data.py
python3 tools/build_item_data.py
python3 tools/build_enemy_data.py
python3 tools/build_tarot_data.py
python3 tools/build_changelog.py
python3 tools/stamp_cache.py
```

- `stamp_cache.py` **每次部署前必做**（构建/改 `site/app.js` 或 `site/index.html` 之后也要重跑），幂等，可重复执行；详见 `docs/缓存与部署.md`。
- 数据有误要改 `raw/` 的源再重建，不要手改生成物；`site/data_heroes.js` / `site/data.js` 会被其他 build 脚本当输入读取，重跑时不要删掉现有生成物。
- `build_hero_data.py` 需要 `vpk`，`build_enemy_data.py` 的 VRF 图标提取可选；见「5. 易踩的坑」。

## 4. Dota 2 更新同步流程

1. **读本机版本信息**
   - `.../game/dota/steam.inf`：`ClientVersion` / `ServerVersion`、`SourceRevision`、`VersionDate`、`VersionTime`。实际路径：`/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/steam.inf`。
   - `/home/viktor/.local/share/Steam/steamapps/appmanifest_570.acf` 的 `buildid`。
   - `/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk` 的 mtime（`stat -c '%y'`）。
2. **从 GameTracking 定位变更提交**
   - `gh api repos/SteamDatabase/GameTracking-Dota2/commits --jq '.[] | [.sha[0:10], .commit.message] | @tsv'`；提交标题形如 `7041 | 10 files | ...`，含版本号与文件清单。
   - `gh api repos/SteamDatabase/GameTracking-Dota2/commits/<sha> --jq '.files[] | [.filename, .status, .additions, .deletions] | @tsv'` 列出逐文件。
   - 没有独立提交的版本可能是累积提交（例如 7035→7041 含 7037、7038、7041）。
3. **同步 raw（以本机客户端为准，对照 GameTracking）**
   - 散装目录直接复制：`game/dota_addons/dark_carnival/scripts/npc/` 的 `npc_abilities_custom.txt`、`npc_abilities_override.txt`、`npc_items_affixes.txt`、`npc_items_custom.txt`、`npc_items_relics.txt`、`npc_items_souvenir_affixes.txt`、`npc_units_custom.txt` → `raw/npc/` 同名；`resource/addon_english.txt` → `raw/localization/addon_english.txt`；`resource/addon_schinese.txt` → `raw/localization/addon_schinese.txt`。
   - pak 内文件（raw 已存）：`resource/localization/dark_carnival_game_mode_english.txt`、`_schinese.txt` 与 `scripts/dark_carnival_game_mode*.vdata` → `raw/localization/`。用 `tools/extract_vpk.py`（需 vpk），或取 GameTracking 快照：
     `gh api repos/SteamDatabase/GameTracking-Dota2/contents/<path>?ref=<sha> --jq .content | tr -d '\n' | base64 -d`
     （注意 `<path>` 要带 `game/dota/pak01_dir/...` 前缀，`ref` 用对应 commit 的 sha，确认是目标版本状态。）
   - 先与 raw 现有内容 `diff`，确认只有预期变化；没变的文件不要动。保留原文件的行尾/编码（raw 多为 CRLF；不要统一转 LF）。
   - `addon_schinese` 复制后去掉行尾 TAB（只处理差异行）再写入；`addon_english` 同理按上次惯例。
4. **更新文档与 changelog**
   - `docs/游戏版本与同步记录.md`：改顶部「## 当前版本（截至 YYYY-MM-DD HH:MM）」块的 ClientVersion/ServerVersion、buildid、SourceRevision、VersionDate、pak01_dir.vpk mtime；「## 源文件指纹（md5 前8）」表按同步后 raw 用 `md5sum` 现算前 8 更新；「## 同步历史」末尾追加 `### YYYY-MM-DD（第 N 次同步，旧→新 / build <buildid>，pak HH:MM）`，逐文件写清精确数值变化并用本地化正式中文名。
   - `raw/version/changelog.json` 顶部插入新记录：`version`、`build`、`time`（`YYYY-MM-DD HH:MM`）、`label`、`changes`（玩家视角中文数组）。原条目不动，按时间倒序。
5. **重建并打缓存戳**：按第 3 节的 8 条命令（7 个 build + `python3 tools/stamp_cache.py`）。
6. **自检**：核对各脚本输出计数与上次一致（`build_site_data.py` 的 relics、`build_hero_data.py` 的英雄/技能项、`build_item_data.py` 的图鉴总数/英雄池、`build_enemy_data.py` 的输出单位、限时特惠条数等）；`git diff --stat origin/main...HEAD` 只含预期文件；`node --check` 校验 site JS、`python3 -m json.tool raw/version/changelog.json`、`git diff --check`、`git status --porcelain` 干净。
7. **提交**：本地签名提交，提交信息惯例 `同步 Dota2 <ClientVersion> 数据`（例：`同步 Dota2 7041 数据`），如 `git add -A && git commit -S -m "同步 Dota2 7041 数据"`。可先做多个工作性提交；不要 AI 署名/尾注。
8. **推送与线上确认**（先过门禁）：获明确确认后 `git push origin HEAD:main`（ff 直推）或按确认的分支+PR；`gh run list -R feng-yifan/cosmicchaos --limit 3` 看 `Deploy to GitHub Pages` run 完成（`gh run watch <id> -R feng-yifan/cosmicchaos`）；`curl -s https://feng-yifan.github.io/cosmicchaos/build_version.txt` 应等于 `cat site/build_version.txt`。成功后主检出 `git pull --ff-only`，移除工作树、删分支。

## 5. 易踩的坑

- **硬编码不在 build 脚本里**：`site/app.js` 与 `site/index.html` 有少量手工硬编码数据（如 `site/app.js` 的 `LIMITED_TOOLS` 各工具 `cost`、`LIMITED_DISCOUNT`、`BOSSES` 的 hp，`site/index.html` 的限时特惠文案），不随 build 脚本生成，每次同步要人工对照 raw 检查。2026-12-18 的 7041 同步就曾漏掉 `site/app.js` 中 `item_dark_carnival_socket_tool_cleanse` 的 `cost`（1000→625），导致限时特惠显示 ¥800 而不是 ¥500（`site/index.html` 同处文案也一并修正）。
- **`build_hero_data.py` / `build_enemy_data.py` 需要 Python 的 `vpk` 包**：系统 `python3` 没有会 `SystemExit("需要 vpk 库，请用 /tmp/dc-work/venv/bin/python 运行")`。可临时建 venv：`python3 -m venv /tmp/<dir>/venv && /tmp/<dir>/venv/bin/pip install vpk`，用其 python 跑；venv 不入仓库、不提交。`build_enemy_data.py` 的 VRF 图标提取可选（默认 `VRF=/tmp/vrf/Source2Viewer-CLI`；缺失时打印「未找到 VRF…跳过技能图标提取」，不算失败）；`extract_images.py` / `extract_hero_assets.py` 也需要 vpk + VRF。
- **`addon_schinese` 行尾 TAB**：客户端文件与 raw 常有行尾 TAB 差异；写入 raw 前要对差异行 `rstrip('\t')` 去掉再写（只动差异行，别把整文件所有行都 rstrip，否则会产生大量假 diff）。
- **`dark_carnival_game_mode_english.txt` 是合并体**：raw 该文件除 pak 原文（前段）外还含历史合并进来的 addon 本地化 token 块（第二段 `Language English`）；不要拿 GameTracking 的同名全量文件直接覆盖 raw（会丢掉后段），应按 diff 只改对应部分。
- **只改该改的文件**：先 `diff` 再复制；没变的不动（如 `npc_items_levels_override.txt` 多数字未变）；保留 raw 既有 CRLF/BOM；整份 `md5sum` 现算后再填表。
- **别写易过期数字**：本手册不写「当前版本」和固定计数——以 `docs/游戏版本与同步记录.md` 顶部和构建输出为准。日期一律绝对日期（`YYYY-MM-DD`），不要写「昨天/上次」；文档只写最终状态，变更过程只在同步历史的记录里。

## 6. 常用命令与门禁

在仓库根 `/home/viktor/dev/projects/github/fengyifan/cosmicchaos` 下（或 cd 到那里）常用：

```bash
# 隔离工作树（不要直接改主检出）
git worktree add /tmp/cosmicchaos-<task> -b <branch> origin/main

# 重建（7 个 build + 打板）
python3 tools/build_site_data.py
python3 tools/build_augment_data.py
python3 tools/build_hero_data.py
python3 tools/build_item_data.py
python3 tools/build_enemy_data.py
python3 tools/build_tarot_data.py
python3 tools/build_changelog.py
python3 tools/stamp_cache.py

# 版本信息
sed -n '1,20p' "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/steam.inf"
grep buildid /home/viktor/.local/share/Steam/steamapps/appmanifest_570.acf
stat -c '%y' "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk"
gh api repos/SteamDatabase/GameTracking-Dota2/commits --jq '.[] | [.sha[0:10], .commit.message] | @tsv'

# 提交前自检
git status --porcelain
git log --oneline origin/main..HEAD
git -c core.quotepath=false diff --stat origin/main...HEAD
node --check site/app.js
cat site/build_version.txt

# 部署观察
gh run list -R feng-yifan/cosmicchaos --limit 3
curl -s https://feng-yifan.github.io/cosmicchaos/build_version.txt
```

**门禁（硬性）**

- **改前**：先给方案并获用户确认（有 plan 模式工具就调用它）；未确认不动手。
- **推送前**：呈交工作性提交清单（`git log --oneline origin/main..HEAD`）+ 完整 diff + 拟用最终提交信息 + 文件范围，并明确问用户选「**ff 直推 main**」还是「**分支 + PR**」；获用户明确确认才 push。沉默/「知道了」不算确认；不得先 push 后问，不得默认推送方式。
- 确认后：ff 直推用 `git push origin HEAD:main`；推送成功后在主检出 `git pull --ff-only`、`git worktree remove <path>`、`git branch -d <branch>`。禁止用 merge 提交搬运改动（一律 rebase + 快进）。
- 本地签名提交、生成数据、`stamp_cache.py` 等本地动作可自主做；没有用户确认不能 push（不 push 到任何远端）。

## 7. 文档约定

- 本手册与代码冲突时，以仓库实际代码/数据为准，并修正本手册。
- 不写易过期数字：当前版本、数据计数等引用 `docs/游戏版本与同步记录.md` 顶部「当前版本」与构建输出，不固化到本手册。
- 日期用绝对日期（`YYYY-MM-DD` 或 `YYYY-MM-DD HH:MM`）；只写最终状态，不写改动过程（过程只写进 `docs/游戏版本与同步记录.md` 的同步历史/`raw/version/changelog.json`）。
- 一切结论要能追溯来源（`raw/`、本地化 token、`docs/机制模型与数据字典.md`）；推断/存疑必须显式标注，不冒充【实测】。

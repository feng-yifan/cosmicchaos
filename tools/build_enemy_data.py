#!/usr/bin/env python3
"""生成 site/data_enemies.js：迷乱奇境的敌人 / 首领图鉴数据（可重复运行）。

数据来源与规则（详见任务说明）：
  * 单位：raw/npc/npc_units_custom.txt 的 DOTAUnits 块，逐个顶层 `npc_*` 子块解析
    （KeyValues：顶层键可能用制表符或空格缩进，块内还有 Creature 等嵌套子块，需按花括号深度区分）。
  * 字段：StatusHealth(HP)、AttackDamageMin/Max、ArmorPhysical、MovementSpeed、AttackRange、
    Level、ConsideredHero、IsAncient、IsBossCreature、Model、Ability1..20。
  * 中文名：token `<key>` → `<key>:n`，dark_carnival_game_mode_schinese 优先、其次 english；
    都取不到时回退到 key 去掉 npc_dota_/npc_ 前缀与尾部 _dc 后的可读文本。
  * 技能名：`dota_tooltip_ability_<id>`（大小写不敏感），dark_carnival_game_mode_schinese →
    abilities_schinese；先精确 id，再按变体（去 dark_carnival_ 前缀 / 保留首尾去中段 / 取后段）匹配；
    取不到回退为技能 id（详见下方「技能数据」）。
  * 分类 cat：事件NPC / 首领 / 机关 / 召唤物 / 精英 / 小兵（启发式，见 classify）。
    在任务给定关键词之外有小幅补充（已尽量准确）：首领补充 roshan / automaton 结尾；
    机关补充 proximity_mine、capture_point、channel_outpost、press_button、retrieval_object、
    rescue_prison、zealot_mound；召唤物补充 egg/spiderling/tombstone/zombie/lamp/minion/
    courier/minor_imp/hawk/side_gunner/wingman/revenant/cub/turret/scarab；
    精英补充「ConsideredHero=1 且 HP>=10000」的高血量英雄单位。
  * 图标 icon：自动机首领复用 site/assets/bosses/<hero>.png；Cogliacci / Aghanim 从 pak
    `panorama/images/econ/showcase_decorations/` 解码立绘到 site/assets/enemies/ 并引用；
    其余单位 icon=""（前端用分类占位）。
  * 技能数据（补全为「英雄技能」那样可用）：
      - 名称/描述：本地化 zh_gm / zh_ab 的 token `dota_tooltip_ability_<技能id>`、`..._description`。
        先按技能 id 精确匹配；取不到时按「去掉 dark_carnival_ 前缀 / 保留首尾去中段 / 取后段」
        生成变体再匹配（如 dark_carnival_axe_automaton_berserkers_call → axe_berserkers_call）。
        仍取不到：名称回退为技能 id，描述留空。
      - 数值：在 raw/npc 下列出的技能文件里按「行 strip == \"技能id\"」定位技能块并解析
        `AbilityValues`；字段标签优先 token `dota_tooltip_ability_<技能id>_<字段>`（同样支持变体），
        取不到用字段名（下划线换空格）。过滤结构性字段与全 0；数组值 join "/"。
      - 描述里的 %var% 用该技能 AbilityValues 代入（未知用 ?），%%→%，保留 dcchg 高亮，清掉其它标签。
      - 图标：在 pak `panorama/images/spellicons/` 里按技能 id（含变体）匹配 basename，
        先精确 `<id>_png.vtex_c`、再「包含 id」，命中则用 VRF 解码到
        site/assets/enemies/abilities/<safeid>.png，icon 填相对路径；找不到留 ""。

输出：window.ENEMY_DATA = [ { key, n, cat, hp, dmgMin, dmgMax, armor, ms, rng, level,
                              abilities:[{id,n,d,icon,params:[{l,v}]}], icon }, ... ]
"""
import os
import re
import json
import shutil
import subprocess
import tempfile
import itertools

try:  # 复用 relics 的「结构性/非展示字段」过滤表
    from build_site_data import SKIP as _BASE_SKIP
except Exception:  # noqa: BLE001
    _BASE_SKIP = set()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPC_DIR = os.path.join(ROOT, "raw", "npc")
NPC_UNITS = os.path.join(NPC_DIR, "npc_units_custom.txt")
LOC = os.path.join(ROOT, "raw", "localization")
SITE = os.path.join(ROOT, "site")
ASSETS_ENEMIES = os.path.join(SITE, "assets", "enemies")
ABILITY_ICON_DIR = os.path.join(ASSETS_ENEMIES, "abilities")
PAK = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk"
VRF = os.environ.get("VRF", "/tmp/vrf/Source2Viewer-CLI")

# 技能块所在的 npc 文件（按优先级；同一技能多文件定义时先出现的字段优先）
ABILITY_FILES = [
    "npc_abilities_custom.txt",
    "npc_abilities_override.txt",
    "npc_abilities_cogliacci_boss.txt",
    "npc_abilities_morphling_boss.txt",
    "npc_abilities_pugna_boss.txt",
    "npc_abilities_axe_automaton.txt",
    "npc_abilities_event_rounds.txt",  # 补充：事件回合技能
]

SPELLICON_PREFIX = "panorama/images/spellicons/"

# 结构性 / 非展示字段（在 build_site_data.SKIP 之外补充技能块常见项；非数值项另有数值校验兜底）
STRUCT_SKIP = set(_BASE_SKIP) | {
    "enabled", "levelkey", "display_type", "tooltip_summary_properties",
    "abilitybehavior", "abilitycastanimation", "abilitycastgestureslot",
    "damagetypetooltip", "calculatespelldamagetooltip",
}

LOC_FILES = {
    "zh_gm": "dark_carnival_game_mode_schinese.txt",
    "en_gm": "dark_carnival_game_mode_english.txt",
    "zh_ab": "abilities_schinese.txt",
    "en_ab": "abilities_english.txt",
}

# 技能占位（隐藏 / 无实际名称的技能，不进入图鉴）
ABILITY_PLACEHOLDERS = {
    "generic_hidden", "absolute_no_cc", "no_health_bar",
    "provides_fow_position", "trap_unselectable",
}

# 自动机首领 -> 复用已有英雄立绘（site/assets/bosses/<hero>.png）
AUTOMATON_ICONS = {
    "npc_dota_axe_automaton": "axe",
    "npc_dota_lich_automaton": "lich",
    "npc_dota_sven_automaton": "sven",
    "npc_dota_tidehunter_automaton": "tidehunter",
    "npc_dota_pugna_automaton": "pugna",
    "npc_dota_morphling_automaton": "morphling",
    "npc_dota_life_stealer_automaton": "life_stealer",
}

# Cogliacci / Aghanim 立绘：目标文件名 -> pak 内 vtex_c 路径
BOSS_PORTRAITS = {
    "cogliacci": "panorama/images/econ/showcase_decorations/dark_carnival_cogliacci_png.vtex_c",
    "aghanim": "panorama/images/econ/showcase_decorations/dark_carnival_aghanim_cool_png.vtex_c",
}
# 哪些单位使用上述立绘（announcer 复用 cogliacci 图）
BOSS_PORTRAIT_USE = {
    "npc_dota_boss_cogliacci": "cogliacci",
    "npc_dota_announcer_cogliacci": "cogliacci",
    "npc_dota_boss_aghanim": "aghanim",
}

# ---- 分类启发式关键词 ----
MECH_KEYS = [
    "crate", "vase", "explosive_barrel", "treasure_chest", "elite_chest", "shrine",
    "ringmaster_box", "mystery_box_landmine", "breathe_fire_trap", "tesla_coil",
    "pie_catapult", "snail_trebuchet", "building_airlock_indicator",
    # 补充：明确的静态机关 / 目标物
    "proximity_mine", "capture_point", "channel_outpost", "press_button",
    "retrieval_object", "rescue_prison", "zealot_mound",
]
SUMMON_KEYS = [
    "summon", "golem", "ward", "skeleton", "homing_missile", "aether_remnant",
    "plague_ward", "jack_in_the_box", "tonic_vessel", "bounce_ball",
    "impalement_dagger", "_box",
    # 补充：明确的召唤物 / 宠物 / 分身，避免被上级关键词误判为精英
    "egg", "spiderling", "tombstone", "zombie", "lamp", "minion", "courier",
    "minor_imp", "hawk", "side_gunner", "wingman", "revenant", "cub", "turret",
    "scarab",
]
ELITE_KEYS = [
    "jester_archer", "primal_beast", "undying_clown", "broodmother", "faceless_void",
    "monkey_king", "gaoler", "splitting_horror", "cosmic_horror", "undead_ogre_seal",
    "elite",
]

FIELD_NAMES = {
    "hp": "StatusHealth", "dmgMin": "AttackDamageMin", "dmgMax": "AttackDamageMax",
    "armor": "ArmorPhysical", "ms": "MovementSpeed", "rng": "AttackRange", "level": "Level",
}


# ---------------------------------------------------------------------------
# KeyValues 解析
# ---------------------------------------------------------------------------
def tokenize(text):
    """把 KeyValues 文本拆成 ('str'|'{'|'}', value) 序列，剔除 // 注释。"""
    toks, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == '"':
            j, buf = i + 1, []
            while j < n:
                if text[j] == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if text[j] == '"':
                    break
                buf.append(text[j])
                j += 1
            toks.append(("str", "".join(buf)))
            i = j + 1
            continue
        if c == "{":
            toks.append(("{", "{"))
            i += 1
            continue
        if c == "}":
            toks.append(("}", "}"))
            i += 1
            continue
        j = i
        while j < n and text[j] not in " \t\r\n{}\"":
            j += 1
        toks.append(("str", text[i:j]))
        i = j
    return toks


def parse_pairs(toks, pos=0):
    """解析为 [(key, value)]，value 为 str 或 [(key,value)] 子列表。"""
    pairs = []
    while pos < len(toks):
        t, v = toks[pos]
        if t == "}":
            return pairs, pos + 1
        if t == "{":
            pos += 1
            continue
        key = v
        pos += 1
        if pos < len(toks) and toks[pos][0] == "{":
            sub, pos = parse_pairs(toks, pos + 1)
            pairs.append((key, sub))
        elif pos < len(toks):
            pairs.append((key, toks[pos][1]))
            pos += 1
        else:
            pairs.append((key, ""))
    return pairs, pos


def as_dict(pairs):
    """只取标量字段（忽略嵌套子块，如 Creature / AttachWearables）。"""
    return {k: v for k, v in pairs if not isinstance(v, list)}


def parse_units(path):
    """返回 (entries, block_count, duplicates)。
    entries: [(key, merged_dict)]，按源顺序；同键多块按出现顺序合并（后出现的字段覆盖先出现的）。
    """
    text = open(path, encoding="utf-8-sig", errors="replace").read()
    root, _ = parse_pairs(tokenize(text))
    dota = [v for k, v in root if k == "DOTAUnits"]
    if not dota:
        raise SystemExit("未找到 DOTAUnits 根块：%s" % path)
    dota = dota[0]

    order, merged, counts = [], {}, {}
    block_count = 0
    for key, pairs in dota:
        if not key.lower().startswith("npc_") or not isinstance(pairs, list):
            continue
        block_count += 1
        d = as_dict(pairs)
        if key not in merged:
            order.append(key)
            merged[key] = dict(d)
        else:
            merged[key].update(d)
        counts[key] = counts.get(key, 0) + 1
    duplicates = {k: c for k, c in counts.items() if c > 1}
    return [(k, merged[k]) for k in order], block_count, duplicates


# ---------------------------------------------------------------------------
# 本地化
# ---------------------------------------------------------------------------
def load_tokens(path):
    d = {}
    if not os.path.isfile(path):
        return d
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = re.match(r'^\s*"([^"]+)"\s+"(.*)"\s*$', line)
        if m:
            d[m.group(1).lower()] = m.group(2).replace('\\"', '"')
    return d


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def fallback_name(key):
    s = key
    for pre in ("npc_dota_", "npc_"):
        if s.lower().startswith(pre):
            s = s[len(pre):]
            break
    if s.lower().endswith("_dc"):
        s = s[:-3]
    return s.replace("_", " ")


def unit_name(key, tokens):
    base = key.lower()
    for src in (tokens["zh_gm"], tokens["en_gm"]):
        for tok in (base, base + ":n"):
            if src.get(tok, "").strip():
                return clean(src[tok])
    return fallback_name(key)


# ---------------------------------------------------------------------------
# 分类
# ---------------------------------------------------------------------------
def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def classify(key, d):
    k = key.lower()
    if "funhouse_event_npc" in k or "event_npc" in k:
        return "事件NPC"
    # 首领：IsBossCreature 标记、键含 boss / roshan，或以 automaton 结尾（排除 *_warcry_orbit_shield 之类子物体）
    if d.get("IsBossCreature") == "1" or "boss" in k or "roshan" in k or k.endswith("automaton"):
        return "首领"
    if any(s in k for s in MECH_KEYS):
        return "机关"
    if any(s in k for s in SUMMON_KEYS):
        return "召唤物"
    if any(s in k for s in ELITE_KEYS):
        return "精英"
    # 补充：显赫但不含关键词的高血量英雄单位，按精英处理
    if d.get("ConsideredHero") == "1" and to_int(d.get("StatusHealth")) >= 10000:
        return "精英"
    return "小兵"


# ---------------------------------------------------------------------------
# 图标
# ---------------------------------------------------------------------------
def extract_boss_portraits():
    """按需把 Cogliacci / Aghanim 立绘从 pak 解码到 site/assets/enemies/。"""
    os.makedirs(ASSETS_ENEMIES, exist_ok=True)
    missing = {n: p for n, p in BOSS_PORTRAITS.items()
               if not os.path.isfile(os.path.join(ASSETS_ENEMIES, n + ".png"))}
    if not missing:
        return
    try:
        import vpk  # noqa: F401
    except Exception:
        print("[图标] 缺少 vpk 库，跳过立绘提取（请用 /tmp/dc-work/venv/bin/python 运行）")
        return
    if not os.path.isfile(VRF):
        print("[图标] 未找到 VRF（%s），跳过立绘提取" % VRF)
        return
    tmp = tempfile.mkdtemp(prefix="enemy_icons_")
    tin, tout = os.path.join(tmp, "in"), os.path.join(tmp, "out")
    os.makedirs(tin, exist_ok=True)
    os.makedirs(tout, exist_ok=True)
    pak = vpk.open(PAK)
    ok = 0
    try:
        for name, pakpath in missing.items():
            try:
                open(os.path.join(tin, name + ".vtex_c"), "wb").write(pak.get_file(pakpath).read())
            except Exception as exc:  # noqa: BLE001
                print("[图标] 提取失败 %s：%s" % (pakpath, exc))
        subprocess.run([VRF, "-i", tin, "--recursive", "--decompile",
                        "-o", tout, "--threads", "8", "-q"],
                       capture_output=True, text=True)
        for name in missing:
            src = os.path.join(tout, name + ".png")
            if os.path.isfile(src):
                shutil.copyfile(src, os.path.join(ASSETS_ENEMIES, name + ".png"))
                ok += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[图标] 立绘解码输出 %d / %d" % (ok, len(missing)))


def icon_for(key):
    if key in AUTOMATON_ICONS:
        hero = AUTOMATON_ICONS[key]
        rel = "assets/bosses/%s.png" % hero
        return rel if os.path.isfile(os.path.join(SITE, rel)) else ""
    if key in BOSS_PORTRAIT_USE:
        name = BOSS_PORTRAIT_USE[key]
        rel = "assets/enemies/%s.png" % name
        return rel if os.path.isfile(os.path.join(SITE, rel)) else ""
    return ""


# ---------------------------------------------------------------------------
# 技能数据（名称 / 描述 / 数值 / 图标）
# ---------------------------------------------------------------------------
def safe_ability_id(display):
    return re.sub(r"[^A-Za-z0-9]", "_", display)


def find_block_lines(all_lines, name):
    """从行数组中定位 "name" 块（忽略缩进），返回块内行。"""
    target = '"' + name + '"'
    for i, ln in enumerate(all_lines):
        if ln.strip() == target:
            depth = 0
            started = False
            blk = []
            for j in range(i + 1, len(all_lines)):
                s = all_lines[j]
                blk.append(s)
                depth += s.count("{") - s.count("}")
                if "{" in s:
                    started = True
                if started and depth <= 0:
                    return blk
            return blk
    return []


def parse_values(block):
    """解析 AbilityValues 块（与 build_hero_data.parse_values 一致）。"""
    vals = {}
    in_av = False
    depth = 0
    pending = None
    for line in block:
        s = line.strip()
        if s.lower() == '"abilityvalues"':
            in_av = True
            depth = 0
            continue
        if not in_av:
            continue
        opens = s.count("{")
        closes = s.count("}")
        m = re.match(r'^"([a-zA-Z0-9_]+)"\s*(.*)$', s)
        if m:
            nm, rest = m.group(1), m.group(2)
            vm = re.match(r'^"([^"]*)"', rest)
            if vm and nm.lower() != "value":
                vals[nm] = vm.group(1)
                pending = None
            elif vm and nm.lower() == "value" and pending:
                vals[pending] = vm.group(1)
            elif not vm:
                pending = nm
            depth += opens - closes
            if depth < 0:
                in_av = False
            continue
        depth += opens - closes
        if depth < 0:
            in_av = False
    return vals


def fmt_val(v):
    """数值格式化：整数去 .0；空格分隔的数组 join 成 a/b/c。"""
    if v is None:
        return ""
    v = v.strip()
    if re.match(r"^[\d.\- ]+$", v):
        parts = [p for p in v.split() if p]
        return "/".join(parts) if len(parts) > 1 else "".join(parts)
    return v


def clean_label(s):
    """参数标签清洗：去 HTML、去 %var% 占位、去首尾空白与结尾标点。"""
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\\n", " ").replace("\\r", " ").replace("\\t", " ")
    s = re.sub(r"%[A-Za-z0-9_]*%", " ", s)
    s = s.replace("%", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s.strip("：:；;，,、 ").strip()


def load_ability_blocks():
    blocks = {}
    for fn in ABILITY_FILES:
        p = os.path.join(NPC_DIR, fn)
        if os.path.isfile(p):
            blocks[fn] = open(p, encoding="utf-8", errors="replace").read().splitlines()
    return blocks


def ability_variants(display):
    """技能 id 的匹配变体：精确 id → 去 dark_carnival 前缀 → 保留首尾去中段 → 取后段。"""
    toks = display.split("_")
    if len(toks) >= 2 and toks[0].lower() == "dark" and toks[1].lower() == "carnival":
        core = toks[2:]
    elif toks and toks[0].lower() == "darkcarnival":
        core = toks[1:]
    else:
        core = list(toks)
    if not core:
        core = list(toks)

    out = [display]

    def add(x):
        if x and x not in out:
            out.append(x)

    add("_".join(core))
    n = len(core)
    if n >= 3:
        mids = core[1:-1]
        for r in range(0, len(mids)):
            for combo in itertools.combinations(range(len(mids)), r):
                add("_".join([core[0]] + [mids[k] for k in combo] + [core[-1]]))
    for k in range(n - 1, 1, -1):
        add("_".join(core[-k:]))
    return out


def ability_values(display, blocks):
    vals = {}
    for fn in ABILITY_FILES:
        ls = blocks.get(fn)
        if not ls:
            continue
        blk = find_block_lines(ls, display)
        if blk:
            for k, v in parse_values(blk).items():
                vals.setdefault(k, v)
    return vals


def ability_name(display, tokens):
    """返回 (中文名或 id, 命中的变体 id)。"""
    for v in ability_variants(display):
        tok = ("dota_tooltip_ability_" + v).lower()
        for src in (tokens["zh_gm"], tokens["zh_ab"]):
            nv = src.get(tok)
            if nv and clean(nv):
                return clean(nv), v
    return display, None


def ability_field_label(display, field, tokens):
    """字段中文标签：优先逐技能 token（含变体），否则字段名（下划线换空格）。"""
    for v in ability_variants(display):
        tok = ("dota_tooltip_ability_" + v + "_" + field).lower()
        for src in (tokens["zh_gm"], tokens["zh_ab"]):
            if tok in src:
                lab = clean_label(src[tok])
                if lab and re.search(r"[\u4e00-\u9fff]", lab):
                    return lab
    return field.replace("_", " ")


def build_params(vals, display, tokens):
    """AbilityValues → [{l,v}]：过滤结构性字段与全 0；数组按级别 join "/"。"""
    params = []
    for field, raw in vals.items():
        fl = field.lower()
        if fl in STRUCT_SKIP or fl.startswith("special_bonus"):
            continue
        v = fmt_val(raw)
        if not v or not re.match(r"^[\d.\- /%]+$", v):
            continue
        parts = [p for p in v.split("/") if p.strip() != ""]
        try:
            if parts and all(float(p) == 0 for p in parts):
                continue
        except ValueError:
            pass
        params.append({"l": ability_field_label(display, field, tokens), "v": v})
    return params


def render_html(desc, vals):
    """描述渲染：%var% 代入（未知 → ?），%% → %，保留 dcchg 高亮，清掉其它 HTML 标签。"""
    if not desc:
        return ""
    s = desc.replace("\\n", " ").replace("\\r", " ").replace("\n", " ")
    s = s.replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")
    s = (s.replace("<span class='DarkCarnivalChange'>", "\x01")
          .replace('<span class="DarkCarnivalChange">', "\x01")
          .replace("</span>", "\x02"))
    s = re.sub(r"%([A-Za-z0-9_]+)%",
               lambda m: (fmt_val(vals.get(m.group(1))) if vals.get(m.group(1)) is not None else "?"), s)
    s = s.replace("%%", "%")
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.replace("\x01", '<span class="dcchg">').replace("\x02", "</span>")


def ability_desc(display, tokens, vals, name_variant):
    order = []
    if name_variant:
        order.append(name_variant)
    for v in ability_variants(display):
        if v not in order:
            order.append(v)
    for v in order:
        tok = ("dota_tooltip_ability_" + v + "_description").lower()
        for src in (tokens["zh_gm"], tokens["zh_ab"]):
            raw = src.get(tok)
            if raw and raw.strip():
                return render_html(raw, vals)
    return ""


def enrich_ability(display, tokens, blocks):
    vals = ability_values(display, blocks)
    name, nvar = ability_name(display, tokens)
    desc = ability_desc(display, tokens, vals, nvar)
    params = build_params(vals, display, tokens)
    return {"id": display, "n": name, "d": desc, "icon": "", "params": params}


def build_spellicon_index(pak):
    idx = {}
    for path in pak:
        if path.startswith(SPELLICON_PREFIX) and path.endswith(".vtex_c"):
            idx[os.path.basename(path)] = path
    return idx


def find_icon_pak(display, idx):
    variants = ability_variants(display)
    for v in variants:  # 先精确 <id>_png.vtex_c
        key = v + "_png.vtex_c"
        if key in idx:
            return idx[key]
    for v in variants:  # 再包含 id
        matches = [bn for bn in idx if v and v in bn]
        if matches:
            matches.sort(key=lambda b: (len(b), b))
            return idx[matches[0]]
    return None


def extract_ability_icons(pending, pak):
    """pending: {safe_id: pakpath}，解码到 ABILITY_ICON_DIR/<safe_id>.png。"""
    if not pending:
        return set()
    os.makedirs(ABILITY_ICON_DIR, exist_ok=True)
    existing = {s for s in pending
                if os.path.isfile(os.path.join(ABILITY_ICON_DIR, s + ".png"))}
    need = {s: p for s, p in pending.items() if s not in existing}
    if not need:
        return existing
    if not os.path.isfile(VRF):
        print("[图标] 未找到 VRF（%s），跳过技能图标提取" % VRF)
        return existing
    tmp = tempfile.mkdtemp(prefix="enemy_ab_icons_")
    tin, tout = os.path.join(tmp, "in"), os.path.join(tmp, "out")
    os.makedirs(tin, exist_ok=True)
    os.makedirs(tout, exist_ok=True)
    done = set(existing)
    try:
        for safe, pakpath in need.items():
            try:
                with open(os.path.join(tin, safe + ".vtex_c"), "wb") as f:
                    f.write(pak.get_file(pakpath).read())
            except Exception as exc:  # noqa: BLE001
                print("[图标] 技能图标提取失败 %s：%s" % (pakpath, exc))
        subprocess.run([VRF, "-i", tin, "--recursive", "--decompile",
                        "-o", tout, "--threads", "8", "-q"],
                       capture_output=True, text=True)
        for safe in need:
            src = os.path.join(tout, safe + ".png")
            if os.path.isfile(src):
                shutil.copyfile(src, os.path.join(ABILITY_ICON_DIR, safe + ".png"))
        for safe in pending:
            if os.path.isfile(os.path.join(ABILITY_ICON_DIR, safe + ".png")):
                done.add(safe)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[图标] 技能图标输出 %d / %d" % (len(done), len(pending)))
    return done


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def collect_abilities(d):
    out = []
    for i in range(1, 21):
        a = clean(d.get("Ability%d" % i, ""))
        if not a:
            continue
        if a in ABILITY_PLACEHOLDERS or a.startswith("special_bonus"):
            continue
        out.append(a)
    return out


def main():
    tokens = {name: load_tokens(os.path.join(LOC, fn)) for name, fn in LOC_FILES.items()}
    units, block_count, duplicates = parse_units(NPC_UNITS)
    blocks = load_ability_blocks()
    extract_boss_portraits()

    # pak 技能图标索引（vpk 可用时）
    pak = None
    icon_index = {}
    try:
        import vpk
        pak = vpk.open(PAK)
        icon_index = build_spellicon_index(pak)
    except Exception as exc:  # noqa: BLE001
        print("[图标] 无法读取 pak（%s），技能图标留空" % exc)

    # ---- 技能富化（按技能 id 去重）----
    ab_ids, seen = [], set()
    for _key, d in units:
        for a in collect_abilities(d):
            if a not in seen:
                seen.add(a)
                ab_ids.append(a)
    ab_info = {aid: enrich_ability(aid, tokens, blocks) for aid in ab_ids}

    # ---- 技能图标：定位 → 统一解码 → 回填 ----
    if pak is not None:
        pending = {}
        for aid in ab_ids:
            pakpath = find_icon_pak(aid, icon_index)
            if pakpath:
                pending[safe_ability_id(aid)] = pakpath
        extract_ability_icons(pending, pak)
    for aid in ab_ids:
        safe = safe_ability_id(aid)
        if os.path.isfile(os.path.join(ABILITY_ICON_DIR, safe + ".png")):
            ab_info[aid]["icon"] = "assets/enemies/abilities/%s.png" % safe

    data = []
    missing_fields = {}
    fallback_names = []
    for key, d in units:
        name = unit_name(key, tokens)
        if name == fallback_name(key):
            fallback_names.append(key)
        cat = classify(key, d)
        abilities = [ab_info[a] for a in collect_abilities(d)]
        entry = {"key": key, "n": name, "cat": cat}
        for field, kv in FIELD_NAMES.items():
            raw = d.get(kv, "")
            val = to_num(raw)
            entry[field] = val
            if val is None:
                missing_fields.setdefault(field, []).append(key)
        entry["abilities"] = abilities
        entry["icon"] = icon_for(key)
        data.append(entry)

    # JSON 可解析性校验
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    json.loads(payload)

    os.makedirs(os.path.dirname(os.path.join(SITE, "data_enemies.js")), exist_ok=True)
    with open(os.path.join(SITE, "data_enemies.js"), "w", encoding="utf-8") as f:
        f.write("// 自动生成：敌人 / 首领图鉴数据（名称/分类/属性/技能/图标）。数据来自解包，"
                "运行 tools/build_enemy_data.py 可重复生成。\n")
        f.write("window.ENEMY_DATA = ")
        f.write(payload)
        f.write(";\n")

    # ---- 统计与样例 ----
    import collections
    cat_count = collections.Counter(e["cat"] for e in data)
    icon_n = sum(1 for e in data if e["icon"])
    with_ab = sum(1 for e in data if e["abilities"])
    all_ab = [a for e in data for a in e["abilities"]]
    ab_total = len(all_ab)
    ab_named = sum(1 for a in all_ab if a["n"] != a["id"])
    ab_desc = sum(1 for a in all_ab if a["d"])
    ab_params = sum(1 for a in all_ab if a["params"])
    ab_icon = sum(1 for a in all_ab if a["icon"])

    print("单位块: %d | 去重后单位: %d | 重复键: %s" % (block_count, len(data), duplicates or "无"))
    print("分类计数: " + " | ".join("%s=%d" % (c, cat_count.get(c, 0))
                              for c in ("首领", "精英", "小兵", "机关", "召唤物", "事件NPC")))
    print("有图标单位: %d" % icon_n)
    print("技能: 条目 %d 个（%d 个含技能）" % (ab_total, with_ab))
    print("  有中文名: %d / %d | 有描述: %d | 有 params: %d | 有图标: %d"
          % (ab_named, ab_total, ab_desc, ab_params, ab_icon))
    print("名称回退（本地化无 token，用 key 末段）: %d 个" % len(fallback_names))
    if fallback_names:
        print("  回退样例: " + ", ".join(fallback_names[:12]) + (" ..." if len(fallback_names) > 12 else ""))
    if missing_fields:
        print("字段缺失（相关单位数）: " + " | ".join(
            "%s=%d" % (f, len(v)) for f, v in missing_fields.items()))

    samples = ["npc_dota_boss_cogliacci", "npc_dota_clown_melee_creep",
               "npc_dota_giga_melee_clown", "npc_dota_axe_automaton"]
    by_key = {e["key"]: e for e in data}
    print("---- 样例单位 ----")
    for k in samples:
        e = by_key.get(k)
        if not e:
            print("%s: 缺失" % k)
            continue
        print("%s | %s | 分类=%s | HP=%s 攻=%s-%s 甲=%s 移速=%s 距离=%s 等级=%s | 技能=%s | 图标=%s"
              % (k, e["n"], e["cat"], e["hp"], e["dmgMin"], e["dmgMax"], e["armor"],
                 e["ms"], e["rng"], e["level"],
                 [(a["id"], a["n"]) for a in e["abilities"]], e["icon"] or "（无）"))

    print("---- 抽查技能 ----")
    for aid in ("dark_carnival_cogliacci_whip", "giga_clown_melee_smash",
                "dark_carnival_axe_automaton_berserkers_call"):
        a = ab_info.get(aid)
        if not a:
            print("%s: 不存在" % aid)
            continue
        print("%s | n=%s | icon=%s | params(%d)=%s"
              % (aid, a["n"], a["icon"] or "（无）", len(a["params"]),
                 [(p["l"], p["v"]) for p in a["params"][:6]]))
        print("    d=%s" % (a["d"] or "（空）"))


def to_num(v):
    if v is None:
        return None
    s = str(v).strip()
    if s == "":
        return None
    try:
        f = float(s)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


if __name__ == "__main__":
    main()

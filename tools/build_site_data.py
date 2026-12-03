#!/usr/bin/env python3
"""生成网站 data.js：纪念品（中文描述 + 详细参数 + 图标路径）。"""
import re, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # cosmicchaos/
NLP = os.path.join(ROOT, "raw", "npc", "npc_items_relics.txt")
EN = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_english.txt")
ZH = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_schinese.txt")
OUT = os.path.join(ROOT, "site", "data.js")

# 限定英雄 key -> 中文名（仅少数遗物有 RelicHero）
HERO_ZH = {"gyrocopter": "矮人直升机", "disruptor": "干扰者", "kunkka": "昆卡", "kez": "凯兹", "earthshaker": "撼地者"}

# 结构性 / 非展示字段
SKIP = {
    "affected_by_aoe_increase", "damagetypetooltip", "calculatespelldamagetooltip",
    "value", "hero_levelup", "abilityvalues", "abilitybehavior", "affixmodifiername",
    "affix_percent_reduction", "health_bar_offset", "model_scale", "apply_stat_bonus",
    "apply_active_bonus", "maxlevel", "itemcost",
}
# 常用字段中文标签（当缺少逐遗物标签 token 时兜底）
GLOBAL_LABELS = {
    "abilitycooldown": "冷却", "cooldown": "冷却", "duration": "持续时间", "radius": "半径",
    "damage": "伤害", "damage_pct": "伤害百分比", "bonus_damage": "额外伤害",
    "attack_speed": "攻击速度", "attack_damage": "攻击力", "attack_range": "攻击距离",
    "bonus_attack_range": "攻击距离加成", "bonus_movement_speed": "移动速度加成",
    "movement_speed": "移动速度", "movespeed": "移动速度", "stun_duration": "眩晕时间",
    "slow_pct": "减速", "magic_resistance": "魔法抗性", "lifesteal_pct": "吸血",
    "heal_pct": "治疗", "regen": "回复", "max_stacks": "最大层数", "charges": "充能",
    "mana_cost": "魔法消耗", "cast_range": "施法距离", "projectile_count": "弹射物数量",
    "proc_chance_pct": "触发几率", "crit_chance": "暴击几率", "crit_multiplier": "暴击倍率",
    "explosion_radius": "爆炸半径", "explosion_damage": "爆炸伤害", "search_radius": "搜索半径",
    "knockback_distance": "击退距离", "interval": "间隔", "max_speed": "最高速度",
    "kill_count": "击杀数", "bounces": "弹跳次数", "max_targets": "最大目标数",
}


def load_tokens(path):
    """按行解析本地化 token（每行一个 "KEY" "VALUE"），比跨行正则更稳。"""
    d = {}
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = re.match(r'^\s*"([^"]+)"\s+"(.*)"\s*$', line)
        if m:
            d[m.group(1)] = m.group(2).replace('\\"', '"')
    return d


def parse_relics():
    lines = open(NLP, encoding="utf-8", errors="replace").read().splitlines()
    out, cur, buf = [], None, []

    def flush():
        if cur is not None:
            cur["block"] = buf[:]
            out.append(cur)

    for line in lines:
        m = re.match(r'^\t"item_dark_carnival_relic_([a-z0-9_]+)"\s*$', line)
        if m:
            flush(); cur = {"key": m.group(1), "cost": None, "disabled": False, "hero": None, "restrict": None}; buf = []
            continue
        if cur is None:
            continue
        buf.append(line)
        mc = re.match(r'^\s*"ItemCost"\s+"([0-9]+)"', line)
        if mc: cur["cost"] = int(mc.group(1))
        if re.match(r'^\s*"RelicDisabled"\s+"1"', line): cur["disabled"] = True
        mh = re.match(r'^\s*"RelicHero"\s+"npc_dota_hero_([a-z_]+)"', line)
        if mh: cur["hero"] = mh.group(1)
        mr = re.match(r'^\s*"RelicRestriction"\s+"([^"]+)"', line)
        if mr: cur["restrict"] = mr.group(1)
    flush()
    return out


def parse_values(block):
    vals = {}; in_av = False; depth = 0; pending = None
    for line in block:
        s = line.strip()
        if s.lower() == '"abilityvalues"':
            in_av = True; depth = 0; continue
        if not in_av:
            continue
        opens = s.count("{"); closes = s.count("}")
        m = re.match(r'^"([a-zA-Z0-9_]+)"\s*(.*)$', s)
        if m:
            name, rest = m.group(1), m.group(2)
            vm = re.match(r'^"([^"]*)"', rest)
            if vm and name.lower() != "value":
                vals[name] = vm.group(1); pending = None
            elif vm and name.lower() == "value" and pending:
                vals[pending] = vm.group(1)
            elif not vm:
                pending = name
            depth += opens - closes
            if depth < 0: in_av = False
            continue
        depth += opens - closes
        if depth < 0: in_av = False
    return vals


def fmt_val(v):
    if v is None: return ""
    v = v.strip()
    if re.match(r'^[\d.\- ]+$', v):
        parts = [p for p in v.split() if p]
        return "/".join(parts) if len(parts) > 1 else "".join(parts)
    return v


def subst(desc, vals):
    if not desc: return ""
    d = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: fmt_val(vals.get(m.group(1))) or m.group(1).replace("_", " "), desc)
    return d.replace("%%", "%")


def clean_desc(s):
    if not s: return ""
    s = s.replace("<br>", " ").replace("<br/>", " ")
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&quot;", '"').replace("&amp;", "&").replace("&#39;", "'")
    return re.sub(r"\s+", " ", s).strip()


TAG_RULES = [
    ("召唤/宠物", r"summon|skeleton|zombie|illusion|clone|golem|spirit|raptor|\bbear|bear scout|cub|turret|\bward|familiar|revenant|serpent"),
    ("暴击", r"crit"),
    ("吸血/回复", r"lifesteal|heal|regen"),
    ("护盾/减伤", r"barrier|damage reduction|reduction|shield|block"),
    ("弹射/多目标", r"bounce|extra target|chain|split|splash|cleave|spread|multi"),
    ("控制", r"stun|slow|root|taunt|silence|hex|fear|leash"),
    ("移速", r"movement speed|move speed"),
    ("攻速/攻击", r"attack speed|attack damage|attack range|damage per"),
    ("法术/施法", r"spell|magic|cast range|mana|cooldown"),
    ("经济/商店", r"gold|reroll|bounty|shop"),
]


def tag_of(desc):
    low = (desc or "").lower()
    tags = [n for n, p in TAG_RULES if re.search(p, low)]
    return tags[:2] if tags else ["特殊机制"]


def build_params(key, vals, zh_l):
    params = []
    for field, raw in vals.items():
        fl = field.lower()
        if fl in SKIP: continue
        v = fmt_val(raw)
        if not v or not re.match(r'^[\d.\- /%]+$', v): continue
        parts = [p for p in v.split("/") if p.strip() != ""]
        try:
            if parts and all(float(p) == 0 for p in parts): continue
        except ValueError:
            pass
        # 逐遗物中文标签 token
        label = None
        for pre in ("dota_tooltip_ability_item_dark_carnival_relic_", "dota_tooltip_ability_dark_carnival_relic_"):
            lab = zh_l.get((pre + key + "_" + field).lower())
            if lab:
                label = lab.strip().rstrip("：:").strip(); break
        if not label: label = GLOBAL_LABELS.get(fl)
        if not label: label = field.replace("_", " ")
        label = clean_desc(label).strip().lstrip("%").strip().rstrip("：:").strip()
        params.append({"k": field, "l": label, "v": v})
        if len(params) >= 16: break
    return params


def main():
    en = load_tokens(EN); zh = load_tokens(ZH)
    en_l = {k.lower(): v for k, v in en.items()}
    zh_l = {k.lower(): v for k, v in zh.items()}
    relics = parse_relics()
    data = []
    no_desc = 0
    for r in relics:
        k = r["key"]
        base = f"dota_tooltip_ability_item_dark_carnival_relic_{k}".lower()
        name_en = en_l.get(base, ""); name_zh = zh_l.get(base, "") or name_en
        desc_en_raw = en_l.get(base + "_description", "")
        desc_zh_raw = zh_l.get(base + "_description", "")
        vals = parse_values(r["block"])
        params = build_params(k, vals, zh_l)
        if desc_zh_raw:
            desc = subst(clean_desc(desc_zh_raw), vals)
        else:
            no_desc += 1
            loc = [p for p in params if p["l"] != p["k"].replace("_", " ")]
            use = loc if loc else params
            if use:
                desc = "核心效果：" + "；".join(f"{p['l']} {p['v']}" for p in use[:6])
            else:
                desc = "—"
        data.append({
            "k": k, "en": name_en, "zh": name_zh, "cost": r["cost"],
            "tags": tag_of(desc_en_raw), "desc": desc, "params": params,
            "icon": "assets/relics/" + k + ".png", "disabled": r["disabled"],
            "hero": (HERO_ZH.get(r["hero"], r["hero"]) if r.get("hero") else ""),
            "restrict": r.get("restrict") or "",
        })
    data.sort(key=lambda x: (-(x["cost"] or 0), x["zh"]))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 自动生成：纪念品（中文描述 + 详细参数 + 图标路径）。数据来自解包。\n")
        f.write("window.RELIC_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("relics:", len(data), "缺中文描述(回退参数生成):", no_desc, "->", OUT)


if __name__ == "__main__":
    main()

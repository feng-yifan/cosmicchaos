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

# 缺中文描述 token 的遗物：key -> 中文描述（人工译文，数值已代入）
ZH_DESC_FIX = {
    "oyo_malt_draught": "获得20%状态抗性。每1秒在25%移动速度加成与10%移动减速之间交替。生命低于25%时获得2%最大生命回复。",
    "moon_glaive": "你的攻击会射出月刃，在500范围内最多弹跳3次，每次弹跳伤害降低50%。",
    "tether": "自动与600范围内最近的1名友方英雄连接，彼此获得8%移动速度加成。当你回复生命或魔法时，被连接的友军获得该数值的60%。当友军离你超过1000距离时连接断开。",
    "side_gunner": "获得1个侧翼机枪手，每隔1.5秒用你的攻击攻击敌人。",
    "clasureme_cloak": "受到伤害时有20%几率进入相位、无敌并提升1000移动速度，持续1.5秒，冷却若干秒触发一次。",
    "gorgons_gem": "你100%的基础力量转化为智力。魔法值转化为全伤害护盾。施法回复相当于所造成伤害15%的魔法。",
    "spectral_prowlers": "永久处于相位状态并获得20%移动速度。移动时留下持续1秒的幽影轨迹，轨迹上的友军也进入相位并获得同样移速；轨迹上的敌人每秒受到20+50%敏捷的纯粹伤害。",
    "trample_hooves": "每移动350距离，对周围300范围内的敌人造成相当于你60%攻击伤害的伤害。",
    "frostbite_skull": "对敌人造成魔法或纯粹伤害时施加一层霜燃（4秒）。该减益每秒造成10基础伤害，每层减速3%并额外造成10%智力的魔法伤害。",
    "supernova": "死亡时化作燃烧的太阳，每秒对周围敌人造成40+100%力量的魔法伤害。6秒后太阳爆炸，眩晕周围敌人1.5秒，并以满血复活、技能刷新。太阳有8格生命，只能触发一次。",
    "shopkeepers_favor": "每关前2次商店重roll免费，且不提高重roll价格。",
    "bone_guard": "每次击杀召唤一个持续10秒的骷髅战士或骷髅弓手，会自动作战、不可控制。战士200血/30伤，弓手150血/25伤，最多20个。",
    "tiny_boat": "施放潮汐波时，一只小型幽灵船冲向潮汐波并在爆发处撞毁。船体为幽灵船的20%大小，对穿过的敌人造成其20%伤害，并为友方英雄提供其20%的朗姆酒效果与持续时间。",
    "conifer_caltrops": "迅捷生效期间立即种下一棵树，之后每移动300距离种一棵。树会立即向500范围内一名敌人发射一次爆栗出击，弹跳次数为其30%。",
    "squirrel_scope": "狙击可在1级学习且最大等级+1。用狙击击杀敌方队长会刷新其冷却，并永久获得1%法术增强，每关最多叠加3%。",
    "pyrebrand": "压制会每秒对600范围内的敌人造成相当于被强化单位总生命回复100%的魔法伤害。",
    "bronze_legion_emblem": "当敌人处于压倒性优势范围内时，每3.0秒会有一个25%大小的压倒性优势打击该范围内的随机敌人，并提供其25%的攻击速度与魔晶护盾。",
    "runic_infusion": "每关开始时及每隔50秒，获得一个随机能量神符的效果（100%效果）。",
    "rocket_rig": "火箭弹幕持续时间延长1秒。火箭弹幕变为可对友军或地面施放（施法距离650）：对友军释放使其发射弹幕；对地面释放会部署一个发射弹幕、且对敌人无敌的炮台。",
    "dancing_dragon": "神龙摆尾施法距离+100。当神龙摆尾处于备选施法时，莉娜会骑乘其飞向目标地点，途中无敌且脱离世界直到抵达。",
    "training_scope": "暗杀可在1级学习且最大等级+1。暗杀会击穿目标并在其身后锥形区域造成其60%伤害。每次用暗杀击杀队长，永久给予火枪+3敏捷、+50暗杀伤害、5%暗杀施法速度。",
    "death_ward": "施放终极技能时在自身位置召唤一个持续7秒的死亡守卫，攻击附近敌人造成75纯粹伤害，其攻击可在575范围内最多弹跳6次。冷却20秒。",
    "false_prophets_manuscripts": "当虚妄诺言结束、或任意友方英雄阵亡后复活时，他们会获得15%移动速度与20%伤害增幅，持续到本关结束并叠加。神谕者获得1.5倍加成。",
}

# 结构性 / 非展示字段
SKIP = {
    "affected_by_aoe_increase", "damagetypetooltip", "calculatespelldamagetooltip",
    "value", "hero_levelup", "abilityvalues", "abilitybehavior", "affixmodifiername",
    "affix_percent_reduction", "health_bar_offset", "model_scale", "apply_stat_bonus",
    "apply_active_bonus", "maxlevel", "itemcost",
}
# 误绑排除：遗物自带减益/技能名与某英雄技能同名，但实为通用
BIND_EXCLUDE = {"frostbite_skull"}

# 常用字段中文标签（当缺少逐遗物标签 token 时兜底）
GLOBAL_LABELS = {
    "attack_radius": "攻击半径", "sidegunner_radius": "侧翼机枪半径", "num_sidegunners": "侧翼机枪数量",     "abilitycooldown": "冷却", "cooldown": "冷却", "duration": "持续时间", "radius": "半径",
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


HEROES_JS = os.path.join(ROOT, "site", "data_heroes.js")
EN_ABILITIES = os.path.join(ROOT, "raw", "localization", "abilities_english.txt")


def load_hero_data():
    """读取 site/data_heroes.js 的 window.HERO_DATA（heroKey -> 英雄详情）。"""
    try:
        txt = open(HEROES_JS, encoding="utf-8").read()
    except OSError:
        return {}
    m = re.search(r'window\.HERO_DATA\s*=\s*(\{.*\})\s*;', txt, re.S)
    return json.loads(m.group(1)) if m else {}


def build_skill_maps(hero_data):
    """建立「技能中文名 -> heroKey」与「技能英文名 -> heroKey」。"""
    zh2h = {}
    for hk, h in hero_data.items():
        for a in h.get("abilities", []) or []:
            n = (a.get("n") or "").strip()
            if len(n) >= 2:  # 避免超短名误匹配
                zh2h.setdefault(n, hk)
    en_tokens = {k.lower(): v for k, v in load_tokens(EN_ABILITIES).items()}
    en2h = {}
    for hk, h in hero_data.items():
        for a in h.get("abilities", []) or []:
            aid = (a.get("id") or "").lower()
            cands = [aid]
            if aid.endswith("_dc"):
                cands.append(aid[:-3])
            if aid.startswith("darkcarnival_"):
                cands.append(aid[len("darkcarnival_"):])
            nm = None
            for c in cands:
                nm = en_tokens.get("dota_tooltip_ability_" + c)
                if nm:
                    break
            if nm and len(nm.strip()) >= 4:  # 避免超短名误匹配
                en2h.setdefault(nm.strip(), hk)
    return zh2h, en2h


def detect_bind(desc_zh, desc_en, zh2h, en2h):
    """按描述点名的英雄技能判定专属英雄，返回命中 heroKey（无则空串）。

    为避免「突袭/跳跃」这类 2 字通用动词造成误判：若某英雄的唯一证据是
    单个中文技能名、且该名只有 2 字，则不予采信（需更长名或英文名佐证）。
    """
    evidence = {}  # heroKey -> [(lang, name), ...]
    for nm, hk in zh2h.items():
        if nm and nm in (desc_zh or ""):
            evidence.setdefault(hk, []).append(("zh", nm))
    for nm, hk in en2h.items():
        if nm and nm in (desc_en or ""):
            evidence.setdefault(hk, []).append(("en", nm))
    scores = {}
    for hk, evs in evidence.items():
        if len(evs) == 1 and evs[0][0] == "zh" and len(evs[0][1]) < 3:
            continue  # 超短中文名单独出现，不采信
        scores[hk] = len(evs)
    if not scores:
        return ""
    # 命中最多者；并列时取固定顺序（dict 插入顺序）第一个
    return max(scores.items(), key=lambda kv: kv[1])[0]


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
            flush(); cur = {"key": m.group(1), "cost": None, "disabled": False, "hero": None, "restrict": None, "activatable": False, "exclude": False, "active": None}; buf = []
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
        if re.match(r'^\s*"RelicActivatable"\s+"1"', line): cur["activatable"] = True
        if re.match(r'^\s*"RelicExcludeFromDoorPrize"\s+"1"', line): cur["exclude"] = True
        mb = re.match(r'^\s*"AbilityBehavior"\s+"([^"]+)"', line)
        if mb: cur["active"] = ("PASSIVE" not in mb.group(1))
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


def real_types(r):
    """只依据游戏真实字段生成"类型"标签（非关键词推断）。"""
    t = []
    t.append("主动" if r.get("active") else "被动")
    if r.get("hero"): t.append("英雄限定")
    if r.get("restrict") == "Melee": t.append("近战限定")
    elif r.get("restrict") == "Ranged": t.append("远程限定")
    if r.get("activatable"): t.append("可主动使用")
    if r.get("disabled"): t.append("已禁用")
    if r.get("exclude"): t.append("非门奖")
    return t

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
    hero_data = load_hero_data()
    zh2h, en2h = build_skill_maps(hero_data)

    def hero_zh(hk):
        if not hk:
            return ""
        return HERO_ZH.get(hk) or (hero_data.get(hk, {}) or {}).get("zh") or hk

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
        desc_en = subst(clean_desc(desc_en_raw), vals)
        desc_zh = subst(clean_desc(desc_zh_raw), vals) if desc_zh_raw else ZH_DESC_FIX.get(k, "")
        if desc_zh:
            desc = desc_zh
        else:
            no_desc += 1
            loc = [p for p in params if p["l"] != p["k"].replace("_", " ")]
            use = loc if loc else params
            if use:
                desc = "核心效果：" + "；".join(f"{p['l']} {p['v']}" for p in use[:6])
            else:
                desc = "—"
        bind = detect_bind(desc_zh, desc_en, zh2h, en2h)
        if k in BIND_EXCLUDE:  # 同名巧合（如遗物自带“霜燃”减益与水友技能同名），非专属
            bind = ""
        bind_zh = hero_zh(bind)
        # 归属：优先 RelicHero，否则用专属英雄（bindHeroZh）
        hero = hero_zh(r["hero"]) if r.get("hero") else bind_zh
        # 硬绑定（RelicHero 真实字段，仅 6 件）与描述推断分开存储：
        #   relicHero = RelicHero 的原始 hero key（如 earthshaker），空串表示非硬绑定；
        #   hardHero  = 对应中文显示名（如 撼地者）。
        _relic_hero = r.get("hero") or ""
        data.append({
            "k": k, "en": name_en, "zh": name_zh, "cost": r["cost"],
            "tags": real_types(r), "desc": desc, "params": params,
            "active": bool(r.get("active")), "activatable": bool(r.get("activatable")), "neutralDrop": True,
            "icon": "assets/relics/" + k + ".png", "disabled": r["disabled"],
            "hero": hero,
            "relicHero": _relic_hero,
            "hardHero": hero_zh(_relic_hero) if _relic_hero else "",
            "bindHero": bind, "bindHeroZh": bind_zh,
            "restrict": r.get("restrict") or "",
        })
    data.sort(key=lambda x: (-(x["cost"] or 0), x["zh"]))
    generic = sum(1 for x in data if not x["bindHero"] and not x["hero"])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 自动生成：纪念品（中文描述 + 详细参数 + 图标路径）。数据来自解包。\n")
        f.write("window.RELIC_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("relics:", len(data), "缺中文描述(回退参数生成):", no_desc,
          "bindHero:", sum(1 for x in data if x["bindHero"]), "通用款:", generic, "->", OUT)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""生成 site/data_heroes.js：每个英雄的可选技能（中文名+描述，高亮改动）+ 专属纪念品 + 图标清单。"""
import os, re, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPC = os.path.join(ROOT, "raw", "npc")

# 英雄 override 键 -> [中文名, 英文名]
HERO_NAMES = {
    "legion_commander": ["军团指挥官", "Legion Commander"], "hoodwink": ["森海飞霞", "Hoodwink"],
    "muerta": ["琼英碧灵", "Muerta"], "techies": ["工程师", "Techies"], "kez": ["凯兹", "Kez"],
    "venomancer": ["剧毒术士", "Venomancer"], "largo": ["拉尔戈", "Largo"], "snapfire": ["电炎绝手", "Snapfire"],
    "mirana": ["米拉娜", "Mirana"], "lina": ["莉娜", "Lina"], "crystal_maiden": ["水晶室女", "Crystal Maiden"],
    "sniper": ["火枪", "Sniper"], "shredder": ["伐木机", "Shredder"], "gyrocopter": ["矮人直升机", "Gyrocopter"],
    "troll_warlord": ["巨魔战将", "Troll Warlord"], "kunkka": ["昆卡", "Kunkka"], "dark_seer": ["黑暗贤者", "Dark Seer"],
    "axe": ["斧王", "Axe"], "void_spirit": ["虚无之灵", "Void Spirit"], "invoker": ["祈求者", "Invoker"],
    "marci": ["玛西", "Marci"], "arc_warden": ["天穹守望者", "Arc Warden"], "dazzle": ["戴泽", "Dazzle"],
    "spirit_breaker": ["裂魂人", "Spirit Breaker"], "ursa": ["熊战士", "Ursa"], "oracle": ["神谕者", "Oracle"],
    "keeper_of_the_light": ["光之守卫", "Keeper of the Light"], "windrunner": ["风行者", "Windrunner"],
    "mars": ["玛尔斯", "Mars"], "slark": ["斯拉克", "Slark"],
}


def load_tokens(path):
    d = {}
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = re.match(r'^\s*"([^"]+)"\s+"(.*)"\s*$', line)
        if m:
            d[m.group(1).lower()] = m.group(2).replace('\\"', '"')
    return d


def parse_heroes():
    lines = open(os.path.join(NPC, "npc_heroes_custom.txt"), encoding="utf-8", errors="replace").read().splitlines()
    heroes, cur = {}, None
    for ln in lines:
        m = re.match(r'^\s*"npc_dota_hero_([a-z_]+)_dc"\s*$', ln)
        if m:
            cur = {"key": m.group(1), "ab": []}; heroes[cur["key"]] = cur; continue
        if cur is None: continue
        mo = re.match(r'^\s*"override_hero"\s+"npc_dota_hero_([a-z_]+)"', ln)
        if mo: cur["key2"] = mo.group(1)
        ma = re.match(r'^\s*"Ability\d+"\s+"([^"]+)"', ln)
        if ma and ma.group(1) != "generic_hidden" and not ma.group(1).startswith("special_bonus"):
            if ma.group(1) not in cur["ab"]: cur["ab"].append(ma.group(1))
    return heroes


def find_block_lines(all_lines, name):
    """从行数组中定位 "name" 块（忽略缩进），返回块内行。"""
    target = '"' + name + '"'
    for i, ln in enumerate(all_lines):
        if ln.strip() == target:
            depth = 0; started = False; blk = []
            for j in range(i + 1, len(all_lines)):
                s = all_lines[j]; blk.append(s)
                depth += s.count("{") - s.count("}")
                if "{" in s: started = True
                if started and depth <= 0:
                    return blk
            return blk
    return []


def parse_values(block):
    vals = {}; in_av = False; depth = 0; pending = None
    for line in block:
        s = line.strip()
        if s.lower() == '"abilityvalues"':
            in_av = True; depth = 0; continue
        if not in_av: continue
        opens = s.count("{"); closes = s.count("}")
        m = re.match(r'^"([a-zA-Z0-9_]+)"\s*(.*)$', s)
        if m:
            nm, rest = m.group(1), m.group(2); vm = re.match(r'^"([^"]*)"', rest)
            if vm and nm.lower() != "value": vals[nm] = vm.group(1); pending = None
            elif vm and nm.lower() == "value" and pending: vals[pending] = vm.group(1)
            elif not vm: pending = nm
            depth += opens - closes
            if depth < 0: in_av = False
            continue
        depth += opens - closes
        if depth < 0: in_av = False
    return vals


def fmt(v):
    if v is None: return None
    v = v.strip()
    if re.match(r'^[\d.\- ]+$', v):
        p = [x for x in v.split() if x]
        return "/".join(p) if len(p) > 1 else "".join(p)
    return v


def render_html(desc, vals):
    if not desc: return ""
    s = desc.replace("\\n", " ").replace("\\r", " ").replace("\n", " ").replace("<br>", " ").replace("<br/>", " ")
    s = s.replace("<span class='DarkCarnivalChange'>", "\x01").replace('<span class="DarkCarnivalChange">', "\x01").replace("</span>", "\x02")
    s = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: (fmt(vals.get(m.group(1))) if vals.get(m.group(1)) is not None else "?"), s)
    s = s.replace("%%", "%")
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.replace("\x01", '<span class="dcchg">').replace("\x02", "</span>")


def relic_hero_map():
    txt = open(os.path.join(NPC, "npc_items_relics.txt"), encoding="utf-8", errors="replace").read()
    lines = txt.splitlines()
    out = {}
    cur = None
    for ln in lines:
        m = re.match(r'^\t"item_dark_carnival_relic_([a-z0-9_]+)"\s*$', ln)
        if m: cur = m.group(1); continue
        if cur:
            mr = re.match(r'^\s*"RelicHero"\s+"npc_dota_hero_([a-z_]+)"', ln)
            if mr: out.setdefault(mr.group(1), []).append(cur)
    return out


def main():
    zh_gm = load_tokens(os.path.join(ROOT, "raw/localization/dark_carnival_game_mode_schinese.txt"))
    en_gm = load_tokens(os.path.join(ROOT, "raw/localization/dark_carnival_game_mode_english.txt"))
    zh_ab = load_tokens(os.path.join(ROOT, "raw/localization/abilities_schinese.txt"))
    en_ab = load_tokens(os.path.join(ROOT, "raw/localization/abilities_english.txt"))
    ab_lines = open(os.path.join(NPC, "npc_abilities_custom.txt"), encoding="utf-8", errors="replace").read().splitlines()
    # relic zh 名称
    dj = open(os.path.join(ROOT, "site", "data.js"), encoding="utf-8").read()
    relics = json.loads(dj[dj.index("["):dj.rindex("]") + 1])
    relic_zh = {r["k"]: r["zh"] for r in relics}
    rhmap = relic_hero_map()

    heroes = parse_heroes()
    HERO_DATA = {}
    manifest = []  # (ability, tex)
    seen_tex = set()
    for hkey, h in heroes.items():
        ok = h.get("key2") or hkey
        zn = HERO_NAMES.get(ok, [ok, ok])
        abis = []
        for a in h["ab"]:
            base = f"dota_tooltip_ability_{a}"
            name = zh_gm.get(base) or zh_ab.get(base) or en_gm.get(base) or en_ab.get(base) or a
            dzh = zh_gm.get(base + "_description") or zh_ab.get(base + "_description")
            den = en_gm.get(base + "_description") or en_ab.get(base + "_description")
            blk = find_block_lines(ab_lines, a)
            text = ""; tex = ""
            for ln in blk:
                mt = re.match(r'^\s*"AbilityTextureName"\s+"([^"]+)"', ln)
                if mt: tex = mt.group(1)
            vals = parse_values(blk) if blk else {}
            html = render_html(dzh or den or "", vals)
            icon = ""
            if tex:
                icon = "assets/abilities/" + a + ".png"
                if a not in seen_tex:
                    manifest.append((a, tex)); seen_tex.add(a)
            abis.append({"id": a, "n": name, "d": html, "icon": icon})
        reli = [relic_zh.get(k, k) for k in rhmap.get(ok, [])]
        HERO_DATA[ok] = {"zh": zn[0], "en": zn[1], "abilities": abis, "relics": reli,
                         "portrait": "assets/heroes/%s.png" % ok}

    os.makedirs(os.path.join(ROOT, "site", "assets"), exist_ok=True)
    with open(os.path.join(ROOT, "site", "data_heroes.js"), "w", encoding="utf-8") as f:
        f.write("// 自动生成：英雄详情数据（技能/描述/专属纪念品/图标路径）\n")
        f.write("window.HERO_DATA = ")
        json.dump(HERO_DATA, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    with open(os.path.join(ROOT, "site", "assets", "_ability_manifest.tsv"), "w", encoding="utf-8") as f:
        for a, t in manifest:
            f.write(f"{a}\t{t}\n")
    print("英雄:", len(HERO_DATA), "| 技能图标清单:", len(manifest))
    print("样例 axe:", json.dumps(HERO_DATA.get("axe", {}), ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()

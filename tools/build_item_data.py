#!/usr/bin/env python3
"""构建 site/data_items.js：装备图鉴（依据真实 KV 字段 + 官方中文名）。
字段：icon / zh / en / cost / category / quality / active(bool) / activeInfo / passiveStats /
      recipe[{key,zh,icon}] / disassemble / excludeCraftable / charges / upgrade / desc / source
并输出 icons 清单 site/assets/_item_icon_manifest.tsv（物品key<TAB>vtex路径）供解码。"""
import re, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NLP = os.path.join(ROOT, "raw", "npc", "npc_items_custom.txt")
ZH = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_schinese.txt")
EN = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_english.txt")
ITEMLIST = os.path.join(ROOT, "raw", "datafeed", "itemlist.json")
OUT = os.path.join(ROOT, "site", "data_items.js")
MANIFEST = os.path.join(ROOT, "site", "assets", "_item_icon_manifest.tsv")

EXCLUDE_SUB = ("recipe", "socket_tool", "enchantment", "activator", "pickup", "potion", "bag_of_gold", "tome", "scroll_of_aghanim")
SKIP_FIELDS = {"value", "affected_by_aoe_increase", "dynamic_value", "fightrecaplevel"}

NAME_ZH = {  # 客户端无本地化的自定义中立装备：人工中文译名
  "item_carapace_of_qaldin":"卡尔丁之甲","item_glimmerdark_shield":"微光暗盾","item_guardian_shell":"守护者之壳",
  "item_stonework_pendant":"石工吊坠","item_bogduggs_lucky_femur":"博格达格的幸运股骨","item_stony_coat":"石皮大衣",
  "item_bogduggs_cudgel":"博格达格之棍","item_gravel_foot":"砾石之足","item_preserved_skull":"保存的颅骨",
  "item_sign_of_the_arachnid":"蛛形印记","item_pelt_of_the_old_wolf":"老狼之皮","item_ambient_sorcery":"氛围巫术",
  "item_ice_dragon_maw":"冰龙之喉","item_bogduggs_baldric":"博格达格肩带","item_paw_of_lucius":"卢修斯之爪",
  "item_bear_cloak":"熊皮斗篷","item_creed_of_omniscience":"全知信条","item_longclaws_amulet":"长爪护符",
  "item_winter_embrace":"寒冬拥抱","item_oblivions_locket":"湮灭吊坠","item_precious_egg":"珍贵之卵",
  "item_dark_carnival_huge_stuffed_animal":"巨型玩偶",
}

LABELS = {
    "bonus_damage": "攻击力", "bonus_all_stats": "全属性", "bonus_health": "生命", "bonus_mana": "魔法",
    "bonus_armor": "护甲", "bonus_movement_speed": "移动速度", "bonus_move_speed": "移动速度", "bonus_attack_speed": "攻击速度",
    "bonus_health_regen": "生命回复", "bonus_mana_regen": "魔法回复", "bonus_strength": "力量", "bonus_agility": "敏捷",
    "bonus_intellect": "智力", "bonus_evasion": "闪避", "bonus_spell_damage": "法术伤害", "attack_damage_pct": "攻击力%",
    "crit_chance": "暴击几率", "crit_multiplier": "暴击倍率", "spell_amp": "法术强度", "lifesteal_pct": "吸血",
    "bonus_attack_range": "攻击距离", "bonus_cast_range": "施法距离", "status_resistance": "状态抗性",
    "slow_resistance": "减速抗性", "hp_regen_amp": "生命回复增幅", "mana_regen_multiplier": "魔法回复%",
    "movement_speed_percent_bonus": "移动速度%", "cast_speed_pct": "施法速度", "manacost_reduction": "耗蓝降低",
    "bonus_physical_damage": "物理伤害", "magic_resistance": "魔法抗性", "bonus_hp_regen": "生命回复",
}


def load_tokens(path):
    d = {}
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = re.match(r'^\s*"([^"]+)"\s+"(.*)"\s*$', line)
        if m:
            d[m.group(1).lower()] = m.group(2).replace('\\"', '"')
    return d


def parse_blocks(path):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    blocks = {}; cur = None; buf = None
    for ln in lines:
        m = re.match(r'^\t"([a-z0-9_]+)"\s*$', ln)
        if m:
            if cur: blocks[cur] = buf
            cur = m.group(1); buf = []
            continue
        if cur is not None: buf.append(ln)
    if cur: blocks[cur] = buf
    return blocks


def get_field(buf, name):
    for ln in buf:
        m = re.match(r'^\s*"' + re.escape(name) + r'"\s+"([^"]*)"', ln)
        if m: return m.group(1)
    return None


def parse_ability_values(buf):
    vals = []; inav = False; depth = 0
    for ln in buf:
        s = ln.strip()
        if s.lower() == '"abilityvalues"': inav = True; depth = 0; continue
        if not inav: continue
        opens = s.count("{"); closes = s.count("}")
        m = re.match(r'^"([A-Za-z0-9_]+)"\s+"([^"]*)"$', s)
        if m:
            vals.append((m.group(1), m.group(2)))
            depth += opens - closes
            if depth < 0: inav = False
            continue
        depth += opens - closes
        if depth < 0: inav = False
    return vals


def fmt_num(v):
    v = v.strip()
    if re.match(r'^[\d.\- ]+$', v):
        p = [x for x in v.split() if x]
        return "/".join(p) if len(p) > 1 else p[0] if p else v
    return v


def clean(s):
    if not s: return ""
    s = s.replace("<br>", " ").replace("<br/>", " ").replace("\\n", " ")
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    zh = load_tokens(ZH); en = load_tokens(EN)
    il = {}
    if os.path.exists(ITEMLIST):
        for it in json.load(open(ITEMLIST, encoding="utf-8"))["result"]["data"]["itemabilities"]:
            il[it["name"]] = it.get("name_loc") or it.get("name_english_loc") or ""
    blocks = parse_blocks(NLP)

    def name_of(k):
        b = f"dota_tooltip_ability_{k}".lower()
        return zh.get(b) or il.get(k) or en.get(b) or NAME_ZH.get(k) or k

    def desc_of(k):
        b = f"dota_tooltip_ability_{k}_description".lower()
        return clean(zh.get(b) or "")

    def tex_of(k):
        return get_field(blocks.get(k, []), "AbilityTextureName")

    def icon_vtex(k):
        t = tex_of(k)
        if t:
            if t.startswith("item_dark_carnival_game_mode/"):
                return "panorama/images/items/" + t.replace("item_dark_carnival_game_mode/", "dark_carnival_game_mode/") + "_png.vtex_c"
            return "panorama/images/items/" + t + "_png.vtex_c"
        # fallback: strip prefixes from key
        base = re.sub(r'^item_(dc_|recipe_|dark_carnival_)?', '', k)
        return "panorama/images/items/" + base + "_png.vtex_c"

    def safe(k): return re.sub(r'[^a-z0-9]', '_', k)

    # 配方：product -> [component keys]
    recipes = {}
    for k, buf in blocks.items():
        if not k.startswith("item_recipe_"): continue
        res = get_field(buf, "ItemResult")
        if not res: continue
        comps = []
        inreq = False; depth = 0
        for ln in buf:
            s = ln.strip()
            if s.lower() == '"itemrequirements"': inreq = True; depth = 0; continue
            if not inreq: continue
            depth += s.count("{") - s.count("}")
            m = re.match(r'^"[0-9]{2}"\s+"([^"]+)"$', s)
            if m:
                for part in re.split(r'[;,]', m.group(1)):
                    part = part.strip()
                    if part: comps.append(part)
            if depth < 0: inreq = False
        if comps: recipes[res] = comps

    # 装备集合
    equip = []
    for k in blocks:
        kl = k.lower()
        if any(x in kl for x in EXCLUDE_SUB): continue
        if not kl.startswith("item_"): continue
        vals = parse_ability_values(blocks[k])
        cost = get_field(blocks[k], "ItemCost")
        if not vals and (cost in (None, "0")): continue
        equip.append(k)

    manifest = {}
    data = []
    for k in equip:
        buf = blocks[k]
        vals = parse_ability_values(buf)
        cost = int(get_field(buf, "ItemCost") or 0)
        behavior = get_field(buf, "AbilityBehavior") or ""
        active = ("PASSIVE" not in behavior)
        antique = get_field(buf, "IsAntique") == "1"
        model = get_field(buf, "Model") or ""
        quality = get_field(buf, "ItemQuality")
        purch = get_field(buf, "ItemPurchasable") == "1"
        charges = get_field(buf, "ItemInitialCharges")
        disassemble = get_field(buf, "ItemDisassembleRule") not in (None, "", "DOTA_ITEM_DISASSEMBLE_NEVER")
        exclude_craft = get_field(buf, "ExcludeInCraftables") == "1"
        neutral = ("neutral_box" in model) or (not purch and not antique)
        cat = "古董" if antique else ("中立" if neutral else ("消耗品" if (quality == "consumable") else "普通"))
        # stats: 被动 vs 主动字段拆分
        passive = []; active_info = []
        for f, v in vals:
            fl = f.lower()
            if fl in SKIP_FIELDS: continue
            vv = fmt_num(v)
            if not vv: continue
            lab = None
            tok = zh.get(f"dota_tooltip_ability_{k}_{f}".lower())
            if tok:
                tc = clean(tok).strip().rstrip("：:").lstrip("%+").strip()
                if tc and "$" not in tc and "%" not in tc.replace("%%", "") and "{" not in tc:
                    lab = tc
            if not lab: lab = LABELS.get(fl) or f.replace("_", " ")
            passive.append({"l": lab, "v": vv})
        cd = get_field(buf, "AbilityCooldown"); mc = get_field(buf, "AbilityManaCost"); cr = get_field(buf, "AbilityCastRange")
        if active:
            if cd: active_info.append({"l": "冷却", "v": cd})
            if mc: active_info.append({"l": "魔法消耗", "v": mc})
            if cr: active_info.append({"l": "施法距离", "v": cr})
        rec = []
        for comp in recipes.get(k, []):
            rec.append({"key": comp, "zh": name_of(comp), "icon": "assets/items/" + safe(comp) + ".png"})
            manifest[comp] = icon_vtex(comp)
        manifest[k] = icon_vtex(k)
        data.append({
            "key": k, "zh": name_of(k), "en": en.get(f"dota_tooltip_ability_{k}".lower(), "") or k,
            "cost": cost, "category": cat, "quality": quality or "",
            "active": active, "activeInfo": active_info, "stats": passive,
            "recipe": rec, "disassemble": disassemble, "excludeCraftable": exclude_craft,
            "charges": charges or "", "desc": desc_of(k),
            "icon": "assets/items/" + safe(k) + ".png",
            "upgrade": "可被「物品强化」放大：被动数值/主动数值按 25/50/75/100% 提升；可附带 +1 充能。",
            "source": ("商店购买" if purch else "") + ("；可打造" if k in recipes or (recipes.get(k)) else ""),
        })
    data.sort(key=lambda x: (-x["cost"], x["category"], x["zh"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 自动生成：装备图鉴（真实字段+官方中文名；图标见 assets/items）。\n")
        f.write("window.ITEM_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    with open(MANIFEST, "w", encoding="utf-8") as f:
        for k, v in sorted(manifest.items()):
            f.write(f"{k}\t{v}\n")
    print("装备:", len(data), "| 图标清单:", len(manifest), "->", OUT)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""构建 site/data_items.js：装备图鉴（依据真实 KV 字段 + 官方中文名）。
字段：icon / zh / en / cost / category / quality / active(bool) / activeInfo / passiveStats /
      recipe[{key,zh,icon}] / disassemble / excludeCraftable / charges / upgrade / desc / source
并输出 icons 清单 site/assets/_item_icon_manifest.tsv（物品key<TAB>vtex路径）供解码。"""
import re, json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NLP = os.path.join(ROOT, "raw", "npc", "npc_items_custom.txt")
# 基础物品定义缓存（Dota scripts/npc/items.txt，KV 文本，CRLF）：
#   提供每个 item_recipe_* 块的 ItemCost（图纸售价）与各物品 ItemCost（成本兜底）。
ITEMS_TXT = os.path.join(ROOT, "raw", "npc", "items.txt")
ZH = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_schinese.txt")
EN = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_english.txt")
ITEMLIST = os.path.join(ROOT, "raw", "datafeed", "itemlist.json")
OUT = os.path.join(ROOT, "site", "data_items.js")
MANIFEST = os.path.join(ROOT, "site", "assets", "_item_icon_manifest.tsv")
# 官方物品详情缓存：raw/datafeed/itemdata/<id>.json
#   来自 https://www.dota2.com/datafeed/itemdata?language=schinese&item_id=<id>
#   <id> 取自 raw/datafeed/itemlist.json 的 name->id 映射；缓存入库以保证构建可复现（离线）。
ITEMDATA_DIR = os.path.join(ROOT, "raw", "datafeed", "itemdata")

EXCLUDE_SUB = ("recipe", "socket_tool", "enchantment", "activator", "pickup", "potion", "bag_of_gold", "tome", "scroll_of_aghanim")
SKIP_FIELDS = {"value", "affected_by_aoe_increase", "dynamic_value", "fightrecaplevel"}

# 官方 special_values 解析用表（标准物品无 DC 本地化字段名，需按 heading_loc / 字段名翻译）
# heading_loc 形如 "+$damage" / "+$int" / "+<font ...>减速抗性</font>" / "+移动速度"
TOKEN_ZH = {
    "damage": "攻击力", "attack": "攻击速度", "int": "智力", "str": "力量", "agi": "敏捷",
    "all": "全属性", "armor": "护甲", "health": "生命", "mana": "魔法", "mana_regen": "魔法回复",
    "hp_regen": "生命回复", "move_speed": "移动速度", "evasion": "闪避", "spell_resist": "魔法抗性",
    "cast_range": "施法距离", "attack_range": "攻击距离", "aoe_bonus": "作用范围",
    "cooldown_reduction": "冷却缩减", "lifesteal": "吸血", "spell_lifesteal": "技能吸血",
    "spell_amp": "技能增强", "restoration_amp": "恢复增强", "projectile_speed": "弹道速度",
    "attack_range_melee": "攻击距离（近战）",
}
EXTRA_LABEL = {
    "mana_regen": "魔法回复", "cast_range_bonus": "施法距离加成", "bonus_movement": "移动速度",
    "bonus_aoe": "作用范围", "base_attack_range": "基础攻击距离", "slow_resistance": "减速抗性",
    "mana_regen_multiplier": "魔法回复", "spell_amp": "技能增强", "hp_regen_amp": "生命回复增幅",
    "armor": "护甲", "movement_speed_percent_bonus": "移动速度",
    "bonus_movement_speed_ranged": "移动速度（远程英雄）", "bonus_movement_speed_melee": "移动速度（近战英雄）",
    "spell_lifesteal": "技能吸血", "bonus_str": "力量", "bonus_attack_speed_pct": "攻击速度",
    "bonus_movement_speed_pct": "移动速度", "bonus_ms_duration": "移动速度持续时间",
    "bonus_evasion": "闪避", "bonus_spell_damage": "法术伤害", "bonus_heal": "治疗加成",
    "bonus_spell_resist": "魔法抗性", "bonus_aoe_radius": "作用范围", "bonus_aoe_armor": "范围护甲加成",
    "bonus_damage_per_kill": "每次击杀攻击力", "bonus_damage_per_assist": "每次助攻攻击力",
    "projectile_speed": "弹道速度", "bonus_hp": "生命", "base_attack_range_melee": "近战攻击距离",
    "strength": "力量", "agility": "敏捷", "damage": "攻击力", "manacost_reduction": "魔法消耗降低",
    "bonus_chance": "触发几率", "bonus_chance_damage": "触发伤害", "bonus_chance_damage_illu": "触发伤害（幻象）",
    "bonus_night_vision": "额外夜间视野", "bonus_cooldown": "冷却缩减", "health_regen": "生命回复",
    "magic_resistance": "魔法抗性", "evasion": "闪避", "status_resistance": "状态抗性",
    "lifesteal_percent": "吸血", "self_movement_speed": "移动速度", "bonus_agi_active": "敏捷（主动期间）",
    "cast_speed_pct": "施法速度", "blink_range": "闪烁距离", "blink_damage_cooldown": "受击后禁用时间",
    "blink_range_clamp": "闪烁距离上限",
    "cleave_damage_percent": "分裂伤害", "cleave_damage_percent_creep": "分裂伤害（非英雄）", "spell_reduce": "魔法抗性加成",
}
TECH_FIELDS = {"AbilityCooldown", "AbilityManaCost", "AbilityCastRange", "AbilityCharges", "AbilityChargeRestoreTime"}
CORE_STAT_FIELDS = {"crit_chance", "crit_multiplier", "cleave_damage_percent", "cleave_damage_percent_creep", "spell_reduce"}
NOISE_FIELDS = {"max_level", "model_scale", "images_count", "damage_must_be_player_owned_or_roshan",
                "value", "affected_by_aoe_increase", "dynamic_value", "fightrecaplevel",
                "secondary_target_range_bonus"}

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


FIELD_ZH = {"aoe bonus": "作用范围", "spell lifesteal": "技能吸血", "duration": "持续时间", "damage": "伤害", "knockback duration": "击退持续时间", "bonus hp": "生命值加成", "bonus cooldown": "冷却加成", "cast range bonus": "施法距离加成", "stun duration": "眩晕持续时间", "bonus intelligence": "智力加成", "bonus attack damage": "攻击力加成", "attack range bonus": "攻击距离加成", "active bonus attack range": "主动攻击距离加成", "knockback distance": "击退距离", "bonus magical armor": "魔法护甲加成", "phase movement speed": "相位移动速度", "phase movement speed range": "相位远程移动速度", "slow duration": "减速持续时间", "aura movement speed": "光环移动速度", "aura health regen": "光环生命回复", "bonus str": "力量加成", "heal amount": "治疗量", "heal duration": "治疗持续时间", "cooldown reduction pct": "冷却缩减%", "aura mana regen": "光环魔法回复", "tree duration": "树木持续时间", "bonus movement": "移动加成", "replenish amount": "恢复量", "mana cost tooltip": "魔法消耗", "damage per level": "每级伤害", "cast range bonus per level": "每级施法距离加成", "captain kills first level": "首级所需队长击杀", "captain kills increase": "队长击杀递增", "spell lifesteal while active": "主动期间技能吸血", "buff duration": "增益持续时间", "hp cost": "生命消耗", "aura spell vulnerability": "光环法术易伤", "melee attack range": "近战攻击距离", "maim slow movement": "残废减速（移动）", "maim slow attack": "残废减速（攻击）", "maim duration": "残废持续时间", "certain strike damage": "必然打击伤害", "summon count": "召唤数量", "summon duration": "召唤持续时间", "bonus restore pct": "恢复加成%", "damage return pct": "伤害反弹%", "corruption armor": "腐蚀护甲", "corruption duration": "腐蚀持续时间", "bonus damage per kill": "每次击杀攻击力", "bonus damage per assist": "每次助攻攻击力", "max damage": "最大伤害", "bonus regen": "回复加成", "stone duration": "石化持续时间", "cone angle": "锥形角度", "initial fade delay": "初始渐隐延迟", "secondary fade delay": "二次渐隐延迟", "active movement speed": "主动移动速度", "target armor": "目标护甲", "target attack speed": "目标攻击速度", "target movement speed": "目标移动速度", "barrier block": "护盾吸收", "lifesteal percent": "吸血%", "sprint duration": "冲刺持续时间", "berserk bonus attack speed": "狂暴攻击速度加成", "berserk slow resist melee": "狂暴减速抗性（近战）", "berserk slow resist": "狂暴减速抗性", "corruption": "腐蚀", "model scale": "模型大小", "pct str damage per second": "每秒力量伤害%", "self cast range": "自身施法距离", "prism duration": "棱镜持续时间", "prism bonus magic dmg": "棱镜魔法伤害加成", "tooltip prism bonus magic dmg": "棱镜魔法伤害加成", "bubble duration": "泡泡持续时间", "bubble heal per tick": "每跳治疗量", "heal tick interval": "治疗间隔", "bonus selected stat": "所选属性加成", "bonus selected health": "所选生命加成", "bonus selected health regen": "所选生命回复加成", "bonus selected max mana percentage": "所选最大魔法%", "bonus selected mana regen": "所选魔法回复加成", "bonus selected armor": "所选护甲加成", "bonus selected attack speed": "所选攻击速度加成", "slow": "减速", "angle": "角度", "pull distance": "牵引距离", "nuke base dmg": "爆发基础伤害", "nuke str dmg": "爆发力量伤害", "outgoing damage": "输出伤害", "attack lifesteal": "攻击吸血", "hp regen": "生命回复", "push length": "推动距离", "push duration": "推动持续时间", "hex duration": "妖术持续时间", "movespeed": "移动速度", "cc immune damage": "免控期间伤害", "burn dps": "每秒灼烧", "burn duration": "灼烧持续时间", "burn tick interval": "灼烧间隔", "debuff amp": "减益增幅", "bonus int": "智力加成", "bonus attack speed pct": "攻击速度%", "bonus movement speed pct": "移动速度%", "bonus ms duration": "移动加成持续时间", "movement speed": "移动速度", "vision duration": "视野持续时间", "movement speed damage multiplier": "移速伤害倍率", "windup time": "前摇时间", "min movespeed bonus pct": "最低移速加成%", "debuff immune duration": "免减益持续时间", "hp cost multiplier": "生命消耗倍率", "max mana penalty": "最大魔法惩罚", "intelligence penalty": "智力惩罚", "mana regen sec": "每秒魔法回复", "refresh pct": "刷新%", "boulder chance": "巨石几率", "boulder damage": "巨石伤害", "boulder stun duration": "巨石眩晕持续时间", "boulder speed": "巨石速度", "damage threshold": "伤害阈值", "attack speed penalty pct": "攻击速度惩罚%", "damage block": "伤害格挡", "bonus move speed pct": "移动速度%", "attack speed": "攻击速度", "attack speed bonus": "攻击速度加成", "magic resistance reduction": "魔法抗性削减", "debuff duration": "减益持续时间", "bonus primary stat": "主属性加成", "bonus secondary stat": "副属性加成", "bonus max mana percentage": "最大魔法%", "chance to freeze": "冰冻几率", "freeze duration": "冰冻持续时间", "freeze cooldown": "冰冻冷却", "aura magic reduction": "光环魔法减免", "aura magic reduction tooltip": "光环魔法减免", "arc duration": "弧光持续时间", "disable resist pct": "控制抗性%", "move speed penalty": "移动速度惩罚", "rupture chance": "撕裂几率", "rupture duration": "撕裂持续时间", "movement damage pct": "移动伤害%", "hp pct": "生命%", "knockback": "击退", "bonus xp": "经验加成", "movespeed slow": "移动减速", "attackspeed slow": "攻击减速", "bonus magic resist": "魔法抗性加成", "aura bonus magic resist": "光环魔法抗性加成", "spell lifesteal pct": "技能吸血%", "mana cost reduction pct": "魔法消耗降低%", "extra spell damage percent": "额外法术伤害%", "chance to resist death": "抗死亡几率", "phase duration": "相位持续时间", "block damage melee": "格挡伤害（近战）", "block damage ranged": "格挡伤害（远程）", "block chance": "格挡几率", "health portion as damage pct": "生命值转化为伤害%", "unholy bonus damage": "邪恶伤害加成", "unholy bonus strength": "邪恶力量加成", "unholy bonus armor": "邪恶护甲加成", "unholy bonus slow resistance": "邪恶减速抗性加成", "unholy health drain per second": "邪恶每秒生命流失", "toggle cooldown": "开关冷却", "max health": "最大生命", "magic resist": "魔法抗性", "status resist": "状态抗性", "acorn shot chance pct": "爆栗出击几率%", "chain chance": "连锁几率", "chain damage": "连锁伤害", "chain strikes": "连锁次数", "chain radius": "连锁半径", "chain delay": "连锁延迟", "chain cooldown": "连锁冷却", "extra projectiles": "额外弹体", "extra projectile delay": "额外弹体延迟", "max health damage pct": "最大生命伤害%", "agility": "敏捷", "count": "数量", "secondary target range bonus": "次级目标距离加成", "secondary target angle": "次级目标角度", "proc chance": "触发几率", "base proc dmg": "触发基础伤害", "proc dmg pct": "触发伤害%", "tree distance": "树木间距", "mana regen": "魔法回复", "tick interval": "跳数间隔", "evasion": "闪避", "aura damage": "光环伤害", "aura damage illusions": "光环伤害（幻象）", "blind pct": "致盲%", "distance per mine": "每颗雷间距", "max live mines": "最大同时雷数", "think interval": "思考间隔", "max step distance": "最大步距", "cast speed bonus": "施法速度加成", "extra hops": "额外弹跳", "hop distance": "弹跳距离", "hop damage pct": "弹跳伤害%", "hop duration pct": "弹跳持续时间%", "pulse interval": "脉冲间隔", "extra bombs": "额外炸弹", "search radius": "搜索半径", "attach detect radius": "附着侦测半径", "max live bombs": "最大同时炸弹数", "launch interval": "发射间隔", "attack rate": "攻击速率", "root duration": "缠绕持续时间", "search interval": "搜索间隔", "bonus health": "生命", "bonus mana": "魔法", "bonus armor": "护甲", "bonus damage": "攻击力", "bonus all stats": "全属性", "bonus strength": "力量", "bonus agility": "敏捷", "bonus intellect": "智力", "bonus health regen": "生命回复", "bonus mana regen": "魔法回复", "bonus spell damage": "法术伤害", "attack damage pct": "攻击力%", "crit chance": "暴击几率", "crit multiplier": "暴击倍率", "spell amp": "法术强度", "bonus attack speed": "攻击速度", "bonus movement speed": "移动速度", "bonus move speed": "移动速度", "bonus evasion": "闪避", "lifesteal pct": "吸血", "status resistance": "状态抗性", "slow resistance": "减速抗性", "hp regen amp": "生命回复增幅", "mana regen multiplier": "魔法回复%", "movement speed percent bonus": "移动速度%", "cast speed pct": "施法速度", "manacost reduction": "耗蓝降低", "bonus physical damage": "物理伤害", "magic resistance": "魔法抗性"}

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


def parse_items_txt(path):
    """解析 Dota scripts/npc/items.txt（CRLF KV 文本）。
    返回 (recipe_cost, item_cost)：
      recipe_cost[item_recipe_*] = int(ItemCost)   —— 图纸售价
      item_cost[item_*]         = int(ItemCost)   —— 物品成本（用于缺 itemdata 时的兜底）
    按 `\\n\\t"NAME"\\n\\t{ ... \\n\\t}` 切块（嵌套块用两个制表符缩进，不会被这个收尾匹配到）。"""
    recipe_cost = {}; item_cost = {}
    if not os.path.exists(path):
        return recipe_cost, item_cost
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r\n", "\n").replace("\r", "\n")
    for m in re.finditer(r'\n\t"([a-z0-9_]+)"\s*\n\t\{(.*?)\n\t\}', text, re.S):
        name = m.group(1); body = m.group(2)
        cm = re.search(r'"ItemCost"\s+"([^"]*)"', body)
        if not cm:
            continue
        val = cm.group(1).strip()
        if not re.fullmatch(r'-?\d+', val):
            continue
        if name.startswith("item_recipe_"):
            recipe_cost[name] = int(val)
        else:
            item_cost[name] = int(val)
    return recipe_cost, item_cost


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


# ---------- 官方 itemdata 详情解析（标准物品） ----------
def _first_val(vals):
    for v in (vals or []):
        if v is not None:
            return v
    return None


def _fmt_num(v):
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else ("%g" % f)
    except (TypeError, ValueError):
        return str(v)


def _is_pct(name, sv):
    n = (name or "").lower()
    return bool(sv.get("is_percentage")) or ("percent" in n) or n.endswith("_pct") or ("chance" in n) or n in ("spell_reduce", "crit_multiplier")


def _stat_label(sv):
    """属性标签：优先 heading_loc（中文或 +$token），空则用字段名映射/原名。"""
    h = re.sub(r"<[^>]+>", "", sv.get("heading_loc") or "").strip()
    name = sv.get("name") or ""
    if h:
        h2 = h.lstrip("+").strip()
        if h2.startswith("$"):
            tok = h2[1:]
            if tok in TOKEN_ZH:
                return TOKEN_ZH[tok]
        if re.search(r"[\u4e00-\u9fff]", h2):
            return h2
    if name in LABELS:
        return LABELS[name]
    if name in EXTRA_LABEL:
        return EXTRA_LABEL[name]
    return name.replace("_", " ")


def load_official(k, idmap):
    """读取 raw/datafeed/itemdata/<id>.json，返回 cost/stats/activeInfo/active/desc/charges。
    拿不到（id 缺失或缓存缺失/损坏）时返回空值，不臆造。"""
    res = {"ok": False, "cost": None, "stats": [], "activeInfo": [], "active": False,
           "desc": "", "charges": ""}
    iid = idmap.get(k)
    if not iid:
        return res
    p = os.path.join(ITEMDATA_DIR, "%s.json" % iid)
    if not os.path.exists(p):
        return res
    try:
        items = json.load(open(p, encoding="utf-8"))["result"]["data"]["items"]
        d = items[0]
    except Exception:
        return res
    res["ok"] = True
    # 价格：优先 item_cost，否则用 gold_costs 合计
    cost = d.get("item_cost") or 0
    if not cost:
        gc = [x for x in (d.get("gold_costs") or []) if isinstance(x, (int, float))]
        cost = int(sum(gc)) if gc else 0
    res["cost"] = int(cost) if cost else None
    sv = d.get("special_values") or []
    vmap = {}
    for s in sv:
        v = _first_val(s.get("values_float"))
        if v is not None and s.get("name"):
            vmap.setdefault(s["name"], v)

    def val_of(nm):
        for s in sv:
            if s.get("name") == nm:
                return _first_val(s.get("values_float"))
        return None

    cd = val_of("AbilityCooldown"); mc = val_of("AbilityManaCost"); cr = val_of("AbilityCastRange")
    if cd not in (None, ""):
        res["activeInfo"].append({"l": "冷却", "v": _fmt_num(cd)})
    if mc not in (None, ""):
        res["activeInfo"].append({"l": "魔法消耗", "v": _fmt_num(mc)})
    if cr not in (None, ""):
        res["activeInfo"].append({"l": "施法距离", "v": _fmt_num(cr)})
    res["active"] = ("主动" in (d.get("desc_loc") or "")) or (cd not in (None, "", 0))

    # 属性：优先"游戏内展示的加成行"（有 heading_loc 或 bonus_* 字段）；若无则回退到全部可解析字段
    primary = [s for s in sv
               if s.get("name") not in TECH_FIELDS and s.get("name") not in NOISE_FIELDS
               and ((s.get("heading_loc") or "").strip() or (s.get("name") or "").startswith("bonus_")
                    or (s.get("name") or "") in EXTRA_LABEL or (s.get("name") or "") in CORE_STAT_FIELDS)]
    if not primary:
        primary = [s for s in sv if s.get("name") not in TECH_FIELDS and s.get("name") not in NOISE_FIELDS]
    for s in primary:
        v = _first_val(s.get("values_float"))
        if v is None:
            continue
        val = _fmt_num(v)
        if _is_pct(s.get("name"), s):
            val += "%"
        res["stats"].append({"l": _stat_label(s), "v": val})

    ic = d.get("item_initial_charges")
    if ic:
        res["charges"] = str(ic)

    # 描述：desc_loc；为空时回退 lore_loc（官方背景文本），再拼 notes_loc
    raw = d.get("desc_loc") or ""
    used_lore = False
    if not raw.strip():
        raw = d.get("lore_loc") or ""
        used_lore = bool(raw.strip())

    def subst(text):
        text = text.replace("<br>", " ").replace("<br/>", " ").replace("\\n", " ")
        text = re.sub(r"<[^>]+>", "", text)

        def rep(m):
            nm = m.group(1)
            if nm in vmap and vmap[nm] not in (None, ""):
                return _fmt_num(vmap[nm])
            return "?"
        text = re.sub(r"%([A-Za-z][A-Za-z0-9_]*)%", rep, text)
        text = text.replace("%%", "%")
        return re.sub(r"\s+", " ", text).strip()

    parts = []
    dd = subst(raw) if raw.strip() else ""
    if dd:
        parts.append(dd)
    notes = [subst(n) for n in (d.get("notes_loc") or []) if n and n.strip()]
    if notes:
        parts.append("备注：" + "；".join(notes))
    res["desc"] = " ".join(parts)
    res["used_lore"] = used_lore
    return res


def main():
    zh = load_tokens(ZH); en = load_tokens(EN)
    il = {}; il_en = {}; il_id = {}
    _id2name = {}; _itemabil = []
    if os.path.exists(ITEMLIST):
        _itemabil = json.load(open(ITEMLIST, encoding="utf-8"))["result"]["data"]["itemabilities"]
        for it in _itemabil:
            il[it["name"]] = it.get("name_loc") or it.get("name_english_loc") or ""
            il_en[it["name"]] = it.get("name_english_loc") or ""
            il_id[it["name"]] = it.get("id")
            _id2name[it.get("id")] = it["name"]
    # 标准物品官方配方候选：item_recipe_<base>.recipes[0].items（id→name）。
    #   是否进入合成树，由下方"判据2"决定：产品本身∈名册 且 全部组件∈名册。
    std_recipe_official = {}
    for it in _itemabil:
        nm = it["name"]
        if not nm.startswith("item_recipe_") or not it.get("recipes"):
            continue
        prod = "item_" + nm[len("item_recipe_"):]
        comps = [_id2name.get(x) for x in (it["recipes"][0].get("items") or [])]
        comps = [c for c in comps if c]
        if comps:
            std_recipe_official[prod] = comps
    blocks = parse_blocks(NLP)
    # 基础物品定义（items.txt）：图纸售价 base_recipe_cost + 物品成本 base_item_cost（兜底用）
    base_recipe_cost, base_item_cost = parse_items_txt(ITEMS_TXT)
    print("items.txt 图纸售价条目:", len(base_recipe_cost), "| 物品成本条目:", len(base_item_cost))
    # 通用图纸图标兜底：addon 图纸无专用图标，复制达贡图纸作通用图标（幂等）
    _gen_src = os.path.join(ROOT, "site", "assets", "items", "item_recipe_dagon.png")
    _gen_dst = os.path.join(ROOT, "site", "assets", "items", "_recipe_generic.png")
    if os.path.exists(_gen_src) and not os.path.exists(_gen_dst):
        shutil.copyfile(_gen_src, _gen_dst)
    # 物品池（权威：dark_carnival_game_mode_item_pool.vdata 解包）与英雄中文名
    POOL_JSON = os.path.join(ROOT, "raw", "npc", "dark_carnival_item_pool.json")
    HEROES = {}
    _hp = os.path.join(ROOT, "site", "data_heroes.js")
    if os.path.exists(_hp):
        HEROES = json.loads(open(_hp, encoding="utf-8").read().split("window.HERO_DATA = ")[1].rstrip(";\n"))
    pools = json.load(open(POOL_JSON, encoding="utf-8")) if os.path.exists(POOL_JSON) else []
    item2heroes = {}
    for _hpk in pools:
        for _it in _hpk["items"]:
            item2heroes.setdefault(_it, []).append({"key": _hpk["key"], "zh": _hpk["zh"], "group": "基础"})
        for _it in _hpk["antiques"]:
            item2heroes.setdefault(_it, []).append({"key": _hpk["key"], "zh": _hpk["zh"], "group": "古董"})
    ROSTER = set()
    _lv = os.path.join(ROOT, "raw", "npc", "npc_items_levels_override.txt")
    if os.path.exists(_lv):
        for _ln in open(_lv, encoding="utf-8", errors="replace"):
            _m = re.match(r'^\t"([a-z0-9_]+)"\s*$', _ln)
            if _m: ROSTER.add(_m.group(1))

    # 判据2：标准物品有官方配方，且产品本身∈名册 且 全部组件∈名册 → 才承认其配方关系
    std_child = {}
    for _prod, _comps in std_recipe_official.items():
        if _prod in ROSTER and all(_c in ROSTER for _c in _comps):
            std_child[_prod] = _comps

    def name_of(k):
        b = f"dota_tooltip_ability_{k}".lower()
        return zh.get(b) or il.get(k) or en.get(b) or NAME_ZH.get(k) or k

    # 分级物品（达贡之神力 / 死灵书）各级在 itemlist 的 name_loc 往往同名；按 key 尾号补级别后缀
    TIER_LEVELS = {
        "item_dagon": ("达贡之神力", 1), "item_dagon_2": ("达贡之神力", 2),
        "item_dagon_3": ("达贡之神力", 3), "item_dagon_4": ("达贡之神力", 4), "item_dagon_5": ("达贡之神力", 5),
        "item_necronomicon": ("死灵书", 1), "item_necronomicon_2": ("死灵书", 2), "item_necronomicon_3": ("死灵书", 3),
    }
    def disp_name(k):
        if k in TIER_LEVELS:
            return f"{TIER_LEVELS[k][0]}·{TIER_LEVELS[k][1]}级"
        return name_of(k)

    SPECIAL_PH = {"current_level": "（当前等级）", "bonus_selected_stat": "所选属性",
                  "bonus_selected_health": "所选生命", "bonus_selected_mana": "所选魔法",
                  "bonus_selected_value": "所选数值"}
    def av_map(buf):
        m = {}
        text = "\n".join(buf)
        idx = text.lower().find('"abilityvalues"')
        seg = text[idx:] if idx >= 0 else text
        for mm in re.finditer(r'"([A-Za-z0-9_]+)"\s*\{\s*"value"\s*"([^"]*)"', seg):
            m[mm.group(1).lower()] = fmt_num(mm.group(2))
        for mm in re.finditer(r'"([A-Za-z0-9_]+)"\s+"([0-9.\-]+(?:[ ][0-9.\-]+)*)"', seg):
            f = mm.group(1).lower()
            if f in ("value", "01"): continue
            m.setdefault(f, fmt_num(mm.group(2)))
        return m
    def subst_desc(desc, buf):
        av = av_map(buf)
        def rep(mm):
            name = mm.group(1).lower()
            if name in av and av[name] != "": return av[name]
            if name in SPECIAL_PH: return SPECIAL_PH[name]
            return "?"
        out = re.sub(r'%([A-Za-z][A-Za-z0-9_]*)%', rep, desc)
        out = out.replace("%%", "%")
        return out
    def desc_of(k):
        b = f"dota_tooltip_ability_{k}_description".lower()
        raw = clean(zh.get(b) or "")
        if not raw: return ""
        return subst_desc(raw, blocks.get(k, []))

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

    # 配方：product -> [ [组件...], ... ] ；recipe_cost：配方合成费
    #   只认本模式插件里 ItemRecipe=1 且带 ItemResult 的 item_recipe_*（禁用配方无 ItemResult，自然排除）
    recipes = {}
    recipe_cost = {}
    for k, buf in blocks.items():
        if not k.startswith("item_recipe_"): continue
        if get_field(buf, "ItemRecipe") != "1": continue
        res = get_field(buf, "ItemResult")
        if not res: continue
        alts = []
        inreq = False; depth = 0
        for ln in buf:
            s = ln.strip()
            if s.lower() == '"itemrequirements"': inreq = True; depth = 0; continue
            if not inreq: continue
            depth += s.count("{") - s.count("}")
            m = re.match(r'^"[0-9]{2}"\s+"([^"]+)"$', s)
            if m:
                comps = [part.strip() for part in re.split(r'[;,]', m.group(1)) if part.strip()]
                # 组件名尾部 "*"（如 item_necronomicon_3* = 3 级及以上）归一为物品基本名
                comps = [(c[:-1] if c.endswith("*") else c) for c in comps]
                if comps: alts.append(comps)   # 每个编号=一套备选配方（多选一）
            if depth < 0: inreq = False
        if alts:
            recipes[res] = alts
            rc = get_field(buf, "ItemCost")
            if rc is not None and rc.isdigit(): recipe_cost[res] = int(rc)

    # 配方组件集合（用于判定"被引用"，非孤儿）
    recipe_components = set()
    for _alts in recipes.values():
        for _alt in _alts:
            for _c in _alt: recipe_components.add(_c)

    # 合成树：判据1（本模式插件配方 products）+ 判据2（通过校验的标准官方配方）
    tree_groups = {}
    for _k, _g in recipes.items():
        tree_groups.setdefault(_k, _g)
    for _k, _comps in std_child.items():
        tree_groups.setdefault(_k, [_comps])
    # 分级物品（达贡/死灵书）即使组件不在名册，也用官方配方纳入合成树，便于逐级点开/父级反查
    for _k in TIER_LEVELS:
        if _k not in tree_groups and _k in std_recipe_official:
            _c = [x for x in std_recipe_official[_k] if not x.startswith("item_recipe_")]
            if _c:
                tree_groups[_k] = [_c]
    # 反向父级：材料 -> 成品集合（遍历所有成品的全部备选方案）
    from collections import defaultdict as _dd0
    _parent_map = _dd0(set)
    for _prod, _groups in tree_groups.items():
        for _grp in _groups:
            for _comp in _grp:
                _parent_map[_comp].add(_prod)

    RECIPE_GENERIC_ICON = "assets/items/_recipe_generic.png"

    def _chip(k):
        # 图标若未提取则留空（前端渲染占位，避免 404）；名称按级别后缀
        ico = ""
        if os.path.exists(os.path.join(ROOT, "site", "assets", "items", safe(k) + ".png")):
            ico = "assets/items/" + safe(k) + ".png"
        return {"key": k, "zh": disp_name(k), "icon": ico}

    def _first_comps(k):
        """产品的首套配方组件：优先插件/已校验标准配方（tree_groups），
        否则回退到 itemlist 的官方配方（std_recipe_official，用于组件不在名册而未被收的口径）。"""
        groups = tree_groups.get(k) or []
        if groups:
            return groups[0]
        if k in std_recipe_official:
            return std_recipe_official[k]
        return []

    def _recipe_icon(rk):
        if os.path.exists(os.path.join(ROOT, "site", "assets", "items", safe(rk) + ".png")):
            return "assets/items/" + safe(rk) + ".png"
        return RECIPE_GENERIC_ICON

    def recipe_chip(k):
        """为有配方的产品生成图纸 chip：{zh, icon, cost}；无配方返回 None。
        规则：
          - 首套组件里若有以 item_recipe_ 开头的组件 rk → 图纸=该 rk；
            cost=base_recipe_cost[rk]（addon 图纸改用 blocks 的 ItemCost）；
            zh=name_of(rk)（通常"图纸（达贡之神力）"，空则"图纸"）。
          - 否则（配方费直接挂在产品上）→ cost=recipe_cost[k] 或 base_recipe_cost['item_recipe_'+base]；
            zh='图纸（<产品名>）'，图标通用。"""
        if k not in tree_groups and k not in std_recipe_official:
            return None
        # 取原始官方配方（含 item_recipe_* 组件）判断图纸与其售价；tree_groups 里的分级配方已剔除图纸组件
        comps = std_recipe_official.get(k) or _first_comps(k)
        rk = next((c for c in comps if c.startswith("item_recipe_")), None)
        if rk:
            cost = base_recipe_cost.get(rk)
            if rk in blocks:
                v = get_field(blocks[rk], "ItemCost")
                if v is not None and v.strip().isdigit():
                    cost = int(v)
            nm = name_of(rk)
            zh = nm if (nm and nm != rk) else "图纸"
            return {"zh": zh, "icon": _recipe_icon(rk), "cost": cost}
        # 无图纸组件：配方费挂在产品本身
        cost = recipe_cost.get(k)
        base = k[len("item_"):] if k.startswith("item_") else k
        base_rk = "item_recipe_" + base
        if cost is None:
            cost = base_recipe_cost.get(base_rk)
        # 若存在同名图纸物品，优先用其图标（如 item_dagon ← item_recipe_dagon），否则通用图标
        ico = _recipe_icon(base_rk) if (base_rk in base_recipe_cost or base_rk in blocks) else RECIPE_GENERIC_ICON
        return {"zh": "图纸（" + name_of(k) + "）", "icon": ico, "cost": cost}

    def children_of(k):
        """下级/合成材料：取首套备选方案的组件（多套由 recipe 分组展示）。
        排除 item_recipe_*（图纸由 recipeChip 体现，避免与图纸重复）。
        对在 gallery 的产品，tree_groups 缺失时回退 std_recipe_official（组件不在名册也允许展示）。"""
        groups = tree_groups.get(k) or []
        if groups:
            comps = groups[0]
        elif k in std_recipe_official:
            comps = std_recipe_official[k]
        else:
            return []
        seen = set(); out = []
        for comp in comps:
            if comp.startswith("item_recipe_"): continue
            if comp in seen: continue
            seen.add(comp); out.append(_chip(comp))
        return out

    def parents_of(k):
        """上级/可合成为：反向得到哪些成品把它当材料。"""
        return [_chip(p) for p in sorted(_parent_map.get(k, []))]

    # 全局限时特惠池（对所有英雄开放；/tmp 解包 dark_carnival_game_mode.vdata 的 m_LimitedTimeOfferItems）
    LIMITED_JSON = os.path.join(ROOT, "raw", "npc", "dark_carnival_limited_time_items.json")
    limited = set()
    if os.path.exists(LIMITED_JSON):
        try: limited = set(json.load(open(LIMITED_JSON, encoding="utf-8")))
        except Exception: limited = set()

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
        has_recipe = k in recipes
        neutral = ("neutral_box" in model)
        # 只保留真实可获得的装备：古董 / 可合成 / 可商店购买；其余（活动道具/拾取物等）排除
        usable = bool(antique or has_recipe or purch)
        if not usable:
            continue
        if antique: cat = "古董"
        elif has_recipe: cat = "可合成"
        elif purch: cat = "商店"
        else: cat = "其它"
        if not cost and k in recipe_cost: cost = recipe_cost[k]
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
            if lab:
                _lz = FIELD_ZH.get(lab.strip().lower())
                if _lz: lab = _lz
            passive.append({"l": lab, "v": vv})
        cd = get_field(buf, "AbilityCooldown"); mc = get_field(buf, "AbilityManaCost"); cr = get_field(buf, "AbilityCastRange")
        if active:
            if cd: active_info.append({"l": "冷却", "v": cd})
            if mc: active_info.append({"l": "魔法消耗", "v": mc})
            if cr: active_info.append({"l": "施法距离", "v": cr})
        rec = []
        for alt in tree_groups.get(k, []):
            grp = []
            for comp in alt:
                grp.append({"key": comp, "zh": name_of(comp), "icon": "assets/items/" + safe(comp) + ".png"})
                manifest[comp] = icon_vtex(comp)
            rec.append(grp)
        manifest[k] = icon_vtex(k)
        _heroes_here = item2heroes.get(k, [])
        _in_roster = (k in ROSTER)
        _srcs = []
        if _heroes_here: _srcs.append("英雄商店候选")
        if k in limited: _srcs.append("限时特惠（全英雄）")
        if k in tree_groups: _srcs.append("可合成")
        _unverified = (len(_srcs) == 0) and (not _in_roster) and (k not in recipe_components)
        data.append({
            "key": k, "zh": name_of(k), "en": en.get(f"dota_tooltip_ability_{k}".lower(), "") or k,
            "cost": cost, "category": cat, "quality": quality or "",
            "active": active, "activeInfo": active_info, "stats": passive,
            "recipe": rec, "disassemble": disassemble, "excludeCraftable": exclude_craft,
            "charges": charges or "", "desc": desc_of(k),
            "icon": "assets/items/" + safe(k) + ".png",
            "children": children_of(k), "parents": parents_of(k), "recipeChip": recipe_chip(k),
            "upgrade": ("可被「物品强化」放大：被动数值/主动数值按 25/50/75/100% 提升；可附带 +1 充能。" if _in_roster else ""),
            "source": (" · ".join(_srcs) if _srcs else ("未验证" if _unverified else "—")),
            "sources": _srcs, "heroPool": _heroes_here, "inRoster": _in_roster, "unverified": _unverified,
        })

    # ---- 补收标准物品 ----
    #   A) 全局限时特惠池（28 件含标准鞋）
    #   B) 英雄池并集中出现、但图鉴未收录的标准物品（约 27 件，如雷神之锤/蝴蝶/撒旦…）
    #   均用 raw/datafeed/itemdata 官方缓存填 cost/stats/desc；拿不到的留空、不自造。
    _have = set(e["key"] for e in data)
    _std_keys = [k for k in limited if k not in _have]
    for k in ("item_boots_of_bearing", "item_tranquil_boots"):
        if k not in _have and k not in _std_keys:
            _std_keys.append(k)
    _added_union = []
    for k in sorted(item2heroes.keys()):
        if k in _have or k in _std_keys:
            continue
        if k.startswith("item_dc_") or "relic" in k:
            continue  # 仅补标准基础物品
        _std_keys.append(k)
        _added_union.append(k)
    _missing_itemdata = []
    for k in _std_keys:
        _in_roster = (k in ROSTER)
        _srcs = []
        if item2heroes.get(k): _srcs.append("英雄商店候选")
        if k in limited: _srcs.append("限时特惠（全英雄）")
        if k in tree_groups: _srcs.append("可合成")
        if not _srcs and _in_roster:
            # 名册内的标准物品，无池/限时/自定义配方渠道：按"标准商店 / 合成"获得
            _srcs.append("标准商店")
        rec = []
        for alt in tree_groups.get(k, []):
            grp = []
            for comp in alt:
                grp.append({"key": comp, "zh": name_of(comp), "icon": "assets/items/" + safe(comp) + ".png"})
                manifest[comp] = icon_vtex(comp)
            rec.append(grp)
        manifest[k] = icon_vtex(k)
        _off = load_official(k, il_id)
        if not _off["ok"]:
            _missing_itemdata.append(k)
        _unverified = (len(_srcs) == 0) and (not _in_roster)
        data.append({
            "key": k, "zh": il.get(k) or NAME_ZH.get(k) or k, "en": il_en.get(k) or "",
            "cost": _off["cost"], "category": "标准物品", "quality": "",
            "active": _off["active"], "activeInfo": _off["activeInfo"], "stats": _off["stats"],
            "recipe": rec, "disassemble": False, "excludeCraftable": False,
            "charges": _off["charges"], "desc": _off["desc"],
            "icon": "assets/items/" + safe(k) + ".png",
            "children": children_of(k), "parents": parents_of(k), "recipeChip": recipe_chip(k),
            "upgrade": ("可被「物品强化」放大：被动数值/主动数值按 25/50/75/100% 提升；可附带 +1 充能。" if _in_roster else ""),
            "source": (" · ".join(_srcs) if _srcs else "未验证"),
            "sources": _srcs, "heroPool": (item2heroes.get(k, []) or []), "inRoster": _in_roster, "unverified": _unverified,
        })

    # ---- 补收模式名册（levels_override）其余标准物品 ----
    #   差集 = 名册 − 现有图鉴；全部为标准物品（itemlist 可查）。zh=官方 name_loc，
    #   category=标准物品；sources：英雄池候选 / 否则标准商店；仅本模式配方产物才加"可合成"。
    _have2 = set(e["key"] for e in data)
    _roster_missing = [k for k in sorted(ROSTER) if k not in _have2]
    _miss_missing_itemdata = []
    for k in _roster_missing:
        _ch = children_of(k); _pa = parents_of(k)
        _is_product = (k in tree_groups)
        _srcs = []
        if item2heroes.get(k):
            _srcs.append("英雄商店候选")
        else:
            _srcs.append("标准商店")
        if _is_product:
            _srcs.append("可合成")
        rec = []
        for alt in (tree_groups.get(k) or []):
            grp = []
            for comp in alt:
                grp.append(_chip(comp))
                manifest.setdefault(comp, icon_vtex(comp))
            rec.append(grp)
        manifest[k] = icon_vtex(k)
        _off = load_official(k, il_id)
        if not _off["ok"]:
            _miss_missing_itemdata.append(k)
        data.append({
            "key": k, "zh": il.get(k) or NAME_ZH.get(k) or k, "en": il_en.get(k) or "",
            "cost": _off["cost"], "category": "标准物品", "quality": "",
            "active": _off["active"], "activeInfo": _off["activeInfo"], "stats": _off["stats"],
            "recipe": rec, "disassemble": False, "excludeCraftable": False,
            "charges": _off["charges"], "desc": _off["desc"],
            "icon": "assets/items/" + safe(k) + ".png",
            "children": _ch, "parents": _pa, "recipeChip": recipe_chip(k),
            "upgrade": "可被「物品强化」放大：被动数值/主动数值按 25/50/75/100% 提升；可附带 +1 充能。",
            "source": " · ".join(_srcs), "sources": _srcs,
            "heroPool": (item2heroes.get(k, []) or []), "inRoster": True, "unverified": False,
        })


    # ---- 补收达贡之神力升级链（item_dagon / _2 / _3 / _4），便于合成树逐级点开 ----
    #   用 itemlist 的 name_loc（级别后缀由 disp_name 生成）+ 已提取图标（存在才纳入，缺图标留灰置 chip）+ items.txt 成本兜底。
    _have3 = set(e["key"] for e in data)
    _tier_added = []; _tier_skipped = []
    for k in ("item_dagon", "item_dagon_2", "item_dagon_3", "item_dagon_4",
              "item_necronomicon", "item_necronomicon_2", "item_necronomicon_3"):
        if k in _have3:
            continue
        _icon_ok = os.path.exists(os.path.join(ROOT, "site", "assets", "items", safe(k) + ".png"))
        if not _icon_ok:
            # 缺图标 → 不纳入图鉴（树上会以灰置 chip 呈现），记入报告
            _tier_skipped.append(k)
            continue
        _off = load_official(k, il_id)
        _cost = _off["cost"] if _off["cost"] is not None else base_item_cost.get(k)
        _srcs = ["可合成"] if (k in tree_groups or k in std_recipe_official) else []
        data.append({
            "key": k, "zh": disp_name(k), "en": il_en.get(k) or "",
            "cost": _cost, "category": "标准物品", "quality": "",
            "active": _off["active"], "activeInfo": _off["activeInfo"], "stats": _off["stats"],
            "recipe": [], "disassemble": False, "excludeCraftable": False,
            "charges": _off["charges"], "desc": _off["desc"],
            "icon": "assets/items/" + safe(k) + ".png",
            "children": children_of(k), "parents": parents_of(k), "recipeChip": recipe_chip(k),
            "upgrade": "", "source": (" · ".join(_srcs) if _srcs else "标准商店"),
            "sources": _srcs, "heroPool": [], "inRoster": (k in ROSTER), "unverified": False,
        })
        manifest[k] = icon_vtex(k)
        _tier_added.append(k)
    print("层级补收(达贡/死灵书):", _tier_added, "| 缺图标未纳入(树上灰置):", _tier_skipped)


    # ---- 剔除与 DC 版同名的“标准版”重复项（模式内玩家只见到一个；标准版是我早前同名分列时误加）----
    from collections import defaultdict as _dd2
    _byzh = _dd2(list)
    for _e in data: _byzh[_e["zh"]].append(_e)
    _dup = set()
    for _zh, _arr in _byzh.items():
        _hasdc = any(e["key"].startswith("item_dc_") for e in _arr)
        _std = [e for e in _arr if not e["key"].startswith("item_dc_")]
        if _hasdc and _std:
            for e in _std: _dup.add(e["key"])
    if _dup:
        data = [e for e in data if e["key"] not in _dup]
        for _e in data:
            _e["recipe"] = [[c for c in alt if c["key"] not in _dup] for alt in (_e.get("recipe") or [])]
            _e["recipe"] = [alt for alt in _e["recipe"] if alt]
            _e["children"] = [c for c in (_e.get("children") or []) if c["key"] not in _dup]
            _e["parents"]  = [c for c in (_e.get("parents")  or []) if c["key"] not in _dup]
    print("剔除与DC版同名的标准重复项:", len(_dup), sorted(_dup))

    # ---- 可获得集合：种子=英雄商店池∪限时特惠；闭包=递归配方组件 ----
    #   图鉴 = 池∪限时 + 其配方所需组件(递归闭包)；非配方材料的模式外成品(如恐鳌之心)排除。
    _childmap = {}
    for _prod, _comps in std_recipe_official.items():
        _childmap.setdefault(_prod, set()).update(_comps)
    for _prod, _alts in tree_groups.items():
        for _alt in _alts:
            _childmap.setdefault(_prod, set()).update(_alt)
    _seed = set(item2heroes.keys()) | set(limited)
    _closure = set(_seed); _stack = list(_seed)
    while _stack:
        _x = _stack.pop()
        for _c in _childmap.get(_x, ()):
            if _c not in _closure:
                _closure.add(_c); _stack.append(_c)
    _before = len(data)
    data = [e for e in data if e["key"] in _closure]
    # 缺图标的达贡层级不纳入图鉴，但保留其 key，使上层可渲染为灰置 chip（不点击）
    _allowed = set(e["key"] for e in data) | set(_tier_skipped)
    for _e in data:
        _e["children"] = [c for c in (_e.get("children") or []) if c["key"] in _allowed]
        _e["parents"]  = [c for c in (_e.get("parents")  or []) if c["key"] in _allowed]
        _e["recipe"] = [[c for c in alt if c["key"] in _allowed] for alt in (_e.get("recipe") or [])]
        _e["recipe"] = [alt for alt in _e["recipe"] if alt]
    print("可获得集合(池+组件闭包): 保留", len(data), "/", _before, "| 剔除(模式外成品):", _before-len(data))

    # ---- 同名分列：DC 改版与标准版同名时加后缀 ----
    from collections import defaultdict as _dd
    _byname = _dd(list)
    for e in data: _byname[e["zh"]].append(e)
    for _zh, _grp in _byname.items():
        if len(_grp) < 2: continue
        _has_dc = any(e["key"].startswith("item_dc_") for e in _grp)
        _has_std = any(not e["key"].startswith("item_dc_") for e in _grp)
        if _has_dc and _has_std:
            for e in _grp:
                e["zh"] = e["zh"] + ("（DC改版）" if e["key"].startswith("item_dc_") else "（标准）")

    # 分级物品（达贡/死灵书）各级显示名：按 key 尾号统一加级别后缀
    for e in data:
        if e["key"] in TIER_LEVELS:
            e["zh"] = disp_name(e["key"])

    # 芯片显示名与图鉴最终名对齐（DC/标准同名分列后，children/parents 芯片同步后缀）
    _zh_by_key = {e["key"]: e["zh"] for e in data}
    for _e in data:
        for _grp in _e.get("recipe", []):
            for _c in _grp:
                if _c["key"] in _zh_by_key: _c["zh"] = _zh_by_key[_c["key"]]
        for _c in _e.get("children", []):
            if _c["key"] in _zh_by_key: _c["zh"] = _zh_by_key[_c["key"]]
        for _c in _e.get("parents", []):
            if _c["key"] in _zh_by_key: _c["zh"] = _zh_by_key[_c["key"]]

    # ---- 官网商店分类（raw/datafeed/itemscategory.json）：为每件物品补 shopGroup / shopCat ----
    #   basic=基础分类、upgrade=合成分类（cat 为 消耗品/属性/装备/其它/神秘商店 与
    #   配件/辅助/法器/防具/兵刃/宝物）。映射不到的 DC / 本模式专属物品归「本模式 / 本模式专属」。
    ITEMCATEGORY = os.path.join(ROOT, "raw", "datafeed", "itemscategory.json")
    _cat_map = {}
    if os.path.exists(ITEMCATEGORY):
        _ic = json.load(open(ITEMCATEGORY, encoding="utf-8"))
        for _grp_key, _grp_name in (("basic", "基础分类"), ("upgrade", "合成分类")):
            for _sec in _ic.get(_grp_key, []):
                _cat = _sec.get("cat") or ""
                for _ik in _sec.get("items", []):
                    if _ik not in _cat_map:
                        _cat_map[_ik] = (_grp_name, _cat)
    _re_num = re.compile(r"_\d+$")
    def _cat_of(_k):
        if _k in _cat_map: return _cat_map[_k]
        # DC 改版别名：item_dc_X -> item_X（如 宽容之靴DC改版 -> 标准宽容之靴 的分类）
        if _k.startswith("item_dc_"):
            _b = "item_" + _k[len("item_dc_"):]
            if _b in _cat_map: return _cat_map[_b]
            _b2 = _re_num.sub("", _b)
            if _b2 in _cat_map: return _cat_map[_b2]
        # 等级变体别名：item_dagon_5 -> item_dagon
        return _cat_map.get(_re_num.sub("", _k))
    for _e in data:
        if _e.get("category") == "古董":
            _sg, _sc = "古董", "古董"
        else:
            _r = _cat_of(_e["key"])
            if _r:
                _sg, _sc = _r
            elif _e.get("recipe") or ("可合成" in (_e.get("sources") or [])):
                _sg, _sc = "合成分类", "其它"
            else:
                _sg, _sc = "基础分类", "其它"
        _e["shopGroup"] = _sg
        _e["shopCat"] = _sc

    data.sort(key=lambda x: (-(x["cost"] or 0), x["category"], x["zh"]))

    # 确保合成树 / 配方引用的所有图标都纳入待解码清单
    for _e in data:
        manifest.setdefault(_e["key"], icon_vtex(_e["key"]))
        for _r in _e.get("recipe", []):
            for _c in _r:
                manifest.setdefault(_c["key"], icon_vtex(_c["key"]))
        for _c in _e.get("children", []):
            manifest.setdefault(_c["key"], icon_vtex(_c["key"]))
        for _p in _e.get("parents", []):
            manifest.setdefault(_p["key"], icon_vtex(_p["key"]))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 自动生成：装备图鉴（真实字段+官方中文名；图标见 assets/items）。\n")
        f.write("window.ITEM_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    with open(MANIFEST, "w", encoding="utf-8") as f:
        for k, v in sorted(manifest.items()):
            f.write(f"{k}\t{v}\n")
    # 输出英雄物品池（供"按英雄查看"）
    pools_out = []
    for _hpk in pools:
        pools_out.append({
            "key": _hpk["key"], "zh": _hpk["zh"],
            "items": [{"key": i, "zh": name_of(i), "icon": "assets/items/" + safe(i) + ".png"} for i in _hpk["items"]],
            "antiques": [{"key": i, "zh": name_of(i), "icon": "assets/items/" + safe(i) + ".png"} for i in _hpk["antiques"]],
            "souvenirs": _hpk.get("souvenirs", []), "flex": _hpk.get("flex", []),
        })
    POOLS_OUT = os.path.join(ROOT, "site", "data_item_pools.js")
    with open(POOLS_OUT, "w", encoding="utf-8") as f:
        f.write("// 自动生成：英雄物品池（来自 item_pool.vdata）。\n")
        f.write("window.ITEM_POOLS = ")
        json.dump(pools_out, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    from collections import Counter as _C
    _srcc = _C()
    for _e in data:
        for _s in _e.get("sources", []): _srcc[_s] += 1
        if _e.get("unverified"): _srcc["未验证"] += 1
    print("装备:", len(data), "| 图标:", len(manifest), "| 来源:", dict(_srcc), "| unverified:", sum(1 for x in data if x.get("unverified")), "| 英雄池:", len(pools_out))
    _miss_cat = [e["key"] for e in data if not e.get("shopGroup") or not e.get("shopCat")]
    _grp_count = {}
    for _e in data:
        _grp_count[_e.get("shopGroup")] = _grp_count.get(_e.get("shopGroup"), 0) + 1
    print("商店分组缺失:", _miss_cat, "| 三组物品数:", {k: _grp_count.get(k, 0) for k in ("基础分类", "合成分类", "本模式")})
    _catc = {}
    for _e in data:
        _k = (_e.get("shopGroup"), _e.get("shopCat"))
        _catc[_k] = _catc.get(_k, 0) + 1
    print("分组明细:", {f"{g}/{c}": n for (g, c), n in _catc.items()})
    _std = [e for e in data if e.get("category") == "标准物品"]
    print("图鉴总数:", len(data), "| 标准物品条数:", len(_std), "| 补收名单数:", len(_added_union))
    print("标准物品 有价格:", sum(1 for e in _std if e.get("cost")), "/", len(_std),
          "| 有属性:", sum(1 for e in _std if e.get("stats")),
          "| 有描述:", sum(1 for e in _std if (e.get("desc") or "").strip()))
    print("补收名单:", _added_union)
    if _missing_itemdata:
        print("无 itemdata（留空）:", _missing_itemdata)
    if _miss_missing_itemdata:
        print("名册补收 无 itemdata（留空）:", _miss_missing_itemdata)
    print("名册补收:", len(_roster_missing), "| 有 children:", sum(1 for e in data if e.get("children")),
          "| 有 parents:", sum(1 for e in data if e.get("parents")))
    _mm = [e for e in data if e["key"] == "item_mask_of_madness"]
    if _mm:
        _m = _mm[0]
        print("疯狂面具:", _m["zh"], "| children:", [c["zh"] for c in _m.get("children", [])],
              "| parents:", [p["zh"] for p in _m.get("parents", [])], "| cost:", _m["cost"], "| sources:", _m["sources"])
    _boots = [e for e in data if e["key"] == "item_boots"]
    if _boots:
        print("靴子 parents:", [p["zh"] for p in _boots[0].get("parents", [])][:15])
    for _k in ("item_boots_of_bearing", "item_dc_boots_of_bearing", "item_tranquil_boots", "item_dc_tranquil_boots"):
        for _e in data:
            if _e["key"] == _k:
                print("  ", _k, "| zh=", _e["zh"], "| sources=", _e["sources"], "| heroPool=", len(_e["heroPool"]), "| inRoster=", _e["inRoster"], "| cost=", _e["cost"], "| stats=", len(_e["stats"]))

    # ---- 合成树自检（判据1：插件配方 / 判据2：标准官方配方且产品+组件均在名册） ----
    print("=== 合成树自检 ===")
    print("有效配方产品数:", len(tree_groups), "| 判据1插件:", len(recipes), "| 判据2标准:", len(std_child))
    print("有 children:", sum(1 for e in data if e.get("children")),
          "| 有 parents:", sum(1 for e in data if e.get("parents")),
          "| sources含可合成:", sum(1 for e in data if "可合成" in (e.get("sources") or [])))
    _byk = {e["key"]: e for e in data}
    def _desc(k):
        e = _byk.get(k)
        if not e:
            return "（不在图鉴）"
        return {"zh": e["zh"], "children": [c["key"] for c in (e.get("children") or [])],
                "parents": [p["key"] for p in (e.get("parents") or [])],
                "recipe_alts": len(e.get("recipe") or []), "sources": e.get("sources")}
    for _k in ("item_mjollnir", "item_boots_of_bearing", "item_dagon_5", "item_dc_trident", "item_boots"):
        print("自检", _k, "=>", _desc(_k))


if __name__ == "__main__":
    main()

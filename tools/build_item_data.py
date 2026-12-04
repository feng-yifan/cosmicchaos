#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成装备图鉴数据 site/data_items.js（window.ITEM_DATA）。

数据来源（只读，不修改）：
  raw/npc/npc_items_custom.txt                       KeyValues 物品定义
  raw/localization/dark_carnival_game_mode_schinese.txt  中文名称/描述/字段标签
  raw/localization/dark_carnival_game_mode_english.txt   英文名称（可选，取不到回退 key）

可重复运行：python3 tools/build_item_data.py
输出：site/data_items.js
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS_FILE = os.path.join(ROOT, "raw", "npc", "npc_items_custom.txt")
ZH_FILE = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_schinese.txt")
EN_FILE = os.path.join(ROOT, "raw", "localization", "dark_carnival_game_mode_english.txt")
OUT_FILE = os.path.join(ROOT, "site", "data_items.js")

# 排除的非装备条目（key 子串，小写匹配）
EXCLUDE_SUBSTRINGS = ["recipe", "socket_tool", "enchantment", "activator", "pickup", "potion", "bag_of_gold"]

# AbilityValues 字段 → 内置中文标签（取不到本地化标签时使用）
FIELD_LABELS = {
    "bonus_damage": "攻击力",
    "bonus_all_stats": "全属性",
    "bonus_health": "生命",
    "bonus_armor": "护甲",
    "bonus_move_speed": "移动速度",
    "bonus_attack_speed": "攻击速度",
    "bonus_mana": "魔法",
    "bonus_health_regen": "生命回复",
    "bonus_mana_regen": "魔法回复",
    "bonus_strength": "力量",
    "bonus_agility": "敏捷",
    "bonus_intelligence": "智力",
    "crit_chance": "暴击几率",
    "crit_multiplier": "暴击倍率",
    "bonus_evasion": "闪避",
    "bonus_spell_damage": "法术伤害",
    "attack_damage_pct": "攻击力%",
    "life_steal": "吸血",
    # 常见补充
    "bonus_attack_damage": "攻击力",
    "magic_resistance": "魔法抗性",
    "movement_speed_percent_bonus": "移动速度%",
    "spell_amp": "技能增强",
    "status_resistance": "状态抗性",
    "slow_resistance": "减速抗性",
    "hp_regen_amp": "生命回复增强",
    "mana_regen_multiplier": "魔法回复%",
    "attack_range_bonus": "攻击距离",
    "bonus_attack_range": "攻击距离",
    "cast_speed_pct": "施法速度%",
    "cooldown_reduction": "冷却缩减",
    "damage": "伤害",
    "cast_range_bonus": "施法距离",
    "mana_cost_tooltip": "魔法消耗",
    "damage_per_level": "每级伤害",
    "cast_range_bonus_per_level": "每级施法距离",
    # 常见字段补充（实际 AbilityValues 中出现的写法）
    "bonus_intellect": "智力",
    "bonus_int": "智力",
    "bonus_str": "力量",
    "bonus_agi": "敏捷",
    "bonus_hp": "生命",
    "bonus_movement_speed": "移动速度",
    "bonus_move_speed_pct": "移动速度%",
    "bonus_hp_regen": "生命回复",
    "bonus_regen": "生命回复",
    "hp_regen": "生命回复",
    "mana_regen": "魔法回复",
    "spell_lifesteal": "法术吸血",
    "evasion": "闪避",
    "max_health": "最大生命",
    "magic_resist": "魔法抗性",
    "status_resist": "状态抗性",
    "attack_speed": "攻击速度",
    "damage_block": "伤害格挡",
    "radius": "范围",
    "aoe_bonus": "范围加成",
    "duration": "持续时间",
    "stun_duration": "眩晕持续时间",
    "slow_duration": "减速持续时间",
    "knockback_duration": "击退持续时间",
    "knockback_distance": "击退距离",
    "manacost_reduction": "魔法消耗降低",
    "cooldown_reduction_pct": "冷却缩减%",
    "bonus_magical_armor": "魔法护甲",
    "heal_amount": "治疗量",
    "bonus_physical_damage": "物理伤害",
    "bonus_damage_per_kill": "每次击杀攻击力",
    "attack_range": "攻击距离",
    "movespeed": "移动速度",
    "movement_speed": "移动速度",
    "attack_rate": "攻击频率",
    "count": "数量",
}


def read_text(path):
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


# ---------- KeyValues 解析 ----------
TOKEN_RE = re.compile(r'"(?:[^"\\]|\\.)*"|[{}]|[^\s{}"]+')


def tokenize(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in " \t\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == '"':
            j = i + 1
            buf = []
            while j < n:
                if text[j] == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if text[j] == '"':
                    break
                buf.append(text[j])
                j += 1
            out.append(("str", "".join(buf)))
            i = j + 1
            continue
        if c == "{":
            out.append(("{", "{"))
            i += 1
            continue
        if c == "}":
            out.append(("}", "}"))
            i += 1
            continue
        j = i
        while j < n and text[j] not in ' \t\n{}"':
            j += 1
        out.append(("word", text[i:j]))
        i = j
    return out


def parse_kv(tokens):
    """把 token 列表解析为嵌套 dict；返回 (root_dict, pos)。"""
    root = {}
    stack = [root]
    i = 0
    n = len(tokens)
    while i < n:
        typ, val = tokens[i]
        if typ == "}":
            if len(stack) > 1:
                stack.pop()
            i += 1
            continue
        if typ in ("str", "word"):
            key = val
            # 形如 key { ... } 或 key value
            if i + 1 < n:
                nxt_typ, nxt_val = tokens[i + 1]
                if nxt_typ == "{":
                    new = {}
                    stack[-1][key] = new
                    stack.append(new)
                    i += 2
                    continue
                else:
                    stack[-1][key] = nxt_val
                    i += 2
                    continue
            i += 1
            continue
        i += 1
    return root


# ---------- 本地化 ----------
def load_loc(path):
    """返回 token(小写) → 值 的字典。"""
    loc = {}
    if not os.path.exists(path):
        return loc
    text = read_text(path)
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"', text):
        k = m.group(1)
        v = m.group(2)
        loc[k.lower()] = v
    return loc


def clean_text(s):
    """去 HTML 标签、换行与转义。"""
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("\\n", " ").replace("\n", " ").replace("\\t", " ")
    s = s.replace("&nbsp;", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def lookup(loc, *token_names):
    for name in token_names:
        v = loc.get(name.lower())
        if v:
            return v
    return None


def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


NUMERIC_RE = re.compile(r"^-?\d+(?:\.\d+)?$")


def is_numeric_value(v):
    if v is None:
        return False
    v = str(v).strip()
    if not v:
        return False
    parts = re.split(r"[/,]", v)
    parts = [p.strip() for p in parts if p.strip() != ""]
    if not parts:
        return False
    return all(NUMERIC_RE.match(p) or re.match(r"^-?\d+(?:\.\d+)?%$", p) for p in parts)


def collect_ability_values(av):
    """把 AbilityValues 字典压平成 [(field, value_str)]，嵌套块取 value。"""
    out = []
    if not isinstance(av, dict):
        return out
    for field, v in av.items():
        if isinstance(v, dict):
            inner = v.get("value")
            if inner is not None:
                v = inner
            else:
                # 嵌套结构里没有 value，跳过（如复杂 aoe 描述）
                continue
        if isinstance(v, str) and is_numeric_value(v):
            out.append((field, v.strip()))
    return out


def field_label(loc, key, field):
    tok = lookup(loc, "DOTA_Tooltip_ability_%s_%s" % (key, field))
    if tok and has_cjk(tok):
        return clean_text(tok)
    if field in FIELD_LABELS:
        return FIELD_LABELS[field]
    return field.replace("_", " ")


def split_components(raw):
    raw = re.sub(r"[\s]+", "", raw or "")
    parts = re.split(r"[;,]", raw)
    return [p for p in parts if p]


def main():
    text = read_text(ITEMS_FILE)
    root = parse_kv(tokenize(text))
    items = root.get("DOTAAbilities", root)

    zh_loc = load_loc(ZH_FILE)
    en_loc = load_loc(EN_FILE)

    # 直接用 zh_loc 作为字段标签来源；en 只取名称
    def name_of(key):
        zh = lookup(zh_loc, "DOTA_Tooltip_ability_%s" % key, "DOTA_Tooltip_ability_%s" % key)
        en = lookup(en_loc, "DOTA_Tooltip_ability_%s" % key)
        return zh, en

    # 先扫描 recipe 块，建立 result -> 组件列表
    req_map = {}
    for key, block in items.items():
        if not isinstance(block, dict):
            continue
        result = block.get("ItemResult")
        reqs = block.get("ItemRequirements")
        comps = []
        if isinstance(reqs, dict):
            for _, rv in reqs.items():
                if isinstance(rv, str):
                    comps.extend(split_components(rv))
            # 也处理单行字符串形式
        elif isinstance(reqs, str):
            comps.extend(split_components(reqs))
        if isinstance(result, str) and comps:
            req_map.setdefault(result, [])
            req_map[result].extend(comps)

    out_items = []
    for key, block in items.items():
        if not isinstance(block, dict):
            continue
        kl = key.lower()
        if any(sub in kl for sub in EXCLUDE_SUBSTRINGS):
            continue
        # 只处理 item_ 前缀
        if not kl.startswith("item_"):
            continue
        # 技能书（DarkCarnivalTome）与消耗品（ItemQuality=consumable）不属于「装备类」
        if str(block.get("DarkCarnivalTome", "0")).strip() not in ("", "0"):
            continue
        if str(block.get("ItemQuality", "")).strip().lower() == "consumable":
            continue
        try:
            cost = int(str(block.get("ItemCost", "0")).strip() or "0")
        except ValueError:
            cost = 0
        values = collect_ability_values(block.get("AbilityValues", {}))
        if cost <= 0 and not values:
            continue

        zh, en = name_of(key)
        zh = clean_text(zh) if zh else None
        en = clean_text(en) if en else None
        if not zh and not en:
            zh = key.replace("item_", "").replace("_", " ")

        shop_tags = block.get("ItemShopTags", "")
        tags = [t for t in re.split(r"[\s,;]+", str(shop_tags)) if t] if isinstance(shop_tags, str) else []

        stats = [{"l": field_label(zh_loc, key, f), "v": v} for f, v in values]

        # 描述
        desc_raw = lookup(zh_loc, "DOTA_Tooltip_ability_%s_Description" % key)
        desc = clean_text(desc_raw) if desc_raw else ""

        # 配方（该物品若是某配方的产物）
        recipe = []
        for comp in req_map.get(key, []):
            c_zh, c_en = name_of(comp)
            label = clean_text(c_zh) if c_zh else (clean_text(c_en) if c_en else comp.replace("item_", "").replace("_", " "))
            if label and label not in recipe:
                recipe.append(label)

        out_items.append({
            "key": key,
            "zh": zh or (en or key),
            "en": en or "",
            "cost": cost,
            "tags": tags,
            "stats": stats,
            "recipe": recipe,
            "desc": desc,
        })

    # 稳定排序：价格高→低，其次中文名
    out_items.sort(key=lambda x: (-x["cost"], x["zh"]))

    payload = json.dumps(out_items, ensure_ascii=False, separators=(",", ":"))
    content = (
        "// 自动生成：装备图鉴（名称/价格/标签/数值/配方/描述）。数据来自解包。\n"
        "// 由 tools/build_item_data.py 生成，请勿手工编辑。\n"
        "window.ITEM_DATA = %s;\n" % payload
    )
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    print("装备条数: %d" % len(out_items))
    print("输出: %s" % OUT_FILE)
    with_stats = sum(1 for x in out_items if x["stats"])
    with_recipe = sum(1 for x in out_items if x["recipe"])
    print("含数值: %d，含配方: %d" % (with_stats, with_recipe))


if __name__ == "__main__":
    main()

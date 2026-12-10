#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析「迷乱奇境」强化(Augment)数据，生成前端可用的 site/data_augments.js。

数据模型（见 docs/机制对抗复核.md 的 C.6 / D.2）：
  **一条强化 = 一个 affix 块 = 一张卡**。一个块可在 AbilityValues 下按"目标(技能id/纪念品key)"
  分组，每个目标可含多个字段，每字段带 1–4 级数值；少数块有多个目标。
  因此按 affix 块的 `key` 聚合为卡片 CARD = {key,name,pool,targets,effects:[{field,label,v,kind}]}，
  不再把字段拆成多条独立强化。为兼容旧读取，同时保留由 effects 展平得到的 `augments:[{label,v}]`。

数据源（Valve KeyValues）：
  raw/npc/npc_items_affixes.txt           技能/通用/邪异强化
  raw/npc/npc_items_souvenir_affixes.txt  纪念品强化
  raw/npc/npc_items_affixes_event_npcs.txt 欢乐屋事件NPC强化
  raw/localization/*_schinese.txt         中文本地化
  site/data_heroes.js / site/data.js      英雄技能名、纪念品名

输出：window.AUGMENT_DATA = { skills, items, souvenirs, eventNpcs, counts }
  skills:    { heroKey:{ heroZh, skills:{ abilityId:{ skillZh, cards:[CARD], augments:[...] }}}}
  souvenirs: { relicKey:{ relicZh, cards:[CARD], augments:[...] }}
  items:     [CARD]（装备强化）
  eventNpcs: [ {key,name,desc,values} ]（保持原结构）
"""

import json
import os
import re
import sys
from self_zh import AUGMENT_FIELD_ZH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NP = os.path.join(ROOT, "raw", "npc")
LOC = os.path.join(ROOT, "raw", "localization")
SITE = os.path.join(ROOT, "site")

SKILL_FILE = os.path.join(NP, "npc_items_affixes.txt")
SOUVENIR_FILE = os.path.join(NP, "npc_items_souvenir_affixes.txt")
EVENT_FILE = os.path.join(NP, "npc_items_affixes_event_npcs.txt")
OUT_FILE = os.path.join(SITE, "data_augments.js")

RELIC_PREFIX = "item_dark_carnival_relic_"

# 常见技能通用字段的中文名（本地化无单独 token 时兜底）
GENERIC_FIELD_LABELS = {
    "abilitycooldown": "冷却",
    "abilitymanacost": "魔法消耗",
    "base_damage": "基础伤害",
    "int_damage_pct": "智力伤害%",
    "abilitycastrange": "施法距离",
    "abilitycharges": "充能",
    "abilitychargerestoretime": "充能恢复时间",
    "abilitydamage": "伤害",
    "abilityduration": "持续时间",
    "additional_levels": "额外等级",
    # 以下为本地化缺失、原先以英文内部字段名直出的常见字段（AUG-06）
    "affix_bonus_pct": "强化加成百分比",
    "max_target_distance": "最大目标距离",
    "min_target_distance": "最小目标距离",
    "radius": "半径",
    "ricochet_radius_end": "弹射末端半径",
    "blast_width_end": "爆炸末端宽度",
    "starfall_secondary_radius": "星落次级半径",
    "num_cannon_volleys": "炮弹齐射次数",
    "scepter_mark_pct": "神杖标记百分比",
    "max_charges": "最大充能",
    "stun_damage_amp_pct": "眩晕伤害增幅百分比",
    "stun_damage_amp_duration": "眩晕伤害增幅持续时间",
    "tether_mana_amp": "羁绊魔法增幅",
    "illusion_damage_out_pct": "幻象造成伤害百分比",
    "movespeed_bonus_burst": "移速加成爆发",
}
GENERIC_FIELD_LABELS.update({k.lower(): v for k, v in AUGMENT_FIELD_ZH.items()})
GENERIC_FIELD_LABELS.update({k.lower().replace(" ", "_"): v for k, v in AUGMENT_FIELD_ZH.items()})

# 卡名兜底：slug 常见词的逐词中文（用于本地化 token 与合并名都取不到时）
SLUG_WORD_ZH = {
    "support": "支援", "ability": "", "shredder": "伐木机", "twisted": "锯齿",
    "chakram": "轮旋", "range": "范围", "damage": "伤害", "armor": "护甲",
    "speed": "速度", "mana": "魔法", "health": "生命", "attack": "攻击",
    "cooldown": "冷却", "duration": "持续时间", "radius": "半径",
}


# 邪异（Eldritch）强化无 AbilityValues，只有 EldritchModifier；从后缀取中文属性名做卡名
ELDRITCH_STAT_LABELS = {
    "move_speed": "移动速度",
    "attack_damage": "攻击力",
    "spell_amplification": "法术增幅",
    "attack_speed": "攻击速度",
    "max_health": "最大生命值",
    "max_mana": "最大魔法值",
    "item_gold_cost": "物品价格",
    "strength": "力量",
    "agility": "敏捷",
    "intellect": "智力",
    "all_stats": "全属性",
}

# Splashy（浅溅/水花）三维互换类事件NPC强化：属性 key -> 中文名。
# 该类的本地化描述里，图标与中文文字偶有错配（例如 str_int 的 intelligence 图标写成"敏捷"），
# 因此以源字段 SplashyAttributeGain / SplashyAttributeLoss 为准重建描述，不采信本地化文字。
SPLASHY_ATTR_CN = {"str": "力量", "agi": "敏捷", "int": "智力"}


# ---------------------------------------------------------------------------
# KeyValues 解析器（保留键的原始顺序与重复键）
# ---------------------------------------------------------------------------
class KeyValuesParser:
    def __init__(self, text):
        self.s = text
        self.i = 0
        self.n = len(text)

    def parse(self):
        return self._block_contents()

    def _skip(self):
        while self.i < self.n:
            c = self.s[self.i]
            if c in " \t\r\n":
                self.i += 1
            elif c == "/" and self.i + 1 < self.n and self.s[self.i + 1] == "/":
                while self.i < self.n and self.s[self.i] != "\n":
                    self.i += 1
            else:
                break

    def _string(self):
        self.i += 1  # opening quote
        out = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\" and self.i + 1 < self.n:
                out.append(self.s[self.i + 1])
                self.i += 2
            elif c == '"':
                self.i += 1
                return "".join(out)
            else:
                out.append(c)
                self.i += 1
        return "".join(out)

    def _bare(self):
        start = self.i
        while self.i < self.n and self.s[self.i] not in ' \t\r\n{}"':
            self.i += 1
        return self.s[start:self.i]

    def _block_contents(self):
        items = []
        while True:
            self._skip()
            if self.i >= self.n:
                break
            if self.s[self.i] == "}":
                self.i += 1
                break
            if self.s[self.i] == '"':
                key = self._string()
            else:
                key = self._bare()
            self._skip()
            if self.i < self.n and self.s[self.i] == "{":
                self.i += 1
                val = self._block_contents()
            elif self.i < self.n and self.s[self.i] == '"':
                val = self._string()
            else:
                val = self._bare()
            items.append((key, val))
        return items


def parse_kv(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    return KeyValuesParser(text).parse()


def as_dict(pairs):
    d = {}
    for k, v in pairs:
        d[k] = v
    return d


def load_blocks(path):
    """返回 DOTAAbilities 下的 [(blockName, bodyPairs)]。"""
    root = parse_kv(path)
    for key, val in root:
        if key == "DOTAAbilities":
            return val
    return root


# ---------------------------------------------------------------------------
# 读取 JS 数据文件（window.XXX = <json>;）
# ---------------------------------------------------------------------------
def load_js_json(path, var_prefix):
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    idx = text.index(var_prefix)
    body = text[idx + len(var_prefix):].lstrip()
    if body.startswith("="):
        body = body[1:].lstrip()
    body = body.rstrip()
    if body.endswith(";"):
        body = body[:-1]
    return json.loads(body)


# ---------------------------------------------------------------------------
# 本地化
# ---------------------------------------------------------------------------
def load_localization(paths):
    loc = {}
    for path in paths:
        try:
            root = parse_kv(path)
        except FileNotFoundError:
            continue
        for key, val in root:
            if key == "lang":
                tokens = dict(val).get("Tokens", [])
                for k, v in tokens:
                    loc[k.lower()] = v
    return loc


def clean_text(s):
    if s is None:
        return None
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("\\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"[:：]\s*$", "", s).strip()
    return s


# ---------------------------------------------------------------------------
# 数值串 -> 数字数组
# ---------------------------------------------------------------------------
NUM_RE = re.compile(r"^-?\d*\.?\d+$")


def parse_values(vstr):
    if vstr is None:
        return []
    out = []
    for tok in str(vstr).split():
        tok = tok.strip()
        if not tok or not NUM_RE.match(tok):
            continue
        if "." in tok:
            out.append(float(tok))
        else:
            try:
                out.append(int(tok))
            except ValueError:
                out.append(float(tok))
    return out


def humanize(field):
    return field.replace("_", " ").strip().lower()


def is_english_label(s):
    """纯英文（含拉丁字母且无中文）→ 视为未本地化。"""
    s = s or ""
    return bool(re.search(r"[A-Za-z]", s)) and not re.search(r"[\u4e00-\u9fff]", s)


def classify_kind(field, label, pct_reduce=False):
    """数值语义分类：pct_reduce（百分比降低）/ pct（百分比）/ flat（数值）。"""
    if pct_reduce:
        return "pct_reduce"
    f = (field or "").lower()
    l = label or ""
    if "%" in l or "percent" in f or "pct" in f:
        return "pct"
    return "flat"


def summarize_name(effects, fallback):
    """卡名：取卡内各效果标签的去重拼接；无标签时用兜底名。"""
    labels = []
    for e in effects:
        lab = e.get("label") or e.get("field") or ""
        if lab and lab not in labels:
            labels.append(lab)
    if labels:
        return " + ".join(labels)
    return fallback


# ---------------------------------------------------------------------------
# 主构建
# ---------------------------------------------------------------------------

def pct_reduce_fields(relic_file):
    """返回 {(relicKey, field)}：遗物 AbilityValues 中带 affix_percent_reduction=1 的字段（其强化为“百分比降低”）。"""
    out = set()
    cur = None
    inav = False
    depth = 0
    pending = None
    try:
        lines = open(relic_file, encoding="utf-8", errors="replace").read().splitlines()
    except Exception:
        return out
    for ln in lines:
        m = re.match(r'^\t"item_dark_carnival_relic_([a-z0-9_]+)"\s*$', ln)
        if m:
            cur = m.group(1)
            inav = False
            pending = None
            continue
        s = ln.strip()
        if s.lower() == '"abilityvalues"':
            inav = True
            depth = 0
            pending = None
            continue
        if not inav:
            continue
        pm = re.match(r'^"([A-Za-z0-9_]+)"$', s)
        if pm:
            pending = pm.group(1)
        if 'affix_percent_reduction' in s and cur and pending:
            out.add((cur, pending.lower()))
        depth += s.count('{') - s.count('}')
        if depth < 0:
            inav = False
    return out


def build():
    heroes = load_js_json(os.path.join(SITE, "data_heroes.js"), "window.HERO_DATA")
    relics = load_js_json(os.path.join(SITE, "data.js"), "window.RELIC_DATA")

    PCT_REDUCE = pct_reduce_fields(os.path.join(NP, "npc_items_relics.txt"))
    relic_map = {}
    relic_param_labels = {}
    for r in relics:
        k = r.get("k")
        if not k:
            continue
        relic_map[k] = r.get("zh") or k
        relic_param_labels[k] = {
            (p.get("k") or "").lower(): p.get("l") for p in r.get("params", [])
        }

    # 技能 -> 英雄映射
    ab2info = {}
    ab_param_labels = {}
    hero_order = list(heroes.keys())
    for hk, h in heroes.items():
        for ab in h.get("abilities", []):
            ab2info[ab["id"]] = {
                "heroKey": hk,
                "heroZh": h.get("zh"),
                "skillZh": ab.get("n") or ab["id"],
            }
            ab_param_labels[ab["id"]] = {
                (p.get("k") or "").lower(): p.get("l") for p in ab.get("params", [])
            }

    def match_ability(target):
        """把 AbilityValues 目标技能 id 映射到 HERO_DATA 里的技能 id。"""
        if target in ab2info:
            return target
        if target + "_dc" in ab2info:
            return target + "_dc"
        tl = target.lower()
        for k in ab2info:
            if k.lower() == tl:
                return k
        for k in ab2info:
            if k.lower() == tl + "_dc":
                return k
        return None

    loc = load_localization(
        [
            os.path.join(LOC, "dark_carnival_game_mode_schinese.txt"),
            os.path.join(LOC, "abilities_schinese.txt"),
        ]
    )

    def loc_lookup(*tokens):
        for t in tokens:
            if not t:
                continue
            v = loc.get(t.lower())
            if v is not None:
                return clean_text(v)
        return None

    def skill_field_label(target, field, matched):
        lab = loc_lookup(
            "dota_tooltip_ability_%s_%s" % (target, field),
            ("dota_tooltip_ability_%s_%s" % (matched, field)) if matched else None,
        )
        if lab and not is_english_label(lab):
            return lab, "loc"
        if matched and field.lower() in ab_param_labels.get(matched, {}):
            v = ab_param_labels[matched][field.lower()]
            if v and not is_english_label(v):
                return v, "hero_param"
        if field.lower() in GENERIC_FIELD_LABELS:
            return GENERIC_FIELD_LABELS[field.lower()], "generic"
        if lab and is_english_label(lab):
            return lab, "loc_unlocalized"  # 保留英文占位，前端统一标「未本地化」
        return humanize(field), "humanize"

    def relic_field_label(relic_key, target, field):
        lab = loc_lookup(
            "dota_tooltip_ability_%s_%s" % (target, field),
            "dota_tooltip_ability_%s%s_%s" % (RELIC_PREFIX, relic_key, field),
        )
        if lab and not is_english_label(lab):
            return lab, "loc"
        rp = relic_param_labels.get(relic_key, {})
        if field.lower() in rp and rp[field.lower()] and not is_english_label(rp[field.lower()]):
            return rp[field.lower()], "relic_param"
        if field.lower() in GENERIC_FIELD_LABELS:
            return GENERIC_FIELD_LABELS[field.lower()], "generic"
        if lab and is_english_label(lab):
            return lab, "loc_unlocalized"
        return humanize(field), "humanize"

    def block_zh_name(block_name):
        v = loc_lookup("dota_tooltip_ability_%s" % block_name)
        return v if (v and not is_english_label(v)) else None

    def _ability_zh(slug):
        for tok in ("dota_tooltip_ability_%s" % slug, "dota_tooltip_ability_%s_dc" % slug):
            v = loc_lookup(tok)
            if v and not is_english_label(v):
                return v
        return None

    def _slug_zh(slug):
        toks = [t for t in re.split(r"[_\s]+", slug or "") if t]
        zh = "".join(SLUG_WORD_ZH.get(t, "") for t in toks)
        return zh or None

    def target_display_name(target):
        zh = _ability_zh(target)
        if zh:
            return zh
        return _slug_zh(target) or target

    def block_fallback_name(block_name):
        name = block_name
        for pref in ("item_dark_carnival_affix_", "item_dark_carnival_"):
            if name.startswith(pref):
                name = name[len(pref):]
                break
        if name.startswith("support_ability_"):
            ab = name[len("support_ability_"):]
            zh = _ability_zh(ab)
            return "支援强化：" + (zh or (_slug_zh(ab) or ab.replace("_", " ").strip()))
        zh = _ability_zh(name)
        if zh:
            return zh
        return _slug_zh(name) or name.replace("_", " ").strip()

    def block_desc(block_name):
        return loc_lookup("dota_tooltip_ability_%s_Description" % block_name)

    def infer_pool(block_name, body):
        p = body.get("AffixPool")
        if p:
            return p
        if "eldritch" in block_name:
            return "Eldritch"
        return None

    # 输出容器
    skill_hero_cards = {}   # heroKey -> {cardKey: CARD}（同英雄内按 key 唯一）
    skill_index = {}        # heroKey -> {abilityId: [cardKey,...]}（渲染顺序）
    skill_compat = {}       # heroKey -> {abilityId: [augment,...]}（旧读取兼容，逐技能展平）
    souvenirs = {}          # relicKey -> {relicZh, cards:[], augments:[]}
    items = []              # [CARD]
    event_npcs = []

    stats = {
        "skillFieldRows": 0,
        "souvenirFieldRows": 0,
        "labelSource": {},
        "fallback_skill_targets": [],
        "unmatched_souvenir_targets": [],
        "souvenir_missing_relic_name": [],
        "raw_blocks": {},
    }

    def bump_label(src):
        stats["labelSource"][src] = stats["labelSource"].get(src, 0) + 1

    def add_skill_card(block_name, pool, groups):
        """groups: [{'target','matched','fields'}]，同一 affix 块映射到英雄技能的一组目标。"""
        effects = []
        targets = []
        compat = {}  # (hk, aid) -> [augment]
        multi = len(groups) > 1
        for g in groups:
            matched = g["matched"]
            info = ab2info[matched]
            target = g["target"]
            if matched not in targets:
                targets.append(matched)
            lst = compat.setdefault((info["heroKey"], matched), [])
            for field, vstr in g["fields"]:
                label, src = skill_field_label(target, field, matched)
                bump_label(src)
                kind = classify_kind(field, label)
                vals = parse_values(vstr)
                eff = {"field": field, "label": label, "v": vals, "kind": kind}
                if multi:
                    eff["target"] = matched
                effects.append(eff)
                stats["skillFieldRows"] += 1
                lst.append(
                    {
                        "field": field,
                        "label": label,
                        "v": vals,
                        "pool": pool,
                        "key": block_name,
                        "kind": kind,
                    }
                )
        if not effects:
            return
        name = summarize_name(effects, block_fallback_name(block_name))
        card = {
            "key": block_name,
            "name": name,
            "pool": pool,
            "targets": targets,
            "effects": effects,
        }
        for (hk, aid), lst in compat.items():
            skill_hero_cards.setdefault(hk, {}).setdefault(block_name, card)
            idx = skill_index.setdefault(hk, {}).setdefault(aid, [])
            if block_name not in idx:
                idx.append(block_name)
            skill_compat.setdefault(hk, {}).setdefault(aid, []).extend(lst)

    def add_souvenir_card(block_name, pool, relic_key, target, fields):
        if not fields:
            return  # 空目标（如 warped_saw 的 range 块）不生成空卡
        if relic_key not in relic_map:
            stats["souvenir_missing_relic_name"].append(relic_key)
        effects = []
        for field, vstr in fields:
            label, src = relic_field_label(relic_key, target, field)
            bump_label(src)
            pct_reduce = (relic_key, (field or "").lower()) in PCT_REDUCE
            kind = classify_kind(field, label, pct_reduce)
            eff = {"field": field, "label": label, "v": parse_values(vstr), "kind": kind}
            effects.append(eff)
            stats["souvenirFieldRows"] += 1
        name = summarize_name(effects, relic_map.get(relic_key) or block_fallback_name(block_name))
        card = {
            "key": block_name,
            "name": name,
            "pool": pool,
            "targets": [relic_key],
            "effects": effects,
        }
        grp = souvenirs.setdefault(
            relic_key,
            {"relicZh": relic_map.get(relic_key) or relic_key, "cards": [], "augments": []},
        )
        grp["cards"].append(card)
        for e in effects:
            grp["augments"].append(
                {
                    "field": e["field"],
                    "label": e["label"],
                    "v": e["v"],
                    "key": block_name,
                    "pct": e["kind"] == "pct_reduce",
                    "kind": e["kind"],
                }
            )

    def add_item_card(block_name, name, pool, effects, desc, targets=None):
        card = {
            "key": block_name,
            "name": name or block_fallback_name(block_name),
            "pool": pool,
            "targets": targets or [],
            "effects": effects,
        }
        if desc:
            card["desc"] = desc
        items.append(card)

    def build_flat_item_effects(pairs, label_target):
        effects = []
        for field, vstr in pairs:
            label, src = skill_field_label(label_target, field, None)
            bump_label(src)
            kind = classify_kind(field, label)
            effects.append(
                {"field": field, "label": label, "v": parse_values(vstr), "kind": kind}
            )
        return effects

    def eldritch_card_name(block_name, body):
        mod = body.get("EldritchModifier") or block_name
        stat = None
        for pref in ("eldritch_augment_", "modifier_eldritch_augment_"):
            if mod.startswith(pref):
                stat = mod[len(pref):]
                break
        if stat is None:
            stat = block_name.rsplit("_", 1)[-1]
        stat_zh = ELDRITCH_STAT_LABELS.get(stat, humanize(stat))
        return "邪异 · " + stat_zh

    # ---- 1. 技能 / 通用 / 邪异强化 ----
    skill_blocks = load_blocks(SKILL_FILE)
    stats["raw_blocks"]["npc_items_affixes"] = len(skill_blocks)
    for block_name, body_pairs in skill_blocks:
        body = as_dict(body_pairs)
        pool = infer_pool(block_name, body)
        av = body.get("AbilityValues")
        if av is None:
            # 邪异：无 AbilityValues，只有 EldritchModifier
            add_item_card(
                block_name,
                eldritch_card_name(block_name, body),
                pool,
                [],
                block_desc(block_name),
            )
            continue

        nested = bool(av) and all(isinstance(v, list) for _, v in av)
        if not nested:
            # 扁平 AbilityValues：通用 / Item 池强化（直接改某字段，无目标技能）
            effects = build_flat_item_effects(av, block_name)
            name = block_zh_name(block_name) or block_fallback_name(block_name)
            add_item_card(block_name, name, pool, effects, block_desc(block_name))
            continue

        skill_groups = []
        unmatched = []
        for target, fields in av:
            if target.startswith(RELIC_PREFIX):
                add_souvenir_card(block_name, pool, target[len(RELIC_PREFIX):], target, fields)
                continue
            matched = match_ability(target)
            if matched:
                skill_groups.append({"target": target, "matched": matched, "fields": fields})
            else:
                unmatched.append((target, fields))
        if skill_groups:
            add_skill_card(block_name, pool, skill_groups)
        for target, fields in unmatched:
            effects = build_flat_item_effects(fields, target)
            add_item_card(
                block_name, target_display_name(target), pool, effects, block_desc(block_name), targets=[target]
            )
            stats["fallback_skill_targets"].append(target)

    # ---- 2. 纪念品强化 ----
    souvenir_blocks = load_blocks(SOUVENIR_FILE)
    stats["raw_blocks"]["npc_items_souvenir_affixes"] = len(souvenir_blocks)
    for block_name, body_pairs in souvenir_blocks:
        body = as_dict(body_pairs)
        pool = infer_pool(block_name, body)
        av = body.get("AbilityValues")
        if av is None:
            add_item_card(
                block_name,
                block_zh_name(block_name) or block_fallback_name(block_name),
                pool,
                [],
                block_desc(block_name),
            )
            continue
        nested = bool(av) and all(isinstance(v, list) for _, v in av)
        if not nested:
            effects = build_flat_item_effects(av, block_name)
            add_item_card(
                block_name,
                block_zh_name(block_name) or block_fallback_name(block_name),
                pool,
                effects,
                block_desc(block_name),
            )
            continue
        for target, fields in av:
            if target.startswith(RELIC_PREFIX):
                add_souvenir_card(block_name, pool, target[len(RELIC_PREFIX):], target, fields)
            else:
                # 个别纪念品文件里的强化实际指向技能（数据归位偏差）
                stats["unmatched_souvenir_targets"].append(target)
                matched = match_ability(target)
                if matched:
                    add_skill_card(
                        block_name, pool, [{"target": target, "matched": matched, "fields": fields}]
                    )
                else:
                    effects = build_flat_item_effects(fields, target)
                    add_item_card(
                        block_name, target_display_name(target), pool, effects, block_desc(block_name), targets=[target]
                    )
                    stats["fallback_skill_targets"].append(target)

    # ---- 3. 事件NPC强化 ----
    event_blocks = load_blocks(EVENT_FILE)
    stats["raw_blocks"]["npc_items_affixes_event_npcs"] = len(event_blocks)

    def subst_desc(desc, values):
        if not desc:
            return desc

        def repl(m):
            key = m.group(1).strip().lower()
            if key in values and values[key]:
                return str(values[key][0])
            return ""

        desc = re.sub(r"\{s:([^}]+)\}", repl, desc)
        return desc

    for block_name, body_pairs in event_blocks:
        body = as_dict(body_pairs)
        name = loc_lookup("dota_tooltip_ability_%s" % block_name) or block_name
        raw_desc = loc_lookup("dota_tooltip_ability_%s_Description" % block_name)
        values = {}
        for field, vstr in body.get("AbilityValues", []):
            if isinstance(vstr, list):
                continue
            values[field.lower()] = parse_values(vstr)
        desc = subst_desc(raw_desc, values)
        # Splashy 三维互换类：本地化图标/文字可能错配（如 str_int 的 int 写成"敏捷"），
        # 以源字段为准重建描述（+{量} {增益属性} -{量} {损失属性}）。
        _gain = body.get("SplashyAttributeGain")
        _loss = body.get("SplashyAttributeLoss")
        if _gain and _loss and _gain in SPLASHY_ATTR_CN and _loss in SPLASHY_ATTR_CN:
            _amt = (values.get("attribute_amount") or [None])[0]
            if _amt is not None:
                desc = "+%s %s -%s %s" % (_amt, SPLASHY_ATTR_CN[_gain], _amt, SPLASHY_ATTR_CN[_loss])
        event_npcs.append(
            {
                "key": block_name,
                "name": name,
                "desc": desc,
                "values": {
                    f: parse_values(v)
                    for f, v in body.get("AbilityValues", [])
                    if not isinstance(v, list)
                },
            }
        )

    # ---- 组装 skills（按 HERO_DATA 顺序输出，稳定）----
    skills_out = {}
    for hk in hero_order:
        if hk not in skill_hero_cards:
            continue
        cards_by_key = skill_hero_cards[hk]
        idx = skill_index.get(hk, {})
        ab_order = [ab["id"] for ab in heroes[hk].get("abilities", [])]
        skills_map = {}
        for aid in ab_order:
            if aid not in idx:
                continue
            cards = [cards_by_key[k] for k in idx[aid] if k in cards_by_key]
            skills_map[aid] = {
                "skillZh": ab2info[aid]["skillZh"],
                "cards": cards,
                "augments": skill_compat.get(hk, {}).get(aid, []),
            }
        for aid in idx:
            if aid in skills_map:
                continue
            cards = [cards_by_key[k] for k in idx[aid] if k in cards_by_key]
            skills_map[aid] = {
                "skillZh": ab2info.get(aid, {}).get("skillZh", aid),
                "cards": cards,
                "augments": skill_compat.get(hk, {}).get(aid, []),
            }
        if skills_map:
            skills_out[hk] = {"heroZh": heroes[hk].get("zh"), "skills": skills_map}

    # 去重 fallback 统计
    stats["fallback_skill_targets"] = sorted(set(stats["fallback_skill_targets"]))
    stats["unmatched_souvenir_targets"] = sorted(set(stats["unmatched_souvenir_targets"]))
    stats["souvenir_missing_relic_name"] = sorted(set(stats["souvenir_missing_relic_name"]))

    # 补全 item 描述里的占位符（如 %affix_bonus_pct%%）
    def _fill_item_desc(it):
        d = it.get("desc")
        if not d:
            return
        effs = it.get("effects") or []
        vals = effs[0]["v"] if effs else []
        joined = "/".join(str(x) for x in vals)
        d2 = re.sub(r"%[A-Za-z][A-Za-z0-9_]*%", joined, d)
        d2 = d2.replace("%%", "%")
        it["desc"] = d2

    for _it in items:
        _fill_item_desc(_it)

    # ---- 统计 ----
    unique_skill_keys = set()
    for hk, cards_by_key in skill_hero_cards.items():
        unique_skill_keys.update(cards_by_key.keys())
    souvenir_card_count = sum(len(g["cards"]) for g in souvenirs.values())

    counts = {
        "rawBlocks": stats["raw_blocks"],
        # 卡片口径（主展示）
        "skillCards": len(unique_skill_keys),
        "souvenirCards": souvenir_card_count,
        "itemCards": len(items),
        "eventNpcCount": len(event_npcs),
        # 旧口径（保留，便于对比）
        "skillAugments": stats["skillFieldRows"],
        "souvenirAugments": stats["souvenirFieldRows"],
        "heroCount": len(skills_out),
        "skillCount": sum(len(v["skills"]) for v in skills_out.values()),
        "itemAugments": sum(max(1, len(it.get("effects") or [])) for it in items),
        "souvenirCount": len(souvenirs),
        "labelSource": stats["labelSource"],
        "fallbackSkillTargets": stats["fallback_skill_targets"],
        "unmatchedSouvenirTargets": stats["unmatched_souvenir_targets"],
        "souvenirMissingRelicName": stats["souvenir_missing_relic_name"],
    }

    return {
        "skills": skills_out,
        "items": items,
        "souvenirs": souvenirs,
        "eventNpcs": event_npcs,
        "counts": counts,
    }


def main():
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    header = (
        "// 自动生成：强化(Augment)数据（技能/通用/纪念品/事件NPC）。"
        "一条强化=一张卡(cards)，并保留展平的 augments 兼容旧读取。"
        "请勿手改，运行 tools/build_augment_data.py 重新生成。\n"
    )
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(header)
        f.write("window.AUGMENT_DATA = " + payload + ";\n")

    # 自检：Python json 解析
    with open(OUT_FILE, encoding="utf-8") as f:
        text = f.read()
    marker = "window.AUGMENT_DATA"
    body = text[text.index(marker) + len(marker):].lstrip()
    body = body[1:].lstrip() if body.startswith("=") else body
    body = body.strip().rstrip(";").strip()
    json.loads(body)

    c = data["counts"]
    print("written:", OUT_FILE)
    print("bytes:", len(payload))
    print(json.dumps(c, ensure_ascii=False, indent=2))

    # 本地化统计：仍为纯英文的卡名 / 字段标签种类
    all_cards = list(data["items"])
    for h in data["skills"].values():
        for sk in h.get("skills", {}).values():
            all_cards.extend(sk.get("cards", []))
    for sv in data["souvenirs"].values():
        all_cards.extend(sv.get("cards", []))
    eng_names, eng_labels = set(), set()
    for card in all_cards:
        nm = card.get("name") or card.get("key") or ""
        if is_english_label(nm):
            eng_names.add(nm)
        for e in card.get("effects", []):
            lab = e.get("label") or e.get("field") or ""
            if is_english_label(lab):
                eng_labels.add(lab)
    print("强化卡名：仍为纯英文 %d 种（目标下降）" % len(eng_names))
    if eng_names:
        print("  英文卡名: " + ", ".join(sorted(eng_names)))
    print("强化字段标签：仍为纯英文 %d 种（目标下降）" % len(eng_labels))
    if eng_labels:
        print("  英文字段: " + ", ".join(sorted(eng_labels)))


if __name__ == "__main__":
    main()

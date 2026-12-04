#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析「迷乱奇境」强化(Augment)数据，生成前端可用的 site/data_augments.js。

数据源（Valve KeyValues）：
  raw/npc/npc_items_affixes.txt           技能/通用/邪异强化
  raw/npc/npc_items_souvenir_affixes.txt  纪念品强化
  raw/npc/npc_items_affixes_event_npcs.txt 欢乐屋事件NPC强化
  raw/localization/*_schinese.txt         中文本地化
  site/data_heroes.js / site/data.js      英雄技能名、纪念品名

输出：window.AUGMENT_DATA = { skills, items, souvenirs, eventNpcs, counts }
"""

import json
import os
import re
import sys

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
    "abilitycastrange": "施法距离",
    "abilitycharges": "充能",
    "abilitychargerestoretime": "充能恢复时间",
    "abilitydamage": "伤害",
    "additional_levels": "额外等级",
}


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


# ---------------------------------------------------------------------------
# 主构建
# ---------------------------------------------------------------------------

def pct_reduce_fields(relic_file):
    """返回 {(relicKey, field) }：遗物 AbilityValues 中带 affix_percent_reduction=1 的字段（其强化为“百分比降低”）。"""
    import re as _re
    out=set(); cur=None; inav=False; depth=0; pending=None
    try:
        lines=open(relic_file,encoding="utf-8",errors="replace").read().splitlines()
    except Exception:
        return out
    for i,ln in enumerate(lines):
        m=_re.match(r'^\t"item_dark_carnival_relic_([a-z0-9_]+)"\s*$',ln)
        if m: cur=m.group(1); inav=False; pending=None; continue
        s=ln.strip()
        if s.lower()=='"abilityvalues"': inav=True; depth=0; pending=None; continue
        if not inav: continue
        pm=_re.match(r'^"([A-Za-z0-9_]+)"$', s)
        if pm: pending=pm.group(1)
        if 'affix_percent_reduction' in s and cur and pending:
            out.add((cur, pending.lower()))
        depth+=s.count('{')-s.count('}')
        if depth<0: inav=False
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
    bonus_levels = set()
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
            for p in ab.get("params", []):
                bonus_levels.add((p.get("k") or "").lower())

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
        if lab:
            return lab, "loc"
        if matched and field.lower() in ab_param_labels.get(matched, {}):
            v = ab_param_labels[matched][field.lower()]
            if v:
                return v, "hero_param"
        if field.lower() in GENERIC_FIELD_LABELS:
            return GENERIC_FIELD_LABELS[field.lower()], "generic"
        return humanize(field), "humanize"

    def relic_field_label(relic_key, target, field):
        lab = loc_lookup(
            "dota_tooltip_ability_%s_%s" % (target, field),
            "dota_tooltip_ability_%s%s_%s" % (RELIC_PREFIX, relic_key, field),
        )
        if lab:
            return lab, "loc"
        rp = relic_param_labels.get(relic_key, {})
        if field.lower() in rp and rp[field.lower()]:
            return rp[field.lower()], "relic_param"
        if field.lower() in GENERIC_FIELD_LABELS:
            return GENERIC_FIELD_LABELS[field.lower()], "generic"
        return humanize(field), "humanize"

    # 输出容器
    skill_groups = {}   # heroKey -> {heroZh, skills:{abilityId:{skillZh, augments:[]}}}
    souvenirs = {}      # relicKey -> {relicZh, augments:[]}
    items = []
    event_npcs = []

    stats = {
        "skillAugments": 0,
        "itemAugments": 0,
        "souvenirAugments": 0,
        "eventNpcCount": 0,
        "labelSource": {},
        "fallback_skill_targets": [],
        "unmatched_souvenir_targets": [],
        "souvenir_missing_relic_name": [],
        "raw_blocks": {},
    }

    def bump_label(src):
        stats["labelSource"][src] = stats["labelSource"].get(src, 0) + 1

    def add_skill_augment(target, field, vstr, pool, block_name):
        matched = match_ability(target)
        if matched is None:
            return False
        label, src = skill_field_label(target, field, matched)
        bump_label(src)
        info = ab2info[matched]
        hk = info["heroKey"]
        grp = skill_groups.setdefault(hk, {"heroZh": info["heroZh"], "skills": {}})
        sk = grp["skills"].setdefault(
            matched, {"skillZh": info["skillZh"], "augments": []}
        )
        sk["augments"].append(
            {
                "field": field,
                "label": label,
                "v": parse_values(vstr),
                "pool": pool,
                "key": block_name,
            }
        )
        stats["skillAugments"] += 1
        return True

    def add_souvenir_augment(relic_key, target, field, vstr, block_name):
        if relic_key not in relic_map:
            stats["souvenir_missing_relic_name"].append(relic_key)
        label, src = relic_field_label(relic_key, target, field)
        bump_label(src)
        grp = souvenirs.setdefault(
            relic_key,
            {"relicZh": relic_map.get(relic_key) or relic_key, "augments": []},
        )
        grp["augments"].append(
            {
                "field": field,
                "label": label,
                "v": parse_values(vstr),
                "key": block_name,
                "pct": (relic_key, (field or "").lower()) in PCT_REDUCE,
            }
        )
        stats["souvenirAugments"] += 1

    def add_item(name, label, vstr, pool, desc, block_name, field):
        items.append(
            {
                "name": name,
                "label": label,
                "v": parse_values(vstr),
                "pool": pool,
                "desc": desc,
                "key": block_name,
                "field": field,
            }
        )
        stats["itemAugments"] += 1

    def block_zh_name(block_name):
        return loc_lookup("dota_tooltip_ability_%s" % block_name)

    def block_fallback_name(block_name):
        name = block_name
        for pref in ("item_dark_carnival_affix_", "item_dark_carnival_"):
            if name.startswith(pref):
                name = name[len(pref):]
                break
        return humanize(name)

    def block_desc(block_name):
        return loc_lookup("dota_tooltip_ability_%s_Description" % block_name)

    # ---- 1. 技能 / 通用 / 邪异强化 ----
    skill_blocks = load_blocks(SKILL_FILE)
    stats["raw_blocks"]["npc_items_affixes"] = len(skill_blocks)
    for block_name, body_pairs in skill_blocks:
        body = as_dict(body_pairs)
        pool = body.get("AffixPool")
        adjective = body.get("AffixAdjective")
        noun = body.get("AffixNoun")
        av = body.get("AbilityValues")
        if av is None:
            # 例如 Eldritch：无 AbilityValues，只有 EldritchModifier
            mod = body.get("EldritchModifier") or block_name
            label = mod
            for pref in ("eldritch_augment_", "modifier_"):
                if label.startswith(pref):
                    label = label[len(pref):]
            add_item(
                block_zh_name(block_name) or block_fallback_name(block_name),
                humanize(label),
                "",
                pool,
                block_desc(block_name),
                block_name,
                mod,
            )
            continue

        nested = bool(av) and all(isinstance(v, list) for _, v in av)
        if nested:
            for target, fields in av:
                for field, vstr in fields:
                    if target.startswith(RELIC_PREFIX):
                        add_souvenir_augment(
                            target[len(RELIC_PREFIX):], target, field, vstr, block_name
                        )
                    else:
                        if not add_skill_augment(target, field, vstr, pool, block_name):
                            # 目标技能不在 data_heroes 中 -> 归入 items
                            label, src = skill_field_label(target, field, None)
                            bump_label(src)
                            add_item(
                                target, label, vstr, pool, block_desc(block_name),
                                block_name, field,
                            )
                            stats["fallback_skill_targets"].append(target)
        else:
            # 扁平 AbilityValues：通用 / Item 池强化（直接改某字段，无目标技能）
            for field, vstr in av:
                label, src = skill_field_label(block_name, field, None)
                bump_label(src)
                add_item(
                    block_zh_name(block_name) or block_fallback_name(block_name),
                    label,
                    vstr,
                    pool,
                    block_desc(block_name),
                    block_name,
                    field,
                )

    # ---- 2. 纪念品强化 ----
    souvenir_blocks = load_blocks(SOUVENIR_FILE)
    stats["raw_blocks"]["npc_items_souvenir_affixes"] = len(souvenir_blocks)
    for block_name, body_pairs in souvenir_blocks:
        body = as_dict(body_pairs)
        pool = body.get("AffixPool")
        av = body.get("AbilityValues")
        if av is None:
            add_item(
                block_zh_name(block_name) or block_fallback_name(block_name),
                humanize(block_name),
                "",
                pool,
                block_desc(block_name),
                block_name,
                None,
            )
            continue
        nested = bool(av) and all(isinstance(v, list) for _, v in av)
        if not nested:
            for field, vstr in av:
                label, src = skill_field_label(block_name, field, None)
                bump_label(src)
                add_item(
                    block_zh_name(block_name) or block_fallback_name(block_name),
                    label, vstr, pool, block_desc(block_name), block_name, field,
                )
            continue
        for target, fields in av:
            if target.startswith(RELIC_PREFIX):
                for field, vstr in fields:
                    add_souvenir_augment(
                        target[len(RELIC_PREFIX):], target, field, vstr, block_name
                    )
            else:
                # 个别纪念品文件里的强化实际指向技能（数据归位偏差）
                stats["unmatched_souvenir_targets"].append(target)
                for field, vstr in fields:
                    if not add_skill_augment(target, field, vstr, pool, block_name):
                        label, src = skill_field_label(target, field, None)
                        bump_label(src)
                        add_item(
                            target, label, vstr, pool, block_desc(block_name),
                            block_name, field,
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
        event_npcs.append(
            {
                "key": block_name,
                "name": name,
                "desc": desc,
                "values": {f: parse_values(v) for f, v in body.get("AbilityValues", []) if not isinstance(v, list)},
            }
        )
        stats["eventNpcCount"] += 1

    # ---- 组装 skills（按 HERO_DATA 顺序输出，稳定） ----
    skills_out = {}
    for hk in hero_order:
        if hk not in skill_groups:
            continue
        grp = skill_groups[hk]
        ab_order = [ab["id"] for ab in heroes[hk].get("abilities", [])]
        skills_map = {}
        for aid in ab_order:
            if aid in grp["skills"]:
                sk = grp["skills"][aid]
                skills_map[aid] = {
                    "skillZh": sk["skillZh"],
                    "augments": sk["augments"],
                }
        # 追加不在英雄技能顺序里的（理论上不会发生）
        for aid, sk in grp["skills"].items():
            if aid not in skills_map:
                skills_map[aid] = {"skillZh": sk["skillZh"], "augments": sk["augments"]}
        skills_out[hk] = {"heroZh": grp["heroZh"], "skills": skills_map}

    # 去重 fallback 统计
    stats["fallback_skill_targets"] = sorted(set(stats["fallback_skill_targets"]))
    stats["unmatched_souvenir_targets"] = sorted(set(stats["unmatched_souvenir_targets"]))
    stats["souvenir_missing_relic_name"] = sorted(set(stats["souvenir_missing_relic_name"]))

    def _kind(field, label, pct):
        if pct: return "pct_reduce"
        f = (field or "").lower(); l = label or ""
        if "%" in l or "percent" in f or "pct" in f: return "pct"
        return "flat"
    def _norm(aug):
        if isinstance(aug, dict) and "kind" not in aug:
            aug["kind"] = _kind(aug.get("field") or aug.get("name"), aug.get("label"), aug.get("pct"))
    for _g in souvenirs.values():
        for _a in _g.get("augments", []): _norm(_a)
    for _hk, _v in skills_out.items():
        for _sk in _v.get("skills", {}).values():
            for _a in _sk.get("augments", []): _norm(_a)
    for _a in items: _norm(_a)
    for _n in event_npcs:
        for _a in (_n.get("augments", []) if isinstance(_n, dict) else []): _norm(_a)

    def _fill_item_desc(it):
        d = it.get("desc")
        if not d: return
        vv = it.get("v") or []
        joined = "/".join(str(x) for x in vv)
        d2 = re.sub(r'%[A-Za-z][A-Za-z0-9_]*%', joined, d)
        d2 = d2.replace("%%", "%")
        it["desc"] = d2
    for _it in items: _fill_item_desc(_it)

    counts = {
        "rawBlocks": stats["raw_blocks"],
        "skillAugments": stats["skillAugments"],
        "heroCount": len(skills_out),
        "skillCount": sum(len(v["skills"]) for v in skills_out.values()),
        "itemAugments": len(items),
        "souvenirAugments": stats["souvenirAugments"],
        "souvenirCount": len(souvenirs),
        "eventNpcCount": len(event_npcs),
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
        "请勿手改，运行 tools/build_augment_data.py 重新生成。\n"
    )
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(header)
        f.write("window.AUGMENT_DATA = " + payload + ";\n")

    # 自检：Python json 解析
    with open(OUT_FILE, encoding="utf-8") as f:
        text = f.read()
    body = text[text.index("=") + 1:].strip().rstrip(";").strip()
    json.loads(body)

    c = data["counts"]
    print("written:", OUT_FILE)
    print("bytes:", len(payload))
    print(json.dumps(c, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

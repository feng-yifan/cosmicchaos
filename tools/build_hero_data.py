#!/usr/bin/env python3
"""生成 site/data_heroes.js：每个英雄的完整技能列表。

数据来源与合并规则（详见任务说明）：
  * 基础技能槽：pak 内 `scripts/npc/heroes/npc_dota_hero_<key>.txt` 的 `AbilityN`（跳过嵌套的子块，
    如 AbilityDraftAbilities / Facets，避免 Ability1..4 被重复覆盖）。过滤 generic_hidden / special_bonus。
  * 自定义覆盖：raw/npc/npc_heroes_custom.txt 里 `npc_dota_hero_<key>_dc` 块的 `AbilityN`。
  * 槽位集合 = 基础槽 ∪ 自定义槽：有自定义覆盖用自定义值，否则用基础值；值不同才 changed=true。
  * 技能数值/纹理：在 raw/npc/npc_abilities_custom.txt 与 npc_abilities_override.txt 中按块名定位，
    取 AbilityValues（解析同 build_site_data.parse_values）与 AbilityTextureName。基础技能两处都找不到
    模式数值时 → 用 raw/datafeed 官方 datafeed 的 special_values 回填标准数值；仍无则 params=[]。
  * 先天技能：datafeed 的 ability_is_innate 采集为 innate，排序时先天技能置顶。
  * 中文名/描述：dark_carnival_game_mode_schinese → abilities_schinese；缺中文描述的 3 个技能用 TRANS。
输出保持 window.HERO_DATA。
"""
import os
import re
import json
from self_zh import HERO_ABILITY_NAME_ZH, HERO_DESC_ZH

try:
    import vpk
except Exception as exc:  # noqa: BLE001
    raise SystemExit("需要 vpk 库，请用 /tmp/dc-work/venv/bin/python 运行：%s" % exc)

from build_site_data import GLOBAL_LABELS, SKIP  # 复用字段标签与结构性字段过滤

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPC = os.path.join(ROOT, "raw", "npc")
PAK = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk"

# 英雄 override 键 -> [中文名, 英文名]（与 site/app.js 列表一致）
HERO_NAMES = {
    "legion_commander": ["军团指挥官", "Legion Commander"], "hoodwink": ["森海飞霞", "Hoodwink"],
    "muerta": ["琼英碧灵", "Muerta"], "techies": ["工程师", "Techies"], "kez": ["凯", "Kez"],
    "venomancer": ["剧毒术士", "Venomancer"], "largo": ["朗戈", "Largo"], "snapfire": ["电炎绝手", "Snapfire"],
    "mirana": ["米拉娜", "Mirana"], "lina": ["莉娜", "Lina"], "crystal_maiden": ["水晶室女", "Crystal Maiden"],
    "sniper": ["火枪", "Sniper"], "shredder": ["伐木机", "Shredder"], "gyrocopter": ["矮人直升机", "Gyrocopter"],
    "troll_warlord": ["巨魔战将", "Troll Warlord"], "kunkka": ["昆卡", "Kunkka"], "dark_seer": ["黑暗贤者", "Dark Seer"],
    "axe": ["斧王", "Axe"], "bex": ["贝格至友", "Bex"], "dawnbreaker": ["破晓辰星", "Dawnbreaker"], "void_spirit": ["虚无之灵", "Void Spirit"], "invoker": ["祈求者", "Invoker"],
    "marci": ["玛西", "Marci"], "arc_warden": ["天穹守望者", "Arc Warden"], "dazzle": ["戴泽", "Dazzle"],
    "spirit_breaker": ["裂魂人", "Spirit Breaker"], "ursa": ["熊战士", "Ursa"], "oracle": ["神谕者", "Oracle"],
    "keeper_of_the_light": ["光之守卫", "Keeper of the Light"], "windrunner": ["风行者", "Windrunner"],
    "mars": ["玛尔斯", "Mars"],
}

# 缺中文描述的技能译文（构建时优先官方 localization，仅当官方缺失才用此表；未来有官方翻译会自动采用官方）
TRANS = {
    "void_spirit_aether_remnant_dc": "虚无之灵向目标地点派出一个残像。残像会监视一片区域，面向其矢量的方向。<span class='DarkCarnivalChange'>当有单位进入其视线时，残像会将该单位拉向自身并造成伤害。</span>",
}

# 隐藏子技能（不属于技能栏展示）
SKIP_ABILITY_IDS = {"dawnbreaker_converge", "dawnbreaker_land"}

# 额外结构性字段（build_site_data.SKIP 之外，技能数值里常见的非展示项）
EXTRA_SKIP = {
    "enabled", "levelkey", "display_type", "tooltip_summary_properties", "abilitybehavior",
}

# 复用 GLOBAL_LABELS 并补充技能常用字段中文标签
LABELS = dict(GLOBAL_LABELS)
LABELS.update({
    "abilitymanacost": "魔法消耗", "abilitycastrange": "施法距离",
    "abilitycharges": "充能", "abilitychargerestoretime": "充能恢复时间",
    "abilityduration": "持续时间", "abilitycooldown": "冷却", "abilitydamage": "技能伤害",
    "abilitycastpoint": "施法前摇", "abilitychanneltime": "持续施法时间",
    "duration": "持续时间", "damage": "伤害", "radius": "半径",
})
LABELS.update({
    "dmg_pct_per_stack": "每层伤害%",
    "health_pct_per_stack": "每层生命%",
    "heal_from_creeps": "对小兵治疗%",
    "allied_healing_pct": "友军治疗%",
    "decay_delay": "衰减延迟",
    "decay_interval": "衰减间隔",
    "attack_count": "所需攻击次数",
    "heal_pct": "来自队长治疗%",
    "heal_pct_from_units": "来自单位治疗%",
    "heal_radius": "治疗范围",
    "proc_cooldown": "触发冷却",
    "cooldown_reduction": "冷却缩减",
    "absolute_no_cc_damage": "无控制时绝对伤害",
    "high_damage_speech_threshold": "高伤害播报阈值",
    "horror_release_threshold": "魔物释放阈值",
    "levelup_interval": "升级间隔",
    "max_hits_per_unit": "每单位最大命中次数",
    "max_spread_targets": "最大散射目标数",
    "no_cc_effect_pct": "无控制效果%",
    "shackle_distance": "束缚距离",
})

# 参数标签补充表（逐技能本地化 token 取不到时的通用中文标签）。
# 逐技能 token（dota_tooltip_ability_<id>_<field>）优先；其次本表；再次 GLOBAL_LABELS；最后字段名。
FIELD_LABELS = {
    "requiresshard": "需要神杖碎片", "acceleration": "加速度", "activation_delay": "激活延迟",
    "activity_duration": "激活持续时间", "agi_gain": "敏捷增益", "air_duration": "空中时间",
    "air_height": "空中高度", "angle": "角度", "armor_per_stack": "每层护甲", "arrow_speed": "箭矢速度",
    "atk_speed_bonus": "攻击速度加成", "attack_factor_tooltip": "攻击系数", "attack_radius": "攻击范围",
    "attack_speed_bonus_pct": "攻击速度加成百分比", "attacks_increase_counter": "攻击次数增加计数",
    "barrage_duration": "弹幕持续时间", "barrier_amount": "护盾数值", "barrier_restore_time": "护盾恢复时间",
    "base_leash_pull": "基础束缚牵引", "bash_radius": "重击范围", "blast_speed": "冲击波速度",
    "blast_width_end": "冲击波末端宽度", "blast_width_initial": "冲击波初始宽度",
    "bodyguard_attack_range_buffer": "护卫攻击距离缓冲", "bolt_speed": "弹道速度",
    "bonus_knockback_multiplier": "击退加成倍率", "bounty_gold": "赏金", "bounty_xp": "经验奖励",
    "buff_duration": "增益持续时间", "captain_replica_health_pct": "队长复制体生命百分比",
    "cataclysm_cooldown": "灾难冷却", "cataclysm_damage_pct": "灾难伤害百分比",
    "cataclysm_max_range": "灾难最大距离", "cataclysm_min_range": "灾难最小距离",
    "chain_radius": "连锁范围", "charge_speed": "冲锋速度", "collect_distance": "收集距离",
    "collision_knockback_distance": "碰撞击退距离", "collision_knockback_duration": "碰撞击退时间",
    "counter_cooldown": "反击冷却", "courier_speed": "信使速度", "creep_damage_pct": "对小兵伤害百分比",
    "creep_lifesteal_reduction_pct": "对小兵吸血降低百分比", "creep_multiplier": "小兵倍率",
    "creep_penalty": "小兵惩罚", "damage_interval": "伤害间隔", "damage_modifier": "伤害修正",
    "damage_radius": "伤害范围", "damage_trigger": "伤害触发", "double_target": "双重目标",
    "dragon_slave_distance": "龙破斩距离", "dragon_slave_speed": "龙破斩速度",
    "dragon_slave_width_end": "龙破斩末端宽度", "end_radius": "结束半径",
    "end_vision_duration": "结束视野持续时间", "enemy_vision_time": "敌方视野时间",
    "explosion_interval_tooltip": "爆炸间隔", "explosion_max_dist": "爆炸最远距离",
    "explosion_min_dist": "爆炸最近距离", "fail_stun_duration": "失败眩晕时间",
    "focusfire_fire_on_the_move": "集中火力移动开火", "follow_distance": "跟随距离",
    "forward_angle": "正向角度", "fow_duration": "迷雾持续时间", "fow_range": "迷雾范围",
    "frostbite_delay": "霜冻延迟", "gold_bonus_pct": "金币加成百分比", "has_debuff": "是否附带减益",
    "heal_amplification": "治疗增幅", "hit_interval": "命中间隔", "hits_to_kill": "击杀所需命中数",
    "hits_to_kill_tooltip": "击杀所需命中数", "initial_travel_speed": "初始飞行速度",
    "int_bonus_pct": "智力加成百分比", "intelligence_per_speed": "每点速度智力",
    "knockback_duration": "击退时间", "knockback_height": "击退高度", "leap_acceleration": "跳跃加速度",
    "leap_speed": "跳跃速度", "leash_increase": "束缚增加", "leash_start": "束缚初始",
    "lifesteal_from_creeps": "对小兵吸血", "line_width": "线宽", "max_damage_time": "最大伤害时间",
    "max_distance": "最大距离", "max_leash_distance": "最大束缚距离", "max_partner_penalty": "队友最大惩罚",
    "melee_range_buffer": "近战范围缓冲", "meteor_count": "陨石数量", "min_movespeed_bonus_pct": "最低移速加成百分比",
    "movement_per_vision": "每点视野移动", "movement_slow": "移动减速", "neutral_disable": "禁用中立",
    "normal_punch_illusion_delay": "普通拳击幻象延迟", "pierce_hero_damage_reduction_pct": "穿刺英雄伤害降低百分比",
    "pierce_units": "穿刺单位数", "pounce_acceleration": "扑击加速度", "pounce_distance_default": "扑击默认距离",
    "pounce_radius": "扑击范围", "pounce_speed": "扑击速度", "pre_flight_time": "预备飞行时间",
    "priortize_creep_heroes": "优先英雄而非小兵", "process_procs": "触发处理", "projectile_speed": "弹射物速度",
    "proximity_bonus_factor": "邻近加成系数", "pull_all_in_radius": "范围内全部牵引", "pull_angle": "牵引角度",
    "pull_destination": "牵引目标点", "pull_duration": "牵引时间", "pull_offset": "牵引偏移",
    "pulse_duration": "脉冲持续时间", "pulse_interval": "脉冲间隔",
    "purifying_flames_damage_reduction_pct": "净化烈焰伤害降低百分比", "radius_tree": "树木作用范围",
    "recent_duration": "近期持续时间", "redirect_chance": "转移几率", "redirect_close_range": "近距转移范围",
    "remnant_watch_radius": "残迹监视范围", "replica_damage_incoming": "复制体承受伤害",
    "replica_damage_outgoing": "复制体造成伤害", "replica_scale": "复制体规模",
    "return_projectile_speed": "返回弹射物速度", "scepter_cd_increase": "神杖冷却增加",
    "scepter_heal_pct": "神杖治疗百分比", "shackle_angle": "束缚角度",
    "shard_cast_range_bonus": "碎片施法距离加成", "shared_barrier_replenish_amount": "共享护盾补充数值",
    "side_angle": "侧向角度", "slow": "减速", "slow_duration": "减速时间",
    "soul_return_min_speed": "灵魂返回最低速度", "soul_return_time": "灵魂返回时间",
    "spear_attack_interval": "长矛攻击间隔", "spear_distance_from_wall": "长矛距墙距离",
    "spear_speed": "长矛速度", "spear_vision": "长矛视野", "spear_width": "长矛宽度", "speed": "速度",
    "spell_amp_per_round": "每回合法术增幅", "spell_amplification": "法术增幅",
    "stacks_per_captain_hit": "每次命中队长叠加层数", "start_radius": "起始半径", "think_interval": "判定间隔",
    "tick_interval": "结算间隔", "tick_rate": "结算频率", "total_pulses": "脉冲总数", "travel_speed": "飞行速度",
    "tree_width": "树木宽度", "twister_radius": "旋风范围", "twister_tick_rate": "旋风结算频率",
    "unfocused_cancel_initial_cooldown": "未聚焦取消初始冷却", "view_restrict": "视野限制",
    "vision_distance": "视野距离", "vision_duration": "视野持续时间", "vision_radius": "视野半径",
    "warrior_count": "战士数量", "warrior_fade_max_dist": "战士消退最大距离",
    "warrior_fade_min_dist": "战士消退最小距离", "watch_path_vision_radius": "监视路径视野半径",
    "whirling_tick": "回旋结算间隔", "width": "宽度", "windup_time": "前摇时间",
    "wraith_vision_duration": "幽灵视野持续时间", "wraith_vision_radius": "幽灵视野半径",
}
LABELS.update(FIELD_LABELS)


def load_tokens(path):
    d = {}
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        m = re.match(r'^\s*"([^"]+)"\s+"(.*)"\s*$', line)
        if m:
            d[m.group(1).lower()] = m.group(2).replace('\\"', '"')
    return d


def load_icon_map():
    """读取 site/assets/_ability_icon_map.tsv → {技能id: 图标相对路径}。

    每行形如「技能id<TAB>assets/abilities/<safeid>.png」。同时以原 id 与其 safeid
    （非字母数字替换为下划线）两种键登记，便于技能 id 与文件名不同时也能命中。
    """
    path = os.path.join(ROOT, "site", "assets", "_ability_icon_map.tsv")
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            aid, rel = parts[0].strip(), parts[1].strip()
            if not aid or not rel:
                continue
            out[aid] = rel
            out.setdefault(re.sub(r"[^A-Za-z0-9]", "_", aid), rel)
    return out


# datafeed special_value 名称 → 中文标签（heading_loc 为空时的兜底）
BASE_VALUE_LABELS = {
    "abilitycooldown": "冷却", "abilitymanacost": "魔法消耗",
    "abilitycastrange": "施法距离", "abilityduration": "持续时间",
    "abilitychanneltime": "持续施法时间",
}


def fmt_num(x):
    """数值格式化：整数去掉 .0，浮点去尾零。"""
    try:
        f = float(x)
    except (TypeError, ValueError):
        return str(x)
    if f.is_integer():
        return str(int(f))
    return ("%f" % f).rstrip("0").rstrip(".")


def clean_heading(h):
    """heading_loc → 纯文本标签：去 HTML、去结尾冒号。"""
    s = re.sub(r"<[^>]+>", "", h or "")
    s = s.replace("\\n", " ").replace("\n", " ").replace("\r", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s.rstrip("：:").strip()


def load_datafeed():
    """从 raw/datafeed/hero_*.json 解析 {技能id: {"params": [{k,l,v}], "innate": bool}}。

    对每个 special_values：heading_loc 非空 → 用去 HTML、去结尾冒号的 heading 作标签；
    否则按 name 映射（AbilityCooldown→冷却 等），再否则跳过。v=values_float 以 "/" 连接，
    去掉多余 .0，is_percentage 末尾加 %；values 为空则跳过。ability_is_innate 记录为 innate。
    """
    out = {}
    ddir = os.path.join(ROOT, "raw", "datafeed")
    if not os.path.isdir(ddir):
        return out
    for fn in os.listdir(ddir):
        if not (fn.startswith("hero_") and fn.endswith(".json")):
            continue
        try:
            j = json.load(open(os.path.join(ddir, fn), encoding="utf-8"))
        except Exception:
            continue
        heroes = (j.get("result", {}).get("data", {}) or {}).get("heroes") or []
        for hero in heroes:
            for ab in hero.get("abilities") or []:
                aid = (ab.get("name") or "").strip()
                if not aid:
                    continue
                entry = out.setdefault(aid, {"params": [], "innate": False, "render": {}})
                entry.setdefault("render", {})
                params = []
                for sv in ab.get("special_values") or []:
                    vals = sv.get("values_float")
                    if not vals:
                        continue
                    vstr = "/".join(fmt_num(x) for x in vals)
                    if not vstr:
                        continue
                    # 描述字符替换用的全量数值：无论该 special_value 有没有显示标签，
                    # 都按 name（小写）登记，供 render_html 代入 %token%。
                    _nm = (sv.get("name") or "").strip()
                    if _nm:
                        entry["render"][_nm.lower()] = vstr
                    if sv.get("is_percentage"):
                        vstr += "%"
                    label = clean_heading(sv.get("heading_loc") or "")
                    if not label:
                        label = BASE_VALUE_LABELS.get((sv.get("name") or "").lower(), "")
                    if not label:
                        continue
                    params.append({"k": (sv.get("name") or "").strip(), "l": label, "v": vstr})
                if params and not entry["params"]:
                    entry["params"] = params
                if ab.get("ability_is_innate"):
                    entry["innate"] = True
    return out


def norm_ability_id(x):
    """把模式自定义技能 id 归一为 datafeed 的基础技能 id（去 darkcarnival_ 前缀与 _dc/_stop_dc 后缀）。"""
    y = re.sub(r"^darkcarnival_", "", x or "")
    y = re.sub(r"_stop_dc$", "", y)
    y = re.sub(r"_dc$", "", y)
    return y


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
    """与 build_site_data.parse_values 一致：解析 AbilityValues 块。"""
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
    if v is None:
        return ""
    v = v.strip()
    if re.match(r'^[\d.\- ]+$', v):
        parts = [p for p in v.split() if p]
        return "/".join(parts) if len(parts) > 1 else "".join(parts)
    return v


def clean_label(s):
    """参数标签清洗：去 HTML 标签、去 %var% 占位、去首尾空白与结尾「：」。"""
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\\n", " ").replace("\\r", " ").replace("\\t", " ")
    s = re.sub(r"%[A-Za-z0-9_]*%", " ", s)
    s = s.replace("%", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.strip("：:；;，,、 ").strip()
    return s


def ability_label(display, field, zh_gm, zh_ab):
    """逐技能字段中文标签：优先 dota_tooltip_ability_<id>_<字段>，逐级回退。"""
    base = ("dota_tooltip_ability_" + display).lower()
    for cand in (field, field.lower()):
        tok = (base + "_" + cand).lower()
        for src in (zh_gm, zh_ab):
            if tok in src:
                cl = clean_label(src[tok])
                # 仅接受含中文的标签；纯英文占位（如 DURATION）视为取不到
                if cl and re.search(r"[\u4e00-\u9fff]", cl):
                    return cl
    fl = field.lower()
    return LABELS.get(fl) or field.replace("_", " ")


def build_params(vals, display, zh_gm, zh_ab):
    """AbilityValues → [{k,l,v}]，过滤结构性字段与全 0 值；数组按级别拼成 a/b/c/d。
    标签优先取逐技能本地化 token，其次通用 FIELD_LABELS/GLOBAL_LABELS，最后字段名。"""
    params = []
    for field, raw in vals.items():
        fl = field.lower()
        if fl in SKIP or fl in EXTRA_SKIP:
            continue
        if fl.startswith("special_bonus"):
            continue
        v = fmt_val(raw)
        if not v or not re.match(r'^[\d.\- /%]+$', v):
            continue
        parts = [p for p in v.split("/") if p.strip() != ""]
        try:
            if parts and all(float(p) == 0 for p in parts):
                continue
        except ValueError:
            pass
        label = ability_label(display, field, zh_gm, zh_ab)
        params.append({"k": field, "l": label.strip(), "v": v})
    return params


def render_html(desc, vals):
    """描述渲染：%var% 代入，%% → %，保留 dcchg 高亮，清掉其它 HTML 标签。

    未知 token 不再写 "?"（会留下"附近?范围内"这类残句），改为明确的"（数值缺失）"标注；
    正常情况下 vals 已由自定义 AbilityValues 与官方 datafeed 数值合并，不会再缺失。
    """
    if not desc:
        return ""

    def lookup(key):
        v = vals.get(key)
        if v is None:
            v = vals.get(key.lower())
        return v

    s = desc.replace("\\n", " ").replace("\\r", " ").replace("\n", " ")
    s = s.replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")
    s = (s.replace("<span class='DarkCarnivalChange'>", "\x01")
          .replace('<span class="DarkCarnivalChange">', "\x01")
          .replace("</span>", "\x02"))
    s = re.sub(r"%([A-Za-z0-9_]+)%",
               lambda m: (fmt_val(lookup(m.group(1))) if lookup(m.group(1)) is not None else "（数值缺失）"), s)
    s = s.replace("%%", "%")
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.replace("\x01", '<span class="dcchg">').replace("\x02", "</span>")


def read_pak_hero_slots(pak, hero):
    """读取 pak 里英雄的基础技能槽（只取英雄块顶层的 AbilityN，跳过嵌套子块）。"""
    path = "scripts/npc/heroes/npc_dota_hero_%s.txt" % hero
    try:
        data = pak.get_file(path).read().decode("utf-8", "replace")
    except Exception:
        return {}
    blk = find_block_lines(data.splitlines(), "npc_dota_hero_%s" % hero)
    depth = 0
    slots = {}
    for s in blk:
        if depth == 1:
            m = re.match(r'^\s*"Ability(\d+)"\s+"([^"]*)"', s)
            if m:
                val = m.group(2)
                if val and val != "generic_hidden" and not val.startswith("special_bonus"):
                    slots[int(m.group(1))] = val
        depth += s.count("{") - s.count("}")
    return slots


def parse_custom_heroes():
    """解析 npc_heroes_custom.txt 的 <key>_dc 块 → {key: {ov, slots:{n:val}}}。"""
    lines = open(os.path.join(NPC, "npc_heroes_custom.txt"), encoding="utf-8", errors="replace").read().splitlines()
    heroes, cur = {}, None
    for ln in lines:
        m = re.match(r'^\s*"npc_dota_hero_([a-z_]+)_dc"\s*$', ln)
        if m:
            cur = {"key": m.group(1), "ov": None, "slots": {}}
            heroes[cur["key"]] = cur
            continue
        if cur is None:
            continue
        mo = re.match(r'^\s*"override_hero"\s+"npc_dota_hero_([a-z_]+)"', ln)
        if mo:
            cur["ov"] = mo.group(1)
        ma = re.match(r'^\s*"Ability(\d+)"\s+"([^"]*)"', ln)
        if ma:
            cur["slots"][int(ma.group(1))] = ma.group(2)
    return heroes


def relic_hero_map():
    txt = open(os.path.join(NPC, "npc_items_relics.txt"), encoding="utf-8", errors="replace").read()
    out = {}
    cur = None
    for ln in txt.splitlines():
        m = re.match(r'^\t"item_dark_carnival_relic_([a-z0-9_]+)"\s*$', ln)
        if m:
            cur = m.group(1)
            continue
        if cur:
            mr = re.match(r'^\s*"RelicHero"\s+"npc_dota_hero_([a-z_]+)"', ln)
            if mr:
                out.setdefault(mr.group(1), []).append(cur)
    return out


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    pak = vpk.open(PAK)
    zh_gm = load_tokens(os.path.join(ROOT, "raw/localization/dark_carnival_game_mode_schinese.txt"))
    en_gm = load_tokens(os.path.join(ROOT, "raw/localization/dark_carnival_game_mode_english.txt"))
    zh_ab = load_tokens(os.path.join(ROOT, "raw/localization/abilities_schinese.txt"))
    en_ab = load_tokens(os.path.join(ROOT, "raw/localization/abilities_english.txt"))
    custom_lines = open(os.path.join(NPC, "npc_abilities_custom.txt"), encoding="utf-8", errors="replace").read().splitlines()
    override_lines = open(os.path.join(NPC, "npc_abilities_override.txt"), encoding="utf-8", errors="replace").read().splitlines()

    # 纪念品中文名（来自已生成的 site/data.js）
    dj = open(os.path.join(ROOT, "site", "data.js"), encoding="utf-8").read()
    relics = json.loads(dj[dj.index("["):dj.rindex("]") + 1])
    relic_zh = {r["k"]: r["zh"] for r in relics}
    rhmap = relic_hero_map()

    custom = parse_custom_heroes()
    icon_map = load_icon_map()
    # 官方 datafeed：未改动/无模式数值的技能回填标准数值；并采集先天技能标记
    df = load_datafeed()
    base_ability_values = {k: v["params"] for k, v in df.items()}
    base_innate = {k: v["innate"] for k, v in df.items()}
    base_render = {k: v.get("render", {}) for k, v in df.items()}

    def ability_info(name):
        """返回 (vals, tex, found)：优先 custom 块，其次 override 块；两者都取以补全数值。"""
        b1 = find_block_lines(custom_lines, name)
        b2 = find_block_lines(override_lines, name)
        vals = {}
        if b1:
            vals.update(parse_values(b1))
        if b2:
            for k, v in parse_values(b2).items():
                vals.setdefault(k, v)
        # 技能顶层数值字段（不在 AbilityValues 内，常见 AbilityCooldown/AbilityManaCost/AbilityCastRange/AbilityCastPoint）
        for _blk in (b1, b2):
            for _ln in _blk:
                _mm = re.match(r'^\s*"(AbilityCooldown|AbilityManaCost|AbilityCastRange|AbilityCastPoint|AbilityChannelTime)"\s+"([^"]*)"', _ln)
                if _mm:
                    vals.setdefault(_mm.group(1), _mm.group(2))
        tex = ""
        for blk in (b1, b2):
            for ln in blk:
                mt = re.match(r'^\s*"AbilityTextureName"\s+"([^"]+)"', ln)
                if mt:
                    tex = mt.group(1)
                    break
            if tex:
                break
        return vals, tex, bool(b1 or b2)

    HERO_DATA = {}
    manifest = []
    seen_tex = set()
    stat_changed = 0
    stat_params = 0
    stat_ab = 0
    for hkey, names in HERO_NAMES.items():
        base = read_pak_hero_slots(pak, hkey)
        cust = custom.get(hkey, {}).get("slots", {})
        # 自定义值里过滤掉非技能（generic_hidden / special_bonus）——这些槽视为不展示
        cust = {n: v for n, v in cust.items()
                if v and v != "generic_hidden" and not v.startswith("special_bonus")}

        abilities = []
        for slot in sorted(set(base) | set(cust)):
            if slot in cust:
                val = cust[slot]
                changed = (val != base.get(slot))
            else:
                val = base[slot]
                changed = False
            display = val.split(",")[0].strip()  # 逗号技能名取第一段查名/展示
            if not display:
                continue
            if display in SKIP_ABILITY_IDS:
                continue

            vals, tex, found = ability_info(display)
            params = build_params(vals, display, zh_gm, zh_ab)
            # 无模式数值（AbilityValues 为空或过滤后为空）→ 用官方 datafeed 标准数值回填
            # （自定义 id 如 xxx_dc / darkcarnival_xxx 归一后再匹配基础技能 id）
            _basep = (base_ability_values.get(display)
                      or base_ability_values.get(norm_ability_id(display)) or [])
            if not params:
                params = _basep
            else:
                _have = set(p["k"].lower() for p in params if p.get("k"))
                for _bp in _basep:
                    _k = (_bp.get("k") or "").lower()
                    if _k and _k not in _have:
                        params.append(_bp); _have.add(_k)
            # 先天技能标记（按技能 id 匹配 datafeed，含自定义 id 归一；匹配不到按 false）
            innate = bool(base_innate.get(display)
                          or base_innate.get(norm_ability_id(display)))

            base_tok = "dota_tooltip_ability_" + display
            zh_name = zh_gm.get(base_tok) or zh_ab.get(base_tok) or HERO_ABILITY_NAME_ZH.get(display) or en_gm.get(base_tok) or en_ab.get(base_tok)
            name = clean(zh_name) if zh_name else display
            dzh = zh_gm.get(base_tok + "_description") or zh_ab.get(base_tok + "_description")
            den = en_gm.get(base_tok + "_description") or en_ab.get(base_tok + "_description")
            if dzh:
                desc_src = dzh
            elif display in HERO_DESC_ZH:
                desc_src = HERO_DESC_ZH[display]
            elif display in TRANS:
                desc_src = TRANS[display]
            else:
                desc_src = den or ""
            # 描述字符替换的数值：自定义 AbilityValues 为主，官方 datafeed 数值回填缺失 token
            # （与 :523-529 的 params 回填同源；key 统一小写以便大小写不敏感匹配）。
            render_vals = {k.lower(): v for k, v in vals.items()}
            _extra = base_render.get(display) or base_render.get(norm_ability_id(display)) or {}
            for _k, _v in _extra.items():
                render_vals.setdefault(_k.lower(), _v)
            html = render_html(desc_src, render_vals)
            # 背景(lore)：取本地化 dota_tooltip_ability_<id>_lore 中文，缺失则留空
            lore_raw = zh_gm.get(base_tok + "_lore") or zh_ab.get(base_tok + "_lore")
            lore = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (lore_raw or "").replace("\\n", " "))).strip()

            # 图标：优先用 _ability_icon_map.tsv 的映射（原 id 或 safeid 命中），且对应 PNG 须物理存在；
            # 否则回退原有 AbilityTextureName / 技能名逻辑（PNG 存在才算），仍无则留空。
            def _icon_if_exists(cand):
                return cand if (cand and os.path.exists(os.path.join(ROOT, "site", cand))) else ""

            icon = (_icon_if_exists(icon_map.get(display))
                    or _icon_if_exists(icon_map.get(re.sub(r"[^A-Za-z0-9]", "_", display))))
            if not icon:
                icon = _icon_if_exists("assets/abilities/%s.png" % display)
            if not icon and tex:
                icon = _icon_if_exists("assets/abilities/%s.png" % tex)
            if tex and display not in seen_tex:
                # 记录纹理名供 tools/extract_hero_assets.py 提取/更新图标
                manifest.append((display, tex))
                seen_tex.add(display)

            stat_ab += 1
            if changed:
                stat_changed += 1
            if params:
                stat_params += 1
            abilities.append({
                "id": display, "n": name, "d": html, "icon": icon,
                "changed": bool(changed), "params": params, "lore": lore,
                "innate": innate,
            })

        # 先天技能排到该英雄技能列表最前，其余保持原相对顺序（稳定排序）
        abilities.sort(key=lambda a: 0 if a.get("innate") else 1)

        reli = [relic_zh.get(k, k) for k in rhmap.get(hkey, [])]
        HERO_DATA[hkey] = {
            "zh": names[0], "en": names[1],
            "portrait": "assets/heroes/%s.png" % hkey,
            "abilities": abilities, "relics": reli,
        }

    with open(os.path.join(ROOT, "site", "data_heroes.js"), "w", encoding="utf-8") as f:
        f.write("// 自动生成：英雄详情数据（技能/中文名/描述/图标/改动标记/完整数值/专属纪念品）。数据来自解包。\n")
        f.write("window.HERO_DATA = ")
        json.dump(HERO_DATA, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    with open(os.path.join(ROOT, "site", "assets", "_ability_manifest.tsv"), "w", encoding="utf-8") as f:
        for a, t in manifest:
            f.write("%s\t%s\n" % (a, t))

    print("英雄:", len(HERO_DATA), "| 技能项:", stat_ab, "| changed:", stat_changed, "| 含 params:", stat_params)
    for k in ("axe", "muerta", "snapfire", "slark"):
        h = HERO_DATA.get(k, {})
        print("样例 %s: 技能 %d 个 -> %s" % (
            k, len(h.get("abilities", [])),
            [(a["id"], "改动" if a["changed"] else "沿用", len(a["params"])) for a in h.get("abilities", [])]))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""生成 site/data_enemies.js：迷乱奇境的敌人 / 首领图鉴数据（可重复运行）。

数据来源与规则（详见任务说明）：
  * 单位：raw/npc/npc_units_custom.txt 的 DOTAUnits 块，逐个顶层 `npc_*` 子块解析
    （KeyValues：顶层键可能用制表符或空格缩进，块内还有 Creature 等嵌套子块，需按花括号深度区分）。
  * 字段：StatusHealth(HP)、AttackDamageMin/Max、ArmorPhysical、MagicalResistance(魔抗)、
    MovementSpeed、AttackRange、Level、AttackCapabilities(无普攻)、Model、Ability1..20。
  * 过滤：内部非战斗单位 / Boss 子对象 / 护盾子体 / 任务目标物、按钮、友方护送 VIP 等从图鉴剔除（见 FILTERED_UNITS）。
  * 中文名：token `<key>` → `<key>:n`，dark_carnival_game_mode_schinese 优先、其次 english；
    都取不到时回退到 key 去掉 npc_dota_/npc_ 前缀与尾部 _dc 后的可读文本。
  * 技能名：`dota_tooltip_ability_<id>`（大小写不敏感），dark_carnival_game_mode_schinese →
    abilities_schinese；先精确 id，再按变体（去 dark_carnival_ 前缀 / 保留首尾去中段 / 取后段）匹配；
    取不到时显示原始 id 并输出 nameFallback=true（前端标注「未本地化」）。
  * 分类 cat：事件NPC / 首领 / 机关 / 召唤物 / 精英 / 小兵（启发式，见 classify）。
    分类非游戏字段，每条带 catConfidence="推断" 与 catRule（命中的规则）。
  * 图标 icon：自动机首领复用 site/assets/bosses/<hero>.png；Cogliacci / Aghanim 从 pak
    `panorama/images/econ/showcase_decorations/` 解码立绘到 site/assets/enemies/ 并引用；
    其余单位 icon=""（前端用分类占位）。
  * 技能数据（补全为「英雄技能」那样可用）：
      - 名称/描述：本地化 zh_gm / zh_ab 的 token `dota_tooltip_ability_<技能id>`、`..._description`。
        先按技能 id 精确匹配；取不到时按「去掉 dark_carnival_ 前缀 / 保留首尾去中段 / 取后段」
        生成变体再匹配（如 dark_carnival_axe_automaton_berserkers_call → axe_berserkers_call）。
        仍取不到：名称回退为技能 id（nameFallback=true），描述留空。
      - 数值：在 raw/npc 下列出的技能文件里按「行 strip == \"技能id\"」定位技能块并解析
        `AbilityValues`；字段标签优先 token `dota_tooltip_ability_<技能id>_<字段>`（同样支持变体），
        其次通用字段中文表（GLOBAL_LABELS + 英雄 FIELD_LABELS），最后字段名。
        过滤结构性字段、FX/内部调参字段（如 fx/gravity/leash/think/height…）与全 0；数组值 join "/"。
      - 描述里的 %var% 用该技能 AbilityValues 代入（未知用 ?），%%→%，保留 dcchg 高亮，清掉其它标签。
      - 图标：优先读技能块 `AbilityTextureName`（161 处）→ 在「插件 spellicons 目录 + pak spellicons」里
        按纹理名匹配 basename（含逐级去尾段回退）；取不到再按技能 id 变体兜底。命中则用 VRF 解码到
        site/assets/enemies/abilities/<safeid>.png，icon 填相对路径；找不到留 ""。

输出：window.ENEMY_DATA = [ { key, n, cat, catConfidence, catRule, hp, dmgMin, dmgMax, armor, mr,
                              ms, rng, level, noAttack, abilities:[{id,n,nameFallback,d,icon,params:[{l,v}]}], icon }, ... ]
"""
import os
import re
import json
import shutil
import subprocess
import tempfile
import itertools
from self_zh import UNIT_NAME_ZH

try:  # 复用 relics 的「结构性字段」过滤表与「字段中文名」
    from build_site_data import SKIP as _BASE_SKIP, GLOBAL_LABELS as _GLOBAL_LABELS
except Exception:  # noqa: BLE001
    _BASE_SKIP = set()
    _GLOBAL_LABELS = {}
try:  # 复用英雄模块的通用字段中文表（技能常用字段，避免重复维护）
    from build_hero_data import FIELD_LABELS as _HERO_FIELD_LABELS
except Exception:  # noqa: BLE001
    _HERO_FIELD_LABELS = {}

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
# 插件自带 spellicons（自定义技能图标）目录：AbilityTextureName 指向的自定义图标多在此（文件系统，非 pak01_dir）
ADDON_SPELLICONS = ("/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/"
                    "game/dota_addons/dark_carnival/panorama/images/spellicons")

# 结构性 / 非展示字段（在 build_site_data.SKIP 之外补充技能块常见项；非数值项另有数值校验兜底）
STRUCT_SKIP = set(_BASE_SKIP) | {
    "enabled", "levelkey", "display_type", "tooltip_summary_properties",
    "abilitybehavior", "abilitycastanimation", "abilitycastgestureslot",
    "damagetypetooltip", "calculatespelldamagetooltip",
}

# 参数中文标签：GLOBAL_LABELS（站点通用）+ FIELD_LABELS（英雄技能通用），键统一小写
PARAM_LABELS = {}
for _m in (_GLOBAL_LABELS, _HERO_FIELD_LABELS):
    for _k, _v in _m.items():
        PARAM_LABELS.setdefault(_k.lower(), _v)

# FX / 内部调参字段：不属于玩家关心的战斗属性，从「属性」表剔除（如 whip_fx_hand_height / gravity / home_leash_radius / think interval）
INTERNAL_FIELD_PATTERNS = [re.compile(p) for p in (
    r"(^|_)fx(_|$)", r"visual", r"animation", r"model", r"playback_rate",
    r"(^|_)camera(_|$)", r"cinematic", r"(^|_)vo(_|$)", r"laugh", r"wobble",
    r"gravity", r"leash", r"think", r"search_step", r"slot_search",
    r"spacing", r"offset", r"(^|_)yaw", r"(^|_)pitch", r"rotation", r"turn_rate",
    r"arc_height", r"spring_k", r"resistance_power", r"resistance_coefficient",
    r"min_height_above", r"randomize", r"phase_timeout", r"height", r"(^|_)hold(_|$)",
    r"(^|_)ai(_|$)", r"process_procs", r"new_behavior", r"partner_check_interval",
    r"respawn_box", r"warning_lead_time", r"death_cinematic",
)]

# 英文单词 -> 中文（字段名按 _ / 空格分词后逐词翻译，覆盖通用战斗字段；无法全译则保留原字段名）
EN_WORD_ZH = {
    "attack": "攻击", "damage": "伤害", "pct": "百分比", "percent": "百分比",
    "radius": "半径", "min": "最小", "max": "最大", "minimum": "最小", "maximum": "最大",
    "range": "范围", "speed": "速度", "slow": "减速", "duration": "持续时间",
    "count": "数量", "delay": "延迟", "width": "宽度", "distance": "距离",
    "cooldown": "冷却", "health": "生命", "threshold": "阈值", "per": "每",
    "second": "秒", "sec": "秒", "cast": "施法", "trigger": "触发", "chase": "追击",
    "order": "指令", "timeout": "超时", "wait": "等待", "after": "后", "self": "自身",
    "stun": "眩晕", "spawn": "生成", "pull": "牵引", "blast": "冲击波", "enrage": "狂暴",
    "aoe": "范围", "bleed": "流血", "throw": "投掷", "status": "状态", "resist": "抗性",
    "channel": "引导", "end": "结束", "wave": "波", "rage": "狂暴", "infest": "寄生",
    "leap": "跳跃", "knockback": "击退", "split": "分裂", "fling": "抛掷", "crush": "碾碎",
    "puddle": "水洼", "partner": "伙伴", "check": "检查", "interval": "间隔",
    "strike": "打击", "acceleration": "加速度", "z": "Z 轴", "bonus": "加成",
    "barrier": "护盾", "block": "格挡", "sidegunner": "侧翼机枪", "fire": "火力",
    "rate": "速率", "pie": "馅饼", "cluster": "集束", "rock": "岩石", "stagger": "失衡",
    "scale": "缩放", "projectile": "弹射物", "volley": "齐射", "line": "线",
    "length": "长度", "lob": "抛投", "travel": "飞行", "time": "时间",
    "initial": "初始", "base": "基础", "impact": "冲击", "swing": "挥击",
    "ground": "地面", "air": "空中", "freeze": "冰冻", "gaze": "凝视", "heal": "治疗",
    "healing": "治疗", "mana": "魔法", "siphon": "虹吸", "drain": "汲取", "regen": "回复",
    "reduction": "降低", "increase": "增加", "multiplier": "倍率", "chance": "几率",
    "proc": "触发", "stack": "层", "stacks": "层数", "charges": "充能",
    "target": "目标", "targets": "目标", "unit": "单位", "units": "单位",
    "hero": "英雄", "enemy": "敌方", "ally": "友方", "allies": "友方",
    "move": "移动", "movement": "移动", "movespeed": "移速", "attackspeed": "攻击速度",
    "dps": "每秒伤害", "area": "范围", "vision": "视野", "ward": "守卫", "turret": "炮台",
    "missile": "导弹", "homing": "追踪", "remnant": "残迹", "egg": "卵",
    "spiderling": "小蜘蛛", "zombie": "僵尸", "tombstone": "墓碑", "skeleton": "骷髅",
    "golem": "傀儡", "imp": "小鬼", "cc": "控制", "stage": "阶段", "phase": "阶段",
    "cycle": "循环", "period": "周期", "tick": "结算", "pulse": "脉冲", "ring": "环",
    "orb": "球", "beam": "光束", "portal": "传送门", "crystal": "水晶",
    "spear": "长矛", "staff": "法杖", "wheel": "轮盘", "num": "数量",
}
EN_WORD_ZH.update({
    "explosion": "爆炸", "creep": "小兵", "dist": "距离", "extra": "额外",
    "drift": "漂移", "chain": "连锁", "frost": "冰霜", "bounce": "弹跳",
    "spire": "尖塔", "impending": "即将", "destination": "目的地", "gloat": "狂笑",
    "push": "推", "icicle": "冰锥", "additional": "额外", "start": "起始",
    "whips": "鞭击", "whip": "鞭击", "crack": "裂痕", "escalation": "递进",
    "scatter": "散落", "fear": "恐惧", "hit": "命中", "whoopee": "呼噜", "cloud": "云",
    "step": "步长", "number": "数量", "granted": "给予", "grow": "成长",
    "restore": "恢复", "restoration": "恢复", "charges": "充能", "max": "最大",
    "small": "小", "medium": "中", "big": "大", "large": "大", "dagger": "匕首",
    "scuttle": "疾行", "rear": "后", "blind": "致盲", "pattern": "轨迹", "hook": "钩",
    "spotlight": "聚光", "single": "单体", "away": "远离", "darkness": "黑暗",
    "separation": "分离", "transformed": "变身", "return": "返回", "release": "释放",
    "suppression": "抑制", "debuff": "减益", "armor": "护甲", "linger": "残留",
    "create": "生成", "absorb": "吸收", "reflect": "反弹", "leech": "汲取",
    "root": "定身", "silence": "沉默", "disarm": "缴械", "immunity": "免疫",
    "pierce": "穿透", "duration": "持续时间",
})
# 补齐残余的英文属性字段分词（覆盖「嚎叫团块/滚石/螺旋弹幕」等 Boss 技能内部参数，
# 目标是把仍以英文内部字段名直出的标签种类降到最低；词表沿用逐词翻译机制）。
EN_WORD_ZH.update({
    "howling": "嚎叫", "mass": "团块", "box": "箱", "tentacle": "触手",
    "roll": "滚动", "spiral": "螺旋", "ramp": "递进", "victory": "胜利",
    "ball": "球", "burn": "灼烧", "banish": "放逐", "to": "至",
    "fart": "臭气", "arc": "弧", "transform": "变身", "transformation": "变身",
    "strength": "强度", "search": "搜寻", "agi": "敏捷", "str": "力量",
    "magic": "魔法", "latch": "钩连", "pool": "水池", "pulverize": "粉碎",
    "web": "蛛网", "forward": "前向", "clown": "小丑", "item": "物品",
    "angle": "角度", "orbit": "环绕", "fall": "下落", "depth": "深度",
    "clearing": "清除", "stop": "停止", "buffer": "缓冲", "enraged": "狂暴",
    "bolt": "闪电", "shield": "护盾", "gods": "神之", "donkies": "驴",
    "insanity": "疯狂", "counter": "计数", "before": "前", "aura": "光环",
    "break": "挣脱", "hop": "跳跃", "windup": "前摇", "zone": "区域",
    "spinner": "旋转", "spread": "散布", "burrow": "潜地", "trail": "轨迹",
    "half": "半", "bulge": "凸出", "swap": "交换", "slop": "余量",
    "stolen": "被窃", "player": "玩家", "revive": "复活", "enabled": "启用",
    "ascension": "升华", "first": "第一", "form": "形态", "expand": "扩张",
    "closest": "最近", "fan": "扇", "behind": "后方", "land": "着陆",
    "home": "归位", "tolerance": "容差", "velocity": "速度", "in": "内",
    "allowance": "余量", "arrive": "抵达", "constant": "恒定", "force": "力",
    "rest": "剩余", "mult": "倍率", "engorge": "吞噬", "death": "死亡",
    "door": "门", "destroy": "摧毁", "nether": "幽冥", "structure": "建筑",
    "mod": "修正", "fired": "发射", "interrupt": "打断", "life": "生命",
    "heroes": "英雄", "gale": "狂风", "acquisition": "获取", "expire": "到期",
    "kill": "击杀", "spell": "技能", "exit": "退出", "tar": "焦油",
    "hp": "生命", "activation": "激活", "tiers": "层数", "shorten": "缩短",
    "grab": "抓取", "turn": "转向", "total": "总计", "change": "变化",
    "gaps": "缺口", "missing": "缺失", "decay": "衰减", "charge": "蓄力",
    "post": "后", "forced": "强制", "pin": "钉住", "roared": "咆哮",
    "roar": "咆哮", "should": "是否", "dispell": "驱散", "preferred": "偏好",
    "mound": "土堆", "summons": "召唤物", "horizontal": "水平", "horiz": "水平",
    "next": "下次", "shock": "震击", "circle": "圈", "deathlust": "嗜死",
    "lead": "提前", "level": "等级", "hatch": "孵化", "drag": "拖拽",
})
# 个别字段整词直译更准确（优先于逐词翻译）
ENEMY_FIELD_LABELS = {
    "aoe": "范围", "base_swing_speed": "基础攻击间隔", "status_resist": "状态抗性",
    "attack_damage_pct": "攻击伤害百分比", "attack_damage_pct_per_second": "每秒攻击伤害百分比",
    "stagger_pct_per_cc_second": "每控制秒失衡百分比", "impact_radius": "冲击半径",
    "initial_cooldown": "初始冷却", "health_threshold_pct": "生命阈值百分比",
    "damage_threshold_pct_of_max": "最大生命伤害阈值百分比",
    "attack_width_initial": "攻击初始宽度", "attack_width_end": "攻击末端宽度",
    "slow_movement_speed": "移动速度减速", "slow_attack_speed": "攻击速度减速",
    "self_stun_duration": "自身眩晕时间", "min_range": "最小射程", "max_range": "最大射程",
    "attack_distance": "攻击距离", "attack_count": "攻击次数", "attack_time": "攻击时间",
}
ENEMY_FIELD_LABELS.update({
    "abilitychargerestoretime": "充能恢复时间", "abilitycastrange": "施法距离",
    "abilitycharges": "充能", "abilitycooldown": "冷却", "abilityduration": "持续时间",
    "abilitymanacost": "魔法消耗", "abilitydamage": "技能伤害",
    "whips_per_phase": "每阶段鞭击次数", "crack_initial_time": "裂痕初始延迟",
    "crack_duration": "裂痕持续时间", "crack_interval": "裂痕间隔",
    "crack_end_width_step": "裂痕末端宽度步长", "whip_interval": "鞭击间隔",
})


def _zh_field(field):
    """字段中文名：总表 → 整词表 → 逐词翻译；无法翻译返回 None。"""
    fl = field.lower()
    if fl in PARAM_LABELS:
        return PARAM_LABELS[fl]
    if fl in ENEMY_FIELD_LABELS:
        return ENEMY_FIELD_LABELS[fl]
    toks = [t for t in re.split(r"[_\s]+", fl) if t]
    def _tr(t):
        if t in EN_WORD_ZH:
            return EN_WORD_ZH[t]
        if t.endswith("s") and t[:-1] in EN_WORD_ZH:
            return EN_WORD_ZH[t[:-1]]
        return None
    outs = [_tr(t) for t in toks]
    if toks and all(outs):
        return "".join(outs)
    return None


def _is_internal_field(field):
    fl = field.lower()
    return any(p.search(fl) for p in INTERNAL_FIELD_PATTERNS)


# ---- 过滤：非敌人内部单位 / 子对象 / 目标物 ----
# 判据：这些不是「要打的敌人」。宁可少列内部体，也不把它们塞进敌人列表。
# 【实测】公告员（invisiblebox）、Aghanim 可击毁晶体/长矛子对象、Sven 自动机护盾子体；
# 【推断·按命名】护送/守护友方 VIP、路径点、取回/占领/按钮/营救等任务目标物、无 HP 指示器；
# 奖励金鸡（掉金袋，非战斗）。
FILTERED_UNITS = {
    "npc_dota_announcer_cogliacci": "公告员（隐形盒模型，非战斗内部单位）",
    "npc_dota_boss_aghanim_crystal": "Aghanim 可击毁晶体子对象（HP10，npc_dota_base_additive）",
    "npc_dota_boss_aghanim_spear": "Aghanim 长矛子对象（HP10，npc_dota_base_additive）",
    "npc_dota_dark_carnival_sven_automaton_warcry_orbit_shield": "Sven 自动机护盾子体（HP8）",
    "npc_dota_dark_carnival_escort_vip": "护送任务友方 VIP（目标单位）",
    "npc_dota_dark_carnival_defend_vip": "守护任务友方 VIP（目标单位）",
    "npc_dota_dark_carnival_escort_waypoints": "护送路径点标记",
    "npc_dota_dark_carnival_retrieval_object": "取回任务目标物",
    "npc_dota_dark_carnival_channel_outpost": "引导占领点",
    "npc_dota_dark_carnival_press_button": "机关按钮",
    "npc_dota_dark_carnival_rescue_prison": "营救任务囚笼",
    "npc_dota_dark_carnival_capture_point": "占领点",
    "npc_dota_dark_carnival_zealot_mound": "狂热者土堆（任务目标物）",
    "npc_dota_building_airlock_indicator": "空气闸指示器（无 HP）",
    "npc_dota_creature_bonus_chicken": "奖励金鸡（掉落金袋，非战斗单位）",
    "npc_dota_dark_carnival_funhouse_event_npc_oracle_tarot": "算命先生（事件 NPC，已按站点清理决定移除）",
}
# 内部体命名兜底（防新增单位漏网）：护盾子体 / 公告员
INTERNAL_KEY_PATTERNS = [
    re.compile(r"_orbit_shield$"),
    re.compile(r"^npc_dota_announcer_"),
]


def is_filtered(key):
    k = key.lower()
    return k in FILTERED_UNITS or any(p.search(k) for p in INTERNAL_KEY_PATTERNS)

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
    "armor": "ArmorPhysical", "mr": "MagicalResistance",
    "ms": "MovementSpeed", "rng": "AttackRange", "level": "Level",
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
    for tok in (base, base + ":n"):
        if tokens["zh_gm"].get(tok, "").strip():
            return clean(tokens["zh_gm"][tok])
    if key in UNIT_NAME_ZH:
        return UNIT_NAME_ZH[key]
    for tok in (base, base + ":n"):
        if tokens["en_gm"].get(tok, "").strip():
            return clean(tokens["en_gm"][tok])
    return fallback_name(key)


# ---------------------------------------------------------------------------
# 分类
# ---------------------------------------------------------------------------
def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def is_no_attack(d):
    """单位是否为无普攻（AttackCapabilities 含 DOTA_UNIT_CAP_NO_ATTACK）。"""
    return "DOTA_UNIT_CAP_NO_ATTACK" in str(d.get("AttackCapabilities", "")).upper()


def classify(key, d):
    """启发式分类，返回 (类别, 命中规则)。类别非游戏字段，前端须标注「推断」。"""
    k = key.lower()
    if "funhouse_event_npc" in k or "event_npc" in k:
        return "事件NPC", "key:funhouse_event_npc"
    # 首领：IsBossCreature 标记、键含 boss / roshan，或以 automaton 结尾
    if d.get("IsBossCreature") == "1":
        return "首领", "字段 IsBossCreature=1"
    if "boss" in k:
        return "首领", "key:boss"
    if "roshan" in k:
        return "首领", "key:roshan"
    if k.endswith("automaton"):
        return "首领", "key:automaton"
    for s in MECH_KEYS:
        if s in k:
            return "机关", "keyword:" + s
    for s in SUMMON_KEYS:
        if s in k:
            return "召唤物", "keyword:" + s
    for s in ELITE_KEYS:
        if s in k:
            return "精英", "keyword:" + s
    # 补充：显赫但不含关键词的高血量英雄单位，按精英处理
    if d.get("ConsideredHero") == "1" and to_int(d.get("StatusHealth")) >= 10000:
        return "精英", "字段 ConsideredHero=1 且 HP>=10000"
    return "小兵", "default"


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
    """字段中文标签：优先逐技能 token（含变体），其次通用字段中文表，最后字段名。"""
    for v in ability_variants(display):
        tok = ("dota_tooltip_ability_" + v + "_" + field).lower()
        for src in (tokens["zh_gm"], tokens["zh_ab"]):
            if tok in src:
                lab = clean_label(src[tok])
                if lab and re.search(r"[\u4e00-\u9fff]", lab):
                    return lab
    zh = _zh_field(field)
    if zh:
        return zh
    return field.replace("_", " ")


def build_params(vals, display, tokens):
    """AbilityValues → [{l,v}]：剔除结构性字段、FX/内部调参字段与全 0；数组按级别 join "/"。"""
    params = []
    for field, raw in vals.items():
        fl = field.lower()
        if fl in STRUCT_SKIP or fl.startswith("special_bonus"):
            continue
        if _is_internal_field(fl):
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


def ability_texture(display, blocks):
    """读取技能块内的 AbilityTextureName（自定义技能图标名）；无则 None。"""
    for fn in ABILITY_FILES:
        ls = blocks.get(fn)
        if not ls:
            continue
        blk = find_block_lines(ls, display)
        if blk:
            for line in blk:
                m = re.match(r'^\s*"AbilityTextureName"\s+"([^"]+)"', line, re.I)
                if m:
                    return m.group(1).strip()
    return None


def enrich_ability(display, tokens, blocks):
    vals = ability_values(display, blocks)
    name, nvar = ability_name(display, tokens)
    desc = ability_desc(display, tokens, vals, nvar)
    params = build_params(vals, display, tokens)
    return {"id": display, "n": name, "nameFallback": nvar is None,
            "d": desc, "icon": "", "params": params}


def build_spellicon_index(pak):
    """basename -> ("pak"|"fs", 路径)。插件自带 spellicons（文件系统）优先覆盖基础 pak。"""
    idx = {}
    for path in pak:
        if path.startswith(SPELLICON_PREFIX) and path.endswith(".vtex_c"):
            idx[os.path.basename(path)] = ("pak", path)
    if os.path.isdir(ADDON_SPELLICONS):
        for bn in os.listdir(ADDON_SPELLICONS):
            if bn.endswith(".vtex_c"):
                idx[bn] = ("fs", os.path.join(ADDON_SPELLICONS, bn))
    return idx


def _name_candidates(name):
    """把技能 id / 纹理名展开为可能的 spellicon basename：逐级去掉尾段（如 ringmaster_impalement_arts → ringmaster_impalement → ringmaster）。"""
    toks = (name or "").split("_")
    out = []
    for i in range(len(toks), 0, -1):
        n = "_".join(toks[:i])
        if n:
            out.append(n)
    return out


def find_icon_pak(display, texture, idx):
    """按 AbilityTextureName 优先、技能 id 变体兜底定位 spellicon。返回 (kind, path) 或 None。"""
    # 1) AbilityTextureName：精确，或逐级去掉尾段（如 ringmaster_impalement_arts → ringmaster_impalement）
    if texture:
        for n in _name_candidates(texture):
            key = n + "_png.vtex_c"
            if key in idx:
                return idx[key]
    variants = ability_variants(display)
    # 2) 技能 id 变体：精确 <variant>_png.vtex_c
    for v in variants:
        key = v + "_png.vtex_c"
        if key in idx:
            return idx[key]
    # 3) 技能 id 变体：包含匹配（只对足够具体的变体，避免 dark_carnival 之类泛前缀误命中）
    for v in variants:
        if len(v) < 8:
            continue
        matches = [bn for bn in idx if v in bn]
        if matches:
            matches.sort(key=lambda b: (len(b), b))
            return idx[matches[0]]
    return None


def extract_ability_icons(pending, pak):
    """pending: {safe_id: (kind, path)}；解码到 ABILITY_ICON_DIR/<safe_id>.png，并清理已不再使用的旧图标。"""
    os.makedirs(ABILITY_ICON_DIR, exist_ok=True)
    # 清理上一轮遗留、本轮不再生成的图标，保证数据与资产一致
    for fn in os.listdir(ABILITY_ICON_DIR):
        if fn.endswith(".png") and fn[:-4] not in pending:
            try:
                os.remove(os.path.join(ABILITY_ICON_DIR, fn))
            except OSError:
                pass
    if not pending:
        print("[图标] 技能图标输出 0 / 0")
        return set()
    if not os.path.isfile(VRF):
        print("[图标] 未找到 VRF（%s），跳过技能图标提取" % VRF)
        return {s for s in pending if os.path.isfile(os.path.join(ABILITY_ICON_DIR, s + ".png"))}
    tmp = tempfile.mkdtemp(prefix="enemy_ab_icons_")
    tin, tout = os.path.join(tmp, "in"), os.path.join(tmp, "out")
    os.makedirs(tin, exist_ok=True)
    os.makedirs(tout, exist_ok=True)
    try:
        for safe, (kind, path) in pending.items():
            try:
                if kind == "pak":
                    with open(os.path.join(tin, safe + ".vtex_c"), "wb") as f:
                        f.write(pak.get_file(path).read())
                else:
                    shutil.copyfile(path, os.path.join(tin, safe + ".vtex_c"))
            except Exception as exc:  # noqa: BLE001
                print("[图标] 技能图标提取失败 %s：%s" % (path, exc))
        subprocess.run([VRF, "-i", tin, "--recursive", "--decompile",
                        "-o", tout, "--threads", "8", "-q"],
                       capture_output=True, text=True)
        for safe in pending:
            src = os.path.join(tout, safe + ".png")
            if os.path.isfile(src):
                shutil.copyfile(src, os.path.join(ABILITY_ICON_DIR, safe + ".png"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    done = {s for s in pending if os.path.isfile(os.path.join(ABILITY_ICON_DIR, s + ".png"))}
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
    units_all, block_count, duplicates = parse_units(NPC_UNITS)
    blocks = load_ability_blocks()
    extract_boss_portraits()

    # ---- 过滤非敌人内部单位 / 子对象 / 目标物 ----
    filtered = [(k, FILTERED_UNITS.get(k.lower()) or "内部体命名规则")
                for k, _ in units_all if is_filtered(k)]
    units = [(k, d) for k, d in units_all if not is_filtered(k)]

    # pak 技能图标索引（vpk 可用时）
    pak = None
    icon_index = {}
    try:
        import vpk
        pak = vpk.open(PAK)
        icon_index = build_spellicon_index(pak)
    except Exception as exc:  # noqa: BLE001
        print("[图标] 无法读取 pak（%s），技能图标留空" % exc)

    # ---- 技能富化（按技能 id 去重；同时读取 AbilityTextureName）----
    ab_ids, seen = [], set()
    for _key, d in units:
        for a in collect_abilities(d):
            if a not in seen:
                seen.add(a)
                ab_ids.append(a)
    ab_tex = {aid: ability_texture(aid, blocks) for aid in ab_ids}
    ab_info = {aid: enrich_ability(aid, tokens, blocks) for aid in ab_ids}

    # ---- 技能图标：AbilityTextureName 优先 → id 变体兜底 → 统一解码 → 回填 ----
    tex_hit = 0
    if pak is not None:
        pending = {}
        for aid in ab_ids:
            src = find_icon_pak(aid, ab_tex.get(aid), icon_index)
            if src:
                pending[safe_ability_id(aid)] = src
                if ab_tex.get(aid):
                    tnames = {c + "_png.vtex_c" for c in _name_candidates(ab_tex[aid])}
                    if os.path.basename(src[1]) in tnames:
                        tex_hit += 1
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
        cat, cat_rule = classify(key, d)
        abilities = [ab_info[a] for a in collect_abilities(d)]
        entry = {"key": key, "n": name, "cat": cat,
                 "catConfidence": "推断", "catRule": cat_rule,
                 "noAttack": is_no_attack(d)}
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
    mr_n = sum(1 for e in data if e["mr"] is not None)
    noatk_n = sum(1 for e in data if e["noAttack"])
    with_ab = sum(1 for e in data if e["abilities"])
    all_ab = [a for e in data for a in e["abilities"]]
    ab_total = len(all_ab)
    ab_named = sum(1 for a in all_ab if not a.get("nameFallback"))
    ab_desc = sum(1 for a in all_ab if a["d"])
    ab_params = sum(1 for a in all_ab if a["params"])
    ab_icon = sum(1 for a in all_ab if a["icon"])
    by_key = {e["key"]: e for e in data}
    cog = by_key.get("npc_dota_boss_cogliacci")

    print("单位块: %d | 去重后单位: %d | 过滤内部体: %d | 输出单位: %d | 重复键: %s"
          % (block_count, len(units_all), len(filtered), len(data), duplicates or "无"))
    print("过滤的内部体名单（%d）:" % len(filtered))
    for k, why in filtered:
        print("  - %s（%s）" % (k, why))
    print("分类计数（均为启发式推断）: " + " | ".join("%s=%d" % (c, cat_count.get(c, 0))
                              for c in ("首领", "精英", "小兵", "机关", "召唤物", "事件NPC")))
    print("有图标单位: %d | 有魔法抗性: %d / %d | 无普攻: %d / %d"
          % (icon_n, mr_n, len(data), noatk_n, len(data)))
    print("Cogliacci 技能数（数据实际）: %d" % (len(cog["abilities"]) if cog else 0))
    print("技能: 条目 %d 个（%d 个含技能）" % (ab_total, with_ab))
    print("  有中文名: %d / %d | 有描述: %d | 有 params: %d | 有图标: %d（其中按 AbilityTextureName 命中 %d）"
          % (ab_named, ab_total, ab_desc, ab_params, ab_icon, tex_hit))
    print("名称回退（本地化无 token，显示 id 并标「未本地化」）: %d 个" % len(fallback_names))
    if fallback_names:
        print("  回退样例: " + ", ".join(fallback_names[:12]) + (" ..." if len(fallback_names) > 12 else ""))
    if missing_fields:
        print("字段缺失（相关单位数）: " + " | ".join(
            "%s=%d" % (f, len(v)) for f, v in missing_fields.items()))

    # 技能「属性」标签本地化统计：仍为纯英文（无中文）的标签种类
    eng_labels = {}
    for e in data:
        for a in e["abilities"]:
            for p in a["params"]:
                lab = p.get("l", "")
                if re.search(r"[A-Za-z]", lab) and not re.search(r"[\u4e00-\u9fff]", lab):
                    eng_labels[lab] = eng_labels.get(lab, 0) + 1
    print("技能属性标签：仍为英文的标签种类 %d（目标 ≤30）" % len(eng_labels))
    if eng_labels:
        top = sorted(eng_labels.items(), key=lambda kv: (-kv[1], kv[0]))
        print("  英文标签样例: " + ", ".join("%s(%d)" % (k, v) for k, v in top[:30]))

    samples = ["npc_dota_boss_cogliacci", "npc_dota_clown_melee_creep",
               "npc_dota_giga_melee_clown", "npc_dota_axe_automaton"]
    print("---- 样例单位 ----")
    for k in samples:
        e = by_key.get(k)
        if not e:
            print("%s: 缺失" % k)
            continue
        print("%s | %s | 分类=%s(%s) | HP=%s 攻=%s-%s 甲=%s 魔抗=%s 移速=%s 距离=%s 等级=%s | 无普攻=%s | 技能=%s | 图标=%s"
              % (k, e["n"], e["cat"], e["catRule"], e["hp"], e["dmgMin"], e["dmgMax"], e["armor"],
                 e["mr"], e["ms"], e["rng"], e["level"], e["noAttack"],
                 [(a["id"], a["n"]) for a in e["abilities"]], e["icon"] or "（无）"))

    print("---- 抽查技能 ----")
    for aid in ("dark_carnival_cogliacci_whip", "giga_clown_melee_smash",
                "dark_carnival_axe_automaton_berserkers_call"):
        a = ab_info.get(aid)
        if not a:
            print("%s: 不存在" % aid)
            continue
        print("%s | n=%s | fallback=%s | icon=%s | params(%d)=%s"
              % (aid, a["n"], a.get("nameFallback"), a["icon"] or "（无）", len(a["params"]),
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

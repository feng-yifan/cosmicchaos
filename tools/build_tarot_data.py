#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析「迷乱奇境」塔罗牌（Tarot）22 张大阿卡纳，生成 site/data_tarot.js。

数据源（Valve KeyValues 本地化 Tokens）：
  raw/localization/dark_carnival_game_mode_schinese.txt（优先）
  raw/localization/dark_carnival_game_mode_english.txt（中文缺失时兜底）

名称 token：DarkCarnival_Tarot_<key>
效果 token：DarkCarnival_Tarot_<key>_Description

输出：window.TAROT_DATA = [{key, zh, en, effect, hasEffect}, ...]
"""

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOC = os.path.join(ROOT, "raw", "localization")
OUT_FILE = os.path.join(ROOT, "site", "data_tarot.js")

ZH_FILE = os.path.join(LOC, "dark_carnival_game_mode_schinese.txt")
EN_FILE = os.path.join(LOC, "dark_carnival_game_mode_english.txt")

# 大阿卡纳 22 张，保持此顺序
TAROT_KEYS = [
    "the_fool", "the_magician", "the_high_priestess", "the_empress", "the_emperor",
    "the_heirophant", "the_lovers", "the_chariot", "strength", "the_hermit",
    "wheel_of_fortune", "justice", "the_hanged_man", "death", "temperance",
    "the_devil", "the_tower", "the_star", "the_moon", "the_sun", "judgement",
    "the_world",
]

# 匹配形如  "键"\t\t"值"  的行；值内允许转义引号
TOKEN_RE = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"\s*$')
# {d:...} 或 {s:...} 占位符
PLACEHOLDER_RE = re.compile(r"\{[ds]:[^}]*\}")


def _unescape(s):
    """还原 KeyValues 字符串中的转义。"""
    return s.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def load_tokens(path):
    """从本地化文件读取 键->值（大小写不敏感）。"""
    tokens = {}
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            m = TOKEN_RE.match(line)
            if m:
                tokens[m.group(1).lower()] = _unescape(m.group(2))
    return tokens


def clean_effect(s):
    """清洗效果文本：换行分隔、去 HTML、占位符→X、%%→%、压缩空白。"""
    if not s:
        return ""
    s = re.sub(r"<br\s*/?>", "；", s, flags=re.I)      # <br>/<br/> → 分隔符
    s = re.sub(r"[。！？!?]\s*；", lambda m: m.group(0)[0], s)  # 句末标点后不重复加分隔符
    s = re.sub(r"<[^>]+>", "", s)                       # 去其它 HTML 标签
    s = PLACEHOLDER_RE.sub("X", s)                      # {d:...}/{s:...} → X
    s = s.replace("%%", "%")                            # %% → %
    s = re.sub(r"\s+", " ", s).strip()                  # 压缩空白
    s = re.sub(r"[；;]\s*$", "", s).strip()             # 去掉结尾多余分隔符
    return s


def main():
    zh = load_tokens(ZH_FILE)
    en = load_tokens(EN_FILE)

    data = []
    for key in TAROT_KEYS:
        name_token = ("DarkCarnival_Tarot_" + key).lower()
        desc_token = name_token + "_description"

        zh_name = zh.get(name_token) or en.get(name_token) or key
        en_name = en.get(name_token) or ""

        effect = clean_effect(zh.get(desc_token, ""))
        if not effect:
            effect = clean_effect(en.get(desc_token, ""))

        data.append({
            "key": key,
            "zh": zh_name,
            "en": en_name,
            "effect": effect,
            "hasEffect": bool(effect),
        })

    header = "// 自动生成：塔罗牌(Tarot) 22 张大阿卡纳数据。请勿手改，运行 tools/build_tarot_data.py 重新生成。\n"
    body = "window.TAROT_DATA = " + json.dumps(data, ensure_ascii=False, indent=0) + ";\n"
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(header + body)

    have = [d for d in data if d["hasEffect"]]
    missing = [d["key"] for d in data if not d["hasEffect"]]
    print("写入:", OUT_FILE)
    print("总数:", len(data), "| 有效果:", len(have), "| 缺失:", len(missing))
    print("缺失:", ", ".join(missing) if missing else "(无)")


if __name__ == "__main__":
    main()

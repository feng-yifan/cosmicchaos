#!/usr/bin/env python3
"""
从本机 Dota 2 (Source 2) 的 pak 中提取 dark_carnival 活动模式相关文件。

背景：
  Dota 2 大部分资源打包在 game/dota/pak01_dir.vpk（Source 2 VPK v2，
  数据分散在同目录的 pak01_000.vpk ... 分块里）。本脚本用 pip 包 `vpk`
  打开目录索引并抽取指定文件。

依赖：
  python3 -m venv venv && ./venv/bin/pip install vpk

用法：
  ./venv/bin/python extract_vpk.py

说明：
  - game/dota_addons/dark_carnival/ 本身就是「散装」目录（未打包），
    其 scripts/npc、scripts/vscripts 等可直接复制，无需解包。
  - 本脚本只负责从 pak 里取散装目录没有的东西：本地化字符串表。
"""

import os
import vpk

GAME_ROOT = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta"
PAK = os.path.join(GAME_ROOT, "game/dota/pak01_dir.vpk")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw", "localization")

# 目标：活动模式专用的完整字符串表（英/中）
TARGETS = [
    "resource/localization/dark_carnival_game_mode_english.txt",
    "resource/localization/dark_carnival_game_mode_schinese.txt",
    # 活动新增技能/物品在通用表里也有一小部分词条，可一并取出
    "resource/localization/abilities_english.txt",
    "resource/localization/abilities_schinese.txt",
]


def main():
    os.makedirs(OUT, exist_ok=True)
    pak = vpk.open(PAK)
    print(f"打开 {PAK}，条目数 {len(pak)}")
    for name in TARGETS:
        try:
            data = pak.get_file(name).read()
        except KeyError:
            print(f"  [跳过] 未找到 {name}")
            continue
        dst = os.path.join(OUT, os.path.basename(name))
        with open(dst, "wb") as f:
            f.write(data)
        print(f"  [写出] {dst} ({len(data)} 字节)")


if __name__ == "__main__":
    main()

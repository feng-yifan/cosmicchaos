#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取 raw/version/changelog.json，生成 site/data_changelog.js。

输出：window.CHANGELOG = [ ... ]（紧凑 JSON，与其它 data_*.js 风格一致）
幂等：相同输入重复运行输出完全一致。
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_FILE = os.path.join(ROOT, "raw", "version", "changelog.json")
OUT_FILE = os.path.join(ROOT, "site", "data_changelog.js")

HEADER = "// 自动生成：更新记录（游戏版本间的变化，最新在前）。请勿手改，运行 tools/build_changelog.py 重新生成。\n"


def main():
    with open(SRC_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise SystemExit("changelog.json 顶层必须是数组")
    body = "window.CHANGELOG = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(HEADER + body)
    print("写入:", OUT_FILE)
    print("记录数:", len(data))


if __name__ == "__main__":
    main()

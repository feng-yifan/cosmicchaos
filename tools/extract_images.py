#!/usr/bin/env python3
"""从 Dota2 pak / 插件提取并解码图片资源到 site/assets/。
- 纪念品图标：panorama/images/items/dark_carnival_game_mode/*.vtex_c（主 pak）
- 英雄头像：panorama/images/heroes/...（主 pak，优先大图，回退 icons）
- 首领图标：插件 panorama/images/heroes/icons/npc_dota_hero_*_carnival_png.vtex_c
需：vpk 库（python）、ValveResourceFormat 的 Source2Viewer-CLI。
"""
import os, re, json, shutil, subprocess, sys
import vpk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAK = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk"
ADDON = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota_addons/dark_carnival"
VRF = os.environ.get("VRF", "/tmp/vrf/Source2Viewer-CLI")
TMP_IN = "/tmp/vtex_in"
TMP_OUT = "/tmp/vtex_out"
ASSETS = os.path.join(ROOT, "site", "assets")

BOSS_KEYS = ["axe", "lich", "sven", "morphling", "tidehunter", "pugna", "life_stealer"]


def relic_keys():
    s = open(os.path.join(ROOT, "site", "data.js"), encoding="utf-8").read()
    arr = json.loads(s[s.index("["):s.rindex("]") + 1])
    return [r["k"] for r in arr]


def hero_keys():
    txt = open(os.path.join(ROOT, "raw", "npc", "herolist.txt"), encoding="utf-8").read()
    return re.findall(r'"npc_dota_hero_([a-z_]+)"', txt)


def main():
    pak = vpk.open(PAK)
    os.makedirs(TMP_IN, exist_ok=True)
    for sub in ("relics", "heroes", "bosses"):
        os.makedirs(os.path.join(TMP_IN, sub), exist_ok=True)
    got = {"relics": 0, "heroes": 0, "bosses": 0}
    miss = {"relics": [], "heroes": [], "bosses": []}

    def ex_pak(src, dst):
        try:
            data = pak.get_file(src).read()
            open(dst, "wb").write(data); return True
        except Exception:
            return False

    for k in relic_keys():
        src = f"panorama/images/items/dark_carnival_game_mode/dark_carnival_relic_{k}_png.vtex_c"
        dst = os.path.join(TMP_IN, "relics", k + ".vtex_c")
        if ex_pak(src, dst): got["relics"] += 1
        else: miss["relics"].append(k)

    for k in hero_keys():
        cands = [
            f"panorama/images/heroes/npc_dota_hero_{k}_png.vtex_c",
            f"panorama/images/heroes/icons/npc_dota_hero_{k}_png.vtex_c",
        ]
        dst = os.path.join(TMP_IN, "heroes", k + ".vtex_c")
        ok = False
        for src in cands:
            if ex_pak(src, dst): ok = True; break
        if ok: got["heroes"] += 1
        else: miss["heroes"].append(k)

    for k in BOSS_KEYS:
        src = os.path.join(ADDON, "panorama/images/heroes/icons", f"npc_dota_hero_{k}_carnival_png.vtex_c")
        dst = os.path.join(TMP_IN, "bosses", k + ".vtex_c")
        if os.path.exists(src):
            shutil.copyfile(src, dst); got["bosses"] += 1
        else:
            miss["bosses"].append(k)

    print("提取 vtex:", got, "缺失:", {k: v[:6] for k, v in miss.items()})

    # 解码
    if os.path.isdir(TMP_OUT):
        shutil.rmtree(TMP_OUT)
    cmd = [VRF, "-i", TMP_IN, "--recursive", "--decompile", "-o", TMP_OUT, "--threads", "8", "-q"]
    print("运行:", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-500:]); print(r.stderr[-500:])

    # 拷贝到 site/assets
    for sub in ("relics", "heroes", "bosses"):
        os.makedirs(os.path.join(ASSETS, sub), exist_ok=True)
        srcdir = os.path.join(TMP_OUT, sub)
        n = 0
        if os.path.isdir(srcdir):
            for f in os.listdir(srcdir):
                if f.lower().endswith(".png"):
                    shutil.copyfile(os.path.join(srcdir, f), os.path.join(ASSETS, sub, f)); n += 1
        print(f"{sub}: 输出 {n} png")


if __name__ == "__main__":
    main()

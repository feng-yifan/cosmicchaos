#!/usr/bin/env python3
"""提取英雄技能图标与斯拉克头像（vtex_c -> png）。读取 _ability_manifest.tsv。"""
import os, shutil, subprocess
import vpk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAK = "/home/viktor/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk"
VRF = os.environ.get("VRF", "/tmp/vrf/Source2Viewer-CLI")
TMP_IN = "/tmp/hin"
TMP_OUT = "/tmp/hout"
HIN_AB = os.path.join(TMP_IN, "abilities")
HIN_HERO = os.path.join(TMP_IN, "heroes")
ASSETS = os.path.join(ROOT, "site", "assets")


def main():
    if os.path.isdir(TMP_IN):
        shutil.rmtree(TMP_IN)
    os.makedirs(HIN_AB, exist_ok=True)
    os.makedirs(HIN_HERO, exist_ok=True)
    pak = vpk.open(PAK)
    manifest = [l.split("\t") for l in open(os.path.join(ASSETS, "_ability_manifest.tsv"), encoding="utf-8").read().splitlines() if "\t" in l]
    n_ab = 0
    miss = []
    for ability, tex in manifest:
        cands = [f"panorama/images/spellicons/{tex}_png.vtex_c"]
        if "/" in tex:
            cands.append(f"panorama/images/spellicons/{tex.split('/')[-1]}_png.vtex_c")
        ok = False
        for c in cands:
            try:
                data = pak.get_file(c).read()
                open(os.path.join(HIN_AB, ability + ".vtex_c"), "wb").write(data)
                ok = True; n_ab += 1; break
            except Exception:
                continue
        if not ok:
            miss.append((ability, tex))
    # slark 头像
    for c in ["panorama/images/heroes/npc_dota_hero_slark_png.vtex_c",
              "panorama/images/heroes/icons/npc_dota_hero_slark_png.vtex_c"]:
        try:
            data = pak.get_file(c).read()
            open(os.path.join(HIN_HERO, "slark.vtex_c"), "wb").write(data); break
        except Exception:
            continue
    print("技能图标提取:", n_ab, "缺失:", len(miss), miss[:8])

    if os.path.isdir(TMP_OUT):
        shutil.rmtree(TMP_OUT)
    r = subprocess.run([VRF, "-i", TMP_IN, "--recursive", "--decompile", "-o", TMP_OUT, "--threads", "8", "-q"],
                       capture_output=True, text=True)
    print(r.stdout[-300:], r.stderr[-300:])
    for sub, dst in (("abilities", os.path.join(ASSETS, "abilities")), ("heroes", os.path.join(ASSETS, "heroes"))):
        os.makedirs(dst, exist_ok=True)
        src = os.path.join(TMP_OUT, sub)
        n = 0
        if os.path.isdir(src):
            for f in os.listdir(src):
                if f.lower().endswith(".png"):
                    shutil.copyfile(os.path.join(src, f), os.path.join(dst, f)); n += 1
        print(sub, "输出", n, "png")


if __name__ == "__main__":
    main()

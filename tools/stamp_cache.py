#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""静态站自动缓存失效（幂等）。

做四件事：
1. 生成 site/asset_hashes.js：site/assets/ 下所有图片 -> 内容 md5 前8；
2. 计算 site/ 全局版本号写入 site/build_version.txt（HTML 版本探测用）：
   图片复用第 1 步的 asset_map（不重复读图），并另计入 asset_map 的规范化摘要与
   site/index.html 去掉 cache-bust 块后的正文指纹（只改 index 文案也会换版本）；
3. 重写 site/index.html：本地 script/link 资源追加 ?v=<该文件内容 md5 前8>；
4. 在 <head> 起始注入缓存失效块（HTML 版本探测 + 强制重载）。

每次数据构建/部署前运行；重复运行输出字节一致。
用法： python3 tools/stamp_cache.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_DIR = os.path.join(REPO_ROOT, "site")
INDEX_PATH = os.path.join(SITE_DIR, "index.html")
BUILD_VERSION_PATH = os.path.join(SITE_DIR, "build_version.txt")
ASSET_HASHES_PATH = os.path.join(SITE_DIR, "asset_hashes.js")

EXCLUDE_FILES = {"index.html", "build_version.txt", "asset_hashes.js"}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}

CACHE_BUST_START = "<!--cache-bust-start-->"
CACHE_BUST_END = "<!--cache-bust-end-->"


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def md5_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_site_files():
    """按相对路径排序返回 site/ 下需参与全局版本计算的文件绝对路径。"""
    entries = []
    for root, dirs, files in os.walk(SITE_DIR):
        dirs.sort()
        for name in files:
            abs_path = os.path.join(root, name)
            rel = os.path.relpath(abs_path, SITE_DIR).replace(os.sep, "/")
            if rel in EXCLUDE_FILES:
                continue
            if rel.endswith(".map"):
                continue
            entries.append((rel, abs_path))
    entries.sort(key=lambda x: x[0])
    return entries


def compute_global_version(asset_map: dict[str, str]) -> str:
    """全局版本 = md5( 文件行 + asset_map 摘要 + index 正文指纹 ) 前10位。

    - asset_map 里的图片路径直接跳过（不再 md5_file）：其内容已由 generate_asset_hashes()
      按 "路径:md5前8" 算过；这里把按路径排序的 "路径:hash" 行的 md5 作为摘要计入
      ——任一图片内容变 -> 摘要变 -> 全局版本变，没变则不变。
    - site/index.html 仍在 EXCLUDE_FILES 中（其中的 __BUILD__ 是自指）；这里改为把
      去掉 cache-bust 块（以及本脚本写入的 ?v=）后的正文 md5 计入，只改 index 文案
      也能让全局版本变。用去 block 后的文本，避免 __BUILD__ 自指。
    """
    h = hashlib.md5()
    for rel, abs_path in iter_site_files():
        if rel in asset_map:
            continue
        file_hash = md5_file(abs_path)
        h.update(("%s:%s\n" % (rel, file_hash)).encode("utf-8"))
    asset_lines = "".join(
        "%s:%s\n" % (rel, asset_map[rel]) for rel in sorted(asset_map)
    )
    h.update(("__asset_map__:%s\n" % md5_bytes(asset_lines.encode("utf-8"))).encode("utf-8"))
    with open(INDEX_PATH, "r", encoding="utf-8", newline="") as f:
        index_body = remove_block(f.read())
    index_body = re.sub(r"\?v=[0-9a-f]{8}\b", "", index_body)
    h.update(("__index_body__:%s\n" % md5_bytes(index_body.encode("utf-8"))).encode("utf-8"))
    return h.hexdigest()[:10]


def generate_asset_hashes() -> dict:
    """生成 site/asset_hashes.js：图片相对路径 -> 内容 md5 前8。"""
    mapping = {}
    assets_root = os.path.join(SITE_DIR, "assets")
    if os.path.isdir(assets_root):
        for root, dirs, files in os.walk(assets_root):
            dirs.sort()
            for name in files:
                ext = os.path.splitext(name)[1].lower()
                if ext not in IMAGE_EXTS:
                    continue
                abs_path = os.path.join(root, name)
                rel = os.path.relpath(abs_path, SITE_DIR).replace(os.sep, "/")
                mapping[rel] = md5_file(abs_path)[:8]
    ordered = {k: mapping[k] for k in sorted(mapping)}
    body = (
        "/* 由 tools/stamp_cache.py 生成，请勿手改。图片相对路径 -> 内容 md5 前8 */\n"
        "window.ASSET_HASH = "
        + json.dumps(ordered, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + ";\n"
    )
    with open(ASSET_HASHES_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(body)
    return ordered


def strip_v_param(url: str) -> str:
    """去掉查询串里的 v 参数，保留其余部分。"""
    frag = ""
    if "#" in url:
        url, frag = url.split("#", 1)
        frag = "#" + frag
    if "?" in url:
        path, query = url.split("?", 1)
        params = [p for p in query.split("&") if p and not p.startswith("v=")]
        url = path + ("?" + "&".join(params) if params else "")
    return url + frag


def is_local(url: str) -> bool:
    return not re.match(r"^(?:https?:|//|data:|#)", url, re.I)


def cache_bust_tag(tag: str, attr: str) -> str:
    """在单个 <script>/<link> 标签内给指定属性追加 ?v=<文件md5前8>。"""
    pat = re.compile(r"(\b" + re.escape(attr) + r"\s*=\s*)([\"'])(.*?)\2", re.I | re.S)
    m = pat.search(tag)
    if not m:
        return tag
    orig = m.group(3)
    if not is_local(orig):
        return tag
    cleaned = strip_v_param(orig)
    # 仅取路径部分判断文件是否存在（忽略残余查询串/片段）
    path_only = cleaned.split("?")[0].split("#")[0]
    if not path_only:
        return tag
    fs_path = os.path.join(SITE_DIR, path_only)
    if not os.path.isfile(fs_path):
        return tag  # 文件不存在则跳过
    version = md5_file(fs_path)[:8]
    sep = "&" if "?" in cleaned else "?"
    new_url = cleaned + sep + "v=" + version
    return tag[: m.start(3)] + new_url + tag[m.end(3):]


def process_tags(html: str) -> str:
    script_re = re.compile(r"<script\b[^>]*>", re.I)
    link_re = re.compile(r"<link\b[^>]*>", re.I)
    html = script_re.sub(lambda m: cache_bust_tag(m.group(0), "src"), html)
    html = link_re.sub(lambda m: cache_bust_tag(m.group(0), "href"), html)
    return html


def remove_block(html: str) -> str:
    return re.sub(
        r"\n?" + re.escape(CACHE_BUST_START) + r".*?" + re.escape(CACHE_BUST_END),
        "",
        html,
        flags=re.S,
    )


def build_block(global_version: str) -> str:
    return (
        CACHE_BUST_START + "\n"
        '<meta http-equiv="Cache-Control" content="no-store">\n'
        '<meta http-equiv="Pragma" content="no-cache">\n'
        '<script>window.__BUILD__="' + global_version + '";'
        "(function(){try{if(location.search.indexOf('cb=')>=0)return;}catch(e){};"
        "try{fetch('build_version.txt?_='+Date.now(),{cache:'no-store'})"
        ".then(function(r){return r.ok?r.text():'';})"
        ".then(function(v){v=(v||'').trim();"
        "if(v&&v!==window.__BUILD__){"
        "var u=location.pathname+location.search;"
        "location.replace(u+(u.indexOf('?')<0?'?':'&')+'cb='+Date.now()+location.hash);"
        "}}).catch(function(){});}catch(e){}})();</script>\n"
        + CACHE_BUST_END
    )


def rewrite_index(global_version: str) -> None:
    with open(INDEX_PATH, "r", encoding="utf-8", newline="") as f:
        html = f.read()
    html = remove_block(html)
    html = process_tags(html)
    block = build_block(global_version)
    # 在 <head> 起始注入（紧跟 <head> 之后）
    html = re.sub(r"<head>", lambda _m: "<head>\n" + block, html, count=1, flags=re.I)
    with open(INDEX_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(html)


def main() -> int:
    if not os.path.isdir(SITE_DIR):
        print("找不到 site 目录：%s" % SITE_DIR, file=sys.stderr)
        return 1
    # 先生成图片哈希表（同时复用于全局版本），再据其计算全局版本并重写 index
    asset_map = generate_asset_hashes()
    global_version = compute_global_version(asset_map)
    rewrite_index(global_version)
    with open(BUILD_VERSION_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(global_version + "\n")
    print("全局版本: %s" % global_version)
    print("图片哈希条目: %d" % len(asset_map))
    print("已重写: %s" % INDEX_PATH)
    print("已生成: %s" % ASSET_HASHES_PATH)
    print("已写入: %s" % BUILD_VERSION_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

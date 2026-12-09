# -*- coding: utf-8 -*-
"""
prerender.py —— 把 dist/ 里三个页面渲染成静态 HTML

为什么需要：
    页面内容是 JS 从 data/*.js 注入的，原始 HTML 只有 5 KB 壳子。
    Google 会执行 JS，但百度基本不会 —— 它看到的是白页，等于没内容可收。

做法：
    用无头 Chrome 打开 dist 里的页面，等 JS 渲染完，把最终 DOM 抓下来覆盖原文件。
    用的还是 render.js 那套逻辑，不另写一份模板，所以不会和线上长得不一样。
    浏览器打开时 JS 会再渲染一遍，结果一致，不会闪。

前提：
    dist/ 必须先由 tools/deploy.py 生成。

用法：
    python tools/prerender.py            # 有 Chrome 就渲染，没有就跳过（不阻断部署）
    python tools/prerender.py --strict   # 没有 Chrome 直接报错
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

# 每页至少要出现的卡片数，防止把「数据未加载」的错误页当成结果写回去
PAGES = {
    "index.html": 700,
    "movies.html": 120,
    "catalog.html": 270,
}

CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_chrome():
    for c in CANDIDATES:
        p = shutil.which(c) if not os.path.isabs(c) else (c if os.path.exists(c) else None)
        if p:
            return p
    return None


def dump(chrome, path):
    url = "file:///" + path.replace("\\", "/").lstrip("/")
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
           "--hide-scrollbars", "--virtual-time-budget=12000", "--dump-dom", url]
    out = subprocess.run(cmd, capture_output=True, timeout=180).stdout
    html = out.decode("utf-8", errors="replace")
    i = html.find("<!DOCTYPE")
    if i < 0:
        i = html.find("<html")
    return html[i:] if i >= 0 else ""


def main():
    strict = "--strict" in sys.argv
    chrome = find_chrome()
    if not chrome:
        msg = "没找到 Chrome/Edge，跳过预渲染（部署照常，但爬虫只能看到空壳）"
        if strict:
            raise SystemExit(msg)
        print("  " + msg)
        return

    print(f"  使用 {chrome}")
    for page, min_cards in PAGES.items():
        path = os.path.join(DIST, page)
        if not os.path.exists(path):
            print(f"  跳过 {page}：dist 里没有它")
            continue
        html = dump(chrome, path)
        cards = html.count('class="card"')
        if cards < min_cards:
            print(f"  !! {page} 只渲染出 {cards} 张卡片（至少应有 {min_cards}），保留原文件")
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"  {page:16s} {cards:4d} 张卡片  {len(html.encode('utf-8')) / 1024:7.0f} KB")


if __name__ == "__main__":
    main()

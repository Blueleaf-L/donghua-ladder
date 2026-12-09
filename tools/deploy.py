# -*- coding: utf-8 -*-
"""
deploy.py —— 组装要上传到 Cloudflare Worker 的文件到 dist/

只打包页面运行必需的文件。源数据、脚本、文档不上传：
    data/works.json、covers.json、series_alias.json、exclude.json  是数据源
    tools/、docs/                                                是开发用的
    candidates.csv                                              是给你填写的

三个审计页（audit.html / candidates.html / movie_audit.html）**不再上线**（2026-12-04 用户决定）：
它们是脚本生成的产物，只在本地用。打包清单里没有它们，CI 里也不需要它们存在。

用法：
    python tools/deploy.py
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

# (源路径, 目标路径)
FILES = [
    ("index.html", "index.html"),
    ("movies.html", "movies.html"),
    ("catalog.html", "catalog.html"),
    ("css/style.css", "css/style.css"),
    ("js/i18n.js", "js/i18n.js"),
    ("js/domain.js", "js/domain.js"),
    ("js/render.js", "js/render.js"),
    ("js/main.js", "js/main.js"),
    ("js/movie_main.js", "js/movie_main.js"),
    ("js/catalog_main.js", "js/catalog_main.js"),
    ("data/works.js", "data/works.js"),
    ("data/movies.js", "data/movies.js"),
    ("data/pre2015.js", "data/pre2015.js"),
    # 站点图标（tools/make_logo.py 生成）。logo.png / logo-1024.png 是透明底原图，
    # 页面暂时没用到，不进包，省 480 KB。
    ("assets/logo/logo-tile.png", "assets/logo/logo-tile.png"),
    ("assets/logo/favicon.png", "assets/logo/favicon.png"),
    ("assets/logo/apple-touch.png", "assets/logo/apple-touch.png"),
]


def main():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)

    total = 0
    for src, dst in FILES:
        s = os.path.join(ROOT, src)
        if not os.path.exists(s):
            print(f"  缺少 {src}，先跑 python tools/build.py")
            continue
        d = os.path.join(DIST, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        size = os.path.getsize(d)
        total += size
        print(f"  {dst:28s} {size / 1024:7.1f} KB")

    # 打包前的自检：页面引用的四个脚本必须都在
    missing = [dst for _, dst in FILES
               if not os.path.exists(os.path.join(DIST, dst))]
    if missing:
        raise SystemExit(f"打包不完整，缺少：{missing}")

    print(f"\ndist/ 已就绪，共 {total / 1024:.0f} KB，可以上传了")
    print("上传命令：npx wrangler deploy")
    print("（主域名 donghuasite.top 绑在 Worker broken-tree-ebd4 上，见 wrangler.toml；")
    print("  不要用 wrangler pages deploy —— 那个项目名不存在，Pages 也不管主域名）")


if __name__ == "__main__":
    main()

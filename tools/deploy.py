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
    # 社交分享卡片（tools/make_og.py 生成，1200×630）
    ("assets/og/cover.png", "assets/og/cover.png"),
    # 搜索收录：robots.txt 接管 Cloudflare 托管版（那份会屏蔽 Baiduspider）
    ("robots.txt", "robots.txt"),
]


def last_commit_date():
    """站点内容的最后改动日期。取不到就用今天 —— sitemap 的 lastmod 宁新旧不假。"""
    import datetime
    import subprocess
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs"], cwd=ROOT,
            stderr=subprocess.DEVNULL, timeout=10).decode().strip()
        if out:
            return out
    except Exception:
        pass
    return datetime.date.today().isoformat()


def write_sitemap():
    """三个页面。作品独立页以后加进来时，在这里追加 URL 即可。"""
    import datetime
    urls = [
        ("https://donghuasite.top/", "1.0", "daily"),
        ("https://donghuasite.top/movies", "0.8", "weekly"),
        ("https://donghuasite.top/catalog", "0.8", "weekly"),
    ]
    stamp = last_commit_date()
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, prio, freq in urls:
        body.append("  <url>")
        body.append(f"    <loc>{loc}</loc>")
        body.append(f"    <lastmod>{stamp}</lastmod>")
        body.append(f"    <changefreq>{freq}</changefreq>")
        body.append(f"    <priority>{prio}</priority>")
        body.append("  </url>")
    body.append("</urlset>")
    with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")
    print(f"  {'sitemap.xml':28s} {len(urls)} 个 URL，lastmod {stamp}")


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

    write_sitemap()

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

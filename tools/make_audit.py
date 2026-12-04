# -*- coding: utf-8 -*-
"""
make_audit.py —— 生成 audit.html，逐条列出封面匹配结果，供人工抽查

读 data/works.json 与 data/covers.json，输出根目录的 audit.html。
机器匹配不可能百分之百正确，这份表就是给人扫一眼用的。

标黄（待确认）的两种情况：
    1. src=old —— 走了旧封面库兜底，若作品名其实含季数标记则可疑
    2. 条目播出年份与作品年份相差超过 1 年

用法：
    python tools/make_audit.py
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEASON = re.compile(r"第\s*[0-9一二三四五六七八九十]+\s*[季部期]|[上中下]\s*[篇卷]|年番\s*[0-9]*|特别篇")
ORDER = {"exact": 0, "season": 1, "old": 2, "none": 3, "rejected": 4}


def main():
    works = json.load(open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8"))
    covers = json.load(open(os.path.join(ROOT, "data", "covers.json"), encoding="utf-8"))["covers"]

    rows = []
    for y in works["years"]:
        for w in y["works"]:
            c = covers.get(w["id"], {})
            src = c.get("src", "none")
            air = c.get("air") or ""
            air_year = int(air[:4]) if air[:4].isdigit() else None
            suspect = False
            if src == "old" and SEASON.search(w["title"]):
                suspect = True
            if air_year and abs(air_year - y["year"]) > 1:
                suspect = True
            rows.append({
                "year": y["year"], "title": w["title"], "tier": w["tier"],
                "src": src, "name": c.get("name") or "", "air": air,
                "sid": c.get("sid") or "", "sus": suspect,
            })

    rows.sort(key=lambda r: (r["year"], ORDER.get(r["src"], 9), r["title"]))
    sus = sum(1 for r in rows if r["sus"])
    none = sum(1 for r in rows if r["src"] == "none")

    out = os.path.join(ROOT, "audit.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write('''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>封面匹配审计</title><style>
body{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;padding:24px;background:#f6f8fa;color:#1a232c}
h1{font-size:20px;margin:0 0 6px}
p{font-size:13px;color:#5a6672;margin:0 0 16px;line-height:1.7}
table{border-collapse:collapse;width:100%;background:#fff;font-size:12.5px;box-shadow:0 1px 3px rgba(0,0,0,.08);border-radius:8px;overflow:hidden}
th,td{padding:7px 10px;text-align:left;border-bottom:1px solid #eef2f5}
th{background:#f0f4f8;font-weight:600;color:#44525f;position:sticky;top:0}
tr.sus td{background:#fff8e6}
tr.none td{background:#f7f8fa;color:#8b96a0}
.tag{display:inline-block;padding:1px 6px;border-radius:4px;font-size:11px}
.t-exact{background:#e6f4ea;color:#256b3a}
.t-season{background:#e8f0fa;color:#26557f}
.t-old{background:#fdf0e3;color:#8a5a20}
.t-none,.t-rejected{background:#eceff2;color:#7a858f}
</style></head><body>''')
        f.write(f'<h1>封面匹配审计</h1><p>共 {len(rows)} 部 · 无封面 {none} 部 · 待人工确认 {sus} 部（标黄）<br>'
                '来源：exact 名称完全一致 / season 季数与主体名同时一致 / old 无季数标题回退旧库 / none 空缺</p>')
        f.write('<table><thead><tr><th>年</th><th>作品</th><th>评级</th><th>来源</th>'
                '<th>匹配到的条目</th><th>播出</th><th>ID</th></tr></thead><tbody>')
        for r in rows:
            cls = "none" if r["src"] == "none" else ("sus" if r["sus"] else "")
            f.write(f'<tr class="{cls}"><td>{r["year"]}</td><td>{html.escape(r["title"])}</td>'
                    f'<td>{html.escape(r["tier"])}</td>'
                    f'<td><span class="tag t-{r["src"]}">{r["src"]}</span></td>'
                    f'<td>{html.escape(r["name"])}</td><td>{r["air"]}</td><td>{r["sid"]}</td></tr>')
        f.write("</tbody></table></body></html>")

    print(f"已生成 {out}")
    print(f"  共 {len(rows)} 部，无封面 {none}，待确认 {sus}")


if __name__ == "__main__":
    main()

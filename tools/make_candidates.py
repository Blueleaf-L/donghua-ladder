# -*- coding: utf-8 -*-
"""
make_candidates.py —— 为没有封面的作品列出同系列候选，供人工去 Bangumi 核对

读 data/works.json 与 data/covers.json，输出根目录的 candidates.html。

为什么需要人工：原表的季数体系和 Bangumi 的编号体系不一致
（原表「完美世界 年番4」对应 Bangumi「完美世界 第五季」），机器不敢猜。
这份页面列出同系列全部候选，人工确认后把正确名字填进最后一列。

用法：
    python tools/make_candidates.py
"""
import csv
import html
import json
import os
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.animeko.org/v2/subjects/search"
UA = "ani/6.4.1"


def search(q, limit=40):
    url = API + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20)).get("items", [])
    except Exception:
        return []


def main():
    works = json.load(open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8"))
    covers = json.load(open(os.path.join(ROOT, "data", "covers.json"), encoding="utf-8"))["covers"]

    rows = []
    for y in works["years"]:
        for w in y["works"]:
            if covers.get(w["id"], {}).get("poster"):
                continue
            key = w["series"] or w["title"]
            head = key[:3]
            cands = []
            for it in search(key):
                nm = it.get("nameCn") or it.get("name") or ""
                if head and head in nm:
                    cands.append((nm, it.get("airDate") or "", it["id"]))
            cands.sort(key=lambda x: x[1] or "9999")
            rows.append({"year": y["year"], "id": w["id"], "title": w["title"],
                         "tier": w["tier"], "cands": cands[:8]})
            time.sleep(0.4)

    # CSV 供 Excel 填写：浏览器里填的东西一刷新就丢，Excel 保存后能直接交给我读。
    # 用 utf-8-sig 写 BOM，否则 Excel 打开中文会乱码。
    csv_out = os.path.join(ROOT, "candidates.csv")
    with open(csv_out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["年份", "作品ID", "我表里的名字", "评级",
                    "同系列候选（名称|播出日期）", "Bangumi上的正确名字"])
        for r in rows:
            cands = " ; ".join(f"{nm}|{air}" for nm, air, _ in r["cands"])
            w.writerow([r["year"], r["id"], r["title"], r["tier"], cands, ""])

    out = os.path.join(ROOT, "candidates.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write('''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bangumi 待查清单</title><style>
body{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;padding:24px;background:#f6f8fa;color:#1a232c;font-size:13px}
h1{font-size:20px;margin:0 0 8px}
p{font-size:13px;color:#5a6672;margin:0 0 18px;line-height:1.75}
p b{color:#1a232c}
table{border-collapse:collapse;width:100%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.08);border-radius:8px;overflow:hidden}
th,td{padding:9px 10px;text-align:left;border-bottom:1px solid #eef2f5;vertical-align:top}
th{background:#f0f4f8;font-weight:600;color:#44525f;font-size:12px}
tr:hover td{background:#fafcfd}
.cands{display:flex;flex-wrap:wrap;gap:5px}
.cands a{display:inline-block;padding:2px 8px;border-radius:5px;background:#f0f4f8;color:#2b4a63;text-decoration:none;font-size:12px}
.cands a:hover{background:#e2ebf3}
.cands a i{font-style:normal;color:#8b96a0;margin-left:5px;font-size:11px}
.none{color:#a35a12;font-size:12px}
input{width:100%;min-width:150px;padding:5px 8px;border:1px solid #d5dde5;border-radius:6px;font:inherit;font-size:12.5px;background:#fffdf5}
input:focus{outline:none;border-color:#2b5f86;box-shadow:0 0 0 3px rgba(43,95,134,.12)}
</style></head><body>''')
        f.write('<h1>Bangumi 待查清单</h1>'
                f'<p>共 <b>{len(rows)}</b> 部作品没有封面。下面的候选条目按播出日期排，点开可去 Bangumi 核对。</p>'
                '<p><b>这一页只用来核对，不用来填写。</b>浏览器里填的内容一刷新就丢。<br>'
                '请打开同目录的 <b>candidates.csv</b>，用 Excel 填最后一列「Bangumi上的正确名字」，保存后告诉我，我读文件写进映射表。<br>'
                '年番类海报通常不更新，如果确认用同系列第一季的也行，填「用第一季」即可。</p>')
        f.write('<table><thead><tr><th style="width:52px">年份</th><th style="width:190px">我表里的名字</th>'
                '<th>同系列候选（点击核对）</th><th style="width:210px">Bangumi 上的正确名字</th></tr></thead><tbody>')
        for r in rows:
            f.write(f'<tr><td>{r["year"]}</td><td>{html.escape(r["title"])}'
                    f'<div style="color:#8b96a0;font-size:11.5px;margin-top:2px">{html.escape(r["tier"])}</div></td><td>')
            if r["cands"]:
                f.write('<div class="cands">')
                for nm, air, sid in r["cands"]:
                    f.write(f'<a href="https://bgm.tv/subject/{sid}" target="_blank" rel="noopener">'
                            f'{html.escape(nm)}<i>{air}</i></a>')
                f.write('</div>')
            else:
                f.write('<span class="none">同系列在 Bangumi 没有找到任何条目</span>')
            f.write('</td><td><input type="text" placeholder="填 Bangumi 上的名字"></td></tr>')
        f.write("</tbody></table></body></html>")

    print(f"已生成 {out} | {len(rows)} 部待查")


if __name__ == "__main__":
    main()

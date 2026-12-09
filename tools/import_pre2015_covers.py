# -*- coding: utf-8 -*-
"""
import_pre2015_covers.py —— 把人工填好的封面链接导入 data/pre2015_covers.json

流程：
    1. 打开 pre2015_missing_covers.csv（Excel 直接双击）
    2. 在「封面链接（图片直链，https 开头）」列粘贴图片直链
       —— 必须是图片本身，不是作品页地址；粘贴前可以先在浏览器里打开确认是图
    3. 保存，运行 python tools/import_pre2015_covers.py
    4. python tools/build.py

只处理填了链接的行，空行跳过，可以分批填。填错的链接会列出来但不写入，
不会污染数据。

用法：
    python tools/import_pre2015_covers.py
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "pre2015_missing_covers.csv")
COVERS = os.path.join(ROOT, "data", "pre2015_covers.json")
DATA = os.path.join(ROOT, "data", "pre2015.json")
COL = "封面链接（图片直链，https 开头）"


def main():
    if not os.path.exists(CSV_PATH):
        sys.exit(f"找不到 {CSV_PATH}")
    valid_ids = set()
    for g in json.load(open(DATA, encoding="utf-8"))["years"]:
        for w in g["works"]:
            valid_ids.add(w["id"])

    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
    table = json.load(open(COVERS, encoding="utf-8")) if os.path.exists(COVERS) else \
        {"meta": {"schema": 1}, "covers": {}}

    ok, bad, empty = [], [], 0
    for r in rows:
        url = (r.get(COL) or "").strip()
        if not url:
            empty += 1
            continue
        wid = r.get("作品ID", "").strip()
        if wid not in valid_ids:
            bad.append((wid, r.get("作品名", ""), "ID 不在 pre2015.json 里"))
            continue
        if not url.startswith("https://"):
            bad.append((wid, r.get("作品名", ""), "链接不是 https:// 开头"))
            continue
        table["covers"][wid] = {
            "poster": url,
            "thumb": url,
            "name": r.get("作品名", ""),
            "src": "manual",
        }
        ok.append((wid, r.get("作品名", "")))

    json.dump(table, open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"已导入 {len(ok)} 条，跳过空白 {empty} 条，有问题 {len(bad)} 条")
    for wid, name, why in bad:
        print(f"  ✗ {wid} {name}：{why}")
    if ok:
        print("下一步：python tools/build.py")


if __name__ == "__main__":
    main()

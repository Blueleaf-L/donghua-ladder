# -*- coding: utf-8 -*-
"""
extract_xlsx.py —— 从三份清洗小样生成 data/works.json

输入：数据清洗/国产动画_{2024,2025,2026}小样.xlsx（各 9 个 sheet 的星型模型）
输出：data/works.json，纯数据，不含任何逻辑、不含封面

为什么不用 openpyxl：这三份 xlsx 没有 sharedStrings，字符串全是 inlineStr，
用标准库 zipfile + ElementTree 直接解析内部 XML 就够，不引入第三方依赖。

用法：
    python tools/extract_xlsx.py
"""
import glob
import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = r"D:/donghuasite.top2/数据清洗"
OUT = os.path.join(ROOT, "data", "works.json")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

VALID_CODES = {"S", "A", "B", "C", "D", "F"}


def load_sheets(path):
    """返回 {sheet 名: zip 内路径}，以及已打开的 ZipFile。"""
    z = zipfile.ZipFile(path)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid2target = {r.get("Id"): r.get("Target") for r in rels}
    mapping = {}
    for sh in wb.iter(NS + "sheet"):
        target = rid2target.get(sh.get(RNS + "id"), "").lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        mapping[sh.get("name")] = target
    return z, mapping


def read_rows(z, target):
    """逐行读出单元格显示值。inlineStr 与普通值都处理。"""
    root = ET.fromstring(z.read(target))
    for row in root.iter(NS + "row"):
        vals = []
        for c in row.iter(NS + "c"):
            if c.get("t") == "inlineStr":
                vals.append("".join(t.text or "" for t in c.iter(NS + "t")))
            else:
                v = c.find(NS + "v")
                vals.append(v.text if v is not None else "")
        yield vals


def read_table(z, mapping, name):
    """按表头把 sheet 读成 list[dict]，短行补空。"""
    rows = list(read_rows(z, mapping[name]))
    header = rows[0]
    return [dict(zip(header, r + [""] * (len(header) - len(r)))) for r in rows[1:]]


def norm_code(code):
    code = (code or "").strip().upper()
    return code if code in VALID_CODES else "N"


def build_year(path):
    year = int(re.search(r"_(\d{4})", os.path.basename(path)).group(1))
    z, mapping = load_sheets(path)
    works = read_table(z, mapping, "作品主表")
    rels = read_table(z, mapping, "作品公司关系")

    companies_by_id = {}
    for r in rels:
        companies_by_id.setdefault(r["作品ID"], []).append(r["公司名"])

    items = []
    for w in works:
        series = w["系列名"]
        items.append({
            "id": w["作品ID"],
            "title": w["作品名"],
            # 系列名和作品名相同时留空，页面不必重复显示
            "series": "" if series == w["作品名"] else series,
            "season": w["季/篇章"],
            "tech": w["技术形态"],
            "genre": w["题材来源"],
            "director": w["导演"],
            "tier": w["评级档位"],
            "code": norm_code(w["评级代码"]),
            "strength": w["评级强度"],
            "companies": companies_by_id.get(w["作品ID"], []),
            "note": w["备注"],
        })
    z.close()
    return {"year": year, "works": items}


DEFAULT_YEARS = tuple(range(2015, 2027))


def main():
    # 用法：python tools/extract_xlsx.py          → 默认 2015-2026（天梯范围）
    #      python tools/extract_xlsx.py 1979 2014 → 早期作品目录用
    #      python tools/extract_xlsx.py 2016 2026 → 指定起止年份
    argv = sys.argv[1:]
    if len(argv) >= 2:
        want = set(range(int(argv[0]), int(argv[1]) + 1))
    elif len(argv) == 1:
        want = {int(argv[0])}
    else:
        want = set(DEFAULT_YEARS)

    paths = sorted(glob.glob(os.path.join(SRC_DIR, "国产动画_*小样.xlsx")))
    paths = [p for p in paths
             if int(re.search(r"_(\d{4})", os.path.basename(p)).group(1)) in want]
    if not paths:
        raise SystemExit(f"在 {SRC_DIR} 下没找到 {sorted(want)} 年份的小样")

    years = [build_year(p) for p in paths]
    payload = {
        "meta": {
            "schema": 1,
            "source": "数据清洗/国产动画_{2024,2025,2026}小样.xlsx",
            "note": "纯数据，不含封面与排序；排序与分档逻辑在 js/domain.js",
        },
        "years": years,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    total = sum(len(y["works"]) for y in years)
    print(f"已生成 {OUT}")
    for y in years:
        print(f"  {y['year']}: {len(y['works'])} 部")
    print(f"  合计 {total} 部")


if __name__ == "__main__":
    main()

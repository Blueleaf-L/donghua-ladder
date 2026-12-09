# -*- coding: utf-8 -*-
"""
audit_pre2015_series.py —— 把 2014 及以前数据里的「系列混合」行挑出来

背景：早期数据里有一类行不是「一部作品」，而是「一个系列」，
原表用「数量 32+」这种写法表示它下面还有若干部没拆开。
直接放进作品目录会变成一条假装成作品的假数据。

这个脚本做三件事：
  1. 读合集里的《系列汇总》sheet（原表系列行已被移到这里，共 19 条）
  2. 用「来源表 + 来源行」反查作品主表，确认没有漏网的
  3. 额外找出作品主表里「名字本身就是系列」的行（标题以「系列」结尾）

输出：
    pre2015_series.csv    可核对的清单（UTF-8 带 BOM，Excel 直接打开不乱码）

用法：
    python tools/audit_pre2015_series.py
"""
import csv
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r"D:/donghuasite.top2/数据清洗/国产动画_2014及以前合集.xlsx"
OUT = os.path.join(ROOT, "pre2015_series.csv")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def sheets(path):
    z = zipfile.ZipFile(path)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid = {r.get("Id"): r.get("Target") for r in rels}
    mapping = {}
    for sh in wb.iter(NS + "sheet"):
        t = rid[sh.get(RNS + "id")].lstrip("/")
        if not t.startswith("xl/"):
            t = "xl/" + t
        mapping[sh.get("name")] = t
    return z, mapping


def table(z, mapping, name):
    root = ET.fromstring(z.read(mapping[name]))
    rows = []
    for r in root.iter(NS + "row"):
        vals = []
        for c in r.iter(NS + "c"):
            if c.get("t") == "inlineStr":
                vals.append("".join(x.text or "" for x in c.iter(NS + "t")))
            else:
                v = c.find(NS + "v")
                vals.append(v.text if v is not None else "")
        rows.append(vals)
    head = rows[0]
    return [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows[1:]]


def line_no(s):
    m = re.search(r"\d+", s or "")
    return m.group(0) if m else ""


def main():
    if not os.path.exists(SRC):
        sys.exit(f"找不到源文件：{SRC}")
    z, mapping = sheets(SRC)
    series = table(z, mapping, "系列汇总")
    works = table(z, mapping, "作品主表")
    z.close()

    work_key = {(w["来源表"], line_no(w["来源行"])) for w in works}
    rows = []
    leak = 0

    for s in series:
        m = re.match(r"(.+?)\s*第(\d+)行", s["来源"])
        src_t = m.group(1) if m else s["来源"]
        src_l = m.group(2) if m else ""
        hit = [w for w in works
               if w["来源表"] == src_t and line_no(w["来源行"]) == src_l]
        if hit:
            leak += 1
        rows.append({
            "分类": "A 原表系列行",
            "名称": s["系列名"],
            "公司": s["公司"],
            "年份": s["起止年份"],
            "原表数量": re.sub(r".*数量原文\s*", "", s["备注"]).split("；")[0].strip(),
            "在作品表中的情况": ("⚠ 混入：" + hit[0]["作品名"]) if hit else "未混入",
            "出处": s["来源"],
            "建议": "不进作品目录；单独作系列说明或后续拆分",
        })

    # 作品主表里标题本身以「系列」结尾的
    for w in works:
        if w["作品名"].endswith("系列"):
            rows.append({
                "分类": "B 作品表内的系列行",
                "名称": w["作品名"],
                "公司": "（见关系表）",
                "年份": w["年份"],
                "原表数量": "1",
                "在作品表中的情况": f"就是作品 {w['作品ID']} 本身",
                "出处": f"{w['来源表']} {w['来源行']}",
                "建议": "待你确认：改名成单部作品，还是也归入系列",
            })

    # 作品名 = 系列根名的行（是单部作品，但名字和系列行撞）
    # 特例：原表系列名是简称，作品名是全称，光靠前缀匹配抓不到
    ALIAS = {"喜羊羊": "喜羊羊与灰太狼"}
    bases = []
    for s in series:
        b = re.sub(r"系列.*$", "", s["系列名"]).strip()
        if b:
            bases.append((ALIAS.get(b, b), s["系列名"]))
    for w in works:
        for b, full in bases:
            if w["作品名"] == b:
                rows.append({
                    "分类": "C 系列首作（名字同系列名）",
                    "名称": w["作品名"],
                    "公司": "（见关系表）",
                    "年份": w["年份"],
                    "原表数量": "1",
                    "在作品表中的情况": f"作品 {w['作品ID']}，独立一部",
                    "出处": f"{w['来源表']} {w['来源行']}",
                    "建议": "保留为作品；目录里标注「系列首作」避免与系列行混淆",
                })
                break

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["分类", "名称", "公司", "年份", "原表数量",
                                          "在作品表中的情况", "出处", "建议"])
        w.writeheader()
        w.writerows(rows)

    a = sum(1 for r in rows if r["分类"].startswith("A"))
    b = sum(1 for r in rows if r["分类"].startswith("B"))
    c = sum(1 for r in rows if r["分类"].startswith("C"))
    print(f"已生成 {OUT}")
    print(f"  A 原表系列行 {a} 条，混入作品表 {leak} 条")
    print(f"  B 作品表内系列行 {b} 条")
    print(f"  C 系列首作 {c} 条")
    print(f"  合计 {len(rows)} 条")


if __name__ == "__main__":
    main()

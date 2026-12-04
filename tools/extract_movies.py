# -*- coding: utf-8 -*-
"""
extract_movies.py —— 从电影表生成 data/movies.json

输入：E:/OfficeDocuments/国产动画相关信息/国产动画电影表（字段补全）.xlsx
输出：data/movies.json，纯数据，不含任何逻辑、不含封面

为什么不用 openpyxl / 表格 MCP：
    这批 xlsx 没有 sharedStrings，字符串全是 inlineStr；
    表格 MCP 的本地路径校验有 bug（会把 D:\\ 拼成 d:\\D:\\...）。
    用标准库 zipfile + ElementTree 直接解析内部 XML，不引入任何依赖。
    与 tools/extract_xlsx.py 同一套路，已验证可用。

评级映射（用户 2026-12-04 确认）：
    年度推荐 → S    佳作 → A    还行 → B    能看 → C
    较差     → D    不推荐 → F  暂未评级 → N
    电影表没有「评级强度」字段，所以 strength 恒为空。

用法：
    python tools/extract_movies.py
"""
import datetime
import json
import os
import re
import zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r"E:/OfficeDocuments/国产动画相关信息/国产动画电影表（字段补全）.xlsx"
OUT = os.path.join(ROOT, "data", "movies.json")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# 电影表用的是中文七档，和剧集表的 S/A/B/C/D/F 六档不是一套。
# 前四档一一对应；「较差」「不推荐」由用户拍板分别落 D、F。
TIER_MAP = {
    "年度推荐": "S",
    "佳作": "A",
    "还行": "B",
    "能看": "C",
    "较差": "D",
    "不推荐": "F",
    "暂未评级": "N",
}

# 票房写法有四种：51.7亿 / 8403.4万 / 约3500万 / 网络大电影（无票房）
BOX_RE = re.compile(r"^约?\s*(\d+(?:\.\d+)?)\s*(亿|万)$")
NO_BOX = "无票房"

# Excel 日期序列号的零点（1900 年闰年 bug 的常规补偿值）
EXCEL_EPOCH = datetime.date(1899, 12, 30)


def read_rows(path):
    """逐行读出单元格显示值。inlineStr 与普通值都处理。"""
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in root.iter(NS + "row"):
        vals = []
        for c in row.iter(NS + "c"):
            if c.get("t") == "inlineStr":
                vals.append("".join(t.text or "" for t in c.iter(NS + "t")))
            else:
                v = c.find(NS + "v")
                vals.append(v.text if v is not None else "")
        rows.append(vals)
    z.close()
    return rows


def clean(s):
    """去掉首尾空白，含不间断空格（全角空格在导演列出现过 11 处）。"""
    return (s or "").replace("\xa0", " ").replace("　", " ").strip()


def parse_date(s):
    """Excel 日期序列号 → (ISO 日期字符串, 年份)。解析不了返回 (原文, None)。"""
    try:
        d = EXCEL_EPOCH + datetime.timedelta(days=int(float(s)))
        return d.isoformat(), d.year
    except (TypeError, ValueError):
        return clean(s), None


def parse_box(s):
    """
    票房 → (展示文本, 数值元)。
    数值用于排序，展示文本照原表。无法解析成金额的（网大、非院线）数值记 None。
    """
    raw = clean(s)
    m = BOX_RE.match(raw)
    if not m:
        return raw, None
    num, unit = float(m.group(1)), m.group(2)
    return raw, int(round(num * (100_000_000 if unit == "亿" else 10_000)))


def main():
    rows = read_rows(SRC)
    # 第 1 行是合并的标题「国产动画电影汇总」，第 2 行才是表头
    header = [clean(h) for h in rows[1]]
    records = [dict(zip(header, r + [""] * (len(header) - len(r)))) for r in rows[2:]]

    movies = []
    unknown_tiers = []
    for rec in records:
        title = clean(rec["作品名"])
        if not title:
            continue  # 表尾空行

        tier = clean(rec["评级"])
        code = TIER_MAP.get(tier)
        if code is None:
            # 不认识的评级不许静默丢数据：记下来，改成未评级，脚本以非零码退出
            unknown_tiers.append((title, tier))
            code = "N"

        date, year = parse_date(rec["上映日期"])
        box, box_yuan = parse_box(rec["票房"])

        movies.append({
            "id": "M" + clean(rec["id"]).zfill(4),
            "title": title,
            "date": date,
            "year": year,
            "tier": tier,
            "code": code,
            "strength": "",          # 电影表无强度字段，恒空
            "companies": [c for c in [clean(rec["制作公司（简称）"])] if c],
            "director": clean(rec["导演"]),
            "tech": clean(rec["技术类型"]),
            "genre": clean(rec["改编来源"]),
            "theme": clean(rec["题材"]),
            "box": box,
            "boxYuan": box_yuan,
            "runtime": clean(rec["时长（分钟）"]),
            "related": clean(rec["关联作品"]),
            "synopsis": clean(rec["简介"]),
        })

    payload = {
        "meta": {
            "schema": 1,
            "source": "国产动画电影表（字段补全）.xlsx",
            "note": "纯数据，不含封面与排序；排序与分档逻辑在 js/domain.js",
        },
        "movies": movies,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    rated = [m for m in movies if m["code"] != "N"]
    print(f"已生成 {OUT}")
    print(f"  电影 {len(movies)} 部，已评级 {len(rated)} 部"
          f"（{round(len(rated) * 100 / len(movies))}%），未评级 {len(movies) - len(rated)} 部")
    print(f"  年份跨度 {min(m['year'] for m in movies if m['year'])}"
          f"—{max(m['year'] for m in movies if m['year'])}")
    print(f"  有票房数值 {sum(1 for m in movies if m['boxYuan'] is not None)} 部，"
          f"无票房 {sum(1 for m in movies if m['boxYuan'] is None)} 部")

    if unknown_tiers:
        print("\n警告：以下作品的评级不在映射表里，已按未评级处理，请补映射：", file=__import__("sys").stderr)
        for t, tier in unknown_tiers:
            print(f"  {t}：{tier!r}", file=__import__("sys").stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()

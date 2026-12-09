# -*- coding: utf-8 -*-
"""
extract_pre2015.py —— 从 2014 及以前合集生成 data/pre2015.json

为什么不能复用 extract_xlsx.py：
    那个脚本按文件名里的四位年份找文件，`国产动画_2014及以前合集.xlsx` 会被它
    当成「2014 年」整份读进来，263 部全挤在同一年。所以早期目录单独一个提取器。

输入：数据清洗/国产动画_2014及以前合集.xlsx（作品主表 / 作品公司关系 / 系列汇总）
输出：data/pre2015.json

与 2015+ 数据的差别：
    1. 评级代码在原表里用「—」表示未评级，这里统一成契约要求的 `N`
    2. 年份有一个跨年作品《阿凡提的故事》（原文 1979-1988），单独成组，带 label
    3. 原表「备注」列存的是加工记录（「评级空白，保留未评级」等），不是作品备注，
       只保留有信息量的几条，其余置「—」
    4. 追加 21 部由「系列汇总行」拆分出来的作品（2026-12-09 用户确认逐部拆分），
       见 SPLIT_ADD，每条带 Bangumi 条目 ID 便于回查

用法：
    python tools/extract_pre2015.py
"""
import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r"D:/donghuasite.top2/数据清洗/国产动画_2014及以前合集.xlsx"
OUT = os.path.join(ROOT, "data", "pre2015.json")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

# 原表把四部作品合并成一行，用户 2026-12-09 确认是合并错误，不能当单部作品收录。
# 这四部（春日对对碰 / 冬日乐翻天 / 夏日连连看 / 秋日团团转）在天梯里
# 已经是各自独立的四条记录（2015×2、2016×2），再拆一次会变成跨页重复。
EXCLUDE = {
    "W2014-024": "熊出没之春夏秋冬：原表把四部作品合并成一行，四部已在天梯中独立收录",
    "W2014-005": "君临臣下：原表年份记为 2014，经核实为 2016-10-11（Bangumi 175456），已移入 2016 年天梯",
}

# 从系列汇总行拆出来的 21 部具体作品（≤2014，已与作品主表比对过去重）
# (年份, 作品名, 所属系列行, Bangumi 条目 ID)
SPLIT_ADD = [
    ("2014", "喜羊羊与灰太狼之衣橱大冒险", "喜羊羊系列", 208078),
    ("2011", "开心宝贝之开心超人大作战", "开心宝贝系列", 320414),
    ("2012", "开心宝贝之开心大冒险", "开心宝贝系列", 320415),
    ("2012", "开心宝贝之开心星星球", "开心宝贝系列", 320416),
    ("2013", "开心宝贝之古灵星历险记", "开心宝贝系列", 320417),
    ("2014", "开心宝贝之开心联盟争霸战", "开心宝贝系列", 320418),
    ("2014", "开心宝贝之奇幻之旅", "开心宝贝系列", 320419),
    ("2013", "猪猪侠之变身小英雄", "猪猪侠系列", 208070),
    ("2014", "猪猪侠之变身战队", "猪猪侠系列", 208071),
    ("2012", "赛尔号第1季：雷伊传说", "赛尔号系列", 337454),
    ("2013", "赛尔号第2季：圣者逆袭", "赛尔号系列", 463604),
    ("2014", "赛尔号第3季：光明的救赎", "赛尔号系列", 463605),
    ("2014", "小花仙", "小花仙系列", 96972),
    ("2008", "哈皮父子2", "哈皮父子系列", 438162),
    ("2010", "哈皮父子之超能泡蛋2", "哈皮父子系列", 438170),
    ("2013", "哈皮父子之反转泡蛋", "哈皮父子系列", 438173),
    ("2014", "洛克王国大冒险2之恩佐日记", "洛克王国系列(2-3)", 333301),
    ("2014", "燃烧的蔬菜", "燃烧的蔬菜", 247503),
    ("2011", "巴啦啦小魔仙之彩虹心石", "巴啦啦小魔仙系列", 18753),
    ("2013", "巴啦啦小魔仙之奇迹舞步", "巴啦啦小魔仙系列", 71926),
    ("2014", "火力少年王之传奇再现", "火力少年王系列", 148703),
]

# 作品名 → 系列名（拆分补入的作品用得上，原表系列行只有汇总名）
SPLIT_SERIES = {
    "喜羊羊系列": "喜羊羊与灰太狼",
    "开心宝贝系列": "开心宝贝",
    "猪猪侠系列": "猪猪侠",
    "赛尔号系列": "赛尔号",
    "小花仙系列": "小花仙",
    "哈皮父子系列": "哈皮父子",
    "洛克王国系列(2-3)": "洛克王国",
    "燃烧的蔬菜": "燃烧的蔬菜",
    "巴啦啦小魔仙系列": "巴啦啦小魔仙",
    "火力少年王系列": "火力少年王",
}

# 原表备注里哪些是「作品备注」，值得带到站点上
KEEP_NOTE = {
    "跨年作品，年份原文 1979-1988；未按单一年份强行归年；评级空白，保留未评级":
        "原表年份为 1979—1988，未强行归入单一年份",
    "评级空白，保留未评级；与另一年份同名；按两个作品分别保留，不合并":
        "与另一年份同名，按两个作品分别保留",
    "公司原表空白，按用户确认补为神游八方":
        "原表公司空白，按确认补为神游八方",
    "公司原表为“其他”占位，未归属":
        "原表公司为「其他」占位，未归属",
}


def load_sheets(path):
    z = zipfile.ZipFile(path)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid = {r.get("Id"): r.get("Target") for r in rels}
    mapping = {}
    for sh in wb.iter(NS + "sheet"):
        t = rid.get(sh.get(RNS + "id"), "").lstrip("/")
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


def clean_note(raw):
    if raw in KEEP_NOTE:
        return KEEP_NOTE[raw]
    # 「评级空白，保留未评级」这类加工记录不进站点
    return "—"


def code_of(raw):
    """原表用「—」表示未评级，契约要求 N。"""
    c = (raw or "").strip().upper()
    return c if c in {"S", "A", "B", "C", "D", "F"} else "N"


def main():
    if not os.path.exists(SRC):
        sys.exit(f"找不到源文件：{SRC}")
    z, mapping = load_sheets(SRC)
    works = table(z, mapping, "作品主表")
    rels = table(z, mapping, "作品公司关系")
    series = table(z, mapping, "系列汇总")
    z.close()

    companies = {}
    for r in rels:
        companies.setdefault(r["作品ID"], []).append(r["公司名"])

    # 系列行 → (公司, 技术形态)，拆分补入的作品按所属系列行取
    series_meta = {}
    for s in series:
        tech = "三维动画" if s["来源"].startswith("三维") else "二维动画"
        series_meta[s["系列名"]] = {"company": s["公司"], "tech": tech}

    groups = {}
    skipped = []
    for w in works:
        if w["作品ID"] in EXCLUDE:
            skipped.append((w["作品ID"], w["作品名"], EXCLUDE[w["作品ID"]]))
            continue
        year_raw = w["年份"]
        if year_raw.isdigit():
            key, label = int(year_raw), None
        else:
            # 跨年作品：按起始年排序，展示用原文字
            m = re.match(r"(\d{4})", year_raw)
            key = int(m.group(1)) if m else 0
            label = year_raw.replace("-", "—")
        item = {
            "id": w["作品ID"],
            "title": w["作品名"],
            "series": "" if w["系列名"] == w["作品名"] else w["系列名"],
            "season": w["季/篇章"] or "—",
            "tech": w["技术形态"],
            "genre": w["题材来源"] or "未标注",
            "director": w["导演"] or "—",
            "tier": w["评级档位"],
            "code": code_of(w["评级代码"]),
            "strength": w["评级强度"] or "—",
            "companies": companies.get(w["作品ID"], []),
            "note": clean_note(w["备注"]),
        }
        g = groups.setdefault(key, {"year": key, "label": label, "works": []})
        g["works"].append(item)

    # 追加拆分补入的作品：ID 接在该年现有编号之后
    max_seq = {}
    for key, g in groups.items():
        for w in g["works"]:
            m = re.match(r"W(\d{4})-(\d+)", w["id"])
            if m and int(m.group(1)) == key:
                max_seq[key] = max(max_seq.get(key, 0), int(m.group(2)))

    added = 0
    for year, title, series_label, bgm_id in SPLIT_ADD:
        y = int(year)
        meta = series_meta.get(series_label)
        if not meta:
            print(f"  跳过 {title}：找不到系列行 {series_label}")
            continue
        if y not in groups:
            groups[y] = {"year": y, "label": None, "works": []}
        seq = max_seq.get(y, 0) + 1
        max_seq[y] = seq
        groups[y]["works"].append({
            "id": f"W{y}-{seq:03d}",
            "title": title,
            "series": SPLIT_SERIES.get(series_label, ""),
            "season": "—",
            "tech": meta["tech"],
            "genre": "未标注",
            "director": "—",
            "tier": "未评级",
            "code": "N",
            "strength": "—",
            "companies": [meta["company"]],
            "note": f"原表只有「{series_label}」汇总行，2026-12-09 按 Bangumi 条目 {bgm_id} 拆分补入",
        })
        added += 1

    years = [groups[k] for k in sorted(groups)]
    for g in years:
        if g["label"] is None:
            del g["label"]

    payload = {
        "meta": {
            "schema": 1,
            "source": "数据清洗/国产动画_2014及以前合集.xlsx",
            "note": "2014 及以前的早期作品目录；不排天梯，按年份陈列。拆分补入 21 部，见 tools/extract_pre2015.py 的 SPLIT_ADD",
        },
        "years": years,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    total = sum(len(g["works"]) for g in years)
    rated = sum(1 for g in years for w in g["works"] if w["code"] != "N")
    print(f"已生成 {OUT}")
    for wid, title, why in skipped:
        print(f"  已排除 {wid} {title}：{why}")
    print(f"  {len(years)} 个年份组，{total} 部（原表 {len(works)} − 排除 {len(skipped)} + 拆分补入 {added}）")
    print(f"  已评级 {rated} 部，未评级 {total - rated} 部")


if __name__ == "__main__":
    main()

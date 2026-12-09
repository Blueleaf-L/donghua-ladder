# -*- coding: utf-8 -*-
"""
match_cover_pre2015.py —— 给早期目录（2014 及以前）匹配封面

为什么不直接用 match_cover.py：
    1. 数据源不同（data/pre2015.json，按年份组组织）
    2. 早期作品名短、歧义大：《西游记》《三国演义》在 Bangumi 上有多个版本
       （国产剧集、日本改编、剧场版），只按名字完全一致会配错
    所以这里在原有规则上加两道闸：
      · 年份闸：条目播出年份与作品年份相差超过 1 年就不认（源表本身有 1 年的出入）
      · 平台闸：命中后回查条目详情，platform == 3（剧场版）一律不认
    宁可空着，绝不配错 —— 这条底线和剧集站一致。

判定顺序：exact（同名且年份对得上）> season（季数标记 + 主体名同时一致）> none
早期作品几乎没有季数标记，所以 season 分支很少触发。

用法：
    python tools/match_cover_pre2015.py            # 只补还没封面的
    python tools/match_cover_pre2015.py --force    # 全部重算
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import match_cover as mc  # 复用归一化、季数解析、搜索等既有规则

DATA = os.path.join(ROOT, "data", "pre2015.json")
OUT = os.path.join(ROOT, "data", "pre2015_covers.json")
# 缓存放在仓库外面：这是接口响应，不属于项目文件，别污染仓库
CACHE_DIR = os.path.join(os.path.dirname(ROOT), "_work", "bgm_subject_cache")

API_DETAIL = "https://api.animeko.org/v2/subjects/"


def fetch_detail(sid):
    """条目详情带缓存。用来查 platform（3 = 剧场版）。"""
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = hashlib.md5(str(sid).encode()).hexdigest()
    fn = os.path.join(CACHE_DIR, key + ".json")
    if os.path.exists(fn):
        return json.load(open(fn, encoding="utf-8"))
    req = urllib.request.Request(API_DETAIL + str(sid), headers={"User-Agent": mc.UA})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as f:
                d = json.loads(f.read().decode("utf-8"))
            json.dump(d, open(fn, "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(0.25)
            return d
        except Exception:
            if i == 2:
                return {}
            time.sleep(1.5)
    return {}


def year_of(item):
    air = (item or {}).get("airDate") or ""
    return int(air[:4]) if air[:4].isdigit() else None


def relax(title):
    """早期原表的写法清洗：小虎还乡p1 / 老夫子III / 东方神娃1。

    Bangumi 不用 p1、罗马数字这套，直接拿去比永远不相等。
    只用于「严格匹配失败后的第二轮」，命中记 src=relaxed。
    """
    t = title
    t = t.replace("Ⅲ", "3").replace("Ⅱ", "2").replace("Ⅳ", "4").replace("Ⅰ", "1")
    t = re.sub(r"\s*[pP]\s*\d+\s*$", "", t)
    t = re.sub(r"\s*[0-9]+\s*$", "", t)
    return t.strip()


def is_movie(item):
    d = fetch_detail(item["id"])
    return str(d.get("platform") or "") == "3"


def match_relaxed(w, year):
    """严格匹配没结果时的第二轮：用清洗过的名字再搜一次。"""
    rt = relax(w["title"])
    if not rt or rt == w["title"]:
        return None
    target = mc.norm(rt)
    for it in mc.search(rt):
        nm = it.get("nameCn") or it.get("name")
        if not nm or mc.norm(nm) != target:
            continue
        y = year_of(it)
        if year and y and abs(y - year) > 1:
            continue
        if is_movie(it):
            continue
        return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                "air": it.get("airDate"), "src": "relaxed"}
    return None


def match_one(w, year):
    """三段式匹配，顺序不能乱。

    1. exact  —— 名字完全一致（含季数写法也一致）
    2. season —— 季数标记一致且主体名一致
    3. base   —— 去掉季数后一致，且条目**不带任何季数标记**、年份完全相同

    第 3 段是早期数据专有的补丁：原表「茶啊二中 第一季」的 series 字段是空的
    （系列名等于作品名，提取时被置空），而 Bangumi 上只有「茶啊二中」这一条，
    名字比不相等就永远配不上。但这一条必须收紧，否则「超神学院 第二季」会被
    配成没有季数标记的第一季 —— 所以要求条目无季数标记 + 年份严格相等。
    """
    t = w["title"]
    tm = mc.marks(t)
    tb = mc.base(t)
    target = mc.norm(t)
    near = None

    queries = [t]
    if tb and tb != target:
        queries.append(tb)

    items = []
    for q in queries:
        items.extend(mc.search(q))
        time.sleep(0.35)

    def year_ok(it, strict=False):
        y = year_of(it)
        if not year:
            return True
        if not y:
            return not strict
        return y == year if strict else abs(y - year) <= 1

    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if not nm:
            continue
        if mc.norm(nm) == target:
            if not year_ok(it):
                near = near or (it, nm, year_of(it))
                continue
            if is_movie(it):
                continue
            return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                    "air": it.get("airDate"), "src": "exact"}, near

    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if not nm or not tm:
            continue
        if mc.marks(nm) == tm and mc.same_subject(tb, mc.base(nm)):
            if not year_ok(it) or is_movie(it):
                continue
            return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                    "air": it.get("airDate"), "src": "season"}, near

    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if not nm:
            continue
        if mc.marks(nm):
            continue                      # 带季数标记的交给上面两段
        if mc.norm(nm) == tb and year_ok(it, strict=True) and not is_movie(it):
            return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                    "air": it.get("airDate"), "src": "base"}, near

    return {"poster": None, "src": "none"}, near


def main():
    force = "--force" in sys.argv
    payload = json.load(open(DATA, encoding="utf-8"))
    table = {}
    if os.path.exists(OUT) and not force:
        table = json.load(open(OUT, encoding="utf-8")).get("covers", {})

    todo = []
    for g in payload["years"]:
        for w in g["works"]:
            if force or not table.get(w["id"], {}).get("poster"):
                todo.append((w, g["year"], g.get("label")))
    print(f"待匹配 {len(todo)} 部（已有记录 {len(table)} 条）", flush=True)

    near_hits = []
    for i, (w, year, label) in enumerate(todo, 1):
        rec, near = match_one(w, year)
        if not rec.get("poster"):
            # 严格规则没配上，试第二轮：清洗 p1 / 罗马数字 / 尾数字
            relaxed = match_relaxed(w, year)
            if relaxed:
                rec = relaxed
        table[w["id"]] = rec
        if near:
            near_hits.append({"id": w["id"], "title": w["title"], "year": year,
                              "cand": near[1], "candYear": near[2]})
        if i % 20 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
            json.dump({"meta": {"schema": 1}, "covers": table},
                      open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.4)

    json.dump({"meta": {"schema": 1}, "covers": table},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = sum(1 for v in table.values() if v.get("poster"))
    print(f"\n已写入 {OUT}")
    print(f"  {ok}/{len(table)} 部有封面（{round(ok * 100 / max(len(table), 1))}%）")
    if near_hits:
        print(f"  另有 {len(near_hits)} 部找到同名但年份对不上，未采用：")
        for n in near_hits[:15]:
            print(f"    {n['year']} {n['title']} ↔ {n['cand']}（{n['candYear']}）")
        json.dump(near_hits, open(os.path.join(ROOT, "_work", "pre2015_year_mismatch.json"),
                                  "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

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


ROMAN = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "Ⅳ": "4", "Ⅴ": "5", "Ⅵ": "6"}


def roman(s):
    for k, v in ROMAN.items():
        s = s.replace(k, v)
    return s


def strip_marks(s):
    """去掉系列后缀、p1、第N季/部/期、结尾单数字。"""
    s = roman(s)
    s = re.sub(r"系列\s*$", "", s)
    s = re.sub(r"[pP]\s*\d+\s*$", "", s)
    s = re.sub(r"第\s*[0-9一二三四五六七八九十]+\s*[季部期]", "", s)
    s = re.sub(r"(?<=[\u4e00-\u9fa5])[1-9]\s*$", "", s)
    return s


def core(s):
    """比对用的「全名形态」：抹平写法差异，但保留「之」前面的系列名。

    喜羊羊与灰太狼之羊羊运动会 → 喜羊羊与灰太狼羊羊运动会
    老夫子魔界梦战记         → 老夫子魔界梦战记（和 BGM 的「老夫子之魔界梦战记」对得上）
    """
    return mc.norm(strip_marks(s).replace("之", ""))


def tail(s):
    """「之字取尾」形态：喜羊羊与灰太狼之羊羊运动会 → 羊羊运动会。

    有些系列在 Bangumi 上只存短名，不带「喜羊羊与灰太狼之」这层前缀。
    """
    s = strip_marks(s)
    if "之" not in s:
        return ""
    return mc.norm(s.split("之")[-1])


def marks2(s):
    """季数标记，补上 core() 抹掉的那类：结尾单数字。"""
    s = roman(s)
    out = set(mc.marks(s))
    m = re.search(r"(?<=[\u4e00-\u9fa5])([2-9])\s*$", s)
    if m:
        out.add(("S", int(m.group(1))))
    return out


def is_movie(item):
    d = fetch_detail(item["id"])
    return str(d.get("platform") or "") == "3"


def match_one(w, year):
    """四段式匹配，顺序不能乱。

    1. exact    —— 核心名一致 + 季数标记一致 + 年份差 ≤ 1
    2. base     —— 核心名一致，条目**不带季数标记**，目标带；年份严格相等（条目无日期时放行）
    3. contains —— 核心名存在后缀包含关系（武侠2008 ⊂ 猪猪侠第二部：武侠2008），年份差 ≤ 1
    4. none

    早期原表的写法太杂：同一部作品可能写成「果宝特攻2」「果宝特攻第二部」「果宝特攻 第二部」，
    Bangumi 又是另一套。core() 负责抹平，marks2() 负责守住「别把第二季配成第一季」。
    """
    t = w["title"]
    tm = marks2(t)
    targets = [x for x in {core(t), tail(t)} if x and len(x) >= 2]
    near = None

    queries = [t]
    for q in (core_query(t), t.split("之")[-1] if "之" in t else ""):
        if q and q != t and q not in queries:
            queries.append(q)

    items = []
    for q in queries:
        items.extend(mc.search(q))
        time.sleep(0.35)

    def year_ok(it, strict=False):
        y = year_of(it)
        if not year:
            return True
        if not y:
            return not strict          # 严格档不允许「无日期」浑水摸鱼；宽档放行
        return y == year if strict else abs(y - year) <= 1

    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if not nm:
            continue
        if core(nm) in targets and marks2(nm) == tm:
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
        if core(nm) in targets and not marks2(nm):
            y = year_of(it)
            # 条目没有日期时也放行：核心名完全一致、又没有季数标记，基本就是这个系列本体。
            # 《大头儿子和小头爸爸》《甜心格格》《夺宝幸运星》在 BGM 上都只有无日期的总条目。
            if year and y and y != year:
                continue
            if is_movie(it):
                continue
            return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                    "air": it.get("airDate"), "src": "base"}, near

    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if not nm:
            continue
        nc = core(nm)
        if len(nc) < 3:
            continue
        hit = None
        for tg in targets:
            if len(tg) >= 3 and nc != tg and (nc.endswith(tg) or nc.startswith(tg)):
                hit = tg
                break
        if not hit:
            continue
        # 季数必须对得上；只有「目标没标季数、条目标了」这一种例外（原表漏标，如武侠2008）
        if not (marks2(nm) == tm or (not tm and marks2(nm))):
            continue
        if not year_ok(it) or is_movie(it):
            continue
        return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                "air": it.get("airDate"), "src": "contains"}, near

    return {"poster": None, "src": "none"}, near


def core_query(title):
    """给搜索用的清洗版标题：去掉系列前缀和季数，换行搜索召回率更高。"""
    s = roman(title)
    s = re.sub(r"系列\s*$", "", s)
    s = re.sub(r"第\s*[0-9一二三四五六七八九十]+\s*[季部期]", "", s)
    s = re.sub(r"(?<=[\u4e00-\u9fa5])[2-9]\s*$", "", s)
    if "之" in s:
        s = s.split("之")[-1]
    return s.strip()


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
        scratch = os.path.join(os.path.dirname(ROOT), "_work")
        os.makedirs(scratch, exist_ok=True)
        json.dump(near_hits, open(os.path.join(scratch, "pre2015_year_mismatch.json"),
                                  "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

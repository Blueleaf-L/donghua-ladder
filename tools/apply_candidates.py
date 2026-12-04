# -*- coding: utf-8 -*-
"""
apply_candidates.py —— 把人工填写的 Bangumi 名字写回封面表

读 candidates.csv（人工填写）→ 按填写的名字去接口匹配 → 更新 data/covers.json

填写列里有几种写法，这里分别处理：
    1. 直接给名字           → 取括号前的部分当关键词
    2. 带括号说明           → 同样取括号前，括号里的说明忽略
    3. 「没有收录 / 用第一季」→ 回退到系列名，取播出最早的条目
    4. 多季共用一个条目      → 照填写的名字匹配，允许多个作品指向同一封面

用法：
    python tools/apply_candidates.py
"""
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "candidates.csv")
COVERS = os.path.join(ROOT, "data", "covers.json")
WORKS = os.path.join(ROOT, "data", "works.json")

API = "https://api.animeko.org/v2/subjects/search"
UA = "ani/6.4.1"


def norm(s):
    s = (s or "").strip()
    s = re.sub(r"[（(].*?[)）]", "", s)
    return re.sub(r"[\s·・:：\-—_、,，.。!！?？\"“”'’]", "", s).lower()


def search(q, limit=20):
    url = API + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20)).get("items", [])
    except Exception:
        return []


def part_of(s):
    """括号里的上/中/下标记。norm() 会把括号内容整个去掉，所以必须单独抽。"""
    return {m.group(1) for m in re.finditer(r"[（(]\s*([上中下])\s*[篇卷]?\s*[)）]", s or "")}


def pick(items, want, fallback_first=False):
    """按标准化后的名称挑条目；fallback_first 时取播出最早的。"""
    nw = norm(want)
    wp = part_of(want)
    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if norm(nm) == nw:
            # 名称归一化后相同但上/下卷不同就是配错：
            # 「兵主奇魂 第一季（下）」不能拿「第一季（上）」顶替
            np_ = part_of(nm)
            if wp and np_ and wp != np_:
                continue
            return it, "exact"
    if fallback_first:
        dated = [it for it in items if it.get("airDate")]
        if dated:
            return sorted(dated, key=lambda x: x["airDate"])[0], "first"
    # 退一步：名称互相包含（处理「龙族Ⅱ 悼亡者之瞳」这类写法差异）
    for it in items:
        nm = norm(it.get("nameCn") or it.get("name"))
        if nw and nm and (nw in nm or nm in nw):
            return it, "contains"
    return None, None


def main():
    if not os.path.exists(CSV_PATH):
        sys.exit("找不到 candidates.csv")

    works = json.load(open(WORKS, encoding="utf-8"))
    by_id = {w["id"]: w for y in works["years"] for w in y["works"]}
    covers = json.load(open(COVERS, encoding="utf-8"))["covers"]

    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
    filled = [r for r in rows if r["Bangumi上的正确名字"].strip()]
    print(f"CSV 共 {len(rows)} 行，已填 {len(filled)} 行\n")

    stat = {"exact": 0, "first": 0, "contains": 0, "fail": 0}
    fails = []

    for r in filled:
        wid = r["作品ID"]
        raw = r["Bangumi上的正确名字"].strip()
        w = by_id.get(wid)
        if not w:
            print(f"  跳过 {wid}：作品表里没有这个 ID")
            continue

        fallback_first = ("没有收录" in raw) or ("用第一季" in raw)
        if fallback_first:
            want = w.get("series") or w["title"]
        else:
            want = re.split(r"[（(]", raw)[0].strip()
        # 写法差异：罗马数字与阿拉伯数字
        want = want.replace("Ⅱ", "2").replace("Ⅲ", "3")

        items = search(want)
        it, how = pick(items, want, fallback_first)
        if not it:
            # 再试一次不替换罗马数字的写法
            items = search(raw.split("（")[0].strip())
            it, how = pick(items, raw.split("（")[0].strip(), fallback_first)

        if not it:
            stat["fail"] += 1
            fails.append((wid, w["title"], want))
            print(f"  未匹配  {w['title']:24s} 想找「{want}」")
        else:
            stat[how] += 1
            covers[wid] = {
                "poster": it["imageLarge"],
                "thumb": str(it["imageLarge"]).replace("/large", "/thumb"),
                "sid": it["id"], "name": it.get("nameCn") or it.get("name"),
                "air": it.get("airDate"), "src": how, "manual": True,
            }
            print(f"  {how:8s} {w['title']:24s} -> {it.get('nameCn') or it.get('name')}")
        time.sleep(0.5)

    json.dump({"meta": {"schema": 1}, "covers": covers},
              open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = sum(1 for v in covers.values() if v.get("poster"))
    print(f"\n本轮：{stat}")
    print(f"封面表合计 {ok}/{len(covers)}（{round(ok * 100 / len(covers))}%）")
    if fails:
        print("\n需要人工再看：")
        for wid, t, want in fails:
            print(f"  {wid} {t} -> 想找「{want}」")


if __name__ == "__main__":
    main()

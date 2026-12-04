# -*- coding: utf-8 -*-
"""
analyze_alias.py —— 从无封面作品的候选里找出「系列简称 → 全称」的规律

原理：原表「羊守2之奇趣外星客」的系列名是简称「羊守」，Bangumi 上叫
「喜羊羊与灰太狼之奇趣外星客」。两者后缀相同，前缀不同。
如果同一个简称下有多部作品都指向同一个前缀，这个前缀就是别名候选。

只做建议，不自动写入。人工确认后加进 data/series_alias.json。

用法：
    python tools/analyze_alias.py
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.animeko.org/v2/subjects/search"
UA = "ani/6.4.1"
STRIP = " 0123456789一二三四五六七八九十第季部期之·-—"


def search(q, limit=20):
    url = API + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20)).get("items", [])
    except Exception:
        return []


def suffix_of(title, series):
    """标题去掉系列名前缀，再去掉前导的季数/连接符，得到真正的后缀。"""
    if not series or not title.startswith(series):
        return ""
    return title[len(series):].lstrip(STRIP)


def main():
    works = json.load(open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8"))
    covers = json.load(open(os.path.join(ROOT, "data", "covers.json"), encoding="utf-8"))["covers"]
    alias_now = {}
    ap = os.path.join(ROOT, "data", "series_alias.json")
    if os.path.exists(ap):
        alias_now = json.load(open(ap, encoding="utf-8")).get("alias", {})

    missing = [w for y in works["years"] for w in y["works"]
               if not covers.get(w["id"], {}).get("poster")]
    print(f"无封面 {len(missing)} 部\n")

    # series -> {prefix: [作品名]}
    found = defaultdict(lambda: defaultdict(list))

    for w in missing:
        series = w.get("series") or ""
        suffix = suffix_of(w["title"], series)
        if not series or len(suffix) < 2:
            continue
        if series in alias_now:
            continue
        for it in search(series, 40):
            nm = it.get("nameCn") or it.get("name") or ""
            if nm.endswith(suffix) and len(nm) > len(suffix):
                prefix = nm[:-len(suffix)].rstrip("·・:：-— ")
                if prefix and prefix != series:
                    found[series][prefix].append(w["title"])
        time.sleep(0.4)

    print("=== 别名候选（同一简称下多部作品指向同一前缀）===")
    n = 0
    for series, prefixes in sorted(found.items(), key=lambda x: -len(x[1])):
        for prefix, titles in sorted(prefixes.items(), key=lambda x: -len(x[1])):
            if len(titles) >= 2:
                n += 1
                print(f"\n  「{series}」 → 「{prefix}」  （{len(titles)} 部支持）")
                for t in titles:
                    print(f"      {t}")
    if n == 0:
        print("  没有发现稳定的前缀规律")

    print("\n=== 已有别名 ===")
    for k, v in alias_now.items():
        print(f"  {k} → {v}")


if __name__ == "__main__":
    main()

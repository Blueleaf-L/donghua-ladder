# -*- coding: utf-8 -*-
"""
match_cover.py —— 给 data/works.json 里的作品匹配封面，输出 data/covers.json

这是全项目唯一负责「作品 ↔ 封面」的脚本。历史上这里曾经有过三个补丁脚本
（rematch.py / rematch2.py / rematch3.py），每发现一次匹配错误就复制一份改一改，
导致规则散落、无法判断哪份是最新版。现在合并为一个，规则集中在这里。

判定规则（宁可空着，绝不配错）：
    exact   条目名与作品名完全一致
    season  季/篇/年番标记完全一致，且作品名主体一致
    old     标题完全不含季数标记时，回退到 AniList 旧封面库
    none    以上都不满足

已被否决的做法（保留注释以免重蹈覆辙）：
    1. 只按「系列名」匹配旧库 → 每个系列只有一条，81 部带季数的作品全配成了第一季
    2. 只比对季数标记 → 「百妖谱 第四季」配成「凡人修仙传 第四季」，44 条错 32 条
    3. 只取搜索结果第一条 → 「戏精宿舍」的第一条是「0号宿舍」，正确结果在第 4 条

数据源：api.animeko.org（公开接口，数据源为 Bangumi）。它是对方的公益服务器，
批量调用务必保留间隔；已匹配的作品会跳过，可断点续跑。

用法：
    python tools/match_cover.py              # 只补还没封面的
    python tools/match_cover.py --force      # 全部重算
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKS = os.path.join(ROOT, "data", "works.json")
COVERS = os.path.join(ROOT, "data", "covers.json")
LEGACY = r"D:/donghuasite.top2/_work/anilist_matches.json"

API = "https://api.animeko.org/v2/subjects/search"
UA = "ani/6.4.1"
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
      "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


# ---------- 文本归一化 ----------

def norm(s):
    s = (s or "").strip()
    s = re.sub(r"[（(].*?[)）]", "", s)
    return re.sub(r"[\s·・:：\-—_、,，.。!！?？\"“”'’]", "", s).lower()


def base(s):
    """去掉季/篇/年番/Part 标记后的作品名主体。"""
    s = re.sub(r"第\s*[0-9一二三四五六七八九十]+\s*[季部期]", "", s or "")
    s = re.sub(r"[上中下]\s*[篇卷]", "", s)
    s = re.sub(r"年番\s*[0-9一二三四五六七八九十]*", "", s)
    s = re.sub(r"part\s*[0-9ivx]+", "", s, flags=re.I)
    return norm(s)


def num(s):
    if not s:
        return None
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        a, b = s.split("十")
        return CN.get(a, 1) * 10 + (CN.get(b, 0) if b else 0)
    return CN.get(s)


def marks(s):
    """抽出季/篇/年番/上下卷标记集合。集合相等才允许按季匹配。"""
    s = s or ""
    out = set()
    for m in re.finditer(r"第\s*([0-9一二三四五六七八九十]+)\s*[季部期]", s):
        n = num(m.group(1))
        if n:
            out.add(("S", n))
    for m in re.finditer(r"([上中下])\s*[篇卷]", s):
        out.add(("P", m.group(1)))
    # 「第三季下」这种没有篇/卷字的写法也要认
    for m in re.finditer(r"第\s*[0-9一二三四五六七八九十]+\s*[季部期]\s*([上中下])(?![篇卷])", s):
        out.add(("P", m.group(1)))
    for m in re.finditer(r"年番\s*([0-9一二三四五六七八九十]*)", s):
        n = num(m.group(1)) if m.group(1) else 1
        if n:
            out.add(("Y", n))
    for kw in ("特别篇", "剧场版"):
        if kw in s:
            out.add(("T", kw))
    return out


def same_subject(a, b):
    """主体名相同，或存在包含关系且长度接近（容忍「3D」「动态漫」这类后缀）。"""
    if not a or not b:
        return False
    if a == b:
        return True
    if a in b or b in a:
        return abs(len(a) - len(b)) <= 3
    return False


# ---------- 接口 ----------

def search(q, limit=40):
    url = API + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20)).get("items", [])
    except Exception:
        return []


def load_legacy_index():
    """旧 AniList 封面库，只用于「标题不含季数」的兜底。"""
    if not os.path.exists(LEGACY):
        return {}
    idx = {}
    for o in json.load(open(LEGACY, encoding="utf-8")):
        if not o.get("poster"):
            continue
        for k in (o.get("title"), o.get("matched")):
            if k:
                idx.setdefault(norm(k), o["poster"])
    return idx


def load_alias():
    """系列别名表：原表里的简称 → Bangumi 上的全称。"""
    p = os.path.join(ROOT, "data", "series_alias.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8")).get("alias", {})
    return {}


def build_queries(w, alias):
    """按相关性从高到低排列搜索词。

    除了标题和系列名，还试两种写法：
      1. 只用后缀。原表「羊守8之心世界奇遇」系列名是简称「羊守」，
         Bangumi 上却是「喜羊羊与灰太狼之心世界奇遇」，按后缀搜才搜得到。
      2. 别名替换。alias 里配了「羊守 → 喜羊羊与灰太狼」就直接换。

    注意后缀只去掉前导的季数数字，「之」「篇」这类连接字必须保留，
    否则拼出来的是「喜羊羊与灰太狼心世界奇遇」，少一个「之」就搜不到。
    """
    t = w["title"]
    real = w.get("series") or ""
    s = real
    # 系列名为空（等于作品名）时，用标题第一段当疑似系列名，这样后缀策略仍可用
    if not s and " " in t:
        s = t.split(" ")[0].strip()
    qs = [t]
    if s and s != t:
        qs.append(s)
        if t.startswith(s):
            raw = t[len(s):]
            m = re.match(r"^[\s]*[0-9一二三四五六七八九十]*[\s]*", raw)
            suffix = raw[m.end():] if m else raw
            # 后缀如果只是「第二季」这种纯季数标记，搜它等于搜所有第二季，跳过
            if len(suffix) >= 2 and not re.fullmatch(r"第?[0-9一二三四五六七八九十]+[季部期篇卷]?", suffix):
                qs.append(suffix)
            # 别名只对真实系列名生效，不对猜出来的前缀生效
            if real and real in alias and suffix:
                qs.append(alias[real] + suffix)
    if real and real in alias and alias[real] not in qs:
        qs.append(alias[real])
    out = []
    for q in qs:
        if q and q not in out:
            out.append(q)
    return out


def infer_by_year(w, items, year):
    """目标标了「第N季」，但库里只有不带季数的条目时，用播出年份判断是不是它。

    例：原表「剑来 第一季」，Bangumi 上只有「剑来」，没有「第一季」标签。
    既然能搜到第二季，那无后缀的那条就是第一季——再用年份核一遍更稳。
    """
    if not marks(w["title"]) or not year:
        return None
    tb = base(w["title"])
    for it in items:
        nm = it.get("nameCn") or it.get("name")
        if marks(nm):
            continue                      # 带季数标记的归 season 规则管
        if not same_subject(tb, base(nm)):
            continue
        air = it.get("airDate") or ""
        if air[:4] == str(year):
            return it
    return None


def alt_titles(w, alias):
    """把系列名换成别名后的等价写法。

    原表「羊守2之奇趣外星客」在 Bangumi 上是「喜羊羊与灰太狼之奇趣外星客」，
    两者字符串不等、季数标记都为空，只有把别名替换进去再比才能认出来。
    """
    t = w["title"]
    s = w.get("series") or ""
    out = []
    if s and s in alias and t.startswith(s):
        raw = t[len(s):]
        m = re.match(r"^[\s]*[0-9一二三四五六七八九十]*[\s]*", raw)
        suffix = raw[m.end():] if m else raw
        if suffix:
            out.append(alias[s] + suffix)      # 喜羊羊与灰太狼之奇趣外星客
        if raw and raw != suffix:
            out.append(alias[s] + raw)         # 喜羊羊与灰太狼2之奇趣外星客
    return out


def match_one(w, legacy, alias, year=None):
    t = w["title"]
    tm = marks(t)
    tb = base(t)
    names = [t] + alt_titles(w, alias)
    names = [norm(x) for x in names]

    for q in build_queries(w, alias):
        items = search(q)
        for it in items:
            nm = it.get("nameCn") or it.get("name")
            if norm(nm) in names:
                return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                        "air": it.get("airDate"), "src": "exact"}
            if tm and marks(nm) == tm and same_subject(tb, base(nm)):
                return {"poster": it["imageLarge"], "sid": it["id"], "name": nm,
                        "air": it.get("airDate"), "src": "season"}
        # 搜不到时试年份推断
        it = infer_by_year(w, items, year)
        if it:
            return {"poster": it["imageLarge"], "sid": it["id"],
                    "name": it.get("nameCn") or it.get("name"),
                    "air": it.get("airDate"), "src": "year"}
        time.sleep(0.4)

    # 标题完全没有季数标记，才允许回退旧库
    if not tm:
        poster = legacy.get(norm(t)) or legacy.get(norm(w.get("series", "")))
        if poster:
            return {"poster": poster, "src": "old"}
    return {"poster": None, "src": "none"}


def main():
    force = "--force" in sys.argv
    works = json.load(open(WORKS, encoding="utf-8"))
    table = {}
    if os.path.exists(COVERS) and not force:
        table = json.load(open(COVERS, encoding="utf-8")).get("covers", {})

    legacy = load_legacy_index()
    alias = load_alias()
    todo = []
    for y in works["years"]:
        for w in y["works"]:
            if force or not table.get(w["id"], {}).get("poster"):
                todo.append((w, y["year"]))
    print(f"待匹配 {len(todo)} 部，已跳过 {len(table) - len([w for w, _ in todo if w['id'] in table])} 部")

    for i, (w, year) in enumerate(todo, 1):
        table[w["id"]] = match_one(w, legacy, alias, year)
        if i % 20 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
            json.dump({"meta": {"schema": 1}, "covers": table},
                      open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.55)

    json.dump({"meta": {"schema": 1}, "covers": table},
              open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = sum(1 for v in table.values() if v.get("poster"))
    print(f"已写入 {COVERS}")
    print(f"  {ok}/{len(table)} 部有封面（{round(ok * 100 / len(table))}%）")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""
match_cover_movie.py —— 给 data/movies.json 里的电影匹配封面，输出 data/movie_covers.json

这是电影侧唯一负责「电影 ↔ 封面」的脚本。

判定规则（宁可空着，绝不配错）：
    exact   条目中文名与片名归一化后完全一致，且是剧场版，且年份一致
    alias   条目别名里有一个与片名一致，其余条件同上
    date    片名与条目名一致，且条目播出日期与电影上映日期完全相同（不看平台）
    none    以上都不满足

**为什么必须校验 platform：**
    Bangumi 上电影和剧集经常同名。《罗小黑战记》剧集（2011，platform=5）和电影（2019，platform=3）
    名字完全一样，只比名字会把剧集海报配给电影。实测取值：
        platform=3 剧场版 / 电影      platform=5 WEB 剧集      platform=1 TV
    所以主规则强制 platform == 3。

年份口径：
    条目有 airDate 时要求年份与电影年份一致，不一致就弃用并记下原因。
    条目 airDate 为空（早期作品常见，如《大闹天宫》）时，只要名字和平台对上就接受。

数据源：api.animeko.org（公开接口，数据源为 Bangumi），对方是公益服务器，
批量调用保留间隔；已匹配的电影会跳过，可断点续跑。

用法：
    python tools/match_cover_movie.py              # 只补还没封面的
    python tools/match_cover_movie.py --force      # 全部重算
    python tools/match_cover_movie.py --redo M0001 # 只重配一部
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIES = os.path.join(ROOT, "data", "movies.json")
COVERS = os.path.join(ROOT, "data", "movie_covers.json")
AUDIT = os.path.join(ROOT, "movie_audit.html")

SEARCH_API = "https://api.animeko.org/v2/subjects/search"
DETAIL_API = "https://api.animeko.org/v2/subjects/"
UA = "ani/6.4.1"
MOVIE_PLATFORM = 3          # Bangumi 的剧场版 / 电影
SLEEP = 0.35

# Unicode 罗马数字 → ASCII。BGM 上「魁拔Ⅲ 战神崛起」用的就是 U+2162 这一组。
ROMAN = {}
for _i, _r in enumerate(["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"], 1):
    ROMAN[chr(0x2160 + _i - 1)] = _r          # Ⅰ..Ⅻ
    ROMAN[chr(0x2170 + _i - 1)] = _r.lower()  # ⅰ..ⅻ

_cache = {}                 # sid -> 详情，避免重复请求


# ---------- 文本归一化 ----------

def norm(s):
    """去掉括号内容与所有标点空白，只留字母数字汉字，转小写。

    两个必须处理的字符（2026-12-04 实测踩到）：
      1. Unicode 罗马数字。BGM 上《魁拔III：战神崛起》写的是「魁拔Ⅲ 战神崛起」，
         Ⅲ 是 U+2162，直接比和小写后的 iii 不相等。
      2. 间隔号的多种写法。我们写「熊出没·重启未来」，BGM 写「熊出没•重启未来」，
         U+00B7 和 U+2022 是两个字符。
    """
    s = (s or "").strip()
    s = re.sub(r"[（(].*?[)）]", "", s)
    for ch, rep in ROMAN.items():
        s = s.replace(ch, rep)
    return re.sub(r"[\s·・•‧∙:：\-—_、,，.。!！?？\"“”'’《》]", "", s).lower()


def strip_movie_words(s):
    """去掉「剧场版」「电影」「大电影」这类前缀后缀，只用于比对，不用于搜索。"""
    for kw in ("剧场版", "大电影", "电影版", "电影"):
        s = s.replace(kw, "")
    return s


# ---------- 接口 ----------

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.load(urllib.request.urlopen(req, timeout=25))


def search(q, limit=10):
    url = SEARCH_API + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    try:
        return _get(url).get("items", [])
    except Exception:
        return []


def detail(sid):
    if sid in _cache:
        return _cache[sid]
    try:
        d = _get(DETAIL_API + str(sid))
    except Exception:
        d = None
    _cache[sid] = d
    return d


# ---------- 匹配 ----------

def queries_for(m):
    """搜索词：片名优先。片名带「电影/剧场版」字样时再试一次去掉的写法。"""
    t = m["title"]
    out = [t]
    bare = strip_movie_words(t)
    if bare and bare != t:
        out.append(bare)
    return out


def name_hits(m, d):
    """条目名或别名是否与片名对上。返回命中的写法，命中不了返回 None。"""
    want = norm(m["title"])
    want_bare = norm(strip_movie_words(m["title"]))
    names = [d.get("nameCn") or "", d.get("name") or ""]
    for n in names:
        if not n:
            continue
        nn = norm(n)
        if nn and (nn == want or nn == want_bare):
            return ("exact", n)
    for a in (d.get("aliases") or []):
        an = norm(a)
        if an and (an == want or an == want_bare):
            return ("alias", a)
    return None


def year_ok(m, d):
    """条目有播出日期时要求年份一致。返回 (是否通过, 不通过的原因)。"""
    air = (d.get("airDate") or "").strip()
    if not air:
        return True, ""            # 早期条目常缺日期，名字和平台对上就够
    if not m.get("year"):
        return True, ""
    if air[:4] != str(m["year"]):
        return False, f"年份不符（条目 {air[:4]} / 电影 {m['year']}）"
    return True, ""


def match_one(m):
    want = norm(m["title"])
    rejected = []

    for q in queries_for(m):
        for it in search(q):
            d = detail(it["id"])
            if not d:
                rejected.append((it.get("nameCn") or it.get("name"), "详情拉取失败"))
                continue
            hit = name_hits(m, d)
            if not hit:
                continue                      # 名字对不上，不记（搜索结果里本来就一堆无关的）
            ok, why = year_ok(m, d)
            if not ok:
                rejected.append((hit[1], why))
                continue

            kind, matched_name = hit
            air = (d.get("airDate") or "").strip()
            exact_date = bool(air and m.get("date") and air == m["date"])

            # 主规则：必须是剧场版。日期完全相同则放宽平台（网大常被标成 WEB）
            if d.get("platform") != MOVIE_PLATFORM:
                if exact_date:
                    kind = "date"
                else:
                    rejected.append((matched_name, f"不是电影（platform={d.get('platform')}）"))
                    continue

            return {
                "poster": d.get("imageLarge"),
                "thumb": d.get("imageThumb") or d.get("imageLarge"),
                "sid": d["id"],
                "name": matched_name,
                "air": air,
                "src": kind,
                "platform": d.get("platform"),
            }
        time.sleep(SLEEP)

    why = "；".join(f"{n}：{w}" for n, w in rejected[:4]) or "搜索不到同名条目"
    return {"poster": None, "src": "none", "why": why}


# ---------- 审计页 ----------

def write_audit(movies, table):
    """逐条列出匹配结果，重点标出非 exact 的和没配上的。"""
    rows = []
    for m in movies:
        c = table.get(m["id"], {})
        src = c.get("src", "none")
        ok = bool(c.get("poster"))
        if not ok:
            cls, label = "bad", "无封面"
        elif src == "exact":
            cls, label = "good", "exact"
        else:
            cls, label = "warn", src
        rows.append(
            f'<tr class="{cls}"><td>{m["id"]}</td><td>{m["year"] or ""}</td>'
            f'<td>{m["title"]}</td><td>{label}</td>'
            f'<td>{c.get("name") or ""}</td><td>{c.get("air") or ""}</td>'
            f'<td>{c.get("sid") or ""}</td>'
            f'<td>{"<a href=\'" + c["poster"] + "\' target=_blank>封面</a>" if ok else (c.get("why") or "")}</td></tr>'
        )
    ok = sum(1 for v in table.values() if v.get("poster"))
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>电影封面匹配审计</title><style>
body{{font:13px/1.6 -apple-system,"Microsoft YaHei",sans-serif;margin:24px;color:#18222c;background:#f3f5f7}}
h1{{font-size:18px}}p{{color:#6c7883}}
table{{border-collapse:collapse;width:100%;background:#fff;border-radius:8px;overflow:hidden}}
th,td{{padding:7px 10px;border-bottom:1px solid #eaf0f4;text-align:left;vertical-align:top}}
th{{background:#edf1f4;font-size:12px}}
tr.bad{{background:#fff4f2}}tr.warn{{background:#fffaf0}}
</style></head><body>
<h1>电影封面匹配审计</h1>
<p>共 {len(movies)} 部 · 有封面 {ok} 部 · 无封面 {len(movies) - ok} 部（红底）· 非 exact 命中（黄底）请人工看一眼</p>
<table><tr><th>ID</th><th>年份</th><th>片名</th><th>方式</th><th>匹配到的条目</th><th>条目日期</th><th>sid</th><th>封面 / 未配原因</th></tr>
{''.join(rows)}</table></body></html>"""
    with open(AUDIT, "w", encoding="utf-8") as f:
        f.write(html)


# ---------- 主流程 ----------

def main():
    argv = sys.argv[1:]
    force = "--force" in argv
    redo = argv[argv.index("--redo") + 1] if "--redo" in argv else None

    movies = json.load(open(MOVIES, encoding="utf-8"))["movies"]
    table = {}
    if os.path.exists(COVERS) and not force:
        table = json.load(open(COVERS, encoding="utf-8")).get("covers", {})

    todo = [m for m in movies
            if redo and m["id"] == redo
            or (not redo and (force or not table.get(m["id"], {}).get("poster")))]
    print(f"待匹配 {len(todo)} 部")

    for i, m in enumerate(todo, 1):
        table[m["id"]] = match_one(m)
        c = table[m["id"]]
        tag = c["src"] if c.get("poster") else "none"
        print(f"  [{i}/{len(todo)}] {m['id']} {m['title']} → {tag}", flush=True)
        if i % 20 == 0:
            json.dump({"meta": {"schema": 1}, "covers": table},
                      open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(SLEEP)

    json.dump({"meta": {"schema": 1}, "covers": table},
              open(COVERS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = sum(1 for v in table.values() if v.get("poster"))
    by = {}
    for v in table.values():
        by[v.get("src", "none")] = by.get(v.get("src", "none"), 0) + 1
    print(f"\n已写入 {COVERS}")
    print(f"  {ok}/{len(table)} 部有封面（{round(ok * 100 / max(len(table), 1))}%）")
    print("  命中方式：" + "、".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda x: -x[1])))
    write_audit(movies, table)
    print(f"  审计页 {AUDIT}")


if __name__ == "__main__":
    main()

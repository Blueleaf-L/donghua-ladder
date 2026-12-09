# -*- coding: utf-8 -*-
"""
build.py —— 合并作品数据与封面，校验契约，生成浏览器可加载的 data/works.js 与 data/movies.js

输入：data/works.json（extract_xlsx.py 产出）+ data/covers.json（match_cover.py 产出）
      data/movies.json（extract_movies.py 产出）+ data/movie_covers.json（可选，暂无）
输出：data/works.js（window.GL_DATA = {...}）
      data/movies.js（window.GL_MOVIES = {...}）

为什么数据要转成 .js 而不是让页面直接 fetch JSON：
    浏览器在 file:// 协议下禁止 fetch 本地文件，双击 index.html 会失败。
    用 <script src> 加载就没有这个限制，页面依然能直接打开。

排序不在这里做 —— 排序规则属于业务逻辑，交给 js/domain.js 在运行时处理。

用法：
    python tools/build.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKS = os.path.join(ROOT, "data", "works.json")
COVERS = os.path.join(ROOT, "data", "covers.json")
OUT = os.path.join(ROOT, "data", "works.js")
EXCLUDE = os.path.join(ROOT, "data", "exclude.json")

MOVIES = os.path.join(ROOT, "data", "movies.json")
MOVIE_COVERS = os.path.join(ROOT, "data", "movie_covers.json")
MOVIE_OUT = os.path.join(ROOT, "data", "movies.js")

EARLY = os.path.join(ROOT, "data", "pre2015.json")
EARLY_COVERS = os.path.join(ROOT, "data", "pre2015_covers.json")
EARLY_OUT = os.path.join(ROOT, "data", "pre2015.js")

EXTRA = os.path.join(ROOT, "data", "works_extra.json")

REQUIRED = ["id", "title", "series", "season", "tech", "genre",
            "director", "tier", "code", "strength", "companies", "note"]
VALID_CODES = {"S", "A", "B", "C", "D", "F", "N"}

MOVIE_REQUIRED = ["id", "title", "date", "year", "tier", "code", "strength",
                  "companies", "director", "tech", "genre", "theme",
                  "box", "boxYuan", "runtime", "related", "synopsis"]


def fail(msg):
    print(f"契约校验失败：{msg}", file=sys.stderr)
    sys.exit(1)


def validate(works):
    """校验数据是否满足 js/domain.js 与 js/render.js 的假设。"""
    seen = set()
    for y in works["years"]:
        for w in y["works"]:
            missing = [k for k in REQUIRED if k not in w]
            if missing:
                fail(f"{w.get('id', '?')} 缺字段 {missing}")
            if w["id"] in seen:
                fail(f"作品 ID 重复：{w['id']}")
            seen.add(w["id"])
            if w["code"] not in VALID_CODES:
                fail(f"{w['id']} 的 code 非法：{w['code']}")
            if not isinstance(w["companies"], list):
                fail(f"{w['id']} 的 companies 不是数组")
            if not w["title"]:
                fail(f"{w['id']} 没有标题")
    return seen


def load_exclude():
    """人工确认不收录的作品（见 data/exclude.json）。"""
    if os.path.exists(EXCLUDE):
        return json.load(open(EXCLUDE, encoding="utf-8")).get("exclude", {})
    return {}


def merge(works, covers):
    """把封面信息挂到作品上。没有记录的按空缺处理。"""
    table = covers.get("covers", {})
    excl = load_exclude()
    merged = {"meta": works["meta"], "years": []}
    skipped = []
    hit = 0
    for y in works["years"]:
        items = []
        for w in y["works"]:
            if w["id"] in excl:
                skipped.append((w["id"], w["title"], excl[w["id"]]))
                continue
            c = table.get(w["id"], {})
            poster = c.get("poster")
            if poster and not str(poster).startswith("https://"):
                fail(f"{w['id']} 的封面不是 https：{poster}")
            item = dict(w)
            item["poster"] = c.get("thumb") or poster
            item["posterLarge"] = poster or c.get("thumb")
            item["coverSource"] = c.get("src", "none")
            item["bgmId"] = c.get("sid")   # 详情里回链 Bangumi，方便核对
            if item["poster"]:
                hit += 1
            items.append(item)
        if items:
            merged["years"].append({"year": y["year"], "works": items})
    return merged, hit, skipped


def validate_movies(payload):
    """校验电影数据是否满足 js/domain.js 与 js/render.js 的假设。"""
    seen = set()
    for m in payload["movies"]:
        missing = [k for k in MOVIE_REQUIRED if k not in m]
        if missing:
            fail(f"{m.get('id', '?')} 缺字段 {missing}")
        if m["id"] in seen:
            fail(f"电影 ID 重复：{m['id']}")
        seen.add(m["id"])
        if m["code"] not in VALID_CODES:
            fail(f"{m['id']} 的 code 非法：{m['code']}")
        if not isinstance(m["companies"], list):
            fail(f"{m['id']} 的 companies 不是数组")
        if not m["title"]:
            fail(f"{m['id']} 没有标题")
        # boxYuan 要么是整数，要么是 None（无票房的网大 / 非院线），不能是别的
        if m["boxYuan"] is not None and not isinstance(m["boxYuan"], int):
            fail(f"{m['id']} 的 boxYuan 类型非法：{type(m['boxYuan'])}")
    return seen


def build_movies():
    """电影分支：合并封面、校验契约、生成 data/movies.js。封面缺失是常态，不报错。"""
    if not os.path.exists(MOVIES):
        print(f"\n跳过电影：没找到 {MOVIES}，先跑 python tools/extract_movies.py")
        return
    payload = json.load(open(MOVIES, encoding="utf-8"))
    covers = (json.load(open(MOVIE_COVERS, encoding="utf-8"))
              if os.path.exists(MOVIE_COVERS) else {"covers": {}})

    ids = validate_movies(payload)
    stray = set(covers.get("covers", {})) - ids
    if stray:
        print(f"提示：movie_covers.json 里有 {len(stray)} 条电影 ID 不在 movies.json 中，已忽略")

    table = covers.get("covers", {})
    hit = 0
    items = []
    for m in payload["movies"]:
        c = table.get(m["id"], {})
        poster = c.get("poster")
        if poster and not str(poster).startswith("https://"):
            fail(f"{m['id']} 的封面不是 https：{poster}")
        item = dict(m)
        item["poster"] = c.get("thumb") or poster
        item["posterLarge"] = poster or c.get("thumb")
        item["coverSource"] = c.get("src", "none")
        item["bgmId"] = c.get("sid")
        if item["poster"]:
            hit += 1
        items.append(item)

    out = {"meta": payload["meta"], "movies": items}
    body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(MOVIE_OUT, "w", encoding="utf-8") as f:
        f.write("/* 自动生成，请勿手改。运行 python tools/build.py 重新生成 */\n")
        f.write("window.GL_MOVIES = " + body + ";\n")

    rated = sum(1 for m in items if m["code"] != "N")
    print(f"\n已生成 {MOVIE_OUT}（{os.path.getsize(MOVIE_OUT) / 1024:.0f} KB）")
    print(f"  电影 {len(items)} 部，已评级 {rated} 部"
          f"（{round(rated * 100 / len(items))}%），封面 {hit} 部")


def build_early():
    """早期目录（2014 及以前）：合并封面、校验契约、生成 data/pre2015.js。

    结构与 works.json 一致（years[].works[]），但年份组可能带 label
    （《阿凡提的故事》原文 1979-1988），前端展示时优先用 label。
    """
    if not os.path.exists(EARLY):
        print(f"\n跳过早期目录：没找到 {EARLY}，先跑 python tools/extract_pre2015.py")
        return
    payload = json.load(open(EARLY, encoding="utf-8"))
    covers = (json.load(open(EARLY_COVERS, encoding="utf-8"))
              if os.path.exists(EARLY_COVERS) else {"covers": {}})

    seen = set()
    for g in payload["years"]:
        for w in g["works"]:
            missing = [k for k in REQUIRED if k not in w]
            if missing:
                fail(f"{w.get('id', '?')} 缺字段 {missing}")
            if w["id"] in seen:
                fail(f"早期作品 ID 重复：{w['id']}")
            seen.add(w["id"])
            if w["code"] not in VALID_CODES:
                fail(f"{w['id']} 的 code 非法：{w['code']}")
            if not isinstance(w["companies"], list):
                fail(f"{w['id']} 的 companies 不是数组")
            if not w["title"]:
                fail(f"{w['id']} 没有标题")

    table = covers.get("covers", {})
    stray = set(table) - seen
    if stray:
        print(f"提示：pre2015_covers.json 里有 {len(stray)} 条 ID 不在 pre2015.json 中，已忽略")

    hit = 0
    out_years = []
    for g in payload["years"]:
        items = []
        for w in g["works"]:
            c = table.get(w["id"], {})
            poster = c.get("poster")
            if poster and not str(poster).startswith("https://"):
                fail(f"{w['id']} 的封面不是 https：{poster}")
            item = dict(w)
            item["poster"] = c.get("thumb") or poster
            item["posterLarge"] = poster or c.get("thumb")
            item["coverSource"] = c.get("src", "none")
            item["bgmId"] = c.get("sid")   # 详情里回链 Bangumi，方便核对
            if item["poster"]:
                hit += 1
            items.append(item)
        grp = {"year": g["year"], "works": items}
        if g.get("label"):
            grp["label"] = g["label"]
        out_years.append(grp)

    out = {"meta": payload["meta"], "years": out_years}
    body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(EARLY_OUT, "w", encoding="utf-8") as f:
        f.write("/* 自动生成，请勿手改。运行 python tools/build.py 重新生成 */\n")
        f.write("window.GL_EARLY = " + body + ";\n")

    total = sum(len(g["works"]) for g in out_years)
    rated = sum(1 for g in out_years for w in g["works"] if w["code"] != "N")
    print(f"\n已生成 {EARLY_OUT}（{os.path.getsize(EARLY_OUT) / 1024:.0f} KB）")
    print(f"  早期作品 {total} 部，{len(out_years)} 个年份组，"
          f"已评级 {rated} 部（{round(rated * 100 / total)}%），封面 {hit} 部")


def merge_extra(works):
    """把 data/works_extra.json 里人工补录的作品并进对应年份。

    为什么不直接改 works.json：那是 extract_xlsx.py 从 xlsx 生成的，一重跑就覆盖。
    补录单独放一个文件，提取脚本不认识它，构建时才合并，重跑也不会丢。
    """
    if not os.path.exists(EXTRA):
        return works, []
    payload = json.load(open(EXTRA, encoding="utf-8"))
    added = payload.get("works", [])
    if not added:
        return works, []
    by_year = {y["year"]: y for y in works["years"]}
    for item in added:
        y = item["year"]
        if y not in by_year:
            by_year[y] = {"year": y, "works": []}
            works["years"].append(by_year[y])
            works["years"].sort(key=lambda g: g["year"])
        by_year[y]["works"].append(item["work"])
    return works, added


def main():
    works = json.load(open(WORKS, encoding="utf-8"))
    covers = json.load(open(COVERS, encoding="utf-8")) if os.path.exists(COVERS) else {"covers": {}}

    works, extra = merge_extra(works)
    ids = validate(works)
    for e in extra:
        print(f"  已补录 {e['work']['id']} {e['work']['title']}（{e['year']}，来自 works_extra.json）")
    stray = set(covers.get("covers", {})) - ids
    if stray:
        print(f"提示：covers.json 里有 {len(stray)} 条作品 ID 不在 works.json 中，已忽略")

    merged, hit, skipped = merge(works, covers)
    total = sum(len(y["works"]) for y in merged["years"])
    for wid, title, why in skipped:
        print(f"  已排除 {wid} {title}：{why}")

    body = json.dumps(merged, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("/* 自动生成，请勿手改。运行 python tools/build.py 重新生成 */\n")
        f.write("window.GL_DATA = " + body + ";\n")

    print(f"已生成 {OUT}（{os.path.getsize(OUT) / 1024:.0f} KB）")
    print(f"  作品 {total} 部，覆盖 {hit} 部（{round(hit * 100 / total)}%）")
    for y in merged["years"]:
        n = len(y["works"])
        c = sum(1 for w in y["works"] if w["poster"])
        print(f"  {y['year']}: {n} 部，封面 {c}")

    build_movies()
    build_early()


if __name__ == "__main__":
    main()

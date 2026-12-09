/* ============================================================
   国际化层：只提供「文字」，不碰 DOM、不做业务判断
   中文是原始口径，英文是面向海外读者的转写
   —— 作品标题、公司名、导演名一律保留中文，不做音译
   ============================================================ */
(function (GL) {
  "use strict";

  var STORE_KEY = "gl-lang";

  /* ---------- 界面文案 ---------- */

  var D = {
    zh: {
      "title.works": "国产动画天梯 · 年度版",
      "title.movies": "国产动画电影天梯",
      "title.early": "国产动画早期天梯 · 1979—2014",
      "brand.works": "国产动画天梯",
      "brand.movies": "国产动画电影天梯",
      "brand.early": "国产动画早期天梯",
      "nav.works": "剧集",
      "nav.movies": "电影",
      "nav.early": "早期",
      "nav.about": "关于",

      "eyebrow.works": "国产动画 · 年度天梯",
      "eyebrow.movies": "国产动画 · 电影天梯",
      "eyebrow.early": "国产动画 · 早期天梯",
      "h1.works": "年度天梯",
      "h1.movies": "电影天梯",
      "h1.early": "早期天梯",

      "lead.works": "共 {n} 部国产动画，按原表的六档评级分层，从年度推荐一路往下到史。同一年内的作品排在一起，方便横向看每一年的整体水准。",
      "lead.movies": "共 {n} 部国产动画电影，按原表的评级分层，从年度推荐一路往下到史。未评级的排在最后，不做推断。",
      "lead.early": "共 {n} 部 2014 年以前的国产动画，按原表评级分层，从年度推荐一路往下到史。这批作品评级覆盖率只有四成多，未评级按年份排在每年最后，不做推断。",

      "stat.works": "作品",
      "stat.films": "电影",
      "stat.companies": "参与公司",
      "stat.years": "年度",
      "stat.rated": "已评级",

      "search.placeholder": "搜作品、公司",
      "search.placeholderMovies": "搜索电影",
      "search.empty": "没有匹配的作品，换个词试试。",
      "search.emptyMovies": "没有匹配的电影，换个词试试。",
      "search.clear": "清空搜索",

      "drawer.title": "作品详情",
      "drawer.titleMovies": "电影详情",
      "drawer.close": "关闭",
      "drawer.year": "年份",
      "drawer.release": "上映",
      "drawer.company": "公司",
      "drawer.director": "导演",
      "drawer.tech": "形态",
      "drawer.genre": "题材",
      "drawer.adapt": "改编",
      "drawer.theme": "题材",
      "drawer.runtime": "时长",
      "drawer.related": "关联",
      "drawer.note": "备注",
      "drawer.minutes": "{n} 分钟",

      "foot.note": "评级为原表判断，不代表客观质量 · 封面仅以链接引用",
      "foot.works": "共 {n} 部 · {c} 家公司 · 已评级 {r} 部",
      "foot.early": "共 {n} 部 · {c} 家公司 · 已评级 {r} 部 · {span}",
      "foot.movies": "共 {n} 部 · {c} 家公司 · 已评级 {r} 部 · {span}",

      "unit.suffix": "部",
      "unit.titleCount": "{n} 部",
      "unit.workLine": "{n} 部作品 · {c} 家公司",
      "unit.ratedLine": "已评级 {a} 部 · 未评级 {b} 部",
      "card.coverAlt": "{title} 封面",
      "join.comma": "、",

      "dist.perYear": "每年评级分布",
      "dist.byCount": "按部数",
      "dist.rating": "评级分布",
      "dist.ratedOf": "已评级 {a} / {b} 部",
      "dist.unratedShort": "未评",

      "tiertag.unrated": "未评级",
      "about.title.works": "关于剧集",
      "about.title.movies": "关于电影",
      "about.title.early": "关于早期模块",
      "about.sub": "口径 · 来源 · 声明"
    },

    en: {
      "title.works": "Donghua Ladder · Yearly",
      "title.movies": "Donghua Film Ladder",
      "title.early": "Early Donghua Ladder · 1979—2014",
      "brand.works": "Donghua Ladder",
      "brand.movies": "Donghua Film Ladder",
      "brand.early": "Early Donghua Ladder",
      "nav.works": "Series",
      "nav.movies": "Films",
      "nav.early": "Early",
      "nav.about": "About",

      "eyebrow.works": "DONGHUA · YEARLY LADDER",
      "eyebrow.movies": "DONGHUA · FILM LADDER",
      "eyebrow.early": "DONGHUA · EARLY LADDER",
      "h1.works": "Yearly Ladder",
      "h1.movies": "Film Ladder",
      "h1.early": "Early Ladder",

      "lead.works": "All {n} donghua series, tiered on the source table's six-level rating — from must-watch down to disaster. Titles from the same year sit together, so a year's overall form reads in one pass.",
      "lead.movies": "All {n} donghua films, tiered on the same scale. Unrated titles sit at the bottom, with no guesswork.",
      "lead.early": "{n} donghua series released before 2015, tiered on the same scale. Only about 40% carry a rating, so unrated titles are grouped at the end of each year rather than inferred.",

      "stat.works": "Titles",
      "stat.films": "Films",
      "stat.companies": "Studios",
      "stat.years": "Years",
      "stat.rated": "Rated",

      "search.placeholder": "Search titles",
      "search.placeholderMovies": "Search films",
      "search.empty": "No matches. Try another keyword.",
      "search.emptyMovies": "No matching films. Try another keyword.",
      "search.clear": "Clear search",

      "drawer.title": "Title details",
      "drawer.titleMovies": "Film details",
      "drawer.close": "Close",
      "drawer.year": "Year",
      "drawer.release": "Release",
      "drawer.company": "Studio",
      "drawer.director": "Director",
      "drawer.tech": "Format",
      "drawer.genre": "Source",
      "drawer.adapt": "Adapted from",
      "drawer.theme": "Genre",
      "drawer.runtime": "Runtime",
      "drawer.related": "Related",
      "drawer.note": "Note",
      "drawer.minutes": "{n} min",

      "foot.note": "Ratings follow the source table and are subjective · covers are hot-linked, not copied",
      "foot.works": "{n} titles · {c} studios · {r} rated",
      "foot.early": "{n} titles · {c} studios · {r} rated · {span}",
      "foot.movies": "{n} films · {c} studios · {r} rated · {span}",

      "unit.suffix": "titles",
      "unit.titleCount": "{n} titles",
      "unit.workLine": "{n} titles · {c} studios",
      "unit.ratedLine": "{a} rated · {b} unrated",
      "card.coverAlt": "{title} cover",
      "join.comma": ", ",

      "dist.perYear": "Rating mix by year",
      "dist.byCount": "by title count",
      "dist.rating": "Rating mix",
      "dist.ratedOf": "{a} of {b} rated",
      "dist.unratedShort": "N/A",

      "tiertag.unrated": "Unrated",
      "about.title.works": "About the ladder",
      "about.title.movies": "About the film ladder",
      "about.title.early": "About the early ladder",
      "about.sub": "method · sources · notes"
    }
  };

  /* ---------- 档位名称与描述 ---------- */

  var TIER_TEXT = {
    zh: {
      S: ["年度推荐", "当年必看，天花板"],
      A: ["佳作", "整体优秀，值得追"],
      B: ["还行", "中规中矩，能下饭"],
      C: ["能看", "有亮点也有硬伤"],
      D: ["拉了", "明显拉胯"],
      F: ["史", "灾难级，慎入"],
      N: ["未评级", "原表空白，不推断"]
    },
    en: {
      S: ["Must-watch", "The year's best"],
      A: ["Great", "Excellent overall"],
      B: ["Decent", "By the numbers, easy watching"],
      C: ["Watchable", "Bright spots, real flaws"],
      D: ["Weak", "Clearly falls short"],
      F: ["Disaster", "Enter with caution"],
      N: ["Unrated", "No rating in the source"]
    }
  };

  /* ---------- 枚举值 ---------- */

  var TECH = {
    "二维动画": "2D animation",
    "三维动画": "3D animation",
    "三渲二": "3D-shaded 2D",
    "特殊形式": "Special format",
    "二维动画 + 三维动画（分段）": "2D + 3D (segmented)",
    "2D": "2D",
    "3D": "3D",
    "其他": "Other"
  };

  var GENRE = {
    "原创": "Original",
    "漫画改编": "Manga adaptation",
    "漫画改": "Manga adaptation",
    "游戏改编": "Game adaptation",
    "游戏改": "Game adaptation",
    "小说改编": "Novel adaptation",
    "小说改": "Novel adaptation",
    "电影改编": "Film adaptation",
    "其他改编": "Other adaptation",
    "神话传说改": "Mythology adaptation",
    "剧集衍生": "Series spin-off",
    "未标注": "Unspecified"
  };

  var STRENGTH = {
    "强推荐": "Top pick",
    "中推荐": "Recommended",
    "普通推荐": "Worth a look",
    "弱推荐": "Mild pick",
    "未标强度": "No strength"
  };

  var THEME = {
    "动画": "Animation", "奇幻": "Fantasy", "冒险": "Adventure", "喜剧": "Comedy",
    "动作": "Action", "剧情": "Drama", "爱情": "Romance", "家庭": "Family",
    "历史": "History", "古装": "Period", "武侠": "Wuxia", "科幻": "Sci-Fi",
    "悬疑": "Mystery", "运动": "Sports", "音乐": "Music", "青春": "Youth",
    "校园": "School", "儿童": "Kids", "犯罪": "Crime", "热血": "Shounen",
    "玄幻": "Xuanhuan"
  };

  var CN_NUM = { "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10 };

  /* ---------- 语言状态 ---------- */

  GL.lang = "zh";

  GL.t = function (key, vars) {
    var s = (D[GL.lang] && D[GL.lang][key]);
    if (s == null) s = D.zh[key];
    if (s == null) return key;
    if (vars) {
      Object.keys(vars).forEach(function (k) {
        s = s.split("{" + k + "}").join(String(vars[k]));
      });
    }
    return s;
  };

  GL.tierName = function (code) {
    var row = (TIER_TEXT[GL.lang] || TIER_TEXT.zh)[code] || TIER_TEXT.zh.N;
    return row[0];
  };

  GL.tierDesc = function (code) {
    var row = (TIER_TEXT[GL.lang] || TIER_TEXT.zh)[code] || TIER_TEXT.zh.N;
    return row[1];
  };

  /** 枚举值翻译；中文模式下原样返回，保证「中文模式看到的和原表一致」。 */
  GL.techName = function (v) {
    if (!v) return "";
    return GL.lang === "en" ? (TECH[v] || v) : v;
  };

  GL.genreName = function (v) {
    if (!v) return "";
    if (GL.lang !== "en") return v;
    if (GENRE[v]) return GENRE[v];
    // 电影表有「剧集衍生、原创」这种组合值
    if (v.indexOf("、") >= 0) {
      return v.split("、").map(function (p) { return GENRE[p.trim()] || p.trim(); }).join(" · ");
    }
    return v;
  };

  GL.strengthName = function (v) {
    if (!v) return "";
    return GL.lang === "en" ? (STRENGTH[v] || v) : v;
  };

  GL.themeName = function (v) {
    if (!v) return "";
    if (GL.lang !== "en") return v;
    // 电影题材是「动画/奇幻/冒险」这种斜杠串
    if (v.indexOf("/") >= 0) {
      return v.split("/").map(function (p) { return THEME[p.trim()] || p.trim(); }).join(" / ");
    }
    return v;
  };

  /**
   * 季数翻译。只处理「第N季/部/期」「年番N」这类结构，
   * 篇章名（凌霜篇、双城 正篇）是专有名词，原样保留。
   */
  GL.seasonName = function (v) {
    if (!v || v === "—") return "";
    if (GL.lang !== "en") return v;
    return v.split(" / ").map(function (part) {
      var s = part.trim();
      var m = s.match(/^第\s*([0-9一二三四五六七八九十]+)\s*([季部期])$/);
      if (m) {
        var n = m[1].match(/^\d+$/) ? m[1] : String(CN_NUM[m[1]] || m[1]);
        return (m[2] === "部" ? "Part " : "Season ") + n;
      }
      var y = s.match(/^年番\s*([0-9]+)$/);
      if (y) return "Year " + y[1];
      if (s === "特别篇") return "Special";
      if (s === "完结篇") return "Final chapter";
      return s;
    }).join(" / ");
  };

  /* ---------- 三个「关于」页 ---------- */

  GL.aboutWorks = function (n) {
    var pct = Math.round(n.cov * 100 / n.total);
    if (GL.lang === "en") {
      return [
        ["Data source", "Built from 《国产动画（更新至 2026 年）》. The table's 1,081 title rows were flattened, de-duplicated and split into three sheets (titles, studios, relations), then sliced by year."],
        ["Scope", "Only titles whose year matches exactly. Entries marked 2027, 至今 (ongoing) or with an uncertain year are excluded. " + n.total + " titles from " + n.comps + " studios."],
        ["The six tiers", "Tiers follow the source table, from Must-watch (S) to Disaster (F). Inside a tier, titles are ordered by the table's “recommendation strength” — for stable ordering only, not a finer quality claim. Blank ratings stay Unrated."],
        ["Covers", "Cover images come from the public Animeko API (data from Bangumi) and AniList. Only links are stored, never the images; they load on demand. " + n.cov + " of " + n.total + " have a cover (" + pct + "%), the rest use a tier-coloured initial."],
        ["How seasons are matched", "Season matching is strict: “Season N”, “Part 上/中/下” and “Year N” must agree exactly, and the base title must match. Series-level entries, other seasons and arc-only entries are rejected — 《镇魂街 第四季》 never borrows the first season's cover."],
        ["Disclaimer", "Tiers are the source table's subjective judgement, not an objective quality score. Trust your own viewing."]
      ];
    }
    return [
      ["数据来源", "源自《国产动画（更新至 2026 年）》。原表 1,081 条作品行经扁平化、去重、拆表后按年份切片：作品主表存作品，公司表存公司，关系表负责两者关联。"],
      ["范围", "只取年份精确等于该年的作品。2027、至今、年份存疑的条目不在内。合计 " + n.total + " 部，涉及 " + n.comps + " 家公司。"],
      ["六档评级", "沿用原表判断，从年度推荐（S）到史（F）。同一档内部按「评级强度」排序，仅为稳定展示，不代表更细的质量差异。原表空白的保留为「未评级」。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi）与 AniList 公开条目，只保存封面链接、不转存原图，页面按需加载。目前 " + n.cov + "/" + n.total + " 部有封面（" + pct + "%），其余用档位色首字占位。"],
      ["季数怎么对", "匹配时对季数做强校验：「第几季」「上/中/下篇」「年番几」必须和目标完全一致，且作品名主体一致才算命中。系列总条目、别的季、只有篇章名的条目一律不用 ——「镇魂街 第四季」只认第四季，不会拿第一季顶上。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
  };

  GL.aboutMovies = function (n) {
    var pct = Math.round(n.rated * 100 / n.total);
    if (GL.lang === "en") {
      return [
        ["Data source", "《国产动画电影表（字段补全）》 — " + n.total + " films from " + n.comps + " studios."],
        ["Why one ladder", "Only a handful of donghua films come out each year, so a per-year ladder would be thin and fragmented. Everything sits in a single ladder instead. Span: " + n.span + "."],
        ["Rating basis", "The film table has no “recommendation strength” field, so tiers are not split further."],
        ["Coverage", n.rated + " of " + n.total + " rated (" + pct + "%). Unrated titles stay at the bottom — nothing is inferred."],
        ["Ordering", "Within a tier: newest release first, then by title."],
        ["Covers", "From the public Animeko API (data from Bangumi); only links are stored. " + n.cov + " of " + n.total + " have a cover, the other " + (n.total - n.cov) + " use a tier-coloured initial."],
        ["Disclaimer", "Tiers are the source table's subjective judgement, not an objective quality score. Trust your own viewing."]
      ];
    }
    return [
      ["数据来源", "《国产动画电影表（字段补全）》，共 " + n.total + " 部，涉及 " + n.comps + " 家公司。"],
      ["为什么是一条天梯", "电影每年上映的数量本身就不多，按年分档会得到一串只有几部作品的单薄天梯，所以做成整体一条。年份跨度 " + n.span + "。"],
      ["评级口径", "电影表没有「评级强度」字段，所以档内不再分强度子组。"],
      ["评级覆盖率", "已评级 " + n.rated + " / " + n.total + " 部（" + pct + "%）。未评级的作品原样保留在最下方，不做推断。"],
      ["排序", "同档内按上映年份从新到旧，同年按片名。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi），只保存封面链接、不转存原图，页面按需加载。目前 " + n.cov + " / " + n.total + " 部有封面，其余 " + (n.total - n.cov) + " 部用档位色首字占位。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
  };

  GL.aboutEarly = function (n) {
    var pct = Math.round(n.rated * 100 / n.total);
    if (GL.lang === "en") {
      return [
        ["Data source", "From the cleaned pre-2015 collection of 《国产动画（更新至 2026 年）》, tiered by year — " + n.total + " titles from " + n.comps + " studios."],
        ["How it differs", "Only " + pct + "% of these titles carry a rating (" + n.rated + " of " + n.total + "), so every year has a large Unrated block. They keep their original year and sit at the end — no inference, no downgrade. The rated ones still lead."],
        ["Year span", "From " + n.first + " to " + n.last + ". 《阿凡提的故事》 is dated 1979—1988 in the source and is not forced into a single year."],
        ["How series are handled", "19 rows in the source are series-level summaries (e.g. 喜羊羊系列). A series stands for several titles, so it is never treated as one. 21 titles that could be verified one by one were split out using Bangumi entries; the rest stay as series."],
        ["Covers", "From the public Animeko API (data from Bangumi); only links are stored, never the images. " + n.cov + " of " + n.total + " have a cover; the rest use a tier-coloured initial."],
        ["Disclaimer", "Tiers are the source table's subjective judgement, not an objective quality score. Trust your own viewing."]
      ];
    }
    return [
      ["数据来源", "源自《国产动画（更新至 2026 年）》2014 及以前的清洗合集，按年份分档排队，共 " + n.total + " 部，涉及 " + n.comps + " 家公司。"],
      ["和剧集站的区别", "早期作品的评级覆盖率只有 " + pct + "%（" + n.rated + " / " + n.total + " 部），所以每年都有一大块「未评级」。它们按原年份排在当年最后，不推断、不降级。有评级的部分（年度推荐、佳作等）照常排在最上面。"],
      ["年份跨度", "从 " + n.first + " 到 " + n.last + "。《阿凡提的故事》原表年份为 1979—1988，未强行归入单一年份。"],
      ["系列怎么处理", "原表里有 19 行是「系列汇总」（如喜羊羊系列、开心超人联盟系列），一个系列代表若干部作品，不能当成单部。其中能逐部核实的 21 部已按 Bangumi 条目拆分补入，其余保留为系列，不假装成作品。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi），只保存封面链接、不转存原图。目前 " + n.cov + " / " + n.total + " 部有封面，其余用档位色首字占位。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
  };

  /* ---------- 语言切换 ---------- */

  GL.setLang = function (lang, opts) {
    GL.lang = lang === "en" ? "en" : "zh";
    try { localStorage.setItem(STORE_KEY, GL.lang); } catch (e) {}
    document.documentElement.setAttribute("lang", GL.lang === "en" ? "en" : "zh-CN");
    document.documentElement.setAttribute("data-lang", GL.lang);
    if (!(opts && opts.silent)) GL.applyI18n(document);
  };

  GL.initLang = function () {
    // 地址栏 ?lang=en 优先，方便直接分享英文版链接，也方便验收
    var q = (window.location.search || "").match(/[?&]lang=(en|zh)\b/);
    if (q) {
      GL.setLang(q[1], { silent: true });
      return;
    }
    var saved = null;
    try { saved = localStorage.getItem(STORE_KEY); } catch (e) {}
    GL.setLang(saved === "en" ? "en" : "zh", { silent: true });
  };

  /** 把静态 DOM 里的 data-i18n* 属性替换掉。动态内容由各页 paint() 负责。 */
  GL.applyI18n = function (root) {
    root = root || document;
    Array.prototype.forEach.call(root.querySelectorAll("[data-i18n]"), function (el) {
      el.textContent = GL.t(el.getAttribute("data-i18n"));
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-i18n-ph]"), function (el) {
      el.setAttribute("placeholder", GL.t(el.getAttribute("data-i18n-ph")));
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-i18n-aria]"), function (el) {
      el.setAttribute("aria-label", GL.t(el.getAttribute("data-i18n-aria")));
    });
    // 标签页标题也跟着切，否则英文界面配一个中文页签很割裂
    var page = document.documentElement.getAttribute("data-page");
    if (page) document.title = GL.t("title." + page);
  };

  /**
   * 首屏说明里的数字要加粗，但字典是纯文本。
   * 用哨兵占位把数字换成 <b>，转义在替换之前完成，避免注入。
   */
  GL.leadHTML = function (key, n, id) {
    var tpl = GL.esc(GL.t(key, { n: "\u0001" }));
    return tpl.replace("\u0001", '<b id="' + id + '">' + n + "</b>");
  };

  /** 切换按钮上显示「目标语言」。 */
  GL.langButtonLabel = function () {
    return GL.lang === "en" ? "中文" : "EN";
  };

  /**
   * 绑定语言切换按钮。repaint 由各页入口传入，
   * 切换后重跑一次渲染即可——所有渲染函数都实时读 GL.lang。
   */
  GL.bindLang = function (repaint) {
    var btn = document.getElementById("langBtn");
    if (!btn) return;
    btn.textContent = GL.langButtonLabel();
    btn.setAttribute("title", GL.lang === "en" ? "Switch to Chinese" : "Switch to English");
    btn.addEventListener("click", function () {
      GL.setLang(GL.lang === "en" ? "zh" : "en");
      btn.textContent = GL.langButtonLabel();
      btn.setAttribute("title", GL.lang === "en" ? "Switch to Chinese" : "Switch to English");
      if (repaint) repaint();
    });
  };
})(window.GL = window.GL || {});

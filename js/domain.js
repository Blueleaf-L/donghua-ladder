/* ============================================================
   领域层：只管「业务规则」，不碰 DOM，不依赖数据来源
   任何函数都必须是纯函数：同样的输入，永远同样的输出
   ============================================================ */
(function (GL) {
  "use strict";

  /**
   * 六档评级，从高到低。code 是数据里的代号，varName 是样式变量。
   * 档位名称和描述**不在这里**——它们随语言变化，放在 js/i18n.js 的 TIER_TEXT，
   * 用 GL.tierName(code) / GL.tierDesc(code) 取。这里只留与语言无关的判定数据。
   */
  GL.TIERS = [
    { code: "S", varName: "--t-s" },
    { code: "A", varName: "--t-a" },
    { code: "B", varName: "--t-b" },
    { code: "C", varName: "--t-c" },
    { code: "D", varName: "--t-d" },
    { code: "F", varName: "--t-f" }
  ];

  /** 档位顺序，用于排序与展示。N（未评级）永远排在最后。 */
  GL.ORDER = ["S", "A", "B", "C", "D", "F"];

  /** 按代号取档位定义；未评级或未知代号返回 null。 */
  GL.tierOf = function (code) {
    for (var i = 0; i < GL.TIERS.length; i++) {
      if (GL.TIERS[i].code === code) return GL.TIERS[i];
    }
    return null;
  };

  /** 归一化代号：不在六档内的一律视为未评级。 */
  GL.normCode = function (code) {
    return GL.ORDER.indexOf(code) >= 0 ? code : "N";
  };

  /**
   * 全局级别：把「档位 + 强度」组合成一条线性刻度，数字越小越靠前。
   *
   * 关键点：强度不是档位内的细分，而是跨档位的连续刻度。
   * 原表里「佳作 弱推荐」的位置介于「年度推荐 弱推荐」和普通「佳作」之间，
   * 所以不能简单地先按档位排、再在档内按强度排。
   */
  GL.levelOf = function (w) {
    var c = GL.normCode(w.code);
    var s = w.strength || "";
    if (c === "S") {
      if (s === "强推荐") return 1;
      if (s === "中推荐") return 2;
      if (s === "普通推荐") return 3;
      if (s === "弱推荐") return 4;
      return 5;          // 年度推荐但原表未标强度
    }
    if (c === "A") {
      if (s === "弱推荐") return 6;
      return 7;
    }
    return { B: 8, C: 9, D: 10, F: 11, N: 12 }[c];
  };

  /** 级别定义，供渲染层分组与卡片尺寸使用。 */
  GL.LEVELS = [
    { level: 1,  code: "S", strength: "强推荐",   label: "强推荐" },
    { level: 2,  code: "S", strength: "中推荐",   label: "中推荐" },
    { level: 3,  code: "S", strength: "普通推荐", label: "普通推荐" },
    { level: 4,  code: "S", strength: "弱推荐",   label: "弱推荐" },
    { level: 5,  code: "S", strength: "",         label: "未标强度" },
    { level: 6,  code: "A", strength: "弱推荐",   label: "弱推荐" },
    { level: 7,  code: "A", strength: "",         label: "" },
    { level: 8,  code: "B", strength: "",         label: "" },
    { level: 9,  code: "C", strength: "",         label: "" },
    { level: 10, code: "D", strength: "",         label: "" },
    { level: 11, code: "F", strength: "",         label: "" },
    { level: 12, code: "N", strength: "",         label: "" }
  ];

  /** 强度在卡片角标上的缩写，节省空间。 */
  GL.strengthLabel = function (s) {
    if (!s || s === "—") return "";
    return String(s)
      .replace("强烈推荐", "强推")
      .replace("普通推荐", "普推")
      .replace("推荐", "推");
  };

  /** 排序规则：先按全局级别，同级再按标题。 */
  GL.sortWorks = function (works) {
    return works.slice().sort(function (a, b) {
      var la = GL.levelOf(a);
      var lb = GL.levelOf(b);
      if (la !== lb) return la - lb;
      return String(a.title).localeCompare(String(b.title), "zh-CN");
    });
  };

  /**
   * 把一批作品按档位切开。
   * 返回 { S:[...], A:[...], ..., F:[...], N:[...] }，每档内部已排序。
   */
  GL.splitByTier = function (works) {
    var out = { N: [] };
    GL.ORDER.forEach(function (c) { out[c] = []; });
    works.forEach(function (w) { out[GL.normCode(w.code)].push(w); });
    GL.ORDER.forEach(function (c) { out[c] = GL.sortWorks(out[c]); });
    out.N = GL.sortWorks(out.N);
    return out;
  };

  /** 各档数量，用于分布条。返回 { S:n, ..., F:n, N:n }。 */
  GL.tierCounts = function (works) {
    var cnt = { N: 0 };
    GL.ORDER.forEach(function (c) { cnt[c] = 0; });
    works.forEach(function (w) { cnt[GL.normCode(w.code)]++; });
    return cnt;
  };

  /** 参与公司数（去重）。 */
  GL.countCompanies = function (works) {
    var seen = {};
    var n = 0;
    works.forEach(function (w) {
      (w.companies || []).forEach(function (c) {
        if (!seen[c]) { seen[c] = 1; n++; }
      });
    });
    return n;
  };

  /** 有封面的作品数。 */
  GL.countCovers = function (works) {
    return works.filter(function (w) { return !!w.poster; }).length;
  };

  /** 卡片副标题：只取第一家公司的简称，优先公司。 */
  /**
   * 卡片副标题。tech 由调用方传入译好的形态名 —— 领域层不依赖语言，
   * 否则同一条数据在不同语言下会被算成「不同结果」，破坏纯函数约定。
   */
  GL.subLine = function (w, techText) {
    var parts = [];
    if (w.companies && w.companies.length) parts.push(w.companies[0]);
    var tech = techText != null ? techText : w.tech;
    if (tech && tech !== "—") parts.push(tech);
    return parts.join(" · ");
  };

  /** 搜索用的拼接文本，统一小写。 */
  GL.searchText = function (w) {
    return [w.title, w.series, w.director, w.tech, w.genre]
      .concat(w.companies || [])
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
  };

  /** 跨年度展平成一维数组，并给每条补上 year。 */
  GL.flatten = function (years) {
    var out = [];
    years.forEach(function (y) {
      y.works.forEach(function (w) {
        var copy = {};
        for (var k in w) if (Object.prototype.hasOwnProperty.call(w, k)) copy[k] = w[k];
        copy.year = y.year;
        out.push(copy);
      });
    });
    return out;
  };

  /* ============================================================
     电影模块
     电影表与剧集表不是一套评级口径：电影用中文七档且没有「评级强度」，
     所以电影不参与强度子分组，档内也不按强度排。
     票房数据存在 movies.json 里，但按用户要求不展示、不参与排序。
     ============================================================ */

  /** 电影排序：先按全局级别，同级按年份从新到旧，同年再按标题。 */
  GL.sortMovies = function (movies) {
    return movies.slice().sort(function (a, b) {
      var la = GL.levelOf(a);
      var lb = GL.levelOf(b);
      if (la !== lb) return la - lb;
      var ya = a.year || 0;
      var yb = b.year || 0;
      if (ya !== yb) return yb - ya;
      return String(a.title).localeCompare(String(b.title), "zh-CN");
    });
  };

  /** 电影按档位切开。电影没有强度，S / A 也只渲染一个网格。 */
  GL.splitMoviesByTier = function (movies) {
    var out = { N: [] };
    GL.ORDER.forEach(function (c) { out[c] = []; });
    movies.forEach(function (m) { out[GL.normCode(m.code)].push(m); });
    GL.ORDER.forEach(function (c) { out[c] = GL.sortMovies(out[c]); });
    out.N = GL.sortMovies(out.N);
    return out;
  };

  /** 电影卡片副标题：年份 · 首家制作公司。不含票房。 */
  GL.movieSubLine = function (m) {
    var parts = [];
    if (m.year) parts.push(String(m.year));
    if (m.companies && m.companies.length) parts.push(m.companies[0]);
    return parts.join(" · ");
  };

  /** 电影搜索文本，统一小写。 */
  GL.movieSearchText = function (m) {
    return [m.title, m.director, m.tech, m.genre, m.theme, m.related]
      .concat(m.companies || [])
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
  };

  /** 电影年份跨度，形如 "1961—2026"；没有有效年份时返回空串。 */
  GL.movieSpan = function (movies) {
    var ys = movies.map(function (m) { return m.year; }).filter(Boolean);
    if (!ys.length) return "";
    return Math.min.apply(null, ys) + "—" + Math.max.apply(null, ys);
  };

  /** 电影逐年上映数量：{ 年份: 部数 }。只统计有年份的。 */
  GL.movieYearCounts = function (movies) {
    var out = {};
    movies.forEach(function (m) {
      if (m.year) out[m.year] = (out[m.year] || 0) + 1;
    });
    return out;
  };

  /** 上映最多的年份：{ year, n }。没有数据时返回 null。 */
  GL.moviePeakYear = function (movies) {
    var cnt = GL.movieYearCounts(movies);
    var best = null;
    Object.keys(cnt).forEach(function (y) {
      if (!best || cnt[y] > best.n) best = { year: Number(y), n: cnt[y] };
    });
    return best;
  };

  /** 上映量达到 n 部的年份数。用于说明「按年分档会太单薄」。 */
  GL.movieYearsAtLeast = function (movies, n) {
    var cnt = GL.movieYearCounts(movies);
    return Object.keys(cnt).filter(function (y) { return cnt[y] >= n; }).length;
  };
})(window.GL = window.GL || {});

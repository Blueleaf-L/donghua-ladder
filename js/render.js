/* ============================================================
   渲染层：输入数据，输出 HTML 字符串
   这里不做任何业务判断，也不操作 DOM —— 只负责「长什么样」
   ============================================================ */
(function (GL) {
  "use strict";

  var MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

  /** HTML 转义。所有插值都必须过这一层。 */
  GL.esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return MAP[c]; });
  };

  function shows(v) { return !v || v === "—" ? "" : v; }

  /** 回链 Bangumi 条目。只对得上封面的作品有 id，没有就不渲染这一行。 */
  GL.bgmLink = function (id) {
    var url = "https://bgm.tv/subject/" + encodeURIComponent(id);
    return '<a class="ext" href="' + url + '" target="_blank" rel="noopener noreferrer">bgm.tv/subject/' +
      GL.esc(id) + '</a>';
  };

  /** 六档分布条：按部数分配宽度，颜色取档位变量。 */
  GL.segmentsHTML = function (works) {
    var cnt = GL.tierCounts(works);
    var s = "";
    GL.ORDER.forEach(function (c) {
      if (cnt[c]) s += '<i style="flex:' + cnt[c] + ';background:var(--t-' + c.toLowerCase() + ')"></i>';
    });
    if (cnt.N) s += '<i style="flex:' + cnt.N + ';background:var(--t-n)"></i>';
    return s;
  };

  /** 单部作品卡片。无封面时用档位色首字占位。强度由上方子标题表达，卡片上不再重复角标。 */
  GL.cardHTML = function (w) {
    var has = !!w.poster;
    var sub = GL.subLine(w, GL.techName(w.tech));
    return '<button class="card" data-id="' + GL.esc(w.id) + '" aria-label="' + GL.esc(w.title) + '">' +
      '<div class="card-cover">' +
        (has
          ? '<img src="' + GL.esc(w.poster) + '" alt="' + GL.esc(GL.t("card.coverAlt", { title: w.title })) + '" loading="lazy" decoding="async">'
          : '<div class="card-no"><span>' + GL.esc(String(w.title).slice(0, 1)) + '</span></div>') +
      '</div>' +
      '<p class="card-title">' + GL.esc(w.title) + '</p>' +
      (sub ? '<p class="card-sub">' + GL.esc(sub) + '</p>' : '') +
      '</button>';
  };

  /**
   * 档位内部的强度分组。
   * 只有 S 和 A 两档需要：它们的强度跨越了档位边界，是一条连续刻度。
   * 其余档位没有强度标注，整档只渲染一个网格。
   */
  GL.subLevelsHTML = function (items) {
    var groups = {};
    items.forEach(function (w) {
      var lv = GL.levelOf(w);
      (groups[lv] = groups[lv] || []).push(w);
    });
    return Object.keys(groups).map(Number).sort(function (a, b) { return a - b; })
      .map(function (lv) {
        var def = GL.LEVELS.filter(function (d) { return d.level === lv; })[0];
        var arr = groups[lv];
        var head = def && def.label
          ? '<div class="sub-head"><span class="sub-name">' + GL.esc(GL.strengthName(def.label)) + '</span>' +
            '<span class="sub-count">' + GL.esc(GL.t("unit.titleCount", { n: arr.length })) + '</span></div>'
          : '';
        return '<div class="sublevel" data-level="' + lv + '">' + head +
          '<div class="grid">' + arr.map(GL.cardHTML).join("") + '</div></div>';
      }).join("");
  };

  /**
   * 一个档位层。code 传 "N" 表示未评级。
   * opts.plain 为真时不做强度子分组 —— 电影没有强度字段，S / A 也只铺一个网格。
   */
  GL.tierHTML = function (code, items, opts) {
    var t = GL.tierOf(code);
    var tc = t ? "var(" + t.varName + ")" : "var(--t-n)";
    var plain = opts && opts.plain;
    var body = (!plain && (code === "S" || code === "A"))
      ? GL.subLevelsHTML(items)
      : '<div class="grid">' + items.map(opts && opts.card ? opts.card : GL.cardHTML).join("") + '</div>';
    // 锚点只在单页只有一份天梯时才加（电影页）。剧集站每年都有 S 档，加了 id 会重复。
    var anchor = opts && opts.anchor ? ' id="t' + code + '"' : '';
    return '<section class="tier" data-code="' + code + '"' + anchor + ' style="--tc:' + tc + '">' +
      '<div class="tier-axis"><div class="tier-dot">' + (t ? t.code : "—") + '</div></div>' +
      '<div class="tier-body">' +
        '<div class="tier-head">' +
          '<span class="tier-name">' + GL.esc(GL.tierName(code)) + '</span>' +
          '<span class="tier-desc">' + GL.esc(GL.tierDesc(code)) + '</span>' +
          '<span class="tier-count"><b>' + items.length + '</b> ' + GL.esc(GL.t("unit.suffix")) + '</span>' +
        '</div>' +
        body +
      '</div></section>';
  };

  /** 一个年度区块：年份头 + 该年全部档位层。label 只用于跨年作品（1979—1988）。 */
  GL.yearHTML = function (y) {
    var g = GL.splitByTier(y.works);
    var rated = y.works.length - g.N.length;
    var comps = GL.countCompanies(y.works);
    var tiers = GL.ORDER.filter(function (c) { return g[c].length; })
      .map(function (c) { return GL.tierHTML(c, g[c]); }).join("");
    if (g.N.length) tiers += GL.tierHTML("N", g.N);
    var label = y.label || String(y.year);
    return '<section class="year" id="y' + y.year + '">' +
      '<div class="year-head">' +
        '<div class="year-num' + (y.label ? ' is-span' : '') + '">' + GL.esc(label) + '</div>' +
        '<div class="year-meta">' +
          '<span class="t">' + GL.esc(GL.t("unit.workLine", { n: y.works.length, c: comps })) + '</span>' +
          '<span class="d">' + GL.esc(GL.t("unit.ratedLine", { a: rated, b: g.N.length })) + '</span>' +
        '</div>' +
      '</div>' +
      '<div class="tiers">' + tiers + '</div>' +
    '</section>';
  };

  /** 整个天梯：所有年度。 */
  GL.ladderHTML = function (years) {
    return years.map(GL.yearHTML).join("");
  };

  /** 首屏右侧的三年分布卡。 */
  GL.distHTML = function (years) {
    var rows = years.map(function (y) {
      return '<div class="dist-row"><b>' + y.year + '</b>' +
        '<div class="dist-bar">' + GL.segmentsHTML(y.works) + '</div>' +
        '<span>' + y.works.length + '</span></div>';
    }).join("");
    var legend = GL.TIERS.map(function (t) {
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + GL.esc(GL.tierName(t.code)) + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>' + GL.esc(GL.t("tiertag.unrated")) + '</span>';
    return '<div class="dist-t"><b>' + GL.esc(GL.t("dist.perYear")) + '</b><span>' + GL.esc(GL.t("dist.byCount")) + '</span></div>' +
      '<div class="dist-rows">' + rows + '</div>' +
      '<div class="dist-legend">' + legend + '</div>';
  };

  /** 年份导航按钮，每个带迷你分布条。 */
  GL.navHTML = function (years) {
    return years.map(function (y, i) {
      return '<button class="yn" data-year="' + y.year + '" aria-current="' + (i === 0) + '">' +
        '<b>' + y.year + '</b><span>' + GL.esc(GL.t("unit.titleCount", { n: y.works.length })) + '</span>' +
        '<span class="yn-bar">' + GL.segmentsHTML(y.works) + '</span></button>';
    }).join("");
  };

  /** 详情抽屉。 */
  GL.drawerHTML = function (w) {
    var t = GL.tierOf(w.code);
    var tc = t ? "var(" + t.varName + ")" : "var(--t-n)";
    var big = w.posterLarge || w.poster;
    return '<div class="dw-cover">' +
        (big
          ? '<img src="' + GL.esc(big) + '" alt="' + GL.esc(w.title) + '">'
          : '<div class="card-no" style="height:100%"><span style="font-size:56px">' +
            GL.esc(String(w.title).slice(0, 1)) + '</span></div>') +
      '</div>' +
      '<h3 class="dw-title" id="dwTitle">' + GL.esc(w.title) + '</h3>' +
      '<p class="dw-series">' + GL.esc(w.series || "") +
        (shows(w.season) ? " · " + GL.esc(GL.seasonName(w.season)) : "") + '</p>' +
      '<div class="dw-tags" style="--tc:' + tc + '">' +
        (t ? '<span class="tag tier">' + t.code + ' · ' + GL.esc(GL.tierName(t.code)) + '</span>'
           : '<span class="tag tier">' + GL.esc(GL.t("tiertag.unrated")) + '</span>') +
        (shows(w.strength) ? '<span class="tag">' + GL.esc(GL.strengthName(w.strength)) + '</span>' : '') +
        (shows(w.tech) ? '<span class="tag">' + GL.esc(GL.techName(w.tech)) + '</span>' : '') +
        (shows(w.genre) ? '<span class="tag">' + GL.esc(GL.genreName(w.genre)) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>' + GL.esc(GL.t("drawer.year")) + '</dt><dd>' + w.year + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.company")) + '</dt><dd>' + (w.companies && w.companies.length ? GL.esc(w.companies.join(GL.t("join.comma"))) : "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.director")) + '</dt><dd>' + GL.esc(w.director || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.tech")) + '</dt><dd>' + GL.esc(GL.techName(w.tech) || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.genre")) + '</dt><dd>' + GL.esc(GL.genreName(w.genre) || "—") + '</dd>' +
        (shows(w.note) ? '<dt>' + GL.esc(GL.t("drawer.note")) + '</dt><dd>' + GL.esc(w.note) + '</dd>' : '') +
        (w.bgmId ? '<dt>Bangumi</dt><dd>' + GL.bgmLink(w.bgmId) + '</dd>' : '') +
      '</dl>';
  };

  /** 剧集站的「关于」。数字全部来自传入的数据，不硬编码。 */
  GL.aboutHTML = function (years) {
    var all = GL.flatten(years);
    var items = GL.aboutWorks({
      total: all.length,
      comps: GL.countCompanies(all),
      cov: GL.countCovers(all)
    });
    var html = '<h3 class="dw-title" id="dwTitle">' + GL.esc(GL.t("about.title.works")) + '</h3>' +
      '<p class="dw-series">' + GL.esc(GL.t("about.sub")) + '</p>' +
      '<dl class="dw-list" style="grid-template-columns:1fr">';
    items.forEach(function (it) {
      html += '<dt style="margin-top:14px">' + GL.esc(it[0]) + '</dt><dd>' + GL.esc(it[1]) + '</dd>';
    });
    return html + '</dl>';
  };

  /* ============================================================
     电影模块
     结构与剧集站一致（卡片 / 档位层 / 抽屉），但没有年份这一层：
     电影按用户要求做成整体一条天梯，不按年分。
     票房字段存在于数据里，页面一律不渲染。
     ============================================================ */

  /** 单部电影卡片。无封面时用档位色首字占位。 */
  GL.movieCardHTML = function (m) {
    var has = !!m.poster;
    var sub = GL.movieSubLine(m);
    return '<button class="card" data-id="' + GL.esc(m.id) + '" aria-label="' + GL.esc(m.title) + '">' +
      '<div class="card-cover">' +
        (has
          ? '<img src="' + GL.esc(m.poster) + '" alt="' + GL.esc(GL.t("card.coverAlt", { title: m.title })) + '" loading="lazy" decoding="async">'
          : '<div class="card-no"><span>' + GL.esc(String(m.title).slice(0, 1)) + '</span></div>') +
      '</div>' +
      '<p class="card-title">' + GL.esc(m.title) + '</p>' +
      (sub ? '<p class="card-sub">' + GL.esc(sub) + '</p>' : '') +
      '</button>';
  };

  /** 电影整体天梯：直接铺档位层，不套年份区块。 */
  GL.movieLadderHTML = function (movies) {
    var g = GL.splitMoviesByTier(movies);
    var opts = { plain: true, anchor: true, card: GL.movieCardHTML };
    var tiers = GL.ORDER.filter(function (c) { return g[c].length; })
      .map(function (c) { return GL.tierHTML(c, g[c], opts); }).join("");
    if (g.N.length) tiers += GL.tierHTML("N", g.N, opts);
    return '<div class="tiers">' + tiers + '</div>';
  };

  /** 首屏右侧：电影按档位分布（不是按年）。 */
  GL.movieDistHTML = function (movies) {
    var cnt = GL.tierCounts(movies);
    var rated = movies.length - cnt.N;
    var rows = GL.ORDER.map(function (c) {
      var t = GL.tierOf(c);
      return '<div class="dist-row"><b>' + c + '</b>' +
        '<div class="dist-bar"><i style="flex:' + (cnt[c] || 1) + ';background:var(' + t.varName + ')"></i></div>' +
        '<span>' + cnt[c] + '</span></div>';
    }).join("") +
      '<div class="dist-row"><b>' + GL.esc(GL.t("dist.unratedShort")) + '</b>' +
        '<div class="dist-bar"><i style="flex:' + cnt.N + ';background:var(--t-n)"></i></div>' +
        '<span>' + cnt.N + '</span></div>';
    var legend = GL.TIERS.map(function (t) {
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + GL.esc(GL.tierName(t.code)) + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>' + GL.esc(GL.t("tiertag.unrated")) + '</span>';
    return '<div class="dist-t"><b>' + GL.esc(GL.t("dist.rating")) + '</b><span>' + GL.esc(GL.t("dist.ratedOf", { a: rated, b: movies.length })) + '</span></div>' +
      '<div class="dist-rows">' + rows + '</div>' +
      '<div class="dist-legend">' + legend + '</div>';
  };

  /** 电影侧边栏的档位索引。 */
  GL.movieRailHTML = function (movies) {
    var cnt = GL.tierCounts(movies);
    return GL.ORDER.filter(function (c) { return cnt[c]; })
      .map(function (c) {
        return '<a class="ry" href="#t' + c + '" data-tier="' + c + '">' + c + '</a>';
      }).join("") +
      (cnt.N ? '<a class="ry" href="#tN" data-tier="N">' + GL.esc(GL.t("dist.unratedShort")) + '</a>' : '');
  };

  /** 电影详情抽屉。不含票房。 */
  GL.movieDrawerHTML = function (m) {
    var t = GL.tierOf(m.code);
    var tc = t ? "var(" + t.varName + ")" : "var(--t-n)";
    var big = m.posterLarge || m.poster;
    return '<div class="dw-cover">' +
        (big
          ? '<img src="' + GL.esc(big) + '" alt="' + GL.esc(m.title) + '">'
          : '<div class="card-no" style="height:100%"><span style="font-size:56px">' +
            GL.esc(String(m.title).slice(0, 1)) + '</span></div>') +
      '</div>' +
      '<h3 class="dw-title" id="dwTitle">' + GL.esc(m.title) + '</h3>' +
      '<p class="dw-series">' + GL.esc(m.date || (m.year ? String(m.year) : "")) + '</p>' +
      '<div class="dw-tags" style="--tc:' + tc + '">' +
        (t ? '<span class="tag tier">' + t.code + ' · ' + GL.esc(GL.tierName(t.code)) + '</span>'
           : '<span class="tag tier">' + GL.esc(GL.t("tiertag.unrated")) + '</span>') +
        (shows(m.tech) ? '<span class="tag">' + GL.esc(GL.techName(m.tech)) + '</span>' : '') +
        (shows(m.theme) ? '<span class="tag">' + GL.esc(GL.themeName(m.theme)) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>' + GL.esc(GL.t("drawer.release")) + '</dt><dd>' + GL.esc(m.date || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.company")) + '</dt><dd>' + (m.companies && m.companies.length ? GL.esc(m.companies.join(GL.t("join.comma"))) : "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.director")) + '</dt><dd>' + GL.esc(m.director || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.runtime")) + '</dt><dd>' + (shows(m.runtime) ? GL.esc(GL.t("drawer.minutes", { n: m.runtime })) : "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.tech")) + '</dt><dd>' + GL.esc(GL.techName(m.tech) || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.adapt")) + '</dt><dd>' + GL.esc(GL.genreName(m.genre) || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.theme")) + '</dt><dd>' + GL.esc(GL.themeName(m.theme) || "—") + '</dd>' +
        (shows(m.related) ? '<dt>' + GL.esc(GL.t("drawer.related")) + '</dt><dd>' + GL.esc(m.related) + '</dd>' : '') +
        (m.bgmId ? '<dt>Bangumi</dt><dd>' + GL.bgmLink(m.bgmId) + '</dd>' : '') +
      '</dl>' +
      (shows(m.synopsis) ? '<p class="dw-syn">' + GL.esc(m.synopsis) + '</p>' : '');
  };

  /** 电影页的口径说明。数字全部来自传入的数据，不硬编码。 */
  GL.movieAboutHTML = function (movies) {
    var items = GL.aboutMovies({
      total: movies.length,
      comps: GL.countCompanies(movies),
      cov: GL.countCovers(movies),
      rated: movies.length - GL.tierCounts(movies).N,
      span: GL.movieSpan(movies)
    });
    var html = '<h3 class="dw-title" id="dwTitle">' + GL.esc(GL.t("about.title.movies")) + '</h3>' +
      '<p class="dw-series">' + GL.esc(GL.t("about.sub")) + '</p>' +
      '<dl class="dw-list" style="grid-template-columns:1fr">';
    items.forEach(function (it) {
      html += '<dt style="margin-top:14px">' + GL.esc(it[0]) + '</dt><dd>' + GL.esc(it[1]) + '</dd>';
    });
    return html + '</dl>';
  };
  /* ============================================================
     早期模块（2014 及以前）
     2026-12-09 用户改口径：早期也按天梯分档，不再用「按年份平铺」的目录形态。
     分档渲染直接复用 yearHTML / ladderHTML，这里只补早期特有的几处：
       · 详情抽屉要显示原始年份（跨年作品 1979—1988）
       · 首屏分布卡是整体评级分布（29 个年份排不下逐年分布）
       · 「关于」的文案口径不同
     ============================================================ */

  /** 早期作品详情抽屉。yearLabel 用来显示跨年作品的原始年份。 */
  GL.earlyDrawerHTML = function (w, yearLabel) {
    var t = GL.tierOf(w.code);
    var tc = t ? "var(" + t.varName + ")" : "var(--t-n)";
    var big = w.posterLarge || w.poster;
    return '<div class="dw-cover">' +
        (big
          ? '<img src="' + GL.esc(big) + '" alt="' + GL.esc(w.title) + '">'
          : '<div class="card-no" style="height:100%"><span style="font-size:56px">' +
            GL.esc(String(w.title).slice(0, 1)) + '</span></div>') +
      '</div>' +
      '<h3 class="dw-title" id="dwTitle">' + GL.esc(w.title) + '</h3>' +
      '<p class="dw-series">' + GL.esc(w.series || "") +
        (shows(w.season) ? (w.series ? " · " : "") + GL.esc(GL.seasonName(w.season)) : "") + '</p>' +
      '<div class="dw-tags" style="--tc:' + tc + '">' +
        (t ? '<span class="tag tier">' + t.code + ' · ' + GL.esc(GL.tierName(t.code)) + '</span>'
           : '<span class="tag tier">' + GL.esc(GL.t("tiertag.unrated")) + '</span>') +
        (shows(w.strength) ? '<span class="tag">' + GL.esc(GL.strengthName(w.strength)) + '</span>' : '') +
        (shows(w.tech) ? '<span class="tag">' + GL.esc(GL.techName(w.tech)) + '</span>' : '') +
        (shows(w.genre) ? '<span class="tag">' + GL.esc(GL.genreName(w.genre)) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>' + GL.esc(GL.t("drawer.year")) + '</dt><dd>' + GL.esc(yearLabel || String(w.year)) + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.company")) + '</dt><dd>' + (w.companies && w.companies.length ? GL.esc(w.companies.join(GL.t("join.comma"))) : "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.director")) + '</dt><dd>' + GL.esc(w.director || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.tech")) + '</dt><dd>' + GL.esc(GL.techName(w.tech) || "—") + '</dd>' +
        '<dt>' + GL.esc(GL.t("drawer.genre")) + '</dt><dd>' + GL.esc(GL.genreName(w.genre) || "—") + '</dd>' +
        (shows(w.note) ? '<dt>' + GL.esc(GL.t("drawer.note")) + '</dt><dd>' + GL.esc(w.note) + '</dd>' : '') +
        (w.bgmId ? '<dt>Bangumi</dt><dd>' + GL.bgmLink(w.bgmId) + '</dd>' : '') +
      '</dl>';
  };

  /** 早期目录首屏右侧：整体评级分布（29 个年份排不下逐年分布）。 */
  GL.earlyDistHTML = function (years) {
    var all = GL.flatten(years);
    var cnt = GL.tierCounts(all);
    var total = all.length;
    var rated = total - cnt.N;
    var rows = GL.ORDER.map(function (c) {
      var t = GL.tierOf(c);
      return '<div class="dist-row"><b>' + c + '</b>' +
        '<div class="dist-bar"><i style="flex:' + (cnt[c] || 1) + ';background:var(' + t.varName + ')"></i></div>' +
        '<span>' + cnt[c] + '</span></div>';
    }).join("") +
      '<div class="dist-row"><b>' + GL.esc(GL.t("dist.unratedShort")) + '</b>' +
        '<div class="dist-bar"><i style="flex:' + cnt.N + ';background:var(--t-n)"></i></div>' +
        '<span>' + cnt.N + '</span></div>';
    var legend = GL.TIERS.map(function (t) {
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + GL.esc(GL.tierName(t.code)) + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>' + GL.esc(GL.t("tiertag.unrated")) + '</span>';
    return '<div class="dist-t"><b>' + GL.esc(GL.t("dist.rating")) + '</b><span>' + GL.esc(GL.t("dist.ratedOf", { a: rated, b: total })) + '</span></div>' +
      '<div class="dist-rows">' + rows + '</div>' +
      '<div class="dist-legend">' + legend + '</div>';
  };

  /** 早期模块的「关于」。数字全部来自数据，不硬编码。 */
  GL.earlyAboutHTML = function (years) {
    var all = GL.flatten(years);
    var first = years[0], last = years[years.length - 1];
    var items = GL.aboutEarly({
      total: all.length,
      comps: GL.countCompanies(all),
      cov: GL.countCovers(all),
      rated: all.length - GL.tierCounts(all).N,
      first: first.year,
      last: last.year
    });
    var html = '<h3 class="dw-title" id="dwTitle">' + GL.esc(GL.t("about.title.early")) + '</h3>' +
      '<p class="dw-series">' + GL.esc(GL.t("about.sub")) + '</p>' +
      '<dl class="dw-list" style="grid-template-columns:1fr">';
    items.forEach(function (it) {
      html += '<dt style="margin-top:14px">' + GL.esc(it[0]) + '</dt><dd>' + GL.esc(it[1]) + '</dd>';
    });
    return html + '</dl>';
  };
})(window.GL = window.GL || {});

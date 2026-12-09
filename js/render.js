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
    var sub = GL.subLine(w);
    return '<button class="card" data-id="' + GL.esc(w.id) + '" aria-label="' + GL.esc(w.title) + '">' +
      '<div class="card-cover">' +
        (has
          ? '<img src="' + GL.esc(w.poster) + '" alt="' + GL.esc(w.title) + ' 封面" loading="lazy" decoding="async">'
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
          ? '<div class="sub-head"><span class="sub-name">' + GL.esc(def.label) + '</span>' +
            '<span class="sub-count">' + arr.length + ' 部</span></div>'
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
          '<span class="tier-name">' + (t ? t.name : "未评级") + '</span>' +
          '<span class="tier-desc">' + (t ? t.desc : "原表空白，不推断") + '</span>' +
          '<span class="tier-count"><b>' + items.length + '</b> 部</span>' +
        '</div>' +
        body +
      '</div></section>';
  };

  /** 一个年度区块：年份头 + 该年全部档位层。 */
  GL.yearHTML = function (y) {
    var g = GL.splitByTier(y.works);
    var rated = y.works.length - g.N.length;
    var comps = GL.countCompanies(y.works);
    var tiers = GL.ORDER.filter(function (c) { return g[c].length; })
      .map(function (c) { return GL.tierHTML(c, g[c]); }).join("");
    if (g.N.length) tiers += GL.tierHTML("N", g.N);
    return '<section class="year" id="y' + y.year + '">' +
      '<div class="year-head">' +
        '<div class="year-num">' + y.year + '</div>' +
        '<div class="year-meta">' +
          '<span class="t">' + y.works.length + ' 部作品 · ' + comps + ' 家公司</span>' +
          '<span class="d">已评级 ' + rated + ' 部 · 未评级 ' + g.N.length + ' 部</span>' +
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
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + t.name + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>未评级</span>';
    return '<div class="dist-t"><b>每年评级分布</b><span>按部数</span></div>' +
      '<div class="dist-rows">' + rows + '</div>' +
      '<div class="dist-legend">' + legend + '</div>';
  };

  /** 年份导航按钮，每个带迷你分布条。 */
  GL.navHTML = function (years) {
    return years.map(function (y, i) {
      return '<button class="yn" data-year="' + y.year + '" aria-current="' + (i === 0) + '">' +
        '<b>' + y.year + '</b><span>' + y.works.length + ' 部</span>' +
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
        (shows(w.season) ? " · " + GL.esc(w.season) : "") + '</p>' +
      '<div class="dw-tags" style="--tc:' + tc + '">' +
        (t ? '<span class="tag tier">' + t.code + ' · ' + t.name + '</span>'
           : '<span class="tag tier">未评级</span>') +
        (shows(w.strength) ? '<span class="tag">' + GL.esc(w.strength) + '</span>' : '') +
        (shows(w.tech) ? '<span class="tag">' + GL.esc(w.tech) + '</span>' : '') +
        (shows(w.genre) ? '<span class="tag">' + GL.esc(w.genre) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>年份</dt><dd>' + w.year + '</dd>' +
        '<dt>公司</dt><dd>' + (w.companies && w.companies.length ? GL.esc(w.companies.join("、")) : "—") + '</dd>' +
        '<dt>导演</dt><dd>' + GL.esc(w.director || "—") + '</dd>' +
        '<dt>形态</dt><dd>' + GL.esc(w.tech || "—") + '</dd>' +
        '<dt>题材</dt><dd>' + GL.esc(w.genre || "—") + '</dd>' +
        (shows(w.note) ? '<dt>备注</dt><dd>' + GL.esc(w.note) + '</dd>' : '') +
      '</dl>';
  };

  /** 剧集站的「关于」。数字全部来自传入的数据，不硬编码。 */
  GL.aboutHTML = function (years) {
    var all = GL.flatten(years);
    var total = all.length;
    var comps = GL.countCompanies(all);
    var cov = GL.countCovers(all);
    var items = [
      ["数据来源", "源自《国产动画（更新至 2026 年）》。原表 1,081 条作品行经扁平化、去重、拆表后按年份切片："
        + "作品主表存作品，公司表存公司，关系表负责两者关联。"],
      ["范围", "只取年份精确等于该年的作品。2027、至今、年份存疑的条目不在内。合计 " + total + " 部，涉及 " + comps + " 家公司。"],
      ["六档评级", "沿用原表判断，从年度推荐（S）到史（F）。同一档内部按「评级强度」排序，"
        + "仅为稳定展示，不代表更细的质量差异。原表空白的保留为「未评级」。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi）与 AniList 公开条目，只保存封面链接、不转存原图，页面按需加载。"
        + "目前 " + cov + "/" + total + " 部有封面（" + Math.round(cov * 100 / total) + "%），其余用档位色首字占位。"],
      ["季数怎么对", "匹配时对季数做强校验：「第几季」「上/中/下篇」「年番几」必须和目标完全一致，且作品名主体一致才算命中。"
        + "系列总条目、别的季、只有篇章名的条目一律不用 ——「镇魂街 第四季」只认第四季，不会拿第一季顶上。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
    var html = '<h3 class="dw-title" id="dwTitle">关于剧集</h3>' +
      '<p class="dw-series">口径 · 来源 · 声明</p>' +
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
          ? '<img src="' + GL.esc(m.poster) + '" alt="' + GL.esc(m.title) + ' 封面" loading="lazy" decoding="async">'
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
      '<div class="dist-row"><b>未评</b>' +
        '<div class="dist-bar"><i style="flex:' + cnt.N + ';background:var(--t-n)"></i></div>' +
        '<span>' + cnt.N + '</span></div>';
    var legend = GL.TIERS.map(function (t) {
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + t.name + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>未评级</span>';
    return '<div class="dist-t"><b>评级分布</b><span>已评级 ' + rated + ' / ' + movies.length + ' 部</span></div>' +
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
      (cnt.N ? '<a class="ry" href="#tN" data-tier="N">未评</a>' : '');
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
        (t ? '<span class="tag tier">' + t.code + ' · ' + t.name + '</span>'
           : '<span class="tag tier">未评级</span>') +
        (shows(m.tech) ? '<span class="tag">' + GL.esc(m.tech) + '</span>' : '') +
        (shows(m.theme) ? '<span class="tag">' + GL.esc(m.theme) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>上映</dt><dd>' + GL.esc(m.date || "—") + '</dd>' +
        '<dt>公司</dt><dd>' + (m.companies && m.companies.length ? GL.esc(m.companies.join("、")) : "—") + '</dd>' +
        '<dt>导演</dt><dd>' + GL.esc(m.director || "—") + '</dd>' +
        '<dt>时长</dt><dd>' + (shows(m.runtime) ? GL.esc(m.runtime) + " 分钟" : "—") + '</dd>' +
        '<dt>形态</dt><dd>' + GL.esc(m.tech || "—") + '</dd>' +
        '<dt>改编</dt><dd>' + GL.esc(m.genre || "—") + '</dd>' +
        '<dt>题材</dt><dd>' + GL.esc(m.theme || "—") + '</dd>' +
        (shows(m.related) ? '<dt>关联</dt><dd>' + GL.esc(m.related) + '</dd>' : '') +
      '</dl>' +
      (shows(m.synopsis) ? '<p class="dw-syn">' + GL.esc(m.synopsis) + '</p>' : '');
  };

  /** 电影页的口径说明。数字全部来自传入的数据，不硬编码。 */
  GL.movieAboutHTML = function (movies) {
    var total = movies.length;
    var comps = GL.countCompanies(movies);
    var cov = GL.countCovers(movies);
    var rated = movies.length - GL.tierCounts(movies).N;
    var items = [
      ["数据来源", "《国产动画电影表（字段补全）》，共 " + total + " 部，涉及 " + comps + " 家公司。"],
      ["为什么是一条天梯", "电影每年上映的数量本身就不多，按年分档会得到一串只有几部作品的单薄天梯，"
        + "所以做成整体一条。年份跨度 " + GL.movieSpan(movies) + "。"],
      ["评级口径", "电影表没有「评级强度」字段，所以档内不再分强度子组。"],
      ["评级覆盖率", "已评级 " + rated + " / " + total + " 部（" + Math.round(rated * 100 / total) + "%）。"
        + "未评级的作品原样保留在最下方，不做推断。"],
      ["排序", "同档内按上映年份从新到旧，同年按片名。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi），只保存封面链接、不转存原图，页面按需加载。"
        + "目前 " + cov + " / " + total + " 部有封面，其余 " + (total - cov) + " 部用档位色首字占位。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
    var html = '<h3 class="dw-title" id="dwTitle">关于电影</h3>' +
      '<p class="dw-series">口径 · 来源 · 声明</p>' +
      '<dl class="dw-list" style="grid-template-columns:1fr">';
    items.forEach(function (it) {
      html += '<dt style="margin-top:14px">' + GL.esc(it[0]) + '</dt><dd>' + GL.esc(it[1]) + '</dd>';
    });
    return html + '</dl>';
  };
  /* ============================================================
     早期目录（2014 及以前）
     早期作品评级覆盖率只有 43%，按档位排天梯会得到一串空档，
     所以改成「按年份陈列 + 卡片上标档位」的目录形态。
     年份组可能带 label（《阿凡提的故事》原文 1979-1988）。
     ============================================================ */

  /** 档位小标：目录里没有档位分层，档位信息落在卡片角上。 */
  GL.tierChipHTML = function (code) {
    var c = GL.normCode(code);
    var t = GL.tierOf(c);
    return '<span class="card-tier">' + (t ? t.code : "未评") + '</span>';
  };

  /** 早期作品卡片：封面 + 档位小标 + 标题 + 公司·形态。 */
  GL.earlyCardHTML = function (w) {
    var has = !!w.poster;
    var sub = GL.subLine(w);
    var c = GL.normCode(w.code);
    // --tc 挂在卡片上：无封面占位块和档位小标都要用它取色
    return '<button class="card" data-id="' + GL.esc(w.id) + '" style="--tc:var(--t-' + c.toLowerCase() + ')" aria-label="' + GL.esc(w.title) + '">' +
      '<div class="card-cover">' +
        (has
          ? '<img src="' + GL.esc(w.poster) + '" alt="' + GL.esc(w.title) + ' 封面" loading="lazy" decoding="async">'
          : '<div class="card-no"><span>' + GL.esc(String(w.title).slice(0, 1)) + '</span></div>') +
        GL.tierChipHTML(w.code) +
      '</div>' +
      '<p class="card-title">' + GL.esc(w.title) + '</p>' +
      (sub ? '<p class="card-sub">' + GL.esc(sub) + '</p>' : '') +
      '</button>';
  };

  /** 一个年份区块：年份头（含评级覆盖情况）+ 该年全部作品。 */
  GL.earlyYearHTML = function (g) {
    var items = GL.sortWorks(g.works);
    var rated = items.length - GL.tierCounts(items).N;
    var label = g.label || String(g.year);
    return '<section class="year" id="y' + g.year + '">' +
      '<div class="year-head">' +
        '<div class="year-num' + (g.label ? ' is-span' : '') + '">' + GL.esc(label) + '</div>' +
        '<div class="year-meta">' +
          '<span class="t">' + items.length + ' 部作品</span>' +
          '<span class="d">已评级 ' + rated + ' 部 · 未评级 ' + (items.length - rated) + ' 部</span>' +
        '</div>' +
      '</div>' +
      '<div class="grid early-grid">' + items.map(GL.earlyCardHTML).join("") + '</div>' +
    '</section>';
  };

  /** 整个早期目录。 */
  GL.earlyCatalogHTML = function (years) {
    return years.map(GL.earlyYearHTML).join("");
  };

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
        (shows(w.season) ? (w.series ? " · " : "") + GL.esc(w.season) : "") + '</p>' +
      '<div class="dw-tags" style="--tc:' + tc + '">' +
        (t ? '<span class="tag tier">' + t.code + ' · ' + t.name + '</span>'
           : '<span class="tag tier">未评级</span>') +
        (shows(w.strength) ? '<span class="tag">' + GL.esc(w.strength) + '</span>' : '') +
        (shows(w.tech) ? '<span class="tag">' + GL.esc(w.tech) + '</span>' : '') +
        (shows(w.genre) ? '<span class="tag">' + GL.esc(w.genre) + '</span>' : '') +
      '</div>' +
      '<dl class="dw-list">' +
        '<dt>年份</dt><dd>' + GL.esc(yearLabel || String(w.year)) + '</dd>' +
        '<dt>公司</dt><dd>' + (w.companies && w.companies.length ? GL.esc(w.companies.join("、")) : "—") + '</dd>' +
        '<dt>导演</dt><dd>' + GL.esc(w.director || "—") + '</dd>' +
        '<dt>形态</dt><dd>' + GL.esc(w.tech || "—") + '</dd>' +
        '<dt>题材</dt><dd>' + GL.esc(w.genre || "—") + '</dd>' +
        (shows(w.note) ? '<dt>备注</dt><dd>' + GL.esc(w.note) + '</dd>' : '') +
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
      '<div class="dist-row"><b>未评</b>' +
        '<div class="dist-bar"><i style="flex:' + cnt.N + ';background:var(--t-n)"></i></div>' +
        '<span>' + cnt.N + '</span></div>';
    var legend = GL.TIERS.map(function (t) {
      return '<span><i style="background:var(' + t.varName + ')"></i>' + t.code + ' ' + t.name + '</span>';
    }).join("") + '<span><i style="background:var(--t-n)"></i>未评级</span>';
    return '<div class="dist-t"><b>评级分布</b><span>已评级 ' + rated + ' / ' + total + ' 部</span></div>' +
      '<div class="dist-rows">' + rows + '</div>' +
      '<div class="dist-legend">' + legend + '</div>';
  };

  /** 早期目录的「关于」。数字全部来自数据，不硬编码。 */
  GL.earlyAboutHTML = function (years) {
    var all = GL.flatten(years);
    var total = all.length;
    var comps = GL.countCompanies(all);
    var cov = GL.countCovers(all);
    var rated = total - GL.tierCounts(all).N;
    var first = years[0], last = years[years.length - 1];
    var items = [
      ["数据来源", "源自《国产动画（更新至 2026 年）》2014 及以前的清洗合集，"
        + "按年份陈列，共 " + total + " 部，涉及 " + comps + " 家公司。"],
      ["为什么不做天梯", "早期作品的评级覆盖率只有 " + Math.round(rated * 100 / total) + "%（" + rated + " / " + total
        + " 部），按档位排天梯会得到大量空档，反而看不出东西。所以这里按年份陈列，档位标在卡片角上。"],
      ["年份跨度", "从 " + (first.label || first.year) + " 到 " + last.year + "。"
        + "《阿凡提的故事》原表年份为 1979—1988，未强行归入单一年份。"],
      ["系列怎么处理", "原表里有 19 行是「系列汇总」（如喜羊羊系列、开心超人联盟系列），"
        + "一个系列代表若干部作品，不能当成单部。其中能逐部核实的 21 部已按 Bangumi 条目拆分补入，"
        + "其余保留为系列，不假装成作品。"],
      ["封面", "来自 Animeko 公开接口（数据源为 Bangumi），只保存封面链接、不转存原图。"
        + "目前 " + cov + " / " + total + " 部有封面，其余用档位色首字占位。"],
      ["免责声明", "评级是原表的主观判断，不代表客观质量，请以实际观看体验为主。"]
    ];
    var html = '<h3 class="dw-title" id="dwTitle">关于早期目录</h3>' +
      '<p class="dw-series">口径 · 来源 · 声明</p>' +
      '<dl class="dw-list" style="grid-template-columns:1fr">';
    items.forEach(function (it) {
      html += '<dt style="margin-top:14px">' + GL.esc(it[0]) + '</dt><dd>' + GL.esc(it[1]) + '</dd>';
    });
    return html + '</dl>';
  };
})(window.GL = window.GL || {});

/* ============================================================
   早期目录入口：装配 DOM、持有状态、绑定事件
   业务规则一律委托给 domain，HTML 一律委托给 render
   ============================================================ */
(function (GL) {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /** 唯一可变状态。渲染结果由它 + 数据决定。 */
  var state = { data: null, flat: [], byId: Object.create(null), q: "" };
  var lastFocus = null;

  /* ---------- 渲染 ---------- */

  function paint() {
    var years = state.data.years;
    // 和剧集站同一套天梯渲染：年份 → 档位 → 作品
    $("#ladder").innerHTML = GL.ladderHTML(years);
    $("#yearnav").innerHTML = GL.navHTML(years);
    $("#dist").innerHTML = GL.earlyDistHTML(years);
    paintRailYears(years);
    paintStats();
  }

  function paintStats() {
    var all = state.flat;
    var total = all.length;
    var comps = GL.countCompanies(all);
    var rated = total - GL.tierCounts(all).N;
    var ys = state.data.years;
    // 用起始年而不是 label：最早那组是《阿凡提的故事》，label 是「1979—1988」，
    // 直接拼会变成「1979—1988—2014」
    var span = ys[ys.length - 1].year + "—" + ys[0].year;
    $("#kWorks").textContent = total;
    $("#h1Span").textContent = span;
    $("#pbYears").textContent = span.replace("—", " — ");
    $("#s1").textContent = total;
    $("#s2").textContent = comps;
    $("#s3").textContent = rated;
    $("#railFoot").innerHTML = total + "<br>" + GL.esc(GL.t("unit.suffix"));
    $("#footStats").textContent = GL.t("foot.early", { n: total, c: comps, r: rated, span: span });
    var lead = $("#lead");
    if (lead) lead.innerHTML = GL.leadHTML("lead.early", total, "kWorks");
  }

  /* ---------- 抽屉 ---------- */

  function openDrawer(id) {
    var w = state.byId[id];
    if (!w) return;
    $("#dwBody").innerHTML = GL.earlyDrawerHTML(w, w.yearLabel);
    showDrawer();
  }

  function openAbout() {
    $("#dwBody").innerHTML = GL.earlyAboutHTML(state.data.years);
    showDrawer();
  }

  function showDrawer() {
    lastFocus = document.activeElement;   // 关闭后把焦点还给它
    $("#drawer").classList.add("open");
    document.body.style.overflow = "hidden";
    $("#dwClose").focus();
  }

  function closeDrawer() {
    $("#drawer").classList.remove("open");
    document.body.style.overflow = "";
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
    lastFocus = null;
  }

  /** Tab 键在抽屉里循环，别跑到底下的页面去。 */
  function trapTab(e) {
    var f = $$('#drawer a[href],#drawer button:not([disabled]),#drawer input,' +
             '#drawer select,#drawer textarea,#drawer [tabindex]:not([tabindex="-1"])')
      .filter(function (el) { return el.offsetParent !== null; });
    if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ---------- 搜索 ---------- */

  function applyFilter() {
    var kw = state.q.trim().toLowerCase();
    var anyVisible = false;

    $$(".year").forEach(function (sec) {
      var visible = 0;
      // 天梯形态下，档位层也要跟着隐藏，否则会留下空白的档位头和一条分隔线
      $$(".tier", sec).forEach(function (tier) {
        var tv = 0;
        $$(".card", tier).forEach(function (c) {
          var w = state.byId[c.dataset.id];
          var ok = !kw || (w && GL.searchText(w).indexOf(kw) >= 0);
          c.style.display = ok ? "" : "none";
          if (ok) tv++;
        });
        tier.style.display = tv ? "" : "none";
        visible += tv;
      });
      sec.style.display = visible ? "" : "none";
      if (visible) anyVisible = true;
    });

    $("#nores").classList.toggle("show", !!kw && !anyVisible);
    $("#searchBox").classList.toggle("has-val", !!state.q);
  }

  /* ---------- 年份高亮 ---------- */

  /** 侧边栏年份索引：纯跳转。跨年作品显示原年份区间。 */
  function paintRailYears(years) {
    $("#railYears").innerHTML = years.map(function (g) {
      var label = g.label || String(g.year);
      return '<a class="ry" href="#y' + g.year + '" data-year="' + g.year + '" title="' + label + '">' +
        label + '</a>';
    }).join("");
  }

  function setCurrent(year) {
    $$(".ry").forEach(function (b) {
      b.setAttribute("aria-current", b.dataset.year === String(year));
    });
  }

  function scrollToYear(year) {
    var el = document.getElementById("y" + year);
    if (el) el.scrollIntoView({ block: "start" });
    setCurrent(year);
  }

  /* ---------- 主题 ---------- */

  function toggleTheme() {
    var cur = document.documentElement.getAttribute("data-theme");
    var next = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("gl-theme", next); } catch (e) {}
    var m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute("content", next === "dark" ? "#0f1318" : "#f3f5f7");
  }

  /* ---------- 事件绑定 ---------- */

  function bind() {
    document.addEventListener("click", function (e) {
      var c = e.target.closest(".card");
      if (c) { openDrawer(c.dataset.id); return; }
      var y = e.target.closest(".yn, .ry");
      if (y) { scrollToYear(y.dataset.year); }
    });

    $("#dwClose").addEventListener("click", closeDrawer);
    $("#dwMask").addEventListener("click", closeDrawer);
    $("#aboutBtn").addEventListener("click", openAbout);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeDrawer();
      if (e.key === "Tab" && $("#drawer").classList.contains("open")) trapTab(e);
      if (e.key === "/" && document.activeElement !== $("#q")) {
        e.preventDefault();
        $("#q").focus();
      }
    });

    $("#q").addEventListener("input", function (e) {
      state.q = e.target.value;
      applyFilter();
    });
    $("#clr").addEventListener("click", function () {
      state.q = "";
      $("#q").value = "";
      applyFilter();
      $("#q").focus();
    });

    $("#themeBtn").addEventListener("click", toggleTheme);
    GL.bindLang(function () { closeDrawer(); paint(); });

    if (window.IntersectionObserver) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          if (e.isIntersecting) setCurrent(e.target.id.slice(1));
        });
      }, { rootMargin: "-70px 0px -70% 0px" });
      $$(".year").forEach(function (el) { io.observe(el); });
    }
  }

  /* ---------- 启动 ---------- */

  function boot() {
    if (!window.GL_EARLY) {
      $("#ladder").innerHTML = '<p class="nores show">数据文件 data/pre2015.js 未加载，请先运行 tools/build.py</p>';
      return;
    }
    state.data = window.GL_EARLY;
    // 年份从新到旧：2014 排最上面，越往下越早
    state.data.years.sort(function (a, b) { return b.year - a.year; });
    // 展平时带上年份与年份标签，抽屉里显示原始年份（跨年作品用 1979—1988）
    GL.initLang();
    GL.applyI18n(document);
    state.flat = [];
    state.data.years.forEach(function (g) {
      g.works.forEach(function (w) {
        var copy = {};
        for (var k in w) if (Object.prototype.hasOwnProperty.call(w, k)) copy[k] = w[k];
        copy.year = g.year;
        copy.yearLabel = g.label || String(g.year);
        state.flat.push(copy);
      });
    });
    state.flat.forEach(function (w) { state.byId[w.id] = w; });
    paint();
    bind();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window.GL);

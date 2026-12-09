/* ============================================================
   入口层：装配 DOM、持有状态、绑定事件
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
    $("#ladder").innerHTML = GL.ladderHTML(years);
    $("#yearnav").innerHTML = GL.navHTML(years);
    $("#dist").innerHTML = GL.distHTML(years);
    paintRailYears(years);
    paintStats();
  }

  function paintStats() {
    var all = state.flat;
    var works = all.length;
    var comps = GL.countCompanies(all);
    var rated = works - GL.tierCounts(all).N;
    var ys = state.data.years;
    var span = ys[ys.length - 1].year + "—" + ys[0].year;
    $("#kWorks").textContent = works;
    $("#h1Span").textContent = span;
    $("#pbYears").textContent = span.replace("—", " — ");
    $("#s1").textContent = works;
    $("#s2").textContent = comps;
    $("#s3").textContent = state.data.years.length;
    $("#railFoot").innerHTML = works + "<br>" + GL.esc(GL.t("unit.suffix"));
    $("#footStats").textContent = GL.t("foot.works", { n: works, c: comps, r: rated });
    var lead = $("#lead");
    if (lead) lead.innerHTML = GL.leadHTML("lead.works", works, "kWorks");
  }

  /* ---------- 抽屉 ---------- */

  function openDrawer(id) {
    var w = state.byId[id];
    if (!w) return;
    $("#dwBody").innerHTML = GL.drawerHTML(w);
    showDrawer();
  }

  function openAbout() {
    $("#dwBody").innerHTML = GL.aboutHTML(state.data.years);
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

  /** 侧边栏年份索引：纯跳转，不带分布条（分布条在顶部导航里）。 */
  function paintRailYears(years) {
    $("#railYears").innerHTML = years.map(function (y) {
      return '<a class="ry" href="#y' + y.year + '" data-year="' + y.year + '">' + y.year + '</a>';
    }).join("");
  }

  function setCurrent(year) {
    $$(".yn, .ry").forEach(function (b) {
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
      var y = e.target.closest(".yn");
      if (y) { scrollToYear(y.dataset.year); }
    });

    $("#dwClose").addEventListener("click", closeDrawer);
    $("#dwMask").addEventListener("click", closeDrawer);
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
    $("#aboutBtn").addEventListener("click", openAbout);
    GL.bindLang(function () { closeDrawer(); paint(); });

    $$(".tab").forEach(function (t) {
      t.addEventListener("click", function () {
        $$(".tab").forEach(function (x) { x.setAttribute("aria-selected", x === t); });
        var act = t.dataset.act;
        if (act === "search") { window.scrollTo({ top: 0, behavior: "smooth" }); $("#q").focus(); }
        if (act === "ladder") { window.scrollTo({ top: 0, behavior: "smooth" }); }
        if (act === "about") { openAbout(); }
      });
    });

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
    if (!window.GL_DATA) {
      $("#ladder").innerHTML = '<p class="nores show">数据文件 data/works.js 未加载，请先运行 tools/build.py</p>';
      return;
    }
    state.data = window.GL_DATA;
    // 年份从新到旧：最新的天梯排在最上面。
    // 数据本身按时间正序存储（便于 diff 与增量），展示顺序在这里决定。
    state.data.years.sort(function (a, b) { return b.year - a.year; });
    state.flat = GL.flatten(state.data.years);
    state.flat.forEach(function (w) { state.byId[w.id] = w; });
    GL.initLang();
    GL.applyI18n(document);
    paint();
    bind();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window.GL);

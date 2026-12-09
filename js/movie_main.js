/* ============================================================
   电影页入口：装配 DOM、持有状态、绑定事件
   业务规则一律委托给 domain，HTML 一律委托给 render
   ============================================================ */
(function (GL) {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /** 唯一可变状态。渲染结果由它 + 数据决定。 */
  var state = { movies: [], q: "" };

  /* ---------- 渲染 ---------- */

  function paint() {
    $("#ladder").innerHTML = GL.movieLadderHTML(state.movies);
    $("#dist").innerHTML = GL.movieDistHTML(state.movies);
    $("#railTiers").innerHTML = GL.movieRailHTML(state.movies);
    paintStats();
  }

  function paintStats() {
    var all = state.movies;
    var total = all.length;
    var comps = GL.countCompanies(all);
    var rated = total - GL.tierCounts(all).N;
    var span = GL.movieSpan(all);
    $("#kMovies").textContent = total;
    $("#h1Span").textContent = span;
    $("#pbSpan").textContent = span.replace("—", " — ");
    $("#s1").textContent = total;
    $("#s2").textContent = comps;
    $("#s3").textContent = rated;
    $("#railFoot").innerHTML = total + "<br>" + GL.esc(GL.t("unit.suffix"));
    $("#footStats").textContent = GL.t("foot.movies", { n: total, c: comps, r: rated, span: span });
    var lead = $("#lead");
    if (lead) lead.innerHTML = GL.leadHTML("lead.movies", total, "kMovies");
  }

  /* ---------- 抽屉 ---------- */

  function openDrawer(id) {
    var m = state.movies.find(function (x) { return x.id === id; });
    if (!m) return;
    $("#dwBody").innerHTML = GL.movieDrawerHTML(m);
    showDrawer();
  }

  function openAbout() {
    $("#dwBody").innerHTML = GL.movieAboutHTML(state.movies);
    showDrawer();
  }

  function showDrawer() {
    $("#drawer").classList.add("open");
    document.body.style.overflow = "hidden";
    $("#dwClose").focus();
  }

  function closeDrawer() {
    $("#drawer").classList.remove("open");
    document.body.style.overflow = "";
  }

  /* ---------- 搜索 ---------- */

  function applyFilter() {
    var kw = state.q.trim().toLowerCase();
    var anyVisible = false;

    $$(".tier").forEach(function (tier) {
      var tv = 0;
      $$(".card", tier).forEach(function (c) {
        var m = state.movies.find(function (x) { return x.id === c.dataset.id; });
        var ok = !kw || (m && GL.movieSearchText(m).indexOf(kw) >= 0);
        c.style.display = ok ? "" : "none";
        if (ok) tv++;
      });
      tier.style.display = tv ? "" : "none";
      if (tv) anyVisible = true;
    });

    $("#nores").classList.toggle("show", !!kw && !anyVisible);
    $("#searchBox").classList.toggle("has-val", !!state.q);
  }

  /* ---------- 档位高亮 ---------- */

  function setCurrent(code) {
    $$("#railTiers .ry").forEach(function (b) {
      b.setAttribute("aria-current", b.dataset.tier === String(code));
    });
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
      var r = e.target.closest("#railTiers .ry");
      if (r) {
        var el = document.getElementById("t" + r.dataset.tier);
        if (el) el.scrollIntoView({ block: "start" });
        setCurrent(r.dataset.tier);
      }
    });

    $("#dwClose").addEventListener("click", closeDrawer);
    $("#dwMask").addEventListener("click", closeDrawer);
    $("#aboutBtn").addEventListener("click", openAbout);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeDrawer();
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
          if (e.isIntersecting) setCurrent(e.target.dataset.code);
        });
      }, { rootMargin: "-70px 0px -70% 0px" });
      $$(".tier").forEach(function (el) { io.observe(el); });
    }
  }

  /* ---------- 启动 ---------- */

  function boot() {
    if (!window.GL_MOVIES) {
      $("#ladder").innerHTML = '<p class="nores show">数据文件 data/movies.js 未加载，请先运行 tools/build.py</p>';
      return;
    }
    state.movies = window.GL_MOVIES.movies;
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

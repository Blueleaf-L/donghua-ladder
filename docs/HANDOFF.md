# 交接文档

给接手这个项目的下一个对话看。读完这份再读 `docs/README.md` 和 `docs/DATA_CONTRACT.md`。

## 一句话

国产动画天梯网站。剧集 775 部（2015—2026）+ 电影 127 部（1961—2026）+ 早期天梯 282 部（1979—2014），按原表评级分层，已部署在 https://donghuasite.top。

## 当前位置

```
D:\donghuasite.top2\guoman-ladder\
```

数据源在 `D:\donghuasite.top2\数据清洗\`（2015—2026 各年一份 xlsx + 2014 及以前一份合集）。
电影源在 `E:\OfficeDocuments\国产动画相关信息\国产动画电影表（字段补全）.xlsx`。

## 当前状态

| 项 | 值 |
|---|---|
| 剧集 | 775 部（2015—2026 共 12 年），原表 773 + 补录 2（W2015-025、W2016-049），已排除 1 部 |
| 剧集封面 | 775/775，100% |
| 电影 | 127 部（1961—2026），已评级 45 部（35%） |
| 电影封面 | 125/127（98%），缺《恶兽》《万世龙魂》（BGM 无条目） |
| 早期天梯 | **282 部（1979—2014）**，29 个年份组；原表 263 − 排除 2 + 系列拆分补入 21；已评级 120 部（43%） |
| 早期封面 | 250/282（89%），来源 exact 221 / base 16 / contains 5 / relaxed 5 / season 3 |
| 排除 | 1 部（W2019-005《全职高手之荣耀巅峰》，是电影，见 `data/exclude.json`） |
| 系列别名 | 1 条（`羊守 → 喜羊羊与太狼`，见 `data/series_alias.json`） |
| 部署 | **主域名 donghuasite.top 由 Cloudflare Worker `broken-tree-ebd4` 提供**（自定义域名，production），不是 Pages |
| 部署包 | `dist/`（`tools/deploy.py` 生成，15 个文件 661 KB） |
| 线上版本 | **2026-12-09 18:38 由 CI 自动部署**，Version ID `9ca3caf5-22e2-4df7-addb-938f7ec47ed5`（新 logo + 自动部署打通）。同日 18:05 手动发过 `52e2de5d-cdf1-407d-89d8-7c8062791c43`（内容相同），12-04 22:50 那版是 `e6c86c94-74ff-4181-8a53-3ce9337c319c` |
| 自动部署 | **已打通（2026-12-09 18:38 首次成功）**：推 `main` → GitHub Actions → wrangler → 线上，全程约 35 秒 |
| 回滚 | Worker 有版本历史（`npx wrangler deployments list` 可查），控制台可回到任意历史版本 |

### 自动部署（2026-12-09 才真正打通，之前文档写的是错的）

**2026-12-04 那份记录写「已改用 GitHub Actions 自动部署」，实际没配通。**
workflow 文件从初始提交就在，但仓库里**从来没有配置 `CLOUDFLARE_API_TOKEN`**，
所以 12-04 和 12-09 两次 push 触发的运行全部失败在 `npx wrangler deploy` 一步，
线上一直是手动 `wrangler deploy` 发的那版。用户看到的现象是「推了没反应」。

2026-12-09 18:38 修好，现在是真的自动：

- 触发：push 到 `main`，或 Actions 页手动 `Run workflow`
- 流程：`build.py`（校验数据契约）→ `deploy.py`（打包 `dist/`）→ `wrangler deploy`
- 耗时：约 35 秒（构建 2 秒 + 上传 18 秒）
- 密钥：仓库 Settings → Secrets and variables → Actions → `CLOUDFLARE_API_TOKEN`，
  用 Cloudflare 的 **Edit Cloudflare Workers** 模板生成，权限只覆盖 Workers 部署
- 工作流里有一道「检查 CLOUDFLARE_API_TOKEN」，密钥缺失会直接报出人话，
  不会再只剩一行 `npx 退出码 1`

**验证是否真的生效（别只看 Actions 绿勾，绿勾只说明流程跑完）：**

```bash
# 1. 看 Worker 最新版本的时间戳和 ID，和 Actions 那次运行对得上才算数
npx wrangler deployments list

# 2. 比对线上与本地构建产物。必须去掉换行符差异：
#    本机 git 检出是 CRLF，CI 是 LF，每个换行差 1 字节，直接比 md5 会假报不一致
python tools/deploy.py
tr -d '\r' < dist/css/style.css | md5sum
curl -s --noproxy '*' https://donghuasite.top/css/style.css | tr -d '\r' | md5sum
```

**⚠️ 别再往 Cloudflare 后台拖文件。** 拖拽上传会覆盖 CI 发的版本，
两边打架之后就分不清线上到底是哪个。唯一入口是 GitHub。

### 站点图标（2026-12-09 换新）

- 原图在 `assets/picture/Gemini_Generated_Image_*.jpeg`（1024²，深藏青底 `#0E121B`）。
  **不能直接用**：浅色主题下是个黑方块，深色主题下深蓝部分会糊掉。
- `python tools/make_logo.py` 负责处理：按与背景色的距离算 alpha，再反解前景色
  （un-premultiply），边缘才不会留一圈黑毛边。产物在 `assets/logo/`：
  `logo-tile.png`（侧栏品牌位，自带浅底圆角，深浅主题都清晰）、`favicon.png`、
  `apple-touch.png` 三张上线；`logo.png` / `logo-1024.png` 是透明底留档，不进 `dist/`。
- 换图流程：替换 `assets/picture/` 里的原图 → 重跑 `make_logo.py` → 三张图文件名不变，
  页面不用改。

### 部署的真实情况（2026-12-04 查清，别再按旧命令试）

这个账号（邮箱与 account id 已从本文档抹去，用 `npx wrangler whoami` 可查）下：

- **Worker `broken-tree-ebd4`** —— 挂了自定义域名 `donghuasite.top`，跑的是本项目（天梯站）。
  它是 **Workers Static Assets（纯静态资源）**，`bindings: []`、无自定义代码，
  `html_handling = "auto-trailing-slash"`、`not_found_handling = "none"`、`base_path = "/"`。
  原来是从 **Cloudflare 控制台拖拽上传**的（来源 `dash`），只有 1 个版本。
  2026-12-04 已在项目根目录建好 `wrangler.toml` 接管它，行为参数照线上实测值填的：

  ```bash
  cd /d/donghuasite.top2/guoman-ladder
  python tools/deploy.py     # 打包 dist/
  npx wrangler deploy        # 上传覆盖线上（自定义域名绑在 service 上，不会掉）
  ```

  线上行为已实测核对（`npx wrangler deploy --dry-run` 通过）：`/audit.html` → 307 → `/audit`、
  `/audit` → 200、不存在的路径 → 404（无 SPA 兜底）。

  **2026-12-04 22:27 首次用 wrangler 部署成功**，线上验证过：
  `/movies` 200、`/movies.html` 307 → `/movies`、首页已无 `id="s4"`、已有 `rail-links`、
  `css/style.css` 21402 / `data/works.js` 315206 / `data/movies.js` 128267 字节与本地一致、
  `robots.txt` 仍 200、404 行为未变。

  **⚠️ wrangler 部署时多开了一个入口**：`workers.dev` 路由是开着的，且 wrangler 默认开启了 Preview URLs，
  所以现在 `https://broken-tree-ebd4.<你的 workers.dev 子域>.workers.dev` 也能访问。内容本来就是公开的，
  不算泄露，但和 20:42 那版（控制台上传）行为不完全一致。
  想恢复成原来那样，在 `wrangler.toml` 里加一行 `preview_urls = false`。
- **Pages 项目 `donghuasite-top`** —— **是另一个站**「国产动画资料库」，
  源码是 GitHub 仓库 `Blueleaf-L/donghuasite.top`，生产分支 `main`，最近部署 2026-08-24。
  只在 `donghuasite-top.pages.dev` 上，**没有绑定主域名**。
- **项目名 `guoman-ladder` 在这个账号里不存在** —— 所以 `wrangler pages deploy --project-name=guoman-ladder`
  会问「要不要新建」。**不要新建**，那是个空项目，跟主域名无关。

**⚠️ 别在 GitHub 仓库 `Blueleaf-L/donghuasite.top` 里加 push 自动部署 workflow。**
那是「国产动画资料库」的仓库，push 触发 `wrangler deploy` 会把资料库的内容发布到
`donghuasite.top`（天梯主域名），等于用另一个站覆盖天梯站。要做自动部署得另建仓库放天梯的 `dist/`。

**`robots.txt` 不是部署里的文件。** 线上 `/robots.txt` 返回 200，内容开头写着
"BEGIN Cloudflare Managed content" —— 那是 Cloudflare 边缘托管的，`dist/` 里没有它也不会丢。

**307 的谜解开了**：主域名把 `.html` 规范化成无后缀 —— `GET /audit.html` 返回
`307 → Location: /audit`。这是 `html_handling = "auto-trailing-slash"` 的正常行为，不是故障。

## 常用命令

```bash
cd /d/donghuasite.top2/guoman-ladder

# 改了 xlsx 后重建数据（默认 2015-2026）
python tools/extract_xlsx.py

# 补封面（只处理还没有封面的，可断点续跑）
python tools/match_cover.py

# 封面全部重算
python tools/match_cover.py --force

# 合并 + 校验契约，生成 data/works.js 和 data/movies.js
python tools/build.py

# 电影：改了电影表后重新提取
python tools/extract_movies.py

# 电影封面（只补没封面的，可断点续跑）
python tools/match_cover_movie.py
python tools/match_cover_movie.py --force      # 全部重算
python tools/match_cover_movie.py --redo M0044 # 只重配一部

# 生成两份辅助页面
python tools/make_audit.py        # audit.html 匹配审计
python tools/make_candidates.py   # candidates.csv/html 待查清单

# 上线：提交并推送即自动部署（约 35 秒）
git add -A && git commit -m "..." && git push origin main

# 应急手动部署（会覆盖 CI 发的那版，非必要不用）
python tools/deploy.py
npx wrangler deploy      # 部署到 Worker broken-tree-ebd4（主域名绑在它上面）
```

`wrangler` 已全局安装（4.171.0），2026-12-04 已完成 `wrangler login`
（凭据在 `C:\Users\<用户名>\AppData\Roaming\xdg.config\.wrangler\config\default.toml`，登录邮箱用 `npx wrangler whoami` 查）。
本机登录态还在，所以**手动部署不需要 API Token**；CI 里没有登录态，必须靠 secret。
非交互环境缺 token 会报 `In a non-interactive environment, it's necessary to set a CLOUDFLARE_API_TOKEN`。
**别再用 `wrangler pages deploy` —— 主域名不归 Pages 管，见上面「部署的真实情况」。**

**日常只用 GitHub 那一条路。** 手动部署和 CI 会互相覆盖：你本地发一版、别人推一版，
线上就说不清是哪个 commit 了。只有 CI 本身坏了、又急着上线时才用本地命令。

## 架构（三层，别破坏）

```
index.html          剧集站骨架，只有四个 <script> 引用（5.2 KB）
movies.html         电影站骨架，同构（5.1 KB）
css/style.css       表现：只认类名，不认数据结构
js/domain.js        领域：分档、排序、统计、搜索文本 —— 纯函数，禁止碰 DOM
js/render.js        渲染：数据 → HTML 字符串 —— 纯函数，禁止碰 DOM
js/main.js          剧集站入口：装配 DOM、持有状态、绑定事件，应该最薄
js/movie_main.js    电影站入口，同构
data/works.json     剧集数据源（纯数据，无封面）
data/movies.json    电影数据源（纯数据，无封面）
data/covers.json    封面映射（作品ID → 封面）
data/movie_covers.json  电影封面映射（125/127，缺《恶兽》《万世龙魂》）
data/works.js       构建产物，不要手改
data/movies.js      构建产物，不要手改
data/exclude.json   人工确认不收录的作品 + 原因
data/series_alias.json  系列简称 → 全称
assets/logo/        站点图标（make_logo.py 生成，三张进包）
assets/picture/     logo 原图（不进包，只作 make_logo.py 的输入）
tools/              数据提取、封面匹配、构建、打包部署、图标生成、审计脚本
docs/               README + 数据契约
```

**硬规矩**：`domain.js` 和 `render.js` 里不允许出现 `document`、DOM 查询。这条是分层的地基，破了就没法单独测试。

## 电影模块（2026-12-04 新建）

**评级映射（用户拍板，别改）**：电影表用中文七档，和剧集表的六档代号不是一套。

```
年度推荐 → S    佳作 → A    还行 → B    能看 → C
较差     → D    不推荐 → F  暂未评级 → N
```

电影表**没有「评级强度」字段**，所以 `strength` 恒空，电影不做强度子分组（`tierHTML` 传 `opts.plain`）。
对应地 `levelOf()` 对无强度的 S 返回 5、A 返回 7，档内不再细分。

**形态：整体一条天梯，不按年分。** 理由是电影每年上映量本身就不多 —— 22 个年份里只有 2 年上双
（2024 年 17 部、2025 年 14 部），其余 20 年都不到 10 部，按年分档会得到一串只有几部作品的单薄天梯。
**这段理由只写在「关于本站」里（`GL.movieAboutHTML` 的「为什么是一条天梯」一节），首页 lead 段落不提**——
用户 2026-12-04 明确要求过。数字由 `GL.movieYearCounts / moviePeakYear / movieYearsAtLeast` 从数据算出，不写死。

**票房不展示。** 用户明确要求「票房不要写进网站」。`movies.json` 里保留了 `box` / `boxYuan`
两个字段（`extract_movies.py` 解析好了），但 `render.js` / `movie_main.js` 一律不渲染，
排序也不用 —— 同档内按上映年份从新到旧，同年按片名。

**侧边栏**：电影页没有年份索引，改成档位索引（`#railTiers`）。两个站共用 `.rail-links` 做站间切换
（剧集 / 电影 / 关于），`index.html` 侧边栏也已加上。

**锚点只在电影页加**：`tierHTML` 的 `opts.anchor` 为真时才输出 `id="tS"`。剧集站每年都有 S 档，
全加会 id 重复。

**电影封面匹配（`tools/match_cover_movie.py` → `data/movie_covers.json`，125/127）**

判定顺序：`exact`（条目中文名与片名归一化后一致 + 剧场版 + 年份一致）> `alias`（别名命中）>
`date`（名字一致且播出日期与上映日期完全相同，不看平台）> `none`。

命中分布：exact 102、date 22、alias 1、none 2。

**关键：必须校验 `platform == 3`（剧场版）。** Bangumi 上电影和剧集经常同名 ——
《罗小黑战记》剧集（2011，platform=5）和电影（2019，platform=3）名字完全一样，
只比名字会把剧集海报配给电影。实测取值：`3` 剧场版/电影、`5` WEB 剧集、`1` TV。
那 22 部 `date` 命中是 BGM 标成 WEB/TV 的网络电影和电视特别篇（如《吞噬星空剧场版》
《完美世界剧场版》《熊出没之过年》），名字和完整日期都对得上，海报可用。

审计页 `movie_audit.html`（已打包上传），红底是无封面的，黄底是非 exact 命中的，值得抽查。

## 早期天梯（2026-12-09 新建）

**282 部，1979—2014，29 个年份组**（《阿凡提的故事》原文 1979-1988，单独一组，带 `label`）。
页面 `catalog.html`，**和剧集站同一套天梯渲染**（直接调 `yearHTML` / `ladderHTML`），
按年份分档：年度推荐、佳作、还行…未评级排在每年最后。

> 口径变更记录：最初定的是「不排天梯、按年份平铺」，理由是评级覆盖率只有 43%、排出来空档多。
> 2026-12-09 用户改回天梯——那样违背站点初心，而且早期确实有年度推荐/强推荐的作品值得分档看。
> 平铺版的渲染函数（earlyCardHTML 等）已删除，需要时从 git 历史取。

**数据链路**（和剧集站同构，只是多一个提取器）：

```
数据清洗/国产动画_2014及以前合集.xlsx
  └ tools/extract_pre2015.py → data/pre2015.json
      └ tools/match_cover_pre2015.py → data/pre2015_covers.json
          └ tools/build.py → data/pre2015.js（window.GL_EARLY）
              └ catalog.html + js/catalog_main.js
```

**⚠️ 不能用 `extract_xlsx.py` 处理这个合集。** 它按文件名里的四位年份找文件，
`国产动画_2014及以前合集.xlsx` 会被当成「2014 年」整份读进来，263 部全挤在同一年。

**系列混合的处理（用户 2026-12-09 拍板「逐部拆分补全」）**

- 原表有 19 行是系列汇总（喜羊羊系列、开心超人联盟系列…），清洗时已移入《系列汇总》sheet，
  用「来源表 + 来源行」反查作品主表，**0 条混入**。
- 这些行后面的「32+」「7+」是**公司区块的总作品数**，不是该系列的作品数（多条系列行共用同一个数字）。
  所以系列规模只能外部枚举，不能相加。
- 用 Bangumi 的 `relations.seriesMainSubjectIds` 枚举系列成员，按平台排除剧场版、按名称去重，
  与作品主表比对后：22 部已有、21 部真缺、2 部年份冲突。
- **21 部已拆分补入**，写在 `extract_pre2015.py` 的 `SPLIT_ADD` 里，每条带 Bangumi 条目 ID；
  公司和技术形态取自所属系列行，导演/题材留空，评级记未评级。
- **19 条系列行本身不进目录**（一个系列是若干部作品的汇总，不能伪装成单部）。
  清单见仓库根目录 `pre2015_series.csv`。
- **2 部年份冲突未擅自改**：猪猪侠之幸福救援队（原表 2012 / BGM 2013）、
  马丁的早晨（原表 2003 / BGM 2004）。等用户定，见「待办」。

**封面匹配（`tools/match_cover_pre2015.py`）**

早期作品名短、歧义大（《西游记》《三国演义》在 Bangumi 上有多个版本），所以在原规则上加两道闸：

1. **年份闸**：条目播出年份与作品年份相差超过 1 年不认（源表本身允许 1 年出入）
2. **平台闸**：命中后回查条目详情，`platform == 3`（剧场版）一律不认

宁可空着，绝不配错。年份对不上但名字一样的候选会写进
`_work/pre2015_year_mismatch.json`，供人工判断。

**匹配分四档，顺序不能乱**（`match_one`）：

1. `exact` —— 核心名一致 + 季数标记一致，年份差 ≤ 1
2. `base` —— 核心名一致，条目**不带季数标记**、目标带；年份相同（条目无日期时放行）
3. `contains` —— 核心名前后缀包含，季数不冲突，年份差 ≤ 1
4. `none`

**核心名 `core()` 要抹平四类写法差异**（早期原表和 Bangumi 各写各的）：

| 差异 | 原表 | Bangumi |
|---|---|---|
| 罗马数字 | 战斗王之飓风战魂2 | 战斗王之飓风战魂**Ⅱ** |
| 「系列」后缀 | 饼干警长系列 | 饼干警长 |
| 第N季/部 与尾数字 | 果宝特攻2 | 果宝特攻**第二部** |
| 「之」的有无 | 老夫子魔界梦战记 | 老夫子**之**魔界梦战记 |

另外维护一个「之字取尾」形态（`喜羊羊与灰太狼之羊羊运动会` → `羊羊运动会`），
因为有些系列在 Bangumi 上只存短名。两种形态都参与比对。

`base` 和 `contains` 必须收紧，否则「超神学院 第二季」会被配成第一季：
`base` 要求条目零季数标记，`contains` 要求季数标记相同（只允许「目标漏标、条目标了」这一种例外，
对应 `猪猪侠之武侠2008 ↔ 猪猪侠第二部：武侠2008`）。第一版把 `base` 的守卫写反，
导致茶啊二中、画江湖等 12 部全部漏配，2026-12-09 已修。

**已知的重复海报**：《小虎还乡》p1—p4 共用同一个系列海报（Bangumi 只有一个总条目、且没有日期），
4 部落在不同年份里，不会在同一屏重复出现。和《民调局异闻录 第二季》用第一季海报是同一种处理。

**剩余 32 部无封面**：多数是 1990 年代及更早的冷门作品，Bangumi 上没有条目；
另有 2 部是年份冲突未采用（中华美德、君临臣下）。页面用档位色首字占位。

**被排除的一行**：`W2014-024 熊出没之春夏秋冬`。原表把这四部（春日对对碰 / 冬日乐翻天 /
夏日连连看 / 秋日团团转）合并成一行，用户 2026-12-09 确认是合并错误。四部在天梯里
已是独立四条（2015×2、2016×2），所以这里直接跳过，不再拆一次造成跨页重复。
代价是那一行原有的 A 评级没有对应的单部作品，评级随汇总行一起消失。

**页面结构**

- 分档渲染**复用剧集站的** `yearHTML / ladderHTML / tierHTML / cardHTML`，不另写一套
- `js/render.js` 里早期模块只剩三个：`earlyDrawerHTML`（抽屉要显示原始年份 1979—1988）、
  `earlyDistHTML`（首屏分布卡，29 个年份排不下逐年分布）、`earlyAboutHTML`（关于文案）
- `js/catalog_main.js` 是入口，和 `main.js` 同构，差别是抽屉/关于走早期版本、
  首屏第三个统计是「已评级」而不是「年份数」
- 侧边栏 29 个年份，跨年那组显示 `1979—1988`；`#h1Span` 用起始年拼，**不能用 label**
  （否则会拼出「1979—1988—2014」）
- 侧栏年份多到要滚动时，用 `mask-image` 做底部渐隐，避免最后一条被硬切一半看着像坏了

## 中英切换（2026-12-09 新增）

顶栏明暗按钮左边多了一个语言按钮，行为完全对称：点一下切语言，写 `localStorage` 的 `gl-lang`，
不刷新页面直接重渲染。地址栏 `?lang=en` 可直接分享英文版，优先级高于本地存储。

**范围（用户 2026-12-09 定）**：只翻界面，**作品标题、公司名、导演名一律保持中文**。
理由是历史作品绝大多数没有官方英文名，硬翻会得到《蓝皮鼠和大脸猫》→ "Blue-Skinned Mouse
and Big-Faced Cat" 这种结果。题材、技术形态、推荐强度、季数这些**枚举值**要翻，
因为它们是有限集合，翻得准。

**用词（用户 2026-12-09 明确要求）**：英文一律用 **donghua**，**不要写 “Chinese animation”**
或 “Chinese animated series”。这是圈内标准叫法，和 anime 之于日本动画同理。
品牌名用 `Donghua Ladder` / `Donghua Film Ladder` / `Early Donghua Ladder`，
正文里小写 `donghua`（All 775 donghua series）。页签标题也跟着语言切，靠 `<html data-page>`。

**分层**

```
js/i18n.js     字典 + 取词 + 语言状态（只提供文字，不碰 DOM）
js/domain.js   档位只剩 code / varName —— 名称与描述搬到了 i18n
js/render.js   所有文案走 GL.t() / GL.tierName() / GL.techName() …
*.html         静态文本打 data-i18n / data-i18n-ph / data-i18n-aria
```

**加一条新文案的做法**

- 动态内容（render 里生成）：在 `i18n.js` 的 `zh` 和 `en` 各加一个键，代码里写 `GL.t("键")`
- 静态文本（HTML 里写死的）：元素加 `data-i18n="键"`，`GL.applyI18n()` 会替换 textContent；
  占位符用 `data-i18n-ph`，无障碍标签用 `data-i18n-aria`
- 带数字的句子：字典里写 `{n}` 占位，`GL.t("键", { n: 775 })`

**几个必须知道的坑**

1. **`js/i18n.js` 必须最先加载**，排在 `domain.js` 之前——`render.js` 一调用就要取词。
2. **`GL.subLine(w, techText)` 的第二个参数**是调用方传进来的译好的形态名。
   领域层不能自己调 `GL.techName`，否则同一条数据在不同语言下会算出不同结果，
   破坏「纯函数」约定（副标题是展示文本，不是业务判定）。
3. **首屏要先定语言再渲染**：`<head>` 里那段内联脚本同时处理主题和语言，
   否则英文用户会看到一瞬间的中文，搜索框也会先窄后宽。
4. **`.pb-brand` 里的品牌文字包了一层 `<span data-i18n>`**，所以窄屏隐藏品牌的规则
   从 `.pb-brand span{display:none}` 改成了按 id 只隐藏年份。改回 span 会把品牌名一起藏掉。
5. **英文比中文长**：搜索框在 `html[data-lang="en"]` 下放宽到 248px（窄屏 150px），
   英文品牌名在 560px 以下直接隐藏，让位给搜索框。加新语言时这些都要重新量。

**没做的**：英文版不是独立页面，没有 hreflang，搜索引擎只会索引中文版。
要做 SEO 得给每种语言出静态页面，那是另一件事。

## 搜索收录（2026-12-09 做了一半）

站点原来的问题是双重的：**内容全靠 JS 注入**（HTML 只有 5 KB 壳子，百度不执行 JS，看到白页），
**每部作品没有独立网址**（1184 个长尾搜索需求全部接不住）。这次只做了前一半。

**已经做了**

| 项 | 位置 | 说明 |
|---|---|---|
| 预渲染 | `tools/prerender.py` | 无头 Chrome 跑完 JS，把最终 DOM 写回静态文件。首页 5 KB → 315 KB，775 张卡片都在 HTML 里。CI 里在打包后、上传前执行；找不到 Chrome 就跳过并提示，不阻断部署 |
| sitemap | `tools/deploy.py` 生成 | 3 个 URL，`lastmod` 取最后提交日期 |
| robots.txt | 仓库根目录 | 显式放行 Baiduspider / PetalBot，保留对 AI 训练爬虫的屏蔽 |
| canonical / OG / 结构化数据 | 三个 HTML | 含 1200×630 分享图 `assets/og/cover.png` |

**⚠️ robots.txt 必须是纯 ASCII**

服务器以 `Content-Type: text/plain` 返回，**不带字符集声明**。文件里只要有中文注释，
中文 Windows 浏览器会按 GBK 解码，直接显示成「鍥戒骇鍔ㄧ敾澶╂」这种乱码；
百度这类爬虫对非 ASCII 的处理也不可靠。所以这份文件**只写英文注释**，
中文说明放在本文档里。（XML 的 sitemap 不受影响，它自带 `encoding="UTF-8"`。）

**关于 Cloudflare 托管 robots.txt**

Cloudflare 的「Managed robots.txt」会在站点文件**前面追加**它自己的规则，
其中把 Baiduspider 和 PetalBot 整段 `Disallow: /` 了 —— 这两个是搜索引擎，不是 AI 爬虫。
部署中文版时线上确实是两份规则并存（4 KB，`Baiduspider` 出现两次，一 Allow 一 Disallow）。

改成纯 ASCII 后重新部署，线上变成只剩我们那份 80 行（`Baiduspider` 一次、`Sitemap:` 一次）。
**没有动 Cloudflare 后台**，托管段自己消失了，原因不确定（可能是站点已有 robots.txt 时不再注入，
也可能是缓存刷新）。所以这条要**定期复查**：

```bash
curl -s https://donghuasite.top/robots.txt | grep -c Baiduspider   # 应为 1，出现 2 就是又追加了
```

如果哪天又变回 2，只能去后台关掉开关（代码绕不过去）：
Cloudflare 控制台 → 选中 donghuasite.top → **Security → Bots**（或 **AI Crawl Control**）
→ 关闭 **Managed robots.txt**。关掉后想继续屏蔽 AI 训练爬虫，用仓库里这份文件即可，不要再开托管版。

**怎么验证**

```bash
curl -s https://donghuasite.top/robots.txt | grep -c "Baiduspider"   # 应为 1
curl -s https://donghuasite.top/sitemap.xml                          # 应为 3 个 <url>
curl -s https://donghuasite.top/ | grep -c 'class="card"'            # 应为 775
```

**还没做（真正的长尾流量在这里）**

每部作品的独立页 `/w/W2015-001`。现在 1184 部作品共用三个列表页，
搜「镇魂街 第四季 怎么样」永远落不到站内。做法：构建时为每部作品生成静态页，
带 title/description/封面/档位/同系列推荐/JSON-LD，sitemap 扩到 1184 个 URL。
预估工作量半天到一天，是下一步最值得做的事。

**提交入口**（需要账号，代码做不了）

- Google Search Console：添加资源 → 验证（DNS TXT）→ 提交 sitemap
- Bing Webmaster Tools：同上
- 百度搜索资源平台：站点验证（文件或 CNAME）→ 提交 sitemap

## 关键决策（别推翻，有原因）

**1. 评级强度是跨档位的连续刻度，不是档位内细分**

```
S 强推荐 > S 中推荐 > S 普通推荐 > S 弱推荐 > S未标强度 > A 弱推荐 > A > B > C > D > F > N
```

在 `js/domain.js` 的 `GL.levelOf()` 里，返回 1-12。用户明确说过：「佳作 弱推荐」位于「年度推荐 弱推荐」和普通「佳作」之间。

**2. 卡片尺寸只按六档分，档内不细分**

用户明确要求过：「同一个大的档次没有必要再细分」。我一度做成按 12 级分尺寸，被否了。尺寸规则在 `css/style.css` 的 `.tier[data-code="X"] .grid`。

**3. 年份从新到旧排**

数据按时间正序存（便于 diff），展示时在 `js/main.js` 的 `boot()` 里倒序。接入更早年份不用改代码。

**4. 数据是 `.js` 不是 `.json`**

浏览器在 `file://` 下禁止 fetch 本地文件，双击打开会白屏。所以构建时把 JSON 转成 `window.GL_DATA = {...}`，用 `<script src>` 加载。

**5. 侧边栏是年份索引**

12 个年份竖排，滚到哪年高亮哪年。桌面上顶部那排年份导航是隐藏的（12 个排不下），移动端才显示。用户说侧边栏以后还要放「关于本站」。

**6. 封面匹配宁可空着，绝不配错**

用户最早反馈的问题就是「镇魂街 第四季配了第一季海报」。判定顺序：exact（名称完全一致）> season（季数标记 + 主体名同时一致）> year（年份推断）> old（仅无季数标题回退旧库）> none。

**7. 首屏大字不喊口号（2026-12-04 用户定稿）**

原来是「12年作品，逐年排位」和「127 部电影，一条天梯」，用户觉得"有点豪"。定稿：

- 剧集 `<h1>` = `2015—2026 年度天梯`
- 电影 `<h1>` = `1961—2026 电影天梯`

年份走 `<span id="h1Span">`，运行时从数据填（`main.js` / `movie_main.js` 各一行），后半段用 `<em>` 强调色。
理由：「排位」暗示网站给作品排了名，但评级是原表的判断，网站只做分层展示 —— 和免责声明矛盾。

小字（`.lead`）也一起收拾了，**不再重复年份跨度，也不再出现「天梯」这类说法**：

- 剧集：`共 N 部国产动画，按原表的六档评级分层，从年度推荐一路往下到史。同一年内的作品排在一起，方便横向看每一年的整体水准。`
- 电影：`共 N 部国产动画电影，按原表的评级分层，从年度推荐一路往下到史。未评级的排在最后，不做推断。`

`#leadSpan` 已删（HTML 和两个 main.js 里的赋值都清了）；年份只在顶栏 `#pbYears` / `#pbSpan` 和大字里出现。

## 踩过的坑（重要，别重犯）

**〇、电影表的评级体系和剧集表不是一套。** 剧集是 `S/A/B/C/D/F` 六档 + 强度；电影是中文七档且**无强度**。
「较差」「不推荐」分别落 D、F 是用户 2026-12-04 拍板的，别自己改。

**〇二、电影表票房字段格式不统一。** 四种写法混在一起：`51.7亿` / `8403.4万` / `约3500万` /
`网络大电影（无票房）` / `非院线、非网大（无票房）`。`extract_movies.py` 用正则 `^约?\s*(\d+(?:\.\d+)?)\s*(亿|万)$`
解析，解析不出的记 `boxYuan: null`（共 26 部）。**但页面一律不展示票房**（用户要求）。

**〇三、电影表导演列有 11 处前导不间断空格 `\xa0`。** `clean()` 里要 `.replace("\xa0", " ")`。

**〇四、电影封面匹配漏了两个字符（2026-12-04 实测）。**
`match_cover_movie.py` 的 `norm()` 除了剧集版那套之外还要处理：
1. **Unicode 罗马数字**：BGM 上《魁拔III：战神崛起》写的是「魁拔**Ⅲ** 战神崛起」（U+2162），直接比不等于 `iii`。
2. **间隔号的多种写法**：我们写「熊出没·重启未来」（U+00B7），BGM 写「熊出没**•**重启未来」（U+2022）。
漏了这两个字符时这两部都报「搜索不到同名条目」，加上之后才配对。**凡做名称归一化，罗马数字和间隔号都要单独处理。**

**一、名称归一化会把括号内容整个去掉。** `norm()` 去掉 `（）` 之后，「兵主奇魂 第一季（上）」和「（下）」变得一模一样。必须用 `part_of()` 单独抽括号里的上/中/下再比一次。之前《剑网3》上卷/下卷、《兵主奇魂》上下部都是栽在这。

**二、只校验季数不校验主体名，会配出完全无关的作品。** 一度出现「百妖谱 第四季 → 凡人修仙传 第四季」「吞噬星空 第五季 → 快乐星猫第五季」，44 条错 32 条。必须同时满足季数一致 **且** 作品名主体一致。

**三、别名替换只用在搜索词上，没用在判定上。** 搜到了正确条目却认不出来，因为目标名和候选名字符串不相等。`match_one()` 里要用 `alt_titles()` 生成等价写法一起比对。

**四、别名拼接不能带季数数字。** 「羊守8之心世界奇遇」要拼成「喜羊羊与灰太狼**之**心世界奇遇」，多一个 8 就搜不到。

**五、表格 MCP 工具读不了这批 xlsx。** `mcp__sheetagent__resolve_local_excel` 的路径校验有 bug，`D:\`、`D:/`、`/d/`、`/D:/` 四种写法都被拼成 `d:\D:\...`。所以 `tools/extract_xlsx.py` 用 Python 标准库（zipfile + ElementTree）直接解析 xlsx 内部 XML，不依赖任何 MCP。**这条路已验证可用，别改回去。**

**六、headless Chrome 的 `--window-size=390` 实际视口是 512。** 截图看着像溢出，其实不是。要验证手机端，用外层 HTML 套一个 390px 宽的 iframe 再截图。

**七、深色主题截图不能用 `sed s/data-theme="light"/.../g`。** 会把 CSS 里 `html[data-theme="light"]` 的浅色覆盖规则一起改掉。要用 Python 精确替换 `<html ...>` 那一处和 JS 里的默认值。

## 待办

**1. 「关于本站」模块**

剧集站和电影站都已有「关于」入口（`#aboutBtn`）。**2026-12-04 用户给了定稿文案，已按文案改完**：
剧集六节（数据来源 / 范围 / 六档评级 / 封面 / 季数怎么对 / 免责声明）、
电影七节（数据来源 / 为什么是一条天梯 / 评级口径 / 评级覆盖率 / 排序 / 封面 / 免责声明）。
数字仍从数据算，不写死。

按用户文案**删掉**的两段，如果以后想加回来要重新写：
- 剧集原来的「已知的坑」（羊守 / 永生 / 斗罗年番这类分篇作品在公开库里只有系列总条目）和「一句话」
- 电影「评级口径」里的中文七档 → S/A/B/C/D/F 映射表，以及封面段里「强制校验 platform=3 排除同名剧集」的说明

用户说这份文案是「暂时先改成这样」，后续可能还要调。

**用户填表时陆续交代、但定稿文案里没有的内容**（他说要写进「关于本站」的，现在没写）：

- 《民调局异闻录 第二季》BGM 未收录，用第一季海报
- 《银之守墓人 第二季》《深海特攻队之超能晶石》BGM 未收录该季
- 《吞噬星空》第五/六/七季 BGM 合并为「宇宙篇」一条
- 《斗罗大陆 绝世唐门》年番 2/3 BGM 合并为一条，且只收录 100 集
- 《中国古诗词动漫》BGM 上是「饮湖上初晴后雨」，系列别名「中国唱诗班」，BGM 把每集拆开了
- 《光阴之外》2025 年 12 月开播，归入 2026
- 《萌妻食神》2018-12-29 开播，归入 2019
- 《风灵玉秀》2021 年才开始周更
- 《风气洛阳之神机少年》原表打错，应为《风起洛阳之双子追凶》
- S 档 11 部原表未标强度的位置说明
- 评级覆盖率逐年变化（1979—1999 仅 12%，2020—2026 83%）

- 《民调局异闻录 第二季》BGM 未收录，用第一季海报
- 《银之守墓人 第二季》《深海特攻队之超能晶石》BGM 未收录该季
- 《吞噬星空》第五/六/七季 BGM 合并为「宇宙篇」一条
- 《斗罗大陆 绝世唐门》年番 2/3 BGM 合并为一条，且只收录 100 集
- 《中国古诗词动漫》BGM 上是「饮湖上初晴后雨」，系列别名「中国唱诗班」，BGM 把每集拆开了
- 《光阴之外》2025 年 12 月开播，归入 2026
- 《萌妻食神》2018-12-29 开播，归入 2019
- 《风灵玉秀》2021 年才开始周更
- 《风气洛阳之神机少年》原表打错，应为《风起洛阳之双子追凶》
- S 档 11 部原表未标强度的位置说明
- 评级覆盖率逐年变化（1979—1999 仅 12%，2020—2026 83%）
- 电影已排除，另有电影模块待做（**已做，见上面「电影模块」**）

**2. 早期作品天梯（2014 及以前）—— 已完成，见下面「早期天梯」**

口径变更：最初定的是「2014 及以前做目录、不排天梯」，2026-12-09 用户改回天梯——
理由是那样违背了站点的初心，而且早期里确实有年度推荐/强推荐的作品，值得分档看。
2026-12-09 已建成 `catalog.html`，284 部（原表 263 + 系列拆分 21），详见下文。

**3. 可扩展性增强（不急）**

- `tools/diff.py`：对比新旧 works.json，列出新增/删除/评级变化/改名
- 作品 ID 格式与连续性校验（现在是人工编号；电影 ID 是 `M0001` 格式，由 `extract_movies.py` 生成）
- `match_cover.py --redo <作品ID>`：按单部重配（电影版 `match_cover_movie.py` 已经有 `--redo`）

**4. 电影封面缺口（2 部）**

《恶兽》《万世龙魂》在 BGM 上没有对应条目，页面用档位色首字占位。
要么人工找图填进 `data/movie_covers.json`，要么就留着占位 —— 不影响其他 125 部。

## 已知的坑（数据层面）

- `audit.html` 里有 15 部标了「待确认」，多是播出年份与作品年份差超过一年，用户还没逐条看
- 10 条数据问题待用户确认（7 条公司是「其他（未归属）」、《城隍录》同名合并等）
- 早期年份（2002 及以前）几乎全无评级，不能排天梯
- 电影 82/127 未评级（65%），页面原样保留在最下方，不做推断
- 电影表 26 部没有票房数值（网大 / 非院线），本来也不展示

## 上次对话卡住的地方

**部署方式搞错了（2026-12-04）**：`wrangler login` 成功了，但 `wrangler pages deploy dist --project-name=guoman-ladder`
报「项目不存在，是否新建」。查下来是三层错位：
1. `guoman-ladder` 这个 Pages 项目不存在（旧文档写错了）；
2. 主域名 `donghuasite.top` 根本不归 Pages 管，是 Worker `broken-tree-ebd4` 在服务；
3. 账号里唯一的 Pages 项目 `donghuasite-top` 是**另一个站**（国产动画资料库，GitHub `Blueleaf-L/donghuasite.top`）。

所以正确做法不是修项目名，而是先弄清那个 Worker 怎么更新。详见上面「部署的真实情况」。

**更早一轮**：检查部署结果时陷入了输出循环（反复输出同一个词、没有发出工具调用），连续两次被用户中断。
**与项目代码无关，是模型输出的偶发问题。**

已确认的事实：`https://donghuasite.top` 返回 200，`css/style.css`、`js/*.js`、`data/works.js` 全部 200。
`audit.html` / `candidates.html` 的 307 已查明是 `.html` 后缀规范化（`→ /audit`），不是故障。

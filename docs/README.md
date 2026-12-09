# 国产动画天梯 · 年度版

> ⚠️ **本文是最初的设计说明，部分数字已过期**（当时只有 2024—2026 三年 239 部）。
> 现在的规模和文件清单以根目录 `README.md` 和 `docs/HANDOFF.md` 为准：
> 剧集 775 部（2015—2026）+ 电影 127 部 + 早期天梯 282 部（1979—2014），共三个页面。

三层架构的设计理由在本文里，那部分没有变。
双击 `index.html` 即可查看，不需要服务器、不需要构建。

## 目录结构

每一层只做一件事，改一层不会波及另外两层。

```
guoman-ladder/
├── index.html          骨架：只有结构 + 四个 <script> 引用（5 KB）
├── css/
│   └── style.css       表现层：全部样式，只认类名，不认数据结构
├── js/
│   ├── domain.js       领域层：分档、排序、统计、搜索文本 —— 纯函数，不碰 DOM
│   ├── render.js       渲染层：数据 → HTML 字符串 —— 纯函数，不碰 DOM
│   └── main.js         入口层：装配 DOM、持有状态、绑定事件
├── data/
│   ├── works.json      作品数据（契约格式，唯一的业务数据源）
│   ├── covers.json     封面映射：作品 ID → 封面地址与匹配方式
│   └── works.js        构建产物，供页面加载（见下方「为什么是 .js」）
├── tools/
│   ├── extract_xlsx.py 从 xlsx 生成 data/works.json
│   ├── match_cover.py  匹配封面，生成 data/covers.json
│   └── build.py        合并 + 校验契约，生成 data/works.js
├── docs/
│   ├── README.md       本文件
│   └── DATA_CONTRACT.md  数据字段定义与约束
├── audit.html          封面匹配审计页（每部匹配到了哪个条目）
└── candidates.html     无封面作品的候选对照页（供人工确认）
```

## 三层为什么要分开

`domain.js` 是**业务规则**。「作品属于哪一档」「同一档里谁排前面」这类判断只在这里做，
换一套评级体系只改这一个文件。

`render.js` 是**长相**。它只负责把数据变成 HTML 字符串，不做任何业务判断。
改版式只改这里，逻辑不会跟着变。

`main.js` 是**胶水**。它持有页面状态（当前搜索词、展平后的作品列表），把事件接到
domain 和 render 上。这层应该最薄。

关键约束：`domain` 和 `render` 里**不允许出现 `document`、`window`、DOM 查询**。
一旦它们依赖 DOM，就没法单独测试，也没法让不同的人（或模型）并行改。

## 数据链路

```
数据清洗/*.xlsx
      │  tools/extract_xlsx.py      解析 xlsx，规范化字段
      ▼
data/works.json ─────────────────┐
      │                          │
      │  tools/match_cover.py    │  调公开接口匹配封面
      ▼                          │
data/covers.json ────────────────┤
      │                          │
      │  tools/build.py          ▼  合并 + 校验契约
      └────────────────────► data/works.js ──► 页面加载
```

### 常用操作

| 想做的事 | 命令 |
|---|---|
| 改了 xlsx，重新生成数据 | `python tools/extract_xlsx.py` |
| 补封面（只处理还没封面的） | `python tools/match_cover.py` |
| 封面全部重算 | `python tools/match_cover.py --force` |
| 数据或封面变了，重新打包 | `python tools/build.py` |

`build.py` 会校验契约，字段缺失、ID 重复、档位非法、封面非 https 都会直接报错退出，
不会生成坏数据。

### 为什么数据是 `works.js` 不是 `works.json`

浏览器在 `file://` 协议下禁止 `fetch` 本地文件。如果页面直接读 JSON，双击
`index.html` 会失败。所以 `build.py` 把 JSON 转成一行 `window.GL_DATA = {...}`，
用 `<script src>` 加载就没有这个限制。

`works.json` 才是数据源，`works.js` 是产物，不要手改它。

## 脚本加载顺序

```html
<script src="js/domain.js"></script>   <!-- 规则 -->
<script src="js/render.js"></script>   <!-- 模板 -->
<script src="data/works.js"></script>  <!-- 数据 -->
<script src="js/main.js"></script>     <!-- 装配 -->
```

顺序不能乱：`main.js` 启动时会读 `window.GL_DATA`，也会调用 `GL.ladderHTML` 等函数，
前三个必须先就位。

## 改某层时的影响范围

| 改这里 | 需要同步检查 |
|---|---|
| `style.css` | 不用看别的，只要类名没改 |
| `render.js` | 类名变了要同步 `style.css` |
| `domain.js` | `render.js` 里若硬编码了档位顺序要跟着改 |
| `main.js` | 一般不影响其他层 |
| `works.json` 字段 | 必改 `DATA_CONTRACT.md`，并检查 `render.js` 用到该字段的地方 |

## 已知边界

- 封面只存链接，不转存图片，断网时退回占位块。
- 51 部作品没有封面，原因和候选见 `candidates.html`。
- 评级来自原表，是主观判断，不代表客观质量。
- 数据目录里还有 2016—2023 的小样，`extract_xlsx.py 2016 2026` 可以一并生成，
  但那批作品还没有封面记录，需要先跑 `match_cover.py`。

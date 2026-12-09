# 国产动画天梯

国产动画剧集与电影的评级天梯。剧集 775 部（2015—2026，按年分档），电影 127 部（1961—2026，整体一条），
早期天梯 282 部（1979—2014，按年分档，与剧集同构）。
界面支持中英切换（只翻界面，作品标题与公司名保持中文；地址栏加 `?lang=en` 可直接进英文版）。
页面在打包时会预渲染成静态 HTML，不执行 JS 的爬虫也能读到全部作品；收录细节见 `docs/HANDOFF.md`。
评级沿用原表判断，网站只做分层展示，不给作品排名。

线上：<https://donghuasite.top> · 电影 <https://donghuasite.top/movies> · 早期 <https://donghuasite.top/catalog>

![站点截图](assets/readme/screenshot.png)

## 本地查看

双击 `index.html` 或 `movies.html` 即可，不需要服务器。
数据是构建时转好的 `data/*.js`（`window.GL_DATA` / `window.GL_MOVIES`），
用 `<script src>` 加载 —— 浏览器在 `file://` 下禁止 fetch 本地文件，直接读 JSON 会白屏。

## 目录结构

三层分离，**`js/domain.js` 与 `js/render.js` 里不允许出现 `document` 或任何 DOM 查询** —— 这是分层的地基。

```
index.html / movies.html / catalog.html   骨架，只有几个 <script> 引用
css/style.css              表现层：只认类名，不认数据结构
js/domain.js               领域层：分档、排序、统计、搜索文本 —— 纯函数
js/render.js               渲染层：数据 → HTML 字符串 —— 纯函数
js/main.js                 剧集站入口：装配 DOM、持有状态、绑定事件
js/movie_main.js           电影站入口
js/catalog_main.js         早期天梯入口
data/*.json                数据源（纯数据，不含封面与排序）
data/*.js                  构建产物，不要手改
tools/                     数据提取、封面匹配、构建、打包脚本
docs/                      数据契约与交接文档
```

## 改数据

```bash
python tools/extract_xlsx.py        # 从 xlsx 生成 data/works.json（默认 2015—2026）
python tools/extract_movies.py      # 从电影表生成 data/movies.json
python tools/extract_pre2015.py     # 从 2014 及以前合集生成 data/pre2015.json
python tools/match_cover.py         # 补剧集封面（只处理没封面的，可断点续跑）
python tools/match_cover_movie.py   # 补电影封面
python tools/match_cover_pre2015.py # 补早期作品封面
python tools/build.py               # 合并 + 校验数据契约 → data/*.js
```

xlsx 源文件**不在仓库里**（体积大且含本地路径），所以 `extract_*.py` 和 `match_cover*.py` 只能在本地跑；
`build.py` 和 `deploy.py` 只读 `data/*.json`，CI 里可以跑。

`build.py` 会校验数据契约：字段缺失、ID 重复、档位非法、封面不是 https 都会直接报错退出。

## 部署

推到 `main` 分支即上线，由 GitHub Actions 完成（`.github/workflows/deploy.yml`）：
CI 里依次跑 `tools/build.py` → `tools/deploy.py` 生成 `dist/` → `wrangler deploy`。

仓库需要配置 secret `CLOUDFLARE_API_TOKEN`（Cloudflare 控制台 → My Profile → API Tokens，
用 "Edit Cloudflare Workers" 模板）。`dist/` 不入库。

本地手动发也可以：

```bash
python tools/deploy.py
npx wrangler deploy
```

站点托管在 Cloudflare Worker（Workers Static Assets），配置见 `wrangler.toml`。
**不要用 `wrangler pages deploy`** —— 主域名绑在 Worker 上，不归 Pages 管。

## 数据来源与声明

- 剧集数据整理自《国产动画（更新至 2026 年）》，电影数据整理自《国产动画电影表（字段补全）》，
  早期天梯整理自同一份原表 2014 及以前的清洗合集。
- 早期天梯里有 21 部是「系列汇总行」按 Bangumi 条目逐部拆出来的（原表只写了「喜羊羊系列 32+」这种汇总），
  每条都在备注里标了 Bangumi 条目 ID，可回查。
- 评级是原表的主观判断，不代表客观质量。
- 封面来自 Animeko 公开接口（数据源为 Bangumi），**只保存图片链接、不转存原图**，页面按需加载。
  没有封面的作品用档位色首字占位。
- 电影表与剧集表的评级口径不同：电影表是中文七档且没有「评级强度」字段，映射关系见 `docs/HANDOFF.md`。

## 许可证

代码以 MIT 许可证发布，见 [LICENSE](LICENSE)。

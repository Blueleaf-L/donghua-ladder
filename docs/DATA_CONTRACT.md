# 数据契约

`works.json` 和 `covers.json` 的字段定义。这份文档是各层之间的约定：
**改字段必须同步改这里，并在 `tools/build.py` 的校验里体现出来。**

## data/works.json

```json
{
  "meta": { "schema": 1, "source": "...", "note": "..." },
  "years": [
    { "year": 2024, "works": [ { ...作品... } ] }
  ]
}
```

### 作品字段

| 字段 | 类型 | 必填 | 含义 | 约束 |
|---|---|---|---|---|
| `id` | string | 是 | 作品唯一标识 | 全局唯一，格式 `W{年份}-{三位序号}`，如 `W2025-001` |
| `title` | string | 是 | 作品名，含季数后缀 | 不能为空 |
| `series` | string | 是 | 系列名 | 与 `title` 相同时存空字符串，页面不重复显示 |
| `season` | string | 是 | 季/篇章信息 | 无则存 `"—"` |
| `tech` | string | 是 | 技术形态 | `二维动画` / `三维动画` / `三渲二` / `特殊形式` / 组合 |
| `genre` | string | 是 | 题材来源 | `小说改编` / `原创` / `漫画改编` / `游戏改编` / `未标注` |
| `director` | string | 是 | 导演 | 缺失时存 `"—"` |
| `tier` | string | 是 | 评级档位中文名 | 与 `code` 一一对应 |
| `code` | string | 是 | 评级代号 | 只能是 `S` `A` `B` `C` `D` `F` `N`，`N` 表示未评级 |
| `strength` | string | 是 | 评级强度 | 原文保留，无则 `"—"` |
| `companies` | string[] | 是 | 关联公司 | 顺序即原表顺序，可能为空数组 |
| `note` | string | 是 | 备注 | 无则 `"—"` |

### 档位代号与档位名

| code | tier | 说明 |
|---|---|---|
| `S` | 年度推荐 | 当年必看 |
| `A` | 佳作 | 整体优秀 |
| `B` | 还行 | 中规中矩 |
| `C` | 能看 | 有亮点也有硬伤 |
| `D` | 拉了 | 明显拉胯 |
| `F` | 史 | 灾难级 |
| `N` | 未评级 | 原表空白，不推断 |

`N` 只用于「原表没给评级」，**不允许用它表示「评级很低」**。顺序由 `js/domain.js`
的 `GL.ORDER` 决定，数据里不存顺序。

## data/covers.json

```json
{
  "meta": { "schema": 1 },
  "covers": {
    "W2025-001": {
      "poster": "https://static.myani.org/subjects/253/cover/large",
      "thumb":  "https://static.myani.org/subjects/253/cover/thumb",
      "sid": 253,
      "name": "诡秘之主",
      "air": "2025-01-18",
      "src": "exact"
    }
  }
}
```

| 字段 | 含义 | 约束 |
|---|---|---|
| `poster` | 原图地址 | 必须是 `https://` 开头，否则 `build.py` 报错 |
| `thumb` | 列表用缩略图 | 可缺省，缺省时 `build.py` 用 `poster` 顶替 |
| `sid` | 数据源条目 ID | 仅供人工核对，页面不用 |
| `name` | 匹配到的条目名 | 审计用，用来发现错配 |
| `air` | 条目播出日期 | 审计用，用来发现年份错配 |
| `src` | 匹配方式 | 见下表 |

### src 取值

| 值 | 含义 | 可信度 |
|---|---|---|
| `exact` | 条目名与作品名完全一致 | 高 |
| `season` | 季数标记与作品名主体同时一致 | 高 |
| `old` | 标题无季数标记，回退旧封面库 | 中 |
| `none` | 没有匹配上 | —— |
| `rejected` | 人工确认后剔除 | —— |

## data/works.js（构建产物）

由 `tools/build.py` 生成，**不要手改**。内容是合并后的结果：

```js
window.GL_DATA = {
  "meta": { ... },
  "years": [ { "year": 2024, "works": [ ... ] } ]
};
```

每部作品在原字段基础上多三个：

| 字段 | 含义 |
|---|---|
| `poster` | 页面实际加载的封面（优先缩略图） |
| `posterLarge` | 详情抽屉用的大图 |
| `coverSource` | 来自 `covers.json` 的 `src`，缺省为 `none` |

## 校验

`tools/build.py` 每次运行都会检查，违反即报错退出、不生成文件：

- 作品缺任何必填字段
- `id` 重复
- `code` 不在枚举内
- `companies` 不是数组
- `title` 为空
- `poster` 不是 `https://` 开头

另外如果 `covers.json` 里存在 `works.json` 中没有的作品 ID，会打印提示并忽略。

## 改字段的流程

1. 改 `tools/extract_xlsx.py` 的字段映射
2. 重新生成 `data/works.json`
3. 更新本文件的字段表
4. 检查 `js/render.js` 里用到该字段的位置（`Ctrl+F` 字段名）
5. 跑 `python tools/build.py`，确认校验通过
6. 刷新页面看渲染是否正常

跳过第 4 步是常见的坑：`render.js` 里如果还引用着旧字段名，页面会静默显示
`undefined`，而 `build.py` 校验不到。

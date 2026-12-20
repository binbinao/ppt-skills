# Slide 文件格式

`deckkit` 的权威内容格式。每张 slide 是 `slides/` 下的一个 Markdown 文件，按文件名排序。

## 文件结构

```markdown
---
type: bullets
title: 每页只回答一个问题
claim: 一页一个主张，证据紧随其后
notes: 这页口播时强调 claim 与标题的区别。
---
- 第一条要点
- 第二条要点
  - 二级要点
```

Frontmatter 与正文之间用 `---` 分隔。frontmatter 必须是 YAML mapping。

## 通用字段

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `type` | 是 | slide 类型，见下表 |
| `title` | 取决于类型 | 页面上显示的标题或断言 |
| `claim` | 内容页必填 | 这一页要让听众记住或相信的断言 |
| `notes` | 默认必填 | speaker notes；`deck.yaml` 的 `require_notes: false` 可关闭 |

内容页类型包括 `bullets`、`statement`、`big_number`、`quote`、`two_column`、`table`、`image`、`chart`。`title`、`section`、`closing` 不要求 `claim`。

## Slide 类型

| 类型 | 必填字段 | 正文字段与说明 |
| --- | --- | --- |
| `title` | `title` | 可选 `subtitle`；正文忽略 |
| `section` | `title` | 可选 `subtitle`；正文忽略 |
| `bullets` | `title`、`claim` | `- ` 一级要点；`  - ` 二级要点；列表项合计默认不超过 6 条（受 `checks.max_bullets` 限制） |
| `statement` | `title`、`claim` | `title` 就是大字断言；可选正文作为补充说明 |
| `big_number` | `value`、`claim` | `label` 或 `title` 至少一个；可选正文；`value` 建议不超过 12 字符 |
| `quote` | `quote` 或 `title`、`claim` | 可选 `attribution`；正文忽略 |
| `two_column` | `title`、`claim` | 正文恰好两个 `## 分栏标题`，每个分栏用 `- ` 列表 |
| `table` | `title`、`claim` | 正文为 Markdown 表格；必须含表头分隔行；最多 7 行（含表头）；可选 `caption`、`source`；分隔行支持 `:---`、`:---:`、`---:` 列对齐 |
| `image` | `image`、`claim` | `image` 为相对工作区根的路径；可选 `title`、`caption`、`alt`；`alt` 缺省回退 `caption` |
| `chart` | `title`、`claim` | 可选 `chart: bar` 或 `chart: line`，默认 `bar`（纵向柱状图）；正文必须是数值表格；可选 `caption`、`source`、`unit`、`x_label`、`y_label`、`number_format` |
| `closing` | `title` | 可选正文；用于结束页 |

### 表格示例

```markdown
| 文件 | 作用 |
| :--- | ---: |
| BRIEF.md | 受众、目标与约束 |
| DESIGN.md | 主题与版式约定 |
```

分隔行的 `:---`、`:---:`、`---:` 分别对应左对齐、居中、右对齐；未写冒号时左对齐。

### 图表示例

图表正文的表格中，第一列是类别，其余列是数值 series：

```markdown
---
type: chart
chart: bar
unit: 个
x_label: 阶段
y_label: 问题数
caption: 问题数量随阶段下降
source: 内部示例数据
notes: 数据为示例，说明每个阶段的问题数在下降。
---
| 阶段 | 问题数 |
| --- | --- |
| 草稿 | 18 |
| 渲染检查后 | 6 |
```

图表默认保留输入数据的小数位与百分号显示，例如 `42.5` 显示为 `42.5`，`18%` 显示为 `18%`；`number_format` 可用 Excel 格式码显式覆盖。`unit` 显示在数值轴标题上：同时提供 `y_label` 时合并为 `y_label（unit）`，只提供 `unit` 时为 `单位：unit`。不把单位重复加到每个数据标签。

### 视觉元数据

`table` 与 `chart` 的 `caption` 与 `source` 渲染为视觉下方一行 muted 小字：有 `caption` 时显示 caption，有 `source` 时追加 `来源：source`，两者都为空时不占高度。`image` 的 `alt` 写入 PPTX 图片的替代文本，缺省回退 `caption`。

### 双栏示例

```markdown
## 叙事侧
- 先写 brief 与 throughline
- 用 spec 拆到每页

## 工程侧
- 主题 token 统一视觉
- 检查器拦截溢出
```

## 工作区配置

### `deck.yaml`

| 字段 | 默认值 | 说明 |
| --- | --- | --- |
| `name` | `deck` | 输出文件名，非字母数字会替换为 `-` |
| `title` | 空 | 页脚与封面使用的 deck 标题 |
| `author` | 空 | 封面署名 |
| `duration_min` | 无 | 演讲时长；没有设置 `max_slides` 时，页数上限按 `ceil(duration_min * 2)` 计算 |
| `max_slides` | 无 | 页数上限 |
| `require_notes` | `true` | 是否要求每页有 notes |
| `output_dir` | `dist` | 输出目录 |
| `min_font_pt` | `12` | `sizes.body`、`sizes.column`、`sizes.subtitle` 以及存在时的 `sizes.table` 的最小字号 |
| `checks.max_bullets` | `6` | `bullets` 与 `two_column` 每页列表项合计上限（含二级要点与两栏合计） |
| `checks.max_table_rows` | `7` | 表格最大行数（含表头） |
| `checks.max_table_cell_chars` | `40` | 单元格宽度估算上限，全角字符为 1，半角字符约 0.55 |
| `checks.max_title_lines` | `2` | 标题最大估算行数 |

`checks` 下的字段缺省使用默认值，显式写 `false` 或 `null` 关闭该项，写正整数覆盖阈值。`min_font_pt` 写在顶层或 `checks` 下均可。

### `theme.yaml`

| 区块 | 字段 | 说明 |
| --- | --- | --- |
| `slide_size` | `width`、`height` | 单位 inch，默认 13.333 × 7.5 |
| `colors` | `background`、`surface`、`text`、`muted`、`accent`、`on_accent`、`series` | `#RGB` 或 `#RRGGBB` |
| `fonts` | `heading`、`body` | 字体名，必须本机可用 |
| `sizes` | `title`、`subtitle`、`section`、`statement`、`label`、`body`、`column`、`table`、`small`、`metric` | 字号，单位 pt；`table` 可选，缺省回退 `column` |

颜色对比度要求：`text` 对 `background` ≥ 4.5:1，`muted` 对 `background` ≥ 4.5:1，`on_accent` 对 `accent` ≥ 4.5:1，`accent` 对 `background` ≥ 3:1。

## 确定性检查一览

`deckkit check` 会拦截：

- frontmatter 或正文格式错误、未知 slide 类型
- 内容页缺少 `claim`
- 需要 notes 时缺少 `notes`
- `TODO`、`TBD`、`FIXME`、`待补`、`待定`、`待确认`、`{{...}}`、`lorem ipsum` 等占位内容
- 标题估算超过 `checks.max_title_lines` 行或超过标题区高度；正文、副标题、指标、图片说明、分栏标题与视觉说明等文本区域估算超过对应区域高度
- `bullets` 与 `two_column` 的列表项合计超过 `checks.max_bullets`
- 表格超过 `checks.max_table_rows` 行（含表头）；表格估算总高度超过可用内容区给出 `table-overflow` error；单元格宽度估算超过 `checks.max_table_cell_chars` 给出 `table-cell-long` warning
- `image` 指向的文件不存在
- 页数超过 `max_slides` 或 `ceil(duration_min * 2)`
- 主题颜色非法、文本对比度不足、字体字段不是非空字符串、正文字号或 `sizes.table` 小于 `min_font_pt`

估算基于 `deckkit/layout.py` 的几何与字符宽度模型，使用与渲染器一致的区域尺寸；表格行高由检查器与渲染器共用 `estimate_table_layout`。`deckkit check` 不检查字体是否本机可用，字体可用性由 `setup-deck-skills` 与工作区初始化验证。

## 命令

```bash
deckkit init <dir>      # 复制模板工作区
deckkit check [dir]     # 确定性检查，--json 输出机器可读结果
deckkit build [dir]     # 检查通过后生成 dist/<name>.pptx
deckkit render [dir]    # 构建并生成 PDF 与 dist/png/slide-*.png
```

退出码：`check` 有 error 时为 1；`build` 与 `render` 在检查失败时为 2；缺少 LibreOffice 或 poppler 时 `render` 返回 2。

新增 slide 类型或检查规则需要修改 `deckkit/` 下的代码和测试，不能只改文档。

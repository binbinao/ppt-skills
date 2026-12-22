# Glossary

本仓库自身使用的术语。具体 deck 工作区的术语放在该工作区的 `GLOSSARY.md`。

| 术语 | 含义 |
| --- | --- |
| **deck** | 一份演示文稿，由按顺序排列的 slide 文件和可选素材组成。 |
| **brief** | `BRIEF.md` 中记录的受众、场合、目标、throughline、时长与约束。 |
| **spec** | `.scratch/<slug>/spec.md` 中记录的可构建计划，包含叙事弧线与逐页 slide plan。 |
| **slide ticket** | 可独立构建和验证的逐页任务，包含 claim、slide 类型、验收标准与 blockers。 |
| **claim** | 一页要让听众记住或相信的断言，不是话题。 |
| **seam** | 可以验证行为的公共边界：`deckkit check`、渲染 PNG 的视觉检查、`/deck-review` 双轴。 |
| **render** | 运行 `deckkit render`，生成 pptx、PDF 与每页 PNG 预览。 |
| **one-way door** | 难以低成本撤回的决策或交付，例如对外承诺或已审批内容。 |
| **two-way door** | 可以低成本修改或撤回的决策或交付。 |
| **deckkit** | 把 `slides/*.md` 检查、构建为 `.pptx` 并渲染预览的 Python 工具。 |
| **slide format** | `slides/*.md` 的 frontmatter 与 Markdown 正文契约，定义 slide 类型、字段与正文语义，由 `claim-first/SLIDE-FORMAT.md` 维护。 |
| **theme token** | `theme.yaml` 中集中定义的颜色、字体、字号与版心尺寸变量，slide 文件只引用语义而不硬编码视觉值。 |
| **视觉方向** | 一份 deck 的 deck 级视觉风格与规则，记录在 `DESIGN.md`，需要时通过 `theme.yaml` 的 theme token 表达。 |
| **逐页视觉设计** | 每一页基于视觉方向与 claim 推导出的版式、视觉层级、字号层级、强调色、视觉载体与留白决策，写入 spec 的 Slide Plan 设计列。 |
| **视觉载体** | 承载 claim 的非纯文字形式，例如图表、图片、表格、数字、图示、对比。 |
| **credit manifest (`assets/CREDITS.md`)** | 工作区图片素材的唯一登记清单，记录来源、作者、许可、访问日期、类型与哈希，用于检查与交付追溯。 |
| **asset kind** | `assets/CREDITS.md` 中的素材来源类型：`web-search` 为搜索下载的公开图片，`ai-generated` 为 AI 生成图片，`manual` 为手工提供或登记的本地素材，`reuse` 为复用工作区已有素材。 |
| **`image_full`** | 整页铺满图片的 slide 类型，支持 `fit`、`focus`、`scrim`、`caption` 与 `alt`，适合强视觉锚点。 |
| **`image_grid`** | 网格排列多张图片的 slide 类型，每格有 `src`、`caption`、`alt` 等字段，支持列数与图片区布局检查。 |
| **`image_annotate`** | 在底图上叠加编号标注与图例的 slide 类型，标注坐标为归一化百分比，检查标注数量、越界与文字溢出。 |
| **visual v1 / 视觉控制面** | `theme.yaml` 顶层 `visual` 启用的严格视觉模式；`theme.yaml` 是唯一机器控制面，slide 只引用命名角色。 |
| **`image_role`** | visual v1 图片版式引用的命名图片角色，定义 `fit`、`styles`、`frame` 与 `overlay`。 |
| **`composition_role`** | visual v1 slide 引用的命名构图角色，六轴为 `weight`、`density`、`focal_side`、`split_bias`、`surface` 与 `flow`。 |
| **`rhythm_role`** | visual v1 slide 引用的命名节奏角色，只含 `beat`（`quiet`、`steady`、`peak`）。 |
| **quiet page** | 以 `rhythm_role.beat: quiet` 或低密度版式承担明确叙事职责的页面，豁免 `underfilled-layout` 检查，不用于凑页数。 |
| **density / fill** | `density` 是构图角色对间距的缩放（`compact`、`standard`、`spacious`）；`fill` 是 `metrics`、`two_column`、`process` 估算内容占可用区域的比例，低于 `checks.min_content_fill_ratio` 报 `underfilled-layout` warning。 |
| **stateful workspace** | 保存 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、spec 与 tickets 的 deck 工作区。 |

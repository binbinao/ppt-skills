# Design

> 视觉系统约定。真正生效的 token 在 `theme.yaml`，这里记录视觉方向、理由与使用边界。

## 视觉方向

- **名称：** 清晰编辑风
- **原则：** 证据优先，一个主视觉，克制的强调色，稳定的版式节奏。

## 版式

- 16:9，左右边距由 `layout.margin_x` 控制，默认 0.7in。
- 版心间距使用 `layout.gap`，默认 0.5in；卡片间距使用 `layout.card_gap`，默认 0.35in；卡片内边距使用 `layout.card_padding`，默认 0.3in；圆角使用 `layout.card_radius`，默认 0.12in。
- 每页最多一个主视觉，标题控制在两行以内。
- 根据 claim 的证据形态选择版式：对比用双栏，步骤用流程或时间线，指标用数字或指标面板，数据关系用图表，真实素材用图片或图文。

## 视觉载体策略

- spec 的 `视觉载体` 取 `图表`、`表格`、`图片`、`数字`、`图示`、`对比`。
- 内容页必须使用非纯文字载体；仅 `title`、`section`、`closing` 可以写 `纯文字`。
- 载体必须支撑 claim 的证据形态，不为填充版式添加装饰性图片或图表。

## 构图与层级

- 先确定一个主视觉或主断言，再安排标题、支撑信息与备注。
- 字体层级用途：`sizes.title` 与 `sizes.subtitle` 用于页标题与副标题，`sizes.section` 用于章节标题，`sizes.statement` 用于单句陈述，`sizes.body` 与 `sizes.column` 用于正文与分栏，`sizes.small` 用于注释与页脚，`sizes.metric` 用于指标数字。
- 每页只保留一个强调点；强调色只用于 claim 关键词、关键数据或主视觉重点，不用来装饰整页。

## 色彩

- 背景使用 `colors.background`，正文使用 `colors.text`，强调使用 `colors.accent`，卡片与分隔线使用 `colors.border` 和 `colors.surface`。
- 所有文本与背景对比度至少 4.5:1。

## 字体

- 标题与正文统一使用 theme 中的字体。
- 正文字号不低于 `min_font_pt`。

## 留白与节奏

- 留白用于层次与呼吸，不用大片空白掩盖内容不足；内容不够时补证据、改用表格、图表、双栏、流程或指标面板，或合并页面。
- 页面节奏使用 `紧凑`、`标准`、`舒展` 三档：数据密集页可用紧凑，普通论证页用标准，关键转折页可适当舒展。

## 内容密度

- 正文页写清具体机制、指标、场景、案例或对比，不能只列短句提纲。
- `section`、`statement`、`quote`、`big_number` 等低密度页面合计不超过总页数的 10% 到 15%，不要用它们凑时长。

## 图片与图表

- 图片说明版权与来源；可选的 `alt` 用于无障碍描述。
- 表格与图表用 `caption` 说明读法，用 `source` 标注数据来源与口径。
- 图表必须标出单位与数据来源，可用 `unit`、`x_label`、`y_label` 显式声明。
- 表格字号由 `theme.yaml` 的 `sizes.table` 控制，缺省回退 `sizes.column`。

## 禁止事项

- 不在 slide 文件中硬编码颜色、字号或像素坐标。
- 不用装饰性视觉、低密度页面或大面积空白掩盖内容不足。
- 不为了版式补造证据，也不使用与 claim 无关的图片或图表。

## 检查配置

- `deck.yaml` 的 `checks` 可配置 `max_bullets`、`max_table_rows`、`max_table_cell_chars`、`max_title_lines`、`max_low_density_ratio`、`max_consecutive_text_pages`、`min_visual_page_ratio`、`min_bullet_chars`
- 字段缺省使用默认值，`false` 或 `null` 关闭该项，数字覆盖阈值；error 阻断检查，warning 不阻断
- 不同时长的 deck 可据此设置更严格的规则，例如 10 分钟档设置 `max_bullets: 5`

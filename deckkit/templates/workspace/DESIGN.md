# Design

> 视觉系统约定。真正生效的 token 在 `theme.yaml`，这里记录理由与使用边界。

## 版式

- 16:9，左右边距 0.7in
- 每页最多一个主视觉
- 标题控制在两行以内

## 内容密度

- 正文页写清具体机制、指标、场景、案例或对比，不能只列短句提纲。
- `section`、`statement`、`quote`、`big_number` 等低密度页面合计不超过总页数的 10% 到 15%，不要用它们凑时长。
- 留白用于层次与呼吸，不用大片空白掩盖内容不足；内容不够时补证据、改用表格/图表/双栏，或合并页面。

## 色彩

- 背景 `background`，正文 `text`，强调 `accent`
- 所有文本与背景对比度至少 4.5:1

## 字体

- 标题与正文统一使用 theme 中的字体
- 正文字号不低于 `min_font_pt`

## 图片与图表

- 图片说明版权与来源；可选的 `alt` 用于无障碍描述
- 表格与图表用 `caption` 说明读法，用 `source` 标注数据来源与口径
- 图表必须标出单位与数据来源，可用 `unit`、`x_label`、`y_label` 显式声明
- 表格字号由 `theme.yaml` 的 `sizes.table` 控制，缺省回退 `sizes.column`

## 检查配置

- `deck.yaml` 的 `checks` 可配置 `max_bullets`、`max_table_rows`、`max_table_cell_chars`、`max_title_lines`
- 字段缺省使用默认值，`false` 或 `null` 关闭该项，数字覆盖阈值
- 不同时长的 deck 可据此设置更严格的规则，例如 10 分钟档设置 `max_bullets: 5`

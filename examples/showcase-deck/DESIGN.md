# Design

> 视觉系统约定。真正生效的 token 在 `theme.yaml`。

## 版式

- 16:9，左右边距 0.7in，标题最多两行
- 每页只保留一个主视觉，留白优先于填满
- 封面与章节页用大字号与短行建立节奏

## 色彩

- 背景 `#FBF8F3` 暖纸色，正文 `#1C1917`
- 强调色 `#B45309` 只用于标题装饰、数字与关键视觉
- 所有文本与背景对比度至少 4.5:1

## 字体

- 标题使用 Songti SC，正文使用 Hiragino Sans GB
- 正文字号不低于 12pt，正文页面使用 18 到 20pt

## 图表

- 图表使用单一主色，突出一个结论
- 示意数据必须在标题或 notes 中标注

## 图片与视觉素材

- 单图流程用 `image`，全幅章节页用 `image_full`（`cover` + `scrim`，文字用 `on_scrim`），多图并置用 `image_grid`（6 图 3 列，单元格 `cover` 裁剪并保留比例），截图标注用 `image_annotate`（`contain` 保留完整界面）
- 每张图片都写 `alt` 与 `caption`，有来源或授权要求时写 `source`；`assets/CREDITS.md` 是来源、授权与 AI 标注的唯一事实来源
- AI 图片只作概念示意，必须在 caption 与 CREDITS 的 `limitations` 中声明非事实证据；网络实拍注明作者与许可；复用素材与手动截图记录来源与限制
- 图片分辨率至少达到显示宽度的 2 倍（按 96 DPI），不使用拉伸；`focus` 只在镜头需要时调整裁剪重心
- 本 deck 保持旧主题 token 兼容：新图片版式使用默认 `border`、`on_scrim` 与 `accent`，不修改原有色板

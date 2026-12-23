# 0004: 图片主导版式与图片检查契约

- **Date:** 2026-12-22
- **Status:** accepted

## Context

deckkit 已有 `image` 与 `image_text` 两个图片版式，但只能按 `contain` 居中放置，无法表达全幅封面、多图并列与截图标注。检查器只确认图片路径是否存在，不验证图片可读性、分辨率、替代文本、来源或版权清单。结果是图片页在视觉与可访问性上依赖人工审查，也无法阻止损坏文件进入交付物。

图片能力需要在不破坏旧 deck 的前提下扩展：旧主题没有新颜色 token、旧工作区没有 `assets/CREDITS.md`、旧 `image` 页面没有 `fit` 与 `focus`。同时渲染器与检查器必须对同一张图的显示尺寸达成一致，否则分辨率检查与溢出检查会各说各话。

## Decision

1. **主题 token。** `theme.yaml` 的 `colors` 新增 `scrim`（默认 `#111827`）与 `on_scrim`（默认 `#FFFFFF`）；旧主题缺省时由默认主题合并补齐。对比度检查新增 `on_scrim` 对 `scrim` ≥ 4.5:1。
2. **共享图片几何。** 在 `deckkit/layout.py` 提供纯函数，输入容器、像素尺寸、`fit`（`contain` 默认或 `cover`）与 `focus`（`center` 默认、`top`、`bottom`、`left`、`right`），输出图片矩形与裁剪偏移。渲染器用该结果放置和裁剪图片，检查器用同一结果显示宽度判断分辨率。
3. **扩展旧版式。** `image` 与 `image_text` 新增可选 `fit`、`focus`、`source`。缺省保持原有 `contain` 居中行为；`source` 通过共享视觉页脚显示为 `来源：source`。所有图片页写入 PPTX 图片替代文本，显式 `alt` 优先，否则回退 `caption`。
4. **新增版式。**
   - `image_full`：`claim` 与 `image` 必填，可选 `title`、`caption`、`alt`、`source`、`focus`、`align`（`left` 默认或 `center`）、`scrim`（0 至 0.85，默认 `0.65`）。图片 `cover` 铺满整页，叠加主题色遮罩，文字使用 `on_scrim`。
   - `image_grid`：`title`、`claim` 与 2 至 6 项 `images` 必填，每项必填 `path`，可选 `caption`、`alt`、`focus`；可选 `columns: 2|3`，2 至 4 张图默认 2 列、5 至 6 张默认 3 列；可选 `source`。单元格 `cover` 裁剪、加 `border` 细边，图注位于单元格下方。
   - `image_annotate`：`title`、`claim`、`image` 与 1 至 5 项 `annotations` 必填，每项必填 0 至 1 归一化坐标 `x`、`y` 与 `text`，可选 `label`（默认顺序编号）；可选 `caption`、`alt`、`source`、`fit`（默认 `contain`）、`focus`。图片在左约 62%，编号图例在右约 38%，标记使用 `accent` 与 `on_accent`。
   三种新版式均属于内容页与硬视觉载体页，进入 `SLIDE_TYPES`、`CONTENT_TYPES` 与 `HARD_VISUAL_TYPES`。
5. **素材检查。** 被引用图片必须存在且可被 Pillow 识别为 PNG 或 JPEG，否则报 `missing-image` 或 `invalid-image` error。检查器按显示宽度与 96 DPI 比较，像素宽度低于显示宽度 2 倍报 `low-resolution-image` warning。缺少显式 `alt` 报 `missing-alt` warning，缺少 `caption` 报 `missing-caption` warning。`image_grid` 估算行高或图片区不足报 `grid-overflow` error，图注溢出报 `text-overflow` error；`image_annotate` 图例超出可用高度或单条超过 2 行报 `text-overflow` error。
6. **来源清单。** 工作区存在 `assets/CREDITS.md` 时，检查器校验清单结构，并要求每张被引用图片有登记条目且 `sha256` 与文件一致；缺失清单的旧工作区对每张被引用图片报 `missing-credits` warning，而非 error。清单是来源信息的事实来源，检查器只验证完整性，不推断许可合法性。

## Consequences

- 图片页可以在保持旧格式兼容的同时表达全幅、网格与标注三种新构图。
- 渲染器与检查器共享几何与显示尺寸，分辨率与溢出规则不会与成片偏离。
- 初始化后的工作区要求登记图片 CREDITS；未登记会阻断检查，旧工作区仅产生 warning。
- 需要同步维护 `SLIDE-FORMAT.md`、工作区模板主题、运行示例与图片相关测试。
- `scrim` 默认值 0.65 来自原型实测：白色文字在浅色图片上达到 4.5:1 以上，同时保留足够背景可见度。

## Alternatives considered

- **只在渲染器内计算图片裁剪：** 实现更少，但检查器无法知道图片实际显示尺寸，分辨率与溢出规则会失效。
- **用脚本直接把 CREDITS 写死为必填：** 会破坏旧工作区，因此选择“存在即严格、缺失仅 warning”的渐进契约。
- **为标注图使用 PowerPoint 原生标注形状并保留相对坐标：** 原生形状在渲染与复用中更复杂，且图例文字溢出难以控制；采用归一化坐标叠加标记与独立图例列更可控。
- **新增主题预设而非 token：** 无法让现有主题平滑继承，也违背 ADR 0002 的 additive 演进原则。

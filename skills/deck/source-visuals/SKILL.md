---
name: source-visuals
description: 获取与检查演示所需图片、图表和截图素材：单一 owner 负责素材来源、授权、AI 标注与 assets/CREDITS.md，并检查分辨率、裁剪、alt、caption 与图表诚信。适用于制作图片页、运行 deckkit image、收集素材或交付前检查视觉资产时。
---

# 视觉素材处理

用于挑选、获取、验证或生成 deck 中的视觉素材。素材质量直接影响 claim 的可信度。本 skill 是素材来源、授权、AI 标注、`assets/CREDITS.md` 与 `assets/manifest.yaml` 的唯一工作流 owner；slide 字段语法以 `/claim-first` 的 `SLIDE-FORMAT.md` 为准，这里不重复定义。图片页的 `image_role`、`composition_role` 与 `rhythm_role` 由 `/claim-first` 选择并写入 slide，本 skill 只记录素材的 `style` 与 `focus` 并给出匹配建议。

## Manifest 与角色匹配

工作区 `theme.yaml` 含 `visual` v1 时，`assets/manifest.yaml` 以工作区相对路径为 key，记录每个被引用图片的 `style` 与 `focus`。

```yaml
assets/cover.jpg:
  style: photo
  focus: center
```

- `style` 必填，只能取 `photo`、`illustration`、`screenshot`、`diagram`、`map`、`render-3d`、`texture`。`photo` 包括摄影外观的 AI 图，AI 来源仍记在 `CREDITS.md`。
- `focus` 可选，取 `center`、`top`、`bottom`、`left`、`right`，缺省 `center`。`contain` 忽略 `focus`，`cover` 用它决定裁剪重心。
- 条目只允许 `style` 与 `focus`；未知 key 与未知字段报 error。每个被引用图片都必须有带合法 `style` 的条目，`style` 必须属于所选 `image_role.styles`。
- 导入或替换素材后立即更新 manifest 对应条目。不得修改 `theme.yaml` 的角色来迁就素材风格；应选择 `styles` 匹配的现有角色并告知 `/claim-first`，没有合适角色时退回 `/design-deck`。
- `CREDITS.md` 仍是版权、许可与 AI 来源的唯一出处；manifest 不记录授权信息。

## 角色与版式兼容

- `cover` 角色不得包含 `screenshot`、`diagram` 或 `map`。截图、流程图与地图选 `contain` 角色；`image_full` 与 `image_grid` 只能使用 `cover` + 排除这三类风格的 `image_role`。
- `image_full` 必须使用 `overlay.mode: scrim` 的角色；`image`、`image_text`、`image_grid`、`image_annotate` 必须使用 `overlay.mode: none` 的角色。
- `image_annotate` 必须使用 `contain`；`image_grid` 必须 `cover` + `border` + `none`。

## 检查清单

### 来源、授权与 CREDITS

- 所有素材都登记在 `assets/CREDITS.md`，格式为 YAML frontmatter 清单加人类可读 Markdown 表格；`deckkit` 的确定性检查只依赖 frontmatter。
- 每个条目至少写明 `asset`（必须在 `assets/` 下）、`kind`、`title`、`creator`、`license`、`accessed`（合法 `YYYY-MM-DD` 日期）。
- 按 `kind` 补齐必填字段：
  - `web-search`：必须有 `provider`、`source_url`、`license_url`。`source_url` 记录作品页或下载来源，`license_url` 记录许可链接。
  - `ai-generated`：必须有 `provider`、`model`、`prompt`、`limitations`、`license_url`；`limitations` 不能为空，至少写明 AI 生成内容不得作为事实证据以及可能含 artifacts 或错误细节。
  - `manual`：必须有 `source_url` 或 `details` 之一，并显式写出 `creator` 与 `license`，例如 `User-provided`、`All rights reserved`。
  - `reuse`：必须有 `source_url` 或 `details` 之一，并写清原资产的 `creator`、`license`、`accessed`。
- `width`、`height`、`sha256` 由 `deckkit image fetch/generate/import` 自动填写；不要手改图片检查结果或伪造哈希。
- 工作区存在 `assets/CREDITS.md` 时检查是严格的；模板工作区默认带有该文件。旧工作区没有该文件时只出现 `missing-credits` warning，不要为了让检查通过而删除 `assets/CREDITS.md` 或跳过登记。
- 不能确认授权的素材不要放进正式 deck，除非用户明确承担风险并记录在案。搜索和下载阶段拒绝 NC/ND 许可。
- slide 的 `source` 只用于页脚展示署名；授权真源始终是 `assets/CREDITS.md`。

### 素材获取与网络授权

- 先检查已有 `assets/` 与 `assets/CREDITS.md`，优先复用已有且合规的素材，避免重复获取。
- 需要新素材时，根据素材类型与用户目标选择命令：
  - 网络搜索与下载：`deckkit image search` 和 `deckkit image fetch`，只使用允许商业使用的 Wikimedia Commons 或 Openverse 结果；不要抓取搜索引擎结果或未授权图库。
  - AI 生成：`deckkit image generate`。
  - 人工截图、照片、既有素材复用或已在本地保存的 AI 输出：`deckkit image import`，并按实际 `kind` 登记。
- 联网搜索和 AI 生图属于显式请求动作，必须得到用户或 ticket 的明确授权。不得把搜索或生图放进 `check/build/render`，不得自动批量抓图。
- 凭据只从环境变量读取：`INFERENCE_API_KEY`、`OPENAI_API_KEY`、`GEMINI_API_KEY`、`GOOGLE_API_KEY`、`OPENVERSE_CLIENT_ID`、`OPENVERSE_CLIENT_SECRET`。绝不把凭据写入仓库、slide、CREDITS、日志或消息。
- provider 不可用、缺少凭据或生成失败时，如实报告阻塞；不得伪造图片、占位图或生成记录，也不得把非 AI 图片标成 AI 图片。

### 分辨率、比例与裁剪

- 计算素材在 slide 中的实际显示尺寸；图片像素宽高应至少达到显示尺寸的 2 倍（按 96 px/in 估算显示宽度）。
- 避免拉伸变形，保持原始宽高比。`fit: contain` 保持完整画面，`fit: cover` 填满容器并裁剪；用 `focus`（`center`、`top`、`bottom`、`left`、`right`）控制 cover 裁剪焦点。
- 写清素材比例并选择能承载它的版式：`image`、`image_text` 适合单图说明，`image_full` 适合全出血封面，`image_grid` 适合 2 到 6 张图的网格，`image_annotate` 适合带归一化标注点的截图。
- 截图默认使用 `contain`，避免裁掉界面边缘；标注坐标使用图片内部归一化值 0 到 1。

### AI 图片标注

- AI 图片必须记录 `provider`、`model`、`prompt`、`limitations` 与 `license_url`，`kind` 保持 `ai-generated`。
- 明确披露 AI 生成属性与限制，不得把 AI 图片当作事实证据、真实数据或一手记录。
- 遵守用户或发布场合的 AI 披露要求；图片说明中应让读者能识别其为生成图。

### 可访问性与说明

- 每张图片都写 `alt` 与 `caption`，并在 v1 下写读者可读的 `source`；`alt` 描述图像内容，`caption` 说明它支撑哪条 claim，而不只是重复画面。`image_grid` 每项写 `alt` 与 `caption`，来源按全部逐项或全部 slide 级提供；`source` 不得出现 `CREDITS.md`、`assets/`、`../`、`file://` 或绝对路径。legacy 工作区缺少 `alt` 或 `caption` 仍给出 warning，v1 缺少任一必填项报 error。
- 图表、截图中不可辨认的小字应重新制作或放大。
- 颜色不应是区分数据的唯一手段；图表使用 `theme.yaml` 中的 series palette。

### 风格一致性

- 素材风格与 `DESIGN.md` 约定一致，不要混用摄影、扁平插画和 3D 渲染而没有理由。
- 背景透明、边缘干净，不引入与 theme 冲突的主色。

### 图表诚信

- 坐标轴不被截断以夸大差异；如必须截断，明确标注。
- 标注单位、时间范围、样本量和数据来源。
- 图表中的数字与 `research` 结果或用户提供的数据一致。

## 流程

1. 读取 `DESIGN.md`、`BRIEF.md`、相关 slide ticket 与 `assets/CREDITS.md`，明确每张素材要支撑的 claim、显示尺寸与获取方式。
2. 检查已有 `assets/`，优先复用已有且合规的素材。
3. 确认新素材的获取方式已获用户或 ticket 授权；尚未授权时暂停并把获取素材标为 blocker 或前置步骤，不要自行联网或生图。
4. 需要新素材时运行对应的 `deckkit image` 命令：`search/fetch` 用于网络图片，`generate` 用于 AI 图片，`import` 用于人工截图、照片、复用素材或本地 AI 输出。命令会规范化图片并更新 `assets/CREDITS.md`。
5. 手动维护 CREDITS 时，按 `kind` 补全必填字段，并用 `width`、`height`、`sha256` 记录实际文件信息。
6. 在 `assets/manifest.yaml` 为每张被引用图片登记 `style` 与 `focus`；把图片路径、`alt`、`caption`、`source`、标注点与推荐角色交给 `/claim-first` 写入 slide。不改 `theme.yaml` 角色，不在 slide 写 `fit`、`focus`、`scrim`、`frame` 等视觉覆盖字段。
7. 运行 `deckkit check` 与 `deckkit render`，查看包含素材的页面 PNG，确认无变形、模糊、溢出、裁切焦点错误或风格冲突。

## 完成标准

- `assets/CREDITS.md` 完整且与 `assets/` 中实际文件一致；每条都有可追溯来源、授权、访问日期与 kind 必填字段。
- AI 图片已记录 provider、model、prompt、limitations，并明确不得当作事实证据。
- 分辨率与宽高比适合其在 slide 中的位置；cover 裁剪与 focus 正确。
- 每张图片都有 `alt` 与 `caption`；v1 下 `alt`、`caption`、`source` 均非空，`image_grid` 来源规则正确且 `source` 无内部路径。
- `assets/manifest.yaml` 每条被引用图片都有合法 `style` 与可选 `focus`，并与所选 `image_role.styles` 匹配；`assets/CREDITS.md` 与实际文件一致。
- `deckkit check` 通过，渲染 PNG 已目检，无明显变形、裁切、溢出或风格不一致。

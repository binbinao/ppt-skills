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
| `composition_role` | v1 必填 | 引用 `theme.yaml` 的 `visual.composition_roles`；决定图片侧、分栏偏置、密度、重量与部分 surface/flow |
| `rhythm_role` | v1 必填 | 引用 `theme.yaml` 的 `visual.rhythm_roles`；决定页面权重与节奏 beat |
| `image_role` | v1 图片页必填 | 引用 `theme.yaml` 的 `visual.image_roles`；决定图片 `fit`、`styles`、`frame` 与 `overlay` |
| `hidden` | 否 | `true` 时该页仍渲染进 pptx，但不计入页数上限，放映时跳过且无页脚页码；默认 `false` |
| `dark` | 否 | 仅 `section` 可用；`true` 时章节页使用暗色背景与 `on_section` 文本色 |

`visual` v1 工作区中所有 slide 都必须声明 `composition_role` 与 `rhythm_role`；含图片的 slide 还必须声明 `image_role`，`image_grid` 整页共用一个 `image_role`。没有隐式默认角色。缺少 `visual` 的 legacy 工作区保持旧语法，只产生一条 `legacy-visual` warning。下表中的 `ratio`、`variant`、`columns`、`direction`、`image_side`、`image_ratio`、`fit`、`focus`、`scrim`、`align` 仅用于 legacy 工作区；在 v1 工作区写这些字段（包括 `images` 条目的 `focus`）报 `forbidden-slide-field` error。

内容页类型包括 `bullets`、`statement`、`big_number`、`quote`、`two_column`、`table`、`image`、`image_text`、`image_full`、`image_grid`、`image_annotate`、`cards`、`process`、`metrics`、`chart`。`title`、`section`、`closing` 不要求 `claim`。v1 下所有内容页的 `claim` 必须可渲染上屏：`statement` 与 `quote` 以主文本承载 claim，其余类型使用独立 claim 槽位。`claim`、卡片正文与 `metrics` 说明中的换行符 `\n` 作为硬换行参与渲染与行数估算，可用于避免词内拆行与孤字尾行。

### 内联加粗

`bullets`（含 `two_column` 分栏）要点、`statement` 正文补充说明与 `table` 单元格支持 `**加粗**`，其余文本按普通字重渲染。不成对的 `**` 原样保留。加粗只改变字重，不引入颜色，颜色仍由 theme token 控制。

## Slide 类型

| 类型 | 必填字段 | 正文字段与说明 |
| --- | --- | --- |
| `title` | `title` | 可选 `subtitle`；正文忽略 |
| `section` | `title` | 可选 `subtitle`；正文忽略 |
| `bullets` | `title`、`claim` | `- ` 一级要点；`  - ` 二级要点；列表项合计默认不超过 6 条（受 `checks.max_bullets` 限制） |
| `statement` | `title`、`claim` | `title` 就是大字断言；可选正文作为补充说明 |
| `big_number` | `value`、`claim` | `label` 或 `title` 至少一个；可选正文；`value` 建议不超过 12 字符 |
| `quote` | `quote` 或 `title`、`claim` | 可选 `attribution`；正文忽略 |
| `two_column` | `title`、`claim` | 正文恰好两个 `## 分栏标题`，每个分栏用 `- ` 列表；legacy 可选 `ratio`（默认 `50:50`，范围 `30:70` 到 `70:30`）、`variant`（`plain` 或 `panel`，默认 `plain`）；v1 中比宽、surface 与密度由 `composition_role` 推导 |
| `table` | `title`、`claim` | 正文为 Markdown 表格；必须含表头分隔行；最多 7 行（含表头）；可选 `caption`、`source`；分隔行支持 `:---`、`:---:`、`---:` 列对齐；v1 按各列内容量分配列宽 |
| `image` | `image`、`claim` | `image` 为相对工作区根的路径；legacy 可选 `title`、`caption`、`alt`、`source`、`fit`（`contain` 默认或 `cover`）、`focus`（`center` 默认、`top`、`bottom`、`left`、`right`）；`alt` 缺省回退 `caption`；v1 中 `fit`/`frame`/`overlay` 来自 `image_role`，`focus` 来自 `assets/manifest.yaml`，`alt`、`caption`、`source` 必填且非空 |
| `image_text` | `title`、`claim`、`image` | legacy `image_side` 为 `left` 或 `right`，默认 `left`；`image_ratio` 默认 45，范围 35 到 55；legacy 可选 `caption`、`alt`、`source`、`fit`、`focus`；v1 中图片侧与宽度比例来自 `composition_role`，`fit` 来自 `image_role`，`focus` 来自 manifest，`alt`、`caption`、`source` 必填；正文为短要点列表，最多 4 条 |
| `image_full` | `claim`、`image` | 全出血封面图，`image` 以 `cover` 铺满整页并叠加 `scrim` 遮罩；legacy 可选 `title`、`caption`、`alt`、`source`、`focus`（默认 `center`）、`align`（`left` 默认或 `center`）、`scrim`（0 到 0.85，默认 `0.65`）；v1 中 `fit: cover`、`frame: none`、`scrim` 与安全区对齐由 `image_role` / `composition_role` 推导，`alt`、`caption`、`source` 必填；文字使用 `colors.on_scrim` |
| `image_grid` | `title`、`claim`、`images` | `images` 为 2 到 6 项列表，每项必填 `path`；legacy 可选 `caption`、`alt`、`focus`，可选 `columns: 2\|3` 与 `source`；v1 中每项 `alt`、`caption` 必填，每项可带 `source` 且必须全有或全无，全部省略时 slide 级 `source` 必填；`columns` 由 `composition_role.density` 推导，`focus` 来自 manifest；单元格使用 `cover` 裁剪与 `border` 边框 |
| `image_annotate` | `title`、`claim`、`image`、`annotations` | `annotations` 为 1 到 5 项列表，每项必填 `x`、`y`（0 到 1，相对于显示图片的位置）与 `text`，可选 `label`（默认按顺序 1、2、3...）；legacy 可选 `caption`、`alt`、`source`、`fit`（默认 `contain`）、`focus`；v1 中 `fit` 来自角色且必须为 `contain`，`focus` 来自 manifest，`alt`、`caption`、`source` 必填；图片在左约 62%，编号图例在右约 38% |
| `cards` | `title`、`claim` | legacy 可选 `columns: 2\|3\|4`，默认 3；v1 中列数必须等于 `## 卡片标题` 分节数，并由内容推导；v1 `composition_role.flow: vertical` 时渲染为等宽行式卡片（标题在左、正文在右），否则等宽竖卡；v1 可选 `caption`、`source` 渲染为视觉下方页脚；每张卡片一段短说明或最多 2 条 `- ` 要点 |
| `process` | `title`、`claim` | legacy 可选 `direction: horizontal` 或 `vertical`，默认 `horizontal`；v1 中方向来自 `composition_role.flow`；正文需要 2 到 5 个 `## 步骤标题`，每个步骤下一行短说明 |
| `metrics` | `title`、`claim` | 正文每项以 `- 数值 \| 标签 \| 可选说明` 开头，需要 2 到 4 项；说明可在后续缩进行续写，并按硬换行渲染；可选 `caption`、`source` |
| `chart` | `title`、`claim` | 可选 `chart: bar` 或 `chart: line`，默认 `bar`（纵向柱状图）；可选 `highlight` 指定高亮类别，存在时该类别用 accent 色、其余类别用 muted 色；正文必须是数值表格；可选 `caption`、`source`、`unit`、`x_label`、`y_label`、`number_format` |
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

`table`、`chart`、`image`、`image_text`、`image_grid`、`image_annotate` 与 `cards`（visual v1 可选）的 `caption` 与 `source` 渲染为视觉下方一行 muted 小字：有 `caption` 时显示 caption，有 `source` 时追加 `来源：source`，两者都为空时不占高度。`image_full` 的 caption 与 source 使用 `colors.on_scrim` 叠在遮罩上。

所有图片页的图片都写入 PPTX 图片的替代文本：显式 `alt` 优先，缺省回退 `caption`（`image_grid` 回退对应条目的 `caption`）；检查器在缺少显式 `alt` 时给出 `missing-alt` warning。`fit: contain` 保持宽高比并居中，`fit: cover` 填满容器并按 `focus` 决定裁剪重心；渲染器与检查器共用 `deckkit/layout.py` 的图片几何函数。

图片来源以 `assets/CREDITS.md` 为唯一出处处；工作区已初始化该文件时，每张被引用的图片必须在其中登记，缺失条目报 `missing-credit` error，条目记录的 `sha256` 与文件不符报 `asset-hash-mismatch` error。旧工作区没有 `assets/CREDITS.md` 时降级为 `missing-credits` warning，不阻断检查。`kind: ai-generated` 的 `limitations` 必填，且必须说明 AI 内容不得作为事实证据、可能含 artifacts 或错误细节；缺失或含义不足报 `missing-credit-field` error。

### 双栏示例

```markdown
## 叙事侧
- 先写 brief 与 throughline
- 用 spec 拆到每页

## 工程侧
- 主题 token 统一视觉
- 检查器拦截溢出
```

`ratio` 必须位于 `30:70` 到 `70:30` 之间且两栏合计 100；`variant: panel` 会给两栏加上卡片底板与内边距。默认 `50:50` 且 `plain` 时保持原有双栏渲染。

### 图文页示例

```markdown
---
type: image_text
title: 六个检查点，把返工挡在前面
claim: 检查点越早暴露问题，返工成本越低
image: assets/workflow.png
alt: 从 brief 到渲染检查的六步流程截图
caption: 流程截图
image_side: left
image_ratio: 45
notes: 左侧图片展示流程，右侧逐条解释四个关键检查点。
---
- Brief 锁定受众与目标
- Spec 写清故事弧线
- Tickets 拆成逐页垂直切片
- Claim-first 构建并检查
```

图片区高度 4.8in，按比例缩放并保持原始宽高比；文字栏垂直居中。`image_text` 的 `alt` 写入图片替代文本，缺省回退 `caption`。可选 `fit: cover` 与 `focus` 可让图片填满图片区并选择裁剪重心。

### 全幅图页示例

```markdown
---
type: image_full
title: 一句话标题
claim: 这一页只留一个听众必须记住的结论
image: assets/cover.png
alt: 产品在真实场景中的照片
caption: 场景照片
source: 内部拍摄
align: left
scrim: 0.65
focus: center
notes: 背景图只承担情绪与场景，不做信息图表使用。
---
```

`image_full` 默认不要求 `title`；`scrim` 默认 `0.65`，范围 0 到 0.85。浅色背景图片建议 `scrim` 不低于 `0.60` 以保证白色文字对比度。

### 图片网格页示例

```markdown
---
type: image_grid
title: 同一流程的四个现场
claim: 四个现场共同说明同一个问题
columns: 2
source: 内部拍摄
notes: 网格用于并列展示 2 到 6 张同层级图片，保持每张图注一行。
images:
  - path: assets/step-1.png
    caption: 现场一
    alt: 生产线第一站照片
    focus: top
  - path: assets/step-2.png
    caption: 现场二
    alt: 生产线第二站照片
---
```

`images` 至少 2 项、最多 6 项；每个条目的 `path` 必填，可选 `caption`、`alt`、`focus`，单元格固定 `cover` 裁剪并加 `border` 细边框。图注建议一行，估算超过图注区会报 `text-overflow` error。

### 标注图页示例

```markdown
---
type: image_annotate
title: 界面上的三个关键入口
claim: 入口位置决定首次使用的理解成本
image: assets/screenshot.png
alt: 产品首页截图
caption: 首页截图
source: 内部产品截图
annotations:
  - x: 0.22
    y: 0.3
    text: 主操作按钮
  - x: 0.7
    y: 0.6
    text: 数据筛选入口
    label: A
notes: 标记坐标相对于实际显示的图片区域，从左到右、从上到下归一化。
---
```

`annotations` 至少 1 项、最多 5 项；`x` 与 `y` 必须在 0 到 1 之间，`text` 必填，`label` 缺省按 1、2、3... 编号。截图类图片默认 `fit: contain`；右侧图例按 18pt 正文字号估算，行中心与图片 marker 的 `y` 对齐并避免相邻重叠；单条标注建议不超过 2 行，图例总高度超过可用区报 `text-overflow` error。

### 卡片页示例

```markdown
---
type: cards
title: 把「感觉不错」拆成三个检查面
claim: 视觉质量可以被拆成可验证的检查面
columns: 3
notes: 三栏分别对应内容、设计与渲染证据。
---
## Brief / Spec
是否服务受众与目标，每页 claim 是否有证据，范围是否收敛。

## Design / Standards
版式是否清楚、克制、一致，字号、对比度与溢出是否通过检查。

## Render / Evidence
渲染 PNG 目检无截断与错位，引用的证据与素材可追溯。
```

卡片数少于或多于 `columns` 报 `card-count-mismatch` error；卡片缺少标题或正文报 `empty-card` error；卡片标题估算超过 1 行报 `card-title-long` warning；卡片内容估算超过内区报 `text-overflow` error。

### 流程页示例

```markdown
---
type: process
title: 五步建立可验证的演示流程
claim: 每一步都有可检查的产物
direction: horizontal
notes: 五个步骤横向排列，编号圆点连接检查链。
---
## 锁定 brief
写下受众与目标

## 写成 spec
拆到每页 claim

## 设计版式
定义主题与版式规则

## 构建页面
按垂直切片生成 slides

## 渲染检查
运行 deckkit 并目检 PNG
```

`process` 需要 2 到 5 个步骤，步骤标题与说明都不能为空。步骤说明估算超过 2 行给 `step-note-long` warning，节点总高度超过可用区域给 `text-overflow` error。

### 指标页示例

```markdown
---
type: metrics
title: 三个数字说明检查价值
claim: 问题越早暴露，返工成本越低
source: 内部示例数据
caption: 检查前后的返工时间对比
notes: 三个指标并排展示，数值最大，标签其次，说明最小。
---
- 42% | 返工时间 | 每次返工平均耗时下降
- 6 处 | 高频错误 | 模板级问题一次性修复
- 3 天 | 交付周期 | 从初稿到可交付
```

`metrics` 每项以 `- 数值 | 标签 | 可选说明` 开头，需要 2 到 4 项；说明需要分行时，在下一行用缩进续写，续行会作为硬换行保留。数值字号取 `sizes.metric`，缺省回退 `sizes.section`；指标卡片内数值块顶部对齐。v1 说明字号取 `sizes.column` 并紧随标签，legacy 使用 `sizes.small` 并锚定在面板底部。数值超过 12 字符给 `metric-too-long` warning，最小字号下仍放不下报 `text-overflow` error。

## Visual v1 视觉契约

`theme.yaml` 存在顶层 `visual` 时启用 v1 严格模式。控制面只有一个：`theme.yaml` 的机器配置。`DESIGN.md` 记录视觉方向、素材风格边界、明暗与噪声一致性预期与角色语义供设计、构建与 review 判断；slide 只引用命名角色与内容字段；`assets/manifest.yaml` 只记录素材的 `style` 与 `focus`；`assets/CREDITS.md` 仍是授权、版权与 AI 来源的唯一出处；`deckkit check` 只做确定性校验，审美、素材是否合适与 claim 是否成立交给 `/deck-review`。

### `theme.yaml` 的 `visual`

```yaml
visual:
  version: 1
  image_roles:
    evidence:
      fit: contain
      styles: [photo, screenshot, diagram, map]
      frame: border
      overlay:
        mode: none
    feature:
      fit: cover
      styles: [photo, illustration, render-3d, texture]
      frame: none
      overlay:
        mode: scrim
        opacity: 0.65
    gallery:
      fit: cover
      styles: [photo, illustration, render-3d, texture]
      frame: border
      overlay:
        mode: none
  composition_roles:
    editorial:
      focal_side: left
      split_bias: balanced
      density: standard
      weight: standard
      surface: plain
      flow: horizontal
  rhythm_roles:
    quiet:
      beat: quiet
  rhythm_rules:
    min_image_page_ratio: 0.25
    max_image_page_ratio: 0.60
    max_consecutive_image_pages: 2
    max_consecutive_peak_pages: 1
    max_consecutive_text_pages: 2
    max_low_density_ratio: 0.15
```

- `visual.version` 必填且只接受 `1`；版本非 1 或取值非法报 `invalid-visual` error。存在 `visual` 即启用 v1 检查。
- 顶层只允许 `version`、`image_roles`、`composition_roles`、`rhythm_roles`、`rhythm_rules`；未知字段报 error。
- 角色名是 deck 内标签，`deckkit` 不识别角色名，只读取角色体内的受控轴值。角色名不能为空。slide 引用的角色必须存在于对应容器，缺失或引用未知角色报 error。
- 没有 `visual` 的旧工作区保持 legacy 行为，只产生一条 `legacy-visual` warning，继续执行旧视觉检查。

#### `image_roles`

每个角色必须包含 `fit`、`styles`、`frame`、`overlay`，未知字段报 error。

| 字段 | 取值 |
| --- | --- |
| `fit` | `contain` 或 `cover` |
| `styles` | 非空数组，元素只能是 `photo`、`illustration`、`screenshot`、`diagram`、`map`、`render-3d`、`texture`；`fit: cover` 时不得包含 `screenshot`、`diagram`、`map` |
| `frame` | `none` 或 `border` |
| `overlay.mode` | `none` 或 `scrim`；`mode: none` 时禁止 `opacity`；`mode: scrim` 时 `opacity` 必填且位于 `0..0.85`；`overlay` 只允许 `mode` 与 `opacity` |

`style` 描述视觉形态，不描述来源性质；`photo` 包括摄影外观的 AI 生成图，AI 来源记在 `CREDITS.md`。

#### `composition_roles`

每个构图角色必须包含六个轴，全部必填，未知字段或非法值报 error。

| 轴 | 取值 | 作用 |
| --- | --- | --- |
| `focal_side` | `left`、`right` 或 `center` | `image_text` 的图片侧（禁止 `center`）；`two_column` 的较宽侧（`center` 表示 `50:50`）；其他版式可作为一般性构图偏好 |
| `split_bias` | `focal`、`balanced` 或 `supporting` | 决定图文或双栏的宽度偏置 |
| `density` | `compact`、`standard` 或 `spacious` | 按 `0.75`、`1`、`1.25` 缩放 `layout.gap`、`card_gap` 与 `card_padding` |
| `weight` | `quiet`、`standard` 或 `dominant` | 单页视觉重量 |
| `surface` | `plain` 或 `panel` | 仅 `two_column` 使用，控制是否加卡片底板 |
| `flow` | `horizontal` 或 `vertical` | `process` 使用方向；v1 `cards` 的 `vertical` 渲染为行式卡片 |

版式映射：

- `image_text`：`focal_side` 指图片侧，禁止 `center`；`split_bias` 为 `focal` / `balanced` / `supporting` 时图片宽度分别为内容宽的 `55%` / `45%` / `35%`。
- `two_column`：`focal_side` 指较宽的一侧；`focal_side: center` 表示 `50:50`，此时 `split_bias` 必须是 `balanced`；非 center 时较宽侧占 `65%` / `50%` / `35%`，分别对应 `focal` / `balanced` / `supporting`。`two_column` 的 `surface` 轴取角色值 `plain` 或 `panel`。
- `cards`：列数恒等于正文 `## 卡片标题` 分节数；不再读取 `columns`；`flow: vertical` 时改为纵向堆叠的行式卡片，标题与正文左右排布。
- `process`：`flow` 为 `horizontal` 或 `vertical`。
- `image_grid` 列数：`compact` 下 2 张为 2 列、其余为 3 列；`standard` 下 2 到 4 张为 2 列、5 到 6 张为 3 列；`spacious` 恒为 2 列。

#### `rhythm_roles`

每个节奏角色必须且只能包含 `beat`，未知字段或非法值报 error。

| 轴 | 取值 |
| --- | --- |
| `beat` | `quiet`、`steady` 或 `peak` |

硬冲突（error）：

- `image_full` 必须使用 `composition_role.weight: dominant` 且 `rhythm_role.beat: peak`。
- `section` 必须使用 `composition_role.weight: quiet` 且 `rhythm_role.beat: quiet`。

软组合（warning）：

- `composition_role.weight: quiet` 用于 `image`、`image_text`、`image_grid`、`image_annotate`、`chart`、`table`、`metrics` 等视觉或数据页时给出 `weight-mismatch` warning。
- `composition_role.weight: dominant` 用于 `bullets`、`two_column`、`cards`、`process` 等密集页时给出 `weight-mismatch` warning。
- `beat: quiet` 与 `composition_role.weight: dominant` 同时出现，或 `beat: peak` 与 `composition_role.weight: quiet` 同时出现时给出 `rhythm-weight-conflict` warning。

#### `rhythm_rules`

六个键全部为可选项，缺省使用下表默认值。比例项范围 `0..1` 且 `min_image_page_ratio <= max_image_page_ratio`，计数项为正整数；显式写 `null` 或 `false` 关闭对应 warning。`checks` 中的旧节奏配置在 v1 下不再生效。

| 键 | 默认值 | 检查 |
| --- | --- | --- |
| `min_image_page_ratio` | `0.25` | 图片页（`image`、`image_text`、`image_full`、`image_grid`、`image_annotate`）占全部内容页比例，低于阈值报 `image-page-ratio` warning；内容页为 0 时跳过 |
| `max_image_page_ratio` | `0.60` | 图片页比例超过阈值报 `image-page-ratio` warning |
| `max_consecutive_image_pages` | `2` | 连续图片页超过阈值报 `consecutive-image-pages` warning；`title`、`section`、`closing` 打断连续序列 |
| `max_consecutive_peak_pages` | `1` | 连续 `beat: peak` 页面超过阈值报 `consecutive-peak-pages` warning；`title`、`section`、`closing` 打断 |
| `max_consecutive_text_pages` | `2` | 连续纯文字内容页（`bullets`、`two_column`）超过阈值报 `consecutive-text-pages` warning；`title`、`section`、`closing` 打断 |
| `max_low_density_ratio` | `0.15` | 低密度页面（`section`、`statement`、`quote`、`big_number`）占全部内容页比例，超过阈值报 `low-density-ratio` warning；总页数不含 `title`、`closing` |

滑出上述阈值只给 warning；结构性冲突（缺少角色、非法值、硬映射冲突、图片硬约束、claim 不可渲染、内容字段缺失、来源内部路径、`image_full` 安全区或对比度不足）为 error。

### `assets/manifest.yaml`

v1 下每个被引用的图片都必须在 `assets/manifest.yaml` 有记录，以工作区相对路径为 key：

```yaml
assets/cover.jpg:
  style: photo
  focus: center
```

- `style` 必填，只能是七类风格之一；`focus` 可选，取 `center`、`top`、`bottom`、`left`、`right`，缺省 `center`。
- 只允许 `style` 与 `focus`；未知 key、未知字段、缺少 `style` 或非法 `focus` 报 error。manifest 文件不存在或条目不完整时报 error。
- `style` 必须属于 slide 所选 `image_role.styles`，否则报 `style-not-allowed` error。
- 被引用图片缺失对应条目报 `missing-manifest-entry` error。`focus` 只影响 `cover` 裁剪；`contain` 忽略 `focus`。
- `manifest.yaml` 的 key 若在工作区 `slides/` 中从未被引用，报 `unknown-manifest-key` error。

### 图片版式硬约束

v1 下图片版式的 `fit`、`frame`、`overlay` 全部来自 `image_role`，slide 不得覆盖。角色值与版式不匹配时报 `image-role-conflict` error。

| 版式 | `fit` | `frame` | `overlay` | 其他约束 |
| --- | --- | --- | --- | --- |
| `image` | 角色决定 | 角色决定 | 必须 `none` | `screenshot`、`diagram`、`map` 只能使用 `contain` 角色 |
| `image_text` | 角色决定 | 角色决定 | 必须 `none` | 同上 |
| `image_full` | 必须 `cover` | 必须 `none` | 必须 `scrim` | 不得使用 `screenshot`、`diagram`、`map` |
| `image_grid` | 必须 `cover` | 必须 `border` | 必须 `none` | 不得使用 `screenshot`、`diagram`、`map` |
| `image_annotate` | 必须 `contain` | 角色决定 | 必须 `none` | 可用任意风格 |

### 图片内容字段与来源

- `image`、`image_text`、`image_full`、`image_annotate` 的 slide 级 `alt`、`caption`、`source` 必须存在且非空；`image_grid` 每项必须有非空 `alt` 与 `caption`。
- `image_grid` 来源二选一：所有条目都提供 `source`，或所有条目都不提供且 slide 级 `source` 必填。混用或全部缺失报 error。逐项来源在对应图注后显示，共同来源在网格下方显示一次。
- `source` 必须是读者可读的来源说明。确定性检查（`source-internal-path` error）拦截包含 `CREDITS.md`、`assets/`、`../`、`file://`、Windows 盘符路径或行首及空白后的绝对 POSIX 路径的来源文本；`http://` 与 `https://` URL 不因路径斜杠误报。`/deck-review` 继续判断来源是否清楚可信。
- `image_grid` 必须为 2 到 6 张；少于 2 或多于 6 报 error。除 `spacious` 且 5 到 6 张以外，最后一行未填满时报 `grid-incomplete-row` warning。
- caption 与 source 的字号、颜色与排版由版式与 theme token 统一控制：普通版式使用小号 muted 文本，`image_full` 使用 `colors.on_scrim`。slide 不得覆盖这些样式。caption 与 source 实际高度计入 footer 槽位，溢出报 `text-overflow` error。

### `image_full` 安全区与对比度

- `focal_side: center` 的安全区宽为内容宽的 `65%`，文字居中；`focal_side: left` 或 `right` 的安全区宽为内容宽的 `55%`，文字靠左或靠右对齐。安全区整体位于内容区内，顶入 `0.7in` 边距，底部在 footer 区上方；标题、claim、caption、source 全部位于安全区内，不得进入 footer。
- 安全区文字依次为可选 `title`、独立 `claim` 槽位、caption/source footer。纵向堆叠在安全区内居中，间距按实际高度分配；任一文字块高度超过安全区可用高度报 `text-overflow` error。
- 对比度检查对每个文字块的外接矩形取并集，合并 title、claim、caption、source 的矩形；缺失文字块时取现有矩形；几何无法确定或全部缺失时回退整个安全区。在该采样区域逐像素计算 `colors.on_scrim` 与 `colors.scrim` 按 `overlay.opacity` 合成图片后的对比度，由 `_check_image_contrast` 在图片加载失败、图片缺失或遮罩配置错误时仍报已有 error，不会静默通过。低于 `4.5:1` 报 `image-contrast` error。
- 对比度只用纯色 `colors.scrim` 与 `colors.on_scrim`，不使用渐变、半透明面板或局部蒙版。

### claim 槽位

- v1 下所有内容页的 `claim` 必须可渲染上屏。`statement` 与 `quote` 以主文本（statement 的 `title` 或 quote 的 `quote`）作为 claim 载体，不再额外渲染一个 claim 文本框；其余内容页使用独立 claim 槽位。
- 独立 claim 槽位使用 `sizes.subtitle`，最多 2 行，高度按 2 行预算，位于标题区下方；文本预估超过 2 行或超过槽位高度报 `claim-overflow` error。`image_grid`、`image_annotate`、`image_text`、`image_full` 的 claim 使用所属版式的实际可用宽度与安全区检查。
- `title`、`section`、`closing` 不要求 `claim`，也不渲染 claim 槽位。

### v1 检查错误码

v1 严格检查的 error 码按阶段分为：

- 主题与角色：`invalid-visual`、`invalid-image-role`、`invalid-composition-role`（含 `image_text` 使用 `center` 或 `two_column` 的 `center` 未配 `balanced`）、`invalid-rhythm-role`、`invalid-rhythm-rules`、`missing-role`、`unknown-role`、`forbidden-slide-field`、`image-role-conflict`、`composition-weight-conflict`、`rhythm-conflict`。
- 图片与 manifest：`invalid-manifest`、`unknown-manifest-field`、`missing-manifest-style`、`invalid-manifest-style`、`invalid-manifest-focus`、`missing-manifest`、`missing-manifest-entry`、`unknown-manifest-key`、`style-not-allowed`、`missing-alt`、`missing-caption`、`missing-source`、`invalid-source`、`grid-source-mismatch`。
- 版面与渲染：`claim-overflow`、`text-overflow`、`title-overflow`、`image-contrast`、`missing-image`、`parse-error`。

v1 的 warning 包括 `legacy-visual`（无 `visual` 的 legacy 工作区只报一次）、`grid-incomplete-row`、`weight-mismatch`、`rhythm-weight-conflict`、`image-page-ratio`、`consecutive-image-pages`、`consecutive-peak-pages`、`consecutive-text-pages`、`low-density-ratio`、`metric-too-long`、`missing-credit`、`underfilled-layout`、`missing-source`（`chart`、`table`、`metrics` 缺少 `source`）等。`underfilled-layout` 在 `metrics`、`two_column`、`process` 的估算内容填充率低于 `checks.min_content_fill_ratio` 时给出提示，建议补充证据细节或改用更密集的载体，不适用于 `title`、`section`、`closing`、`statement`、`quote`、`big_number`。v1 下旧检查中的 `missing-alt`、`missing-caption`、`missing-source` 对图片页升级为 error；其他旧版式检查继续保留。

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
| `min_font_pt` | `12` | `sizes.body`、`sizes.column`、`sizes.subtitle`、存在时的 `sizes.table` 以及 `metrics` 数值缩放的最小字号 |
| `checks.max_bullets` | `6` | `bullets` 与 `two_column` 每页列表项合计上限（含二级要点与两栏合计）；`image_text` 固定最多 4 条，并同时受该值限制 |
| `checks.max_table_rows` | `7` | 表格最大行数（含表头） |
| `checks.max_table_cell_chars` | `40` | 单元格宽度估算上限，全角字符为 1，半角字符约 0.55 |
| `checks.max_title_lines` | `2` | 标题最大估算行数 |
| `checks.max_low_density_ratio` | `0.15` | 低密度页面（`section`、`statement`、`quote`、`big_number`）数量上限比例；总页数不含 `title` 与 `closing`，超过 `ceil(总页数 * 阈值)` 报 `low-density-ratio` error |
| `checks.max_consecutive_text_pages` | `2` | 连续纯文字内容页（`bullets`、`two_column`）上限，超过报 `consecutive-text-pages` warning |
| `checks.min_visual_page_ratio` | `0.4` | 内容页（除 `title`、`section`、`closing`）不少于 4 页时，硬视觉载体页（`chart`、`table`、`image`、`image_text`、`image_full`、`image_grid`、`image_annotate`、`cards`、`process`、`metrics`）占比下限，低于报 `visual-page-ratio` warning |
| `checks.min_bullet_chars` | `12` | `bullets` 与 `two_column` 单个要点宽度估算下限，短于报 `short-bullet` warning |
| `checks.min_content_fill_ratio` | `0.5`（visual v1 新主题）；旧格式主题默认关闭 | `metrics`、`two_column`、`process` 估算内容填充率低于阈值时报 `underfilled-layout` warning；`rhythm_role.beat: quiet` 或 `composition_role.weight: quiet` 的页面豁免；显式 `false` 或 `null` 关闭 |

`checks` 下的字段缺省使用默认值；没有顶层 `visual` 的旧格式主题默认不启用五项节奏与密度检查（`max_low_density_ratio`、`max_consecutive_text_pages`、`min_visual_page_ratio`、`min_bullet_chars`、`min_content_fill_ratio`），显式配置时按配置生效；只有 `layout` 区块不算 visual v1。显式写 `false` 或 `null` 关闭该项，写数字覆盖阈值（计数项为正整数，比例项为 0 到 1 的数字）。`min_font_pt` 写在顶层或 `checks` 下均可。

### `theme.yaml`

| 区块 | 字段 | 说明 |
| --- | --- | --- |
| `slide_size` | `width`、`height` | 单位 inch，默认 13.333 × 7.5 |
| `colors` | `background`、`surface`、`text`、`muted`、`accent`、`on_accent`、`scrim`、`on_scrim`、`border`、`series` | `#RGB` 或 `#RRGGBB`；`border` 默认 `#E2E8F0`，`scrim` 默认 `#111827`，`on_scrim` 默认 `#FFFFFF`；旧主题缺省这两个 token 时自动使用默认值；`section_bg`、`on_section` 可选，仅在 `section` 使用 `dark: true` 时要求提供 |
| `layout` | `margin_x`、`gap`、`card_gap`、`card_padding`、`card_radius` | 单位 inch，默认依次为 `0.7`、`0.5`、`0.35`、`0.3`、`0.12`；缺省 token 自动使用默认值，非正数或非数值报 `invalid-layout` error |
| `fonts` | `heading`、`body` | 字体名，必须本机可用 |
| `sizes` | `title`、`subtitle`、`section`、`statement`、`label`、`body`、`column`、`table`、`small`、`metric` | 字号，单位 pt；`table` 可选，缺省回退 `column` |
| `visual` | `version`、`image_roles`、`composition_roles`、`rhythm_roles`、`rhythm_rules` | 可选；存在即启用 visual v1 严格模式，完整 schema 与规则见上文 `Visual v1 视觉契约` |

颜色对比度要求：`text` 对 `background` ≥ 4.5:1，`muted` 对 `background` ≥ 4.5:1，`on_accent` 对 `accent` ≥ 4.5:1，`on_scrim` 对 `scrim` ≥ 4.5:1，`accent` 对 `background` ≥ 3:1。`border` 只校验十六进制格式，不参与文本对比度检查。启用 dark section 时：`on_section` 对 `section_bg` ≥ 4.5:1，`accent` 对 `section_bg` ≥ 3:1。

## 确定性检查一览

`deckkit check` 会检查以下问题；error 阻断 check 通过，warning 不阻断：

- frontmatter 或正文格式错误、未知 slide 类型
- 内容页缺少 `claim`
- 需要 notes 时缺少 `notes`
- `TODO`、`TBD`、`FIXME`、`待补`、`待定`、`待确认`、`{{...}}`、`lorem ipsum` 等占位内容
- 标题估算超过 `checks.max_title_lines` 行或超过标题区高度；正文、副标题、指标、图片说明、分栏标题与视觉说明等文本区域估算超过对应区域高度
- `bullets` 与 `two_column` 的列表项合计超过 `checks.max_bullets`；`image_text` 列表项超过 4 条或 `checks.max_bullets`；`cards` 单张卡片超过 2 条要点
- 低密度页面数量超过 `checks.max_low_density_ratio` 计算的 `ceil(总页数 * 阈值)`（总页数不含 `title`、`closing`）报 `low-density-ratio` error
- 连续纯文字内容页（`bullets`、`two_column`）超过 `checks.max_consecutive_text_pages` 报 `consecutive-text-pages` warning
- 内容页不少于 4 页时，硬视觉载体页占比低于 `checks.min_visual_page_ratio` 报 `visual-page-ratio` warning
- `bullets` 或 `two_column` 的要点宽度估算短于 `checks.min_bullet_chars` 报 `short-bullet` warning
- `two_column` 的 `ratio` 必须位于 `30:70` 到 `70:30` 且合计 100，`variant` 只能是 `plain` 或 `panel`；非法值报解析错误
- `process` 步骤数不在 2 到 5、空步骤报 error；步骤说明估算超过 2 行报 `step-note-long` warning
- `metrics` 指标数不在 2 到 4 报 `metric-count` error；缺少 `source` 报 `missing-source` warning；指标值按 `sizes.metric`（缺省回退 `sizes.section`）缩放，超过 12 字符报 `metric-too-long` warning
- `chart`、`table`、`metrics` 缺少 `source` 报 `missing-source` warning；`metrics`、`two_column`、`process` 估算内容填充率低于 `checks.min_content_fill_ratio` 报 `underfilled-layout` warning，提示补充证据细节或改用更密集的载体
- `image_text` 缺少 `alt` 给出 `missing-alt` warning；`image_side` 非法或 `image_ratio` 超出 35 到 55 报解析错误
- `image`、`image_text`、`image_full`、`image_grid`、`image_annotate` 缺少显式 `alt` 报 `missing-alt` warning；缺少 `caption` 报 `missing-caption` warning；`fit`、`focus`、`scrim`、`align`、`columns`、图片数量、标注数量与坐标非法报解析错误
- 被引用图片不存在报 `missing-image` error；无法识别、损坏或格式不是 PNG/JPEG 报 `invalid-image` error；像素宽度低于实际渲染显示宽度 2 倍（按共享版式计算，96 DPI）报 `low-resolution-image` warning
- `image_grid` 单元格行高或图片区高度不足报 `grid-overflow` error；图注估算超过单行图注区报 `text-overflow` error
- `image_annotate` 标注图例估算总高度或单条标注估算超过 2 行报 `text-overflow` error
- `assets/CREDITS.md` 存在时：清单 schema 或条目非法报 `invalid-credits` 等 error；被引用图片缺少条目报 `missing-credit` error；条目记录 `sha256` 与文件不符报 `asset-hash-mismatch` error；条目指向不存在的图片报 `credit-missing-asset` warning；清单不存在时对每张被引用图片报 `missing-credits` warning
- `cards` 的 `columns` 不是 2、3 或 4 报解析错误；卡片数与 `columns` 不一致报 `card-count-mismatch` error；空卡片报 `empty-card` error；卡片标题估算超过 1 行报 `card-title-long` warning
- 表格超过 `checks.max_table_rows` 行（含表头）；表格估算总高度超过可用内容区给出 `table-overflow` error；单元格宽度估算超过 `checks.max_table_cell_chars` 给出 `table-cell-long` warning
- `image`、`image_text`、`image_full`、`image_grid` 或 `image_annotate` 引用的图片文件检查（见上）
- 页数超过 `max_slides` 或 `ceil(duration_min * 2)`
- 主题颜色非法、文本与 `on_scrim` 对比度不足、`layout` token 非数值或越界、字体字段不是非空字符串、正文字号或 `sizes.table` 小于 `min_font_pt`
- visual v1：`visual.version` 非 1、角色缺失或未知、角色字段缺失/未知/越界、slide 使用禁止视觉字段、`image_role` 与版式硬约束冲突、manifest 缺失条目或未知 key、图片 `style` 不匹配角色 `styles`、图片页 `alt`/`caption`/`source` 缺失、`image_grid` 来源混用或全缺、`source` 内部路径、`image_full` 安全区溢出与合成对比度低于 4.5:1、独立 claim 槽位超过 2 行或槽位高度
- visual v1 warning：`legacy-visual`（每个 legacy workspace 一次）、`image_grid` 未填满行、rhythm weight 组合警告、图片页比例/连续图片页/连续 peak/连续文字页/低密度比例超过 `visual.rhythm_rules` 阈值

- `dark: true` 的 section 缺少 `section_bg` 或 `on_section`，或这两组对比度不足
- `hidden` 页不计入 `max_slides` 或 `ceil(duration_min * 2)` 上限
- `highlight` 不在图表类别中（parse error）
- 本机未检测到 theme 字体（`font-missing` warning，不阻塞）

估算基于 `deckkit/layout.py` 的几何与字符宽度模型，使用与渲染器一致的区域尺寸；表格列宽与行高由检查器与渲染器共用 `estimate_table_layout`，v1 按 `sqrt(字符宽度)` 权重分配列宽并限制在 18% 到 55%。字体可用性由 `deckkit check` 以 `font-missing` warning 提示，工作区初始化时由 `setup-deck-skills` 做严格验证。

## 命令

```bash
deckkit init <dir>      # 复制模板工作区
deckkit check [dir]     # 确定性检查，--json 输出机器可读结果
deckkit build [dir]     # 检查通过后生成 dist/<name>.pptx
deckkit render [dir]    # 构建并生成 PDF 与 dist/png/slide-*.png
deckkit image ...       # 搜索、下载、生成或导入图片并登记 CREDITS
```

`deckkit render` 的 PDF 与 PNG 包含 hidden 页（供审查）；生成的 pptx 放映时跳过 hidden 页。

退出码：`check` 有 error 时为 1；`build` 与 `render` 在检查失败时为 2；缺少 LibreOffice 或 poppler 时 `render` 返回 2。

macOS 上 `deckkit render` 会为 LibreOffice 生成包含系统字体目录的临时 fontconfig 配置，避免 `Songti SC` 等系统中文字体被回退并丢失中文字形；已设置 `FONTCONFIG_FILE` 时保持原值。

### `deckkit image` 命令契约

`deckkit image` 负责把图片放入工作区 `assets/` 并登记 `assets/CREDITS.md`。网络边界：只有显式运行 `deckkit image search`、`fetch`、`generate` 时才可能访问网络；`deckkit image import` 只处理本地文件，拒绝 `http://` / `https://` 源，不发起网络请求；`deckkit check`、`build`、`render` 不会导入网络模块或访问网络。

```bash
deckkit image search <query> [--provider commons|openverse] [--limit 1..20] \
  [--orientation landscape|portrait|square] [--min-width <px>] [--license-type commercial|all]
deckkit image fetch --provider commons|openverse --id <provider-id> \
  [--asset-id <id>] [--output assets/<file>] [--overwrite]
deckkit image generate <prompt> [--provider inference|openai|gemini] [--model <model>] \
  [--aspect-ratio W:H] [--asset-id <id>] [--output assets/<file>] [--overwrite]
deckkit image import <local-file> --kind web-search|ai-generated|manual|reuse \
  --title <text> --creator <text> --license <text> \
  [--license-url <url>] [--source-url <url>] [--accessed YYYY-MM-DD] \
  [--provider <name>] [--model <name>] [--prompt <text>] [--limitations <text>] \
  [--notes <text>] [--asset-id <id>] [--output assets/<file>] \
  [--max-width <px>] [--overwrite]
```

通用选项：`--workspace <dir>` 指定工作区（默认当前目录）；`--json` 输出机器可读结果，可放在子命令任意位置或 `image` 之后。`search` 默认 `--limit 10`（最大 20）、`--license-type commercial`（`all` 不过滤商业使用），不写入工作区。`fetch` 从 Commons 或 Openverse 按 provider ID 下载，拒绝不允许商业使用或衍生作品的许可；`generate` 调用 inference.sh、OpenAI 或 Gemini，未指定 `--model` 时使用 provider 默认模型，`--aspect-ratio` 为 `W:H` 正整数比例，未指定时使用 provider 默认尺寸。

`fetch`、`generate` 与 `import` 的输出必须位于当前工作区 `assets/` 下，仅支持 `.png`、`.jpg`、`.jpeg`；未指定 `--output` 时按资源 ID 生成默认文件名，或使用 `--asset-id` 生成 `assets/<asset-id>.png`。`--max-width` 控制输出最长边上限（默认 2400，不放大原图）；输出统一应用 EXIF 方向、去除元数据并原子写入。`import` 不执行 `supply.license_allowed` 许可过滤，手工条目可显式登记 `User-provided`、`All rights reserved` 等许可；`--kind web-search` 必须提供 `--provider`、`--source-url` 与 `--license-url`；`--kind manual` 或 `reuse` 必须提供 `--source-url` 或 `--notes`；`--kind ai-generated` 必须提供 `--provider`、`--model`、`--prompt`、`--limitations`（须同时说明不得作为事实证据与可能含 artifacts/错误细节）与 `--license-url`；`--accessed` 缺省使用当天日期，非法日期报错。本地源文件已在 `assets/` 内且目标路径相同时只登记 CREDITS，不复制也不重编码；目标已存在且未指定 `--overwrite` 时报 `output-exists`。失败的 import 不会留下部分文件或错误 CREDITS 条目。

凭据只从环境变量读取：Commons 无需密钥（可选 `DECK_IMAGE_USER_AGENT`）；Openverse 可选 `OPENVERSE_CLIENT_ID` 与 `OPENVERSE_CLIENT_SECRET`；inference.sh 需要 `INFERENCE_API_KEY` 与 PATH 中的 `belt`、`infsh` 或 `inferencesh`；OpenAI Images 需要 `OPENAI_API_KEY`；Gemini Images 需要 `GOOGLE_API_KEY` 或 `GEMINI_API_KEY`。联网 URL 只允许有效公开 HTTPS 地址，拒绝 localhost、内网、回环、链路本地、保留地址及解析到非公开地址的域名；重定向最多 5 次并重新校验目标与剥离跨域敏感请求头；下载超过上限、超时或 HTTP 错误都会失败。`deck.yaml` 的 `images.timeout_sec`（默认 300 秒）是生成总超时，包含 OpenAI URL 响应的图片下载。

退出码：`0` 成功；`1` 运行时失败（网络或 provider 错误、下载失败、图片损坏、输出已存在、CREDITS 文件无效、生成超时）；`2` 命令行或配置错误（参数非法、缺少环境变量凭据、`import` 传入 URL、本地源文件不存在、缺少必填字段或 `limitations` 不合规）。`--json` 失败时输出 `{"ok": false, "error": {"code": "...", "message": "..."}}`，非 JSON 模式写到 stderr。

新增 slide 类型或检查规则需要修改 `deckkit/` 下的代码和测试，不能只改文档。

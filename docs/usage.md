# PPT Skills 使用说明

本说明面向使用 `deckkit` 编写、检查和渲染 deck 的作者，重点说明工作区配置与 slide 格式的常用写法。完整语法以 [`skills/deck/claim-first/SLIDE-FORMAT.md`](../skills/deck/claim-first/SLIDE-FORMAT.md) 为准；下面侧重实际使用步骤与本次新增的格式能力。

## 1. 初始化工作区

先确认 `deckkit` 可用，然后初始化一个独立工作区：

```bash
deckkit init my-deck
cd my-deck
deckkit check
deckkit build
deckkit render
```

`deckkit init` 会复制模板工作区，包含：

```text
my-deck/
├── BRIEF.md            # 受众、场合、目标与约束
├── GLOSSARY.md         # 术语与统一措辞
├── DESIGN.md           # 视觉约定与理由
├── theme.yaml          # 颜色、字体、字号、版心与尺寸 token
├── deck.yaml           # 名称、标题、时长、页数上限与 checks 配置
├── slides/             # 每页一个 Markdown 文件
├── assets/             # 图片与本地素材
├── docs/adr/           # 叙事与格式决策
└── .scratch/<slug>/    # spec、tickets、research、rehearsal
```

建议在 agent 中先运行 `/setup-deck-skills` 检查字体、`deckkit` 与预览工具；没有 LibreOffice（`soffice`）或 poppler（`pdftoppm`）时仍可以 `check` 与 `build`，但不能声称视觉验证通过。

## 2. 核心工作流

1. `/grill-with-brief` 确定受众、目标、throughline 与约束。
2. `/to-deck-spec` 把对话收束成逐页计划。
3. `/design-deck` 选择视觉方向并填写 spec 的逐页设计字段。
4. `/to-slide-tickets` 拆成逐页 ticket。
5. `/build-deck` 或 `/build-deck-spec` 按 ticket 构建页面。
6. 每页运行 `deckkit check` 与 `deckkit render`，实际查看 `dist/png/slide-*.png`。
7. 用 `/deck-review` 做 Brief/Spec 与 Design/Standards 双轴评审。

slide 文件的基本结构：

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

所有 slide 都要写 `notes`，内容页要写 `claim`；`title`、`section`、`closing` 不要求 `claim`。

## 2.1 内容密度与版式选择

- 正文页必须给出具体机制、指标、场景、案例或对比；只有短句要点的页面应视为提纲稿，不是完成稿。
- 避免大面积空白；留白用于层次，不要用空泛的 `section`、`statement` 页面凑页数或时长，低密度页面合计建议不超过总页数的 10% 到 15%。
- 内容不够时优先补证据、改用 `table`、`chart`、`two_column`、或合并页面，而不是缩小字号或堆装饰。
- `deckkit check` 通过不代表内容已经可用；目检 PNG 时同时检查页面是否有实质信息量、是否像提纲。

## 3. 表格：字号、对齐与视觉说明

### 3.1 表格字号

表格字号由 `theme.yaml` 的 `sizes.table` 控制：

```yaml
sizes:
  body: 18
  column: 16
  table: 14
```

`table` 是可选 token；未设置时回退到 `sizes.column`。模板工作区的 `theme.yaml` 默认显式设置 `table: 16`。如果设置了 `table`，它必须不低于 `min_font_pt`。

### 3.2 表格对齐

Markdown 表头分隔行支持列对齐标记：

```markdown
| 文件 | 行数 | 状态 |
| :--- | ---: | :---: |
| BRIEF.md | 32 | 稳定 |
| slides/01.md | 18 | 修改中 |
```

- `:---` 左对齐
- `:---:` 居中
- `---:` 右对齐
- 不写冒号为左对齐

### 3.3 表格说明与来源

`table` 支持可选的 `caption` 与 `source`：

```markdown
---
type: table
title: 工作区关键文件
claim: 每个文件只承担一种状态
caption: 文件与职责对应关系
source: 模板示例
notes: 解释每个文件的职责边界。
---
| 文件 | 作用 |
| --- | --- |
| BRIEF.md | 受众、目标与约束 |
| DESIGN.md | 主题与版式约定 |
```

渲染时会在表格下方显示一行 muted 小字：有 `caption` 显示 caption，有 `source` 追加 `来源：source`，两者都为空时不占高度。该说明行会占用内容区高度，过长的说明会被 `deckkit check` 拦截。

表格检查还会估算每个单元格换行后的行高；如果表格总高度超出可用内容区，`deckkit check` 会报 `table-overflow`，单元格宽度估算超过阈值会报 `table-cell-long` warning。

## 4. 图表：单位、坐标轴与数值格式

`chart` 支持可选的 `unit`、`x_label`、`y_label`、`number_format`、`caption` 与 `source`：

```markdown
---
type: chart
title: 各阶段问题数
claim: 检查越早，问题越少
chart: bar
unit: 个
x_label: 阶段
y_label: 问题数
caption: 问题数量随阶段下降
source: 内部示例数据
notes: 数据来自示例，展示各阶段的问题数量变化。
---
| 阶段 | 问题数 |
| --- | ---: |
| 草稿 | 18 |
| 渲染检查后 | 6 |
| 视觉评审后 | 2 |
```

行为说明：

- `chart: bar` 渲染纵向柱状图；`chart: line` 渲染折线图。
- 数据默认保留输入的小数位与百分号，例如 `42.5` 显示为 `42.5`，`18%` 显示为 `18%`。
- `number_format` 使用 Excel 格式码覆盖默认格式，例如 `0.0` 或 `0"%"`。
- `x_label` 作为分类轴标题；`y_label` 作为数值轴标题。
- 同时提供 `unit` 与 `y_label` 时，数值轴标题显示为 `y_label（unit）`；只提供 `unit` 时显示为 `单位：unit`。
- `caption` 与 `source` 与表格相同，合并渲染为图表下方一行 muted 小字。
- `source` 与 `caption` 属于可选字段；`deckkit check` 不会因为缺失它们而报错，但 `DESIGN.md` 与 `/deck-review` 会要求图表标出单位与来源。

## 5. 图片：caption 与 alt

`image` 支持可选的 `caption` 与 `alt`：

```markdown
---
type: image
title: 端到端工作流
claim: 每个检查点都有明确输入与输出
image: assets/workflow.png
caption: 从 brief 到交付的六个检查点
alt: 流程图展示 brief、spec、tickets、claim-first、review、package 六个阶段
notes: 说明每个检查点的输入与输出。
---
```

`alt` 会写入 PPTX 图片的替代文本；未写 `alt` 时回退到 `caption`。`alt` 与 `caption` 都缺失时不会阻塞 `deckkit check`，但会在评审中作为无障碍问题处理。

## 6. `checks` 配置

`deck.yaml` 的 `checks` 块可以覆盖确定性检查阈值：

```yaml
checks:
  max_bullets: 5
  max_table_rows: 7
  max_table_cell_chars: 40
  max_title_lines: 2
  max_low_density_ratio: 0.15
  max_consecutive_text_pages: 2
  min_visual_page_ratio: 0.4
  min_bullet_chars: 12
```

规则：

| 配置 | 默认值 | 说明 |
| --- | --- | --- |
| `max_bullets` | `6` | `bullets` 页全部列表项（含二级要点）与 `two_column` 两栏列表项合计的上限 |
| `max_table_rows` | `7` | 表格最大行数，含表头 |
| `max_table_cell_chars` | `40` | 单元格宽度估算上限；全角字符为 1，半角字符约 0.55 |
| `max_title_lines` | `2` | 标题最大估算行数 |
| `max_low_density_ratio` | `0.15` | 低密度页面（`section`、`statement`、`quote`、`big_number`）数量上限比例；总页数不含 `title` 与 `closing`，超过 `ceil(总页数 * 阈值)` 报 `low-density-ratio` error |
| `max_consecutive_text_pages` | `2` | 连续纯文字内容页（`bullets`、`two_column`）上限，超过报 `consecutive-text-pages` warning |
| `min_visual_page_ratio` | `0.4` | 内容页不少于 4 页时，硬视觉载体页（`chart`、`table`、`image`、`image_text`、`cards`、`process`、`metrics`）占比下限，低于报 `visual-page-ratio` warning |
| `min_bullet_chars` | `12` | `bullets` 与 `two_column` 单个要点宽度估算下限，短于报 `short-bullet` warning |

字段缺省时使用默认值；显式写 `false` 或 `null` 关闭该项；写数字覆盖阈值（计数项为正整数，比例项为 0 到 1 的数字）。例如 10 分钟档 deck 可以设置 `max_bullets: 5` 来把 `DESIGN.md` 中的密度要求交给确定性检查。warning 不阻断 `deckkit check` 通过，error 会阻断。

> 注意：`max_table_cell_chars: false` 会关闭单元格长度 warning，但 `table-overflow` 与 `max_table_rows` 是独立检查，需要分别关闭。

`min_font_pt` 可写在 `deck.yaml` 顶层或 `checks` 下，默认 12；它同时约束 `sizes.body`、`sizes.column`、`sizes.subtitle` 以及存在时的 `sizes.table`。

## 7. 字体设置

`theme.yaml` 的字体必须使用本机可用字体：

```yaml
fonts:
  heading: "Noto Sans CJK SC"
  body: "Noto Sans CJK SC"
```

模板默认使用 `PingFang SC`，但不要假设它在所有系统上存在。运行 `/setup-deck-skills` 时应读取系统字体列表或向用户确认可用字体，并替换 `theme.yaml` 中未经验证的默认字体。macOS 常见可选字体包括 `PingFang SC`、`Hiragino Sans GB`、`Songti SC` 或已安装的 `Noto Sans CJK SC`，Linux 常用 `Noto Sans CJK SC`，Windows 常用 `Microsoft YaHei`。

`deckkit check` 只校验 `fonts.heading` 与 `fonts.body` 是非空字符串，不做跨平台字体探测；缺失字体时的实际渲染效果由视觉预览与 `/deck-review` 检查。

macOS 上 LibreOffice 默认只加载自带字体，直接渲染时 `Songti SC`、`Hiragino Sans GB` 等系统中文字体可能被回退为 Latin 字体并丢失中文字形。`deckkit render` 会在 `sys.platform == "darwin"` 且未设置 `FONTCONFIG_FILE` 时，自动生成包含 `/System/Library/Fonts`、`/System/Library/Fonts/Supplemental`、`/Library/Fonts` 与 `~/Library/Fonts` 的临时 fontconfig 配置并传给 LibreOffice；调用方已设置 `FONTCONFIG_FILE` 时保持原值，非 macOS 平台不做改动。渲染后可用 `pdffonts dist/<name>.pdf` 确认实际嵌入的字体。

## 8. 常用检查与排错

```bash
deckkit check              # 确定性检查
deckkit check --json       # 机器可读输出
deckkit build              # 生成 dist/<name>.pptx
deckkit render             # 生成 PDF 与 dist/png/slide-*.png；macOS 自动处理系统中文字体
```

`deckkit render` 在 macOS 上会自动生成包含系统字体目录的临时 fontconfig 配置并传给 LibreOffice，无需手动设置 `FONTCONFIG_FILE`；渲染后可用 `pdffonts dist/<name>.pdf` 确认中文字体已嵌入。

常见问题：

| 错误码 | 含义 | 处理方式 |
| --- | --- | --- |
| `title-overflow` | 标题估算超过行数上限或标题区高度 | 缩短标题、改写 claim，或确认 `checks.max_title_lines` 是否适合当前版式 |
| `text-overflow` | 要点、副标题、正文、图片说明或视觉说明超出区域 | 删减文字、拆页，或把细节移到 notes |
| `too-many-bullets` | 页面列表项超过 `max_bullets` | 合并要点或拆页 |
| `table-too-dense` | 表格行数超过 `max_table_rows` | 拆分表格或减少行数 |
| `table-overflow` | 表格估算总高度超过可用内容区 | 缩短单元格、减少列数或拆成两页 |
| `table-cell-long` | 单元格宽度估算超过阈值（warning） | 缩短单元格内容或移到 notes |
| `low-density-ratio` | 低密度页面超过比例上限 | 合并或改写低密度页面，或调整 `checks.max_low_density_ratio` |
| `consecutive-text-pages` | 连续纯文字内容页超过上限（warning） | 插入图表、过程、指标或视觉页，或调整 `checks.max_consecutive_text_pages` |
| `visual-page-ratio` | 硬视觉载体页占比低于阈值（warning） | 把部分内容改用图表、表格、流程、指标或图示，或调整 `checks.min_visual_page_ratio` |
| `short-bullet` | 要点宽度估算低于阈值（warning） | 合并短要点或补充必要信息，或调整 `checks.min_bullet_chars` |
| `missing-image` | `image` 路径不存在 | 检查 `assets/` 路径与文件名 |
| `invalid-font` | 字体字段为空或不是字符串 | 在 `theme.yaml` 填写本机可用字体 |
| `small-font` | 正文字号或 `sizes.table` 小于 `min_font_pt` | 放大字号或调整 `min_font_pt` |
| `low-contrast` | 主题颜色对比度不足 | 调整 `colors` 中的颜色 |

`deckkit check` 仅处理确定性规则；叙事、审美、来源可信度与图文匹配由 `/claim-first`、`/deck-review` 与渲染 PNG 目检负责。

## 9. 兼容性与验证

- 新增的 `sizes.table`、`caption`、`source`、`alt`、`unit`、`x_label`、`y_label`、`number_format` 全部可选；旧工作区无需迁移。
- 节奏检查字段 `max_low_density_ratio`、`max_consecutive_text_pages`、`min_visual_page_ratio`、`min_bullet_chars` 在包含 `layout` 区块的新主题中缺省启用；没有 `layout` 的旧格式主题保持旧检查行为，默认不启用这四项节奏检查，避免旧 deck 升级后被新规则阻断；显式配置 `checks` 时按配置生效。新工作区模板已包含 `layout`，无需迁移。
- 未设置 `sizes.table` 的旧主题继续使用 `sizes.column`。
- `examples/showcase-deck` 保持旧格式，作为向后兼容回归样本；`examples/design-stage-deck` 展示设计阶段 spec 字段、ticket 契约与新增视觉载体的完整示例。
- 修改 slide 后至少运行 `deckkit check`；有视觉改动时运行 `deckkit render` 并实际查看 PNG。
- 修改 `deckkit` 格式、检查规则或模板后，同步更新 `skills/deck/claim-first/SLIDE-FORMAT.md` 与 `tests/`。

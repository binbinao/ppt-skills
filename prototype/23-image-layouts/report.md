# Ticket #23 图片主导版式 storyboard 原型报告

## 目的与范围

用同一份示例内容与现有 design-stage-deck 主题 token，为 #20 选出的 `image_full`、`image_grid`、`image_annotate` 各做一张低精度 storyboard 原型，渲染为 PNG 后目检构图、字体层级、版面密度、裁剪与说明文字可读性，并整理 #25 实现时需要的 layout token 与视觉规则。

原型不修改 deckkit 源码，也不修改 `SLIDE-FORMAT.md`。构建脚本直接用 python-pptx 绘制候选页，复用 `deckkit.layout` 的边距、分栏和脚注公式，以及 `deckkit.preview` 的 LibreOffice 渲染流程。

- 主题：`examples/design-stage-deck/theme.yaml`
- 示例图片：`examples/design-stage-deck/assets/design-flow.png`（1200 x 1100，白底蓝图风格）
- 统一示例内容：标题「设计阶段按四步推进」，claim「每一步都留下可核对的产物」，caption「设计阶段四步流程示意」，source「design-stage-deck 示例资产」
- 渲染参数：16:9，100 dpi；构建脚本 `prototype/23-image-layouts/build_prototypes.py`

## 渲染结果

| 候选 | 渲染图 | 说明 |
| --- | --- | --- |
| `image_full`（scrim 0.55） | [rendered/image_full.png](rendered/image_full.png) | 全幅 cover，居中焦点，底部左侧叠标题、claim、caption |
| `image_grid` | [rendered/image_grid.png](rendered/image_grid.png) | 两列网格，每列一张裁切后的卡片条与一行 caption |
| `image_annotate` | [rendered/image_annotate.png](rendered/image_annotate.png) | 左 62% 图像 contain，右 38% 编号列表，4 个标注点 |
| `image_full`（scrim 0.68 对比变体） | [rendered/image_full_scrim068.png](rendered/image_full_scrim068.png) | 只用于验证提高 scrim 后的对比度与观感 |

可编辑 PPTX 在 `prototype/23-image-layouts/build/layout-prototypes.pptx`（构建产物，已忽略提交）。

## 逐版式评估

### image_full：全幅图上的标题与 claim

**构图与几何**：图片 cover 到整页，16:9 相对于原图 1.09:1 产生上下各约 19.3% 的裁剪，保留中部两行卡片；标题、claim、caption 左对齐置于下沿安全区（y 4.12 到 6.92），scrim 覆盖整页。

**字体层级**：标题 34pt 粗体与 claim 32pt 常规同处底部，靠字重区分主次；因为字号接近，层级偏紧。caption 12pt 白色放在底部，字号与背景细节竞争明显。

**密度与可读性**：当前只有密集截图类素材，`design-flow.png` 自带卡片文字，叠字后与底层「03 写回主题」「DESIGN.md + theme.yaml」等字样直接碰撞。即使把 scrim 提到 0.68，底层细节变暗、前景文字更清楚，遮挡和干扰仍然存在。`image_full` 不适合承载信息密集的截图，应该要求低频背景图，例如照片、渐变或抽象纹理。

**对比度**：scrim 0.55 时，白色图片上叠加 scrim 与白字的坏情况合成对比度为 3.96:1，低于 4.5:1；12pt caption 首先不达标。scrim 0.60 为 4.68:1，0.65 为 5.51:1，0.68 为 6.12:1。提高 scrim 可解决对比度，但解决不了截图文字碰撞。

**建议**：保留 `image_full` 作为封面、章节页或情绪页；默认 scrim 建议从 0.55 提高到 0.65（或至少 0.60），并写明浅色图需要更高 scrim。若维持 0.55 默认值，#25 的检查至少应能对浅色图片给出合成对比度警告。caption 与 source 在 `on_scrim` 上用 12pt 小字，仍需满足 4.5:1。

### image_grid：两列图片网格

**构图与几何**：内容区高度 4.80in，扣除 0.58in 脚注区后可用 4.22in。两列单元宽 5.716in，图片按 2.12:1 裁成 5.716 x 2.697in，图片下留 0.14in 间距放 12pt caption，整块在可用高度内垂直居中（顶部 2.431in）。

**字体层级**：页头标题 34pt 加 18pt muted claim，层级清楚。每张图下方 12pt muted caption 单行可读，来源脚注居中、12pt，阅读负担低。

**密度与可读性**：网格布局干净、留白充足，适合快速浏览。原图卡片内的小字缩到 2.7in 高后变得偏小，`image_grid` 更适合照片、图标、简单示意图或粗体信息图，不适合需要读正文的密集截图。两张裁切条不对称：第一张带「设计先于构建」标题与上排卡片，第二张只有下排卡片，白底块的高度与内容重心不完全一致；真实使用时应由作者提供视觉密度相近的独立图片。白色图片与 `#F7F9FC` 页面背景只有轻微色差，图块边界不够明确。

**建议**：默认两列适合 2 到 4 张图；3 列会把单格压到约 3.64in 宽，只建议放简单图像。caption 建议限制单行；可考虑用主题的 `border` token 给图片加细边框，增强网格边界。图内信息要保证缩略图尺寸下仍可辨认。

### image_annotate：左图右注

**构图与几何**：左右 62/38 分栏，间距 0.5in。左栏 7.088in 宽、4.22in 高，原图按 contain 绘制为 4.604 x 4.22in，在左栏内水平居中，因而图片与右栏列表之间实际留出约 1.74in 宽的空白带。4 个标注点按原图归一化坐标换算到实际绘制矩形，圆心分别落在 (2.453, 3.143)、(4.601, 3.143)、(2.453, 4.678)、(4.601, 4.678)，正好盖在原图四个蓝色编号圆点上。

**字体层级**：页头标题、claim 与另外两版一致。右侧列表用 18pt body，粗体标签加常规正文，12pt 白色数字放在 accent 圆形徽标上。accent `#1D4ED8` 与 `on_accent` 白色对比度为 6.70:1，标注可读。

**密度与可读性**：这是三版里信息解释最完整、阅读顺序最清楚的一版。标注点准确对应图中四个位置，右栏 4 条说明间距充分，不拥挤。需要留意文字容量：右栏文字宽度约 3.865in，18pt 下每行大约容纳 14 个全角字符；初版文案「确认输入：留下输入清单与证据边界」等出现单字孤行，缩短到约 14 个字符以内后单行稳定，「写回主题：固化 DESIGN.md 与 theme token」按预期折成两行。若增加到 5 条标注，单条高度约 0.68in，双行文案会接近上限，建议限制每条 1 行或继续缩短文案。

**建议**：`image_annotate` 作为截图和示意图讲解的默认选择；保持 contain，禁止裁切标注目标；标记直径 0.30 到 0.34in，避开图像边缘；默认 62/38 分栏可行，但应把「每条正文约 14 个全角字符以内，最多两行」写进格式规则，或者把右栏放宽到 40% 并相应减少左侧空白。

## 需要的 layout token 与视觉规则

1. `scrim` 默认值：建议 0.65，最低 0.60 才能在纯白图片上达到 4.5:1；0.55 在浅色图上只有 3.96:1。若 #25 按 #20 保留 0.55 默认值，至少要在文档中说明浅色图需要 0.60 以上，或在检查中提示合成对比度。
2. 图片适配：`image_full` 与 `image_grid` 默认 cover、焦点 center；`image_annotate` 固定 contain。cover 的裁剪比例应由纯几何函数计算，原型中 full 版上下各裁约 19.3%，grid 与 derived 图比例一致时不产生额外裁剪。
3. 页头 claim：当前原型为了评估版式在 `image_grid` 与 `image_annotate` 上补了 18pt muted claim。现有 deckkit 渲染器只画标题，不画 claim，#25 若继续要求页头 claim，需要渲染器支持，否则实际 slide 会丢失这行层级。
4. 脚注与来源：caption 与 source 合并为 `caption · 来源：source`，放内容区底部 0.58in 脚注带；full 版放图内底部安全区，grid 与 annotate 放图片下方居中或左侧。三者均用 12pt small token，在浅底上用 `muted`，在 `image_full` 上用 `on_scrim`。
5. 边框与边界：白底图在 `#F7F9FC` 页面上边界偏弱，建议 `image_grid` 可选使用 `border` token 的 1px 细边框；`image_annotate` 也可采用同一规则。
6. 文案容量：`image_annotate` 在 18pt、38% 右栏下每行约 14 个全角字符，格式规则应给出这条上限，或要求构建时用 `estimate_lines` 提示孤行/溢出；`image_grid` caption 限制 1 行。
7. alt 文本：三版原型都给每张图写入 `descr`，`image_grid` 每张图独立 alt；#25 应保留缺省 alt 警告（#20 已定）。

## 推荐组合

1. **image_annotate 优先**：用于截图、流程图、设计稿讲解，3 到 5 个标注，contain 不裁图，标注与说明一一对应，信息最完整。
2. **image_grid 次选**：用于 2 到 4 张视觉素材的概览页，2 列默认，caption 单行，素材内容应简单且视觉密度接近。
3. **image_full 限定使用**：只用于封面或章节分隔，配低频摄影/抽象背景图，默认 scrim 至少 0.65；不要用密集文字截图，也不要用它承载需要逐字阅读的说明。

## 局限

原型用 python-pptx 直接搭建，不代表最终 deckkit 渲染器的全部行为；未覆盖解析校验、缺图/缺 alt 报错、5 条以上标注溢出检查和字体回退测试。`image_grid` 的两张图是从同一张示例图裁出的，只用于模拟多图输入；`image_full` 受现有素材限制，只验证了密集截图这一种失败场景，没有验证理想摄影背景下的最终观感。

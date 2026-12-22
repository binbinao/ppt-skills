---
name: design-deck
description: 为单份 deck 选择视觉方向并填写 spec 的逐页设计字段（含图片策略与素材规格），先把变体渲染给用户比较，再写入 DESIGN.md、theme.yaml 与 spec。
disable-model-invocation: true
---

# 设计单份 Deck

这是 `/to-deck-spec` 与 `/to-slide-tickets` 之间的设计阶段。它决定一份 deck 的视觉方向以及每一页如何被看见，不修改已确认的 claim、叙事弧线与 spec 的叙事结构。

## 流程

1. **读取上下文。** 先调用 Skill 工具并指定 `deck-design`，获取系统层设计词汇与标准；再阅读同目录的 [REFERENCES.md](REFERENCES.md)，确认本 deck 适用的范本锚点、视觉载体与留白判据。然后阅读 `BRIEF.md`、`GLOSSARY.md`、当前 `DESIGN.md`、`theme.yaml`、`.scratch/<slug>/spec.md`、相关 ADR、现有 `assets/` 与 `assets/CREDITS.md`。确认 spec 是否存在；不存在时说明缺口并建议先运行 `/to-deck-spec`。检查 spec 的 Slide Plan 是否已有设计列：遗留 spec 缺少设计列时，在不改写既有内容列的前提下补建 `版式`、`视觉载体`、`构图与层级`、`素材/图表规格`、`留白与节奏` 五列，旧列保持原样。如果 spec 中有缺证据、缺 claim 或叙事结构不清的内容页，先向用户说明；需要重新访谈时建议回到 `/grill-with-brief`，不要自行补写 claim。

2. **产生 deck 级视觉方向变体。** 根据 brief、品牌约束、受众与内容类型提出 2 到 3 个差异明显的视觉方向，为每个方向命名并说明它为什么适合这份 deck。变体必须同时在以下维度上拉开差异：

   - 色彩与字体 token，例如配色、heading 与 body 字体、字号层级；
   - 版式节奏，例如网格、留白密度、卡片与分栏的使用；
   - 视觉载体倾向，例如更偏图表与数据、图片与说明、流程与图示、对比布局；
   - 图片策略倾向，例如优先复用现有素材、人工截图、网络图片或 AI 生图，以及整体偏纪实摄影、界面截图还是生成插画。

   本阶段只决定图片策略与规格，不联网搜索、不生成新素材，也不要假设 renderer 支持尚未存在的版式。

   调用 Skill 工具并指定 `storyboard`，使用同一组代表性内容在 `prototype/design-<direction>/` 为每个方向建立 throwaway 工作区，写粗糙 slide 并运行 `deckkit check` 与 `deckkit render`，让用户看到真实渲染差异。每个原型顶部写明“一次性原型，不要直接合并”。变体阶段不要修改正式 `slides/`、`theme.yaml` 或 `DESIGN.md`。向用户展示变体路径、关键差异与渲染 PNG，请用户选择一个方向或给出杂交、修改意见；用户选定前不要进入下一步。

3. **固化 deck 级设计。** 把选定方向中可渲染的 token 写入 `theme.yaml`，包括颜色、字体、字号，以及需要时的 `layout.margin_x`、`layout.gap`、`layout.card_gap`、`layout.card_padding`、`layout.card_radius` 与 `colors.border`。同时写入或更新 `theme.yaml` 的 `visual` 控制面：`version: 1`、`image_roles`、`composition_roles`、`rhythm_roles` 与 `rhythm_rules`，可从模板起始角色与默认阈值出发按本 deck 需要调整或新增命名角色。把视觉方向名称、设计原则、版式规则、视觉载体策略、字体层级用途、强调色使用规则、留白与密度约定、允许与禁止的素材来源、七类素材风格（`photo`、`illustration`、`screenshot`、`diagram`、`map`、`render-3d`、`texture`）的选用边界、明暗与噪声一致性预期、角色语义与选用理由、禁止事项写入 `DESIGN.md`，保留已有且仍成立的设计规则，不要覆盖用户已确认的约定。如果选择涉及难以撤回的 deck 专属例外，例如脱离公司模板、特殊品牌 token 或不可复用的版式，写 ADR 记录背景、决定与后果。复查 `DESIGN.md`、`theme.yaml` 与 `BRIEF.md` 的约束一致，修改 theme token 时保持对比度与 `min_font_pt` 要求。本阶段不获取素材，不写 `assets/manifest.yaml` 或 `assets/CREDITS.md`，不修改 `slides/`。

4. **推导逐页设计。** 读取 spec 的 Slide Plan，为每一页填写五列：

   - `版式`：写一行构图描述，例如“左图右文 45:55，标题在顶部，右侧三点说明”；现有 layout primitive 无法表达时写成 `待新增:<name>（<构图描述>）`，并说明这是待实现的版式缺口。可用的图片版式为 `image`、`image_text`、`image_full`、`image_grid`、`image_annotate`；未知构图仍写 `待新增:<name>`，不得凭空假设 renderer 支持。
   - `视觉载体`：取 `图表`、`表格`、`图片`、`数字`、`图示`、`对比`；仅 `title`、`section`、`closing` 允许写 `纯文字`。每个内容页必须选择一个非纯文字载体，并让载体匹配 claim 的证据形态；可对应的 slide 类型包括 `chart`、`table`、`image`、`image_text`、`image_full`、`image_grid`、`image_annotate`、`big_number`、`metrics`、`process`、`cards`、`two_column` 等。claim 证据密集时选择更密集的载体（指标、表格、图表、流程或卡片），不要用大片空白或缩小字号替代证据。
   - `构图与层级`：写清主视觉区、标题区、支撑信息与阅读顺序，说明听众先看什么、什么支撑 claim、强调点在哪里。
   - `素材/图表规格`：写清需要的图表类型、字段与口径、图片或数据规格；没有额外素材时写 `无`。图片页必须写清主题、横竖方向或比例、最低分辨率（显示尺寸 2 倍）、风格、裁剪焦点、标注点、获取方式（`search`、`AI`、`manual`、`reuse`）与 AI 限制；先读取现有 `assets/` 与 `assets/CREDITS.md`，避免重复获取；不得把 AI 图片当成事实证据。这里写设计意图即可，不要求在 spec 中填写 `image_role`、`composition_role`、`rhythm_role` 等机器角色名。
   - `留白与节奏`：只能取 `紧凑`、`标准`、`舒展`，结合页面信息密度与相邻页的节奏填写。同时写明该页的留白意图：留白用于分组、强调、转折还是呼吸；低密度页或 quiet 页必须写明叙事理由（强调、转折、回顾或情绪节拍），不能以空白凑页数。

   设计必须服务于已确认的 claim 与叙事结构。每个内容页的 `视觉载体`、`素材/图表规格`、`留白与节奏` 与 `证据` 列都要写出具体证据与留白意图，证据对象与来源要成对出现。不要改写 claim、叙事弧线或 spec 的叙事章节，也不要为了视觉补造证据。反模式守卫：不得用任意空白或极小字号把页面“填满”；claim 证据丰富时必须选择更密集的载体，而不是只放一个短块在大面板里。低密度页必须写明强调、转折、回顾或情绪节拍的理由，并在 `DESIGN.md` 记录 quiet 页面策略。发现缺内容、缺证据或现有版式无法承载时，标记缺口，向用户说明原因，并建议由用户补充内容或回到 `/grill-with-brief`。重跑时先读取已有 `DESIGN.md`、`theme.yaml` 与 spec 设计列，只补缺失或 `待设计` 的行；覆盖任何已有设计值前，先告诉用户要改什么并取得确认。如果 `slides/` 已有页面文件，完成写入后提示用户运行 `deckkit render` 并目检 PNG，确认现有页面与更新后的设计一致；不要在本阶段直接修改 slide 文件。

5. **一次性确认并写入 spec。** 把完整的逐页设计摘要一次性呈现给用户确认，至少包含页号、类型、版式、视觉载体、关键构图、素材或图表规格与留白节奏。用户提出修改时先修改并再次确认，确认后再写入 `.scratch/<slug>/spec.md` 的 Slide Plan 设计列。写入时保持列顺序固定为 `页 | 标题 | Claim | 类型 | 版式 | 视觉载体 | 构图与层级 | 素材/图表规格 | 留白与节奏 | 证据 | Notes 要点 | 分钟`，只更新设计列，不重写其他列；遗留 spec 补建设计列后也按此顺序排列。写入后自检：内容页五列都已填写且不是 `待设计`；视觉载体合法；`留白与节奏` 合法；`素材/图表规格` 用 `无` 而不是留空；所有 `待新增` 版式已列出；没有修改 claim 与叙事结构。

6. **停止。** 只完成设计决策与 spec 设计列，不写 tickets，不修改 slide 文件，不写 `assets/manifest.yaml`、`assets/CREDITS.md` 或 slide frontmatter。向用户汇报选定的视觉方向、`theme.yaml` 中的角色、更新的文件、待新增版式与仍有缺口的页面，并建议下一步运行 `/to-slide-tickets`。

## 完成标准

- 用户已选定 2 到 3 个方向之一，或明确给出并确认修订方向。
- `DESIGN.md` 与 `theme.yaml` 已反映选定方向，`theme.yaml` 含完整 `visual` v1 控制面，`DESIGN.md` 已记录素材风格边界、明暗与噪声一致性预期以及角色语义与选用理由，难撤回例外有 ADR。
- spec 的 Slide Plan 每一页五列设计字段完整，内容页的视觉载体不是纯文字；每个内容页的 `视觉载体`、`素材/图表规格`、`留白与节奏` 与 `证据` 列写明具体证据与留白意图，低密度页写明叙事理由。
- 图片页的 `素材/图表规格` 已写清来源方式、比例、分辨率、裁剪焦点、标注点与 AI 限制，且已检查现有 `assets/` 与 `assets/CREDITS.md`。
- 未写 `assets/manifest.yaml`、`assets/CREDITS.md` 或 slide 文件；角色定义与版式硬约束相容，设计意图可在后续由 `/claim-first` 选择现有角色。
- 未用任意空白、极小字号或装饰性素材替代证据；证据密集页选择了匹配的密集载体。
- 未修改已确认的 claim、叙事弧线与 spec 叙事结构；缺口已明确交给用户或 `/grill-with-brief`。

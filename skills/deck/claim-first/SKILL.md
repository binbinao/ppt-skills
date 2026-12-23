---
name: claim-first
description: 用 claim-first 的 red-green 循环构建单张 slide：先写 claim 与验收标准，再跑 deckkit check、渲染 PNG 并目检。适用于编写或修改 slides/*.md、执行 slide ticket，或需要验证一页是否真正可读时。
---

# Claim-first 页面构建

这个 skill 是构建 slide 的 reference：什么是好的 slide 检查、seams 放在哪里、循环规则与 anti-patterns。每个页面构建前和构建中查阅它，不要事后才看。

先阅读同目录的 [SLIDE-FORMAT.md](SLIDE-FORMAT.md)，它定义了 slide 文件的全部语法、类型和 deckkit 行为。

## Visual v1 角色

当工作区 `theme.yaml` 含 `visual` v1 控制面时，slide 只选择已有角色，不写逐页视觉参数。

- 每张 slide 必须声明 `composition_role` 与 `rhythm_role`；含图片的 slide 还必须声明 `image_role`，`image_grid` 整页共用一个 `image_role`。
- 依据 claim 形态、证据与 `DESIGN.md` 从 `theme.yaml` 的 `composition_roles`、`rhythm_roles`、`image_roles` 中选择语义匹配的角色。`image_text` 需要非 `center` 的 `focal_side`，`two_column` 使用 `center` 时角色必须是 `balanced`，`image_full` 需要 `dominant` + `peak` 与 `scrim` 图片角色，`section` 使用 `quiet`。
- 不得在 slide 写 `ratio`、`variant`、`columns`、`direction`、`image_side`、`image_ratio`、`fit`、`focus`、`scrim`、`align`、`frame`、`overlay` 等禁止字段。`images` 条目只保留 `path`、`alt`、`caption` 与来源，素材的 `style` 与 `focus` 写在 `assets/manifest.yaml`。
- 没有语义匹配的角色时，不要自行改 `theme.yaml`，回到 `/design-deck` 新增角色。素材风格与角色的 `styles` 不匹配时，交给 `/source-visuals` 更换素材或调整 manifest，不要放宽角色风格边界。
- 图片页在 v1 下要求非空 `alt`、`caption`、`source`；`image_grid` 每项要求 `alt` 与 `caption`，来源按逐项或 slide 级全有或全无提供，且不得出现 `CREDITS.md`、`assets/` 等内部路径。`source` 是面向读者的来源说明，授权真源仍是 `assets/CREDITS.md`。
- 渲染后确认 claim 真正上屏：`statement` 与 `quote` 以主文本作为 claim 载体，其他内容页使用独立 claim 槽位。`image_full` 确认标题、claim、caption、source 全部位于安全区且可读。

## 什么是好的 slide 检查

每张内容页都必须有：

- **Claim**：一句可被听众记住或反驳的断言，不是话题。例如「三周内迁移能把故障率降低一半」，而不是「迁移计划」。
- **证据或视觉**：支撑 claim 的数据、图表、图片、demo 或结构化要点。
- **Speaker notes**：这页口播的要点，帮助讲者把 claim 讲清楚。
- **可检查的验收标准**：来自 ticket 与 spec。
- **足够的信息密度**：正文要给出具体机制、指标、场景、案例或对比，而不是几个短句组成的提纲；留白用于层次，不用大片空白掩盖内容不足。
- **来源与证据配对**：图表、表格、指标与数据型结论带 `source`、单位与 `caption`；图片带 `alt`、`caption` 与 `source`。证据与 claim 同屏，来源读者可读。

检查通过 public seam 验证行为，而不是靠肉眼把所有细节看一遍：

1. **确定性 seam**：`deckkit check`。它检查 frontmatter、claim、notes、占位符、文本溢出、标题长度、表格密度、图片存在、主题对比度、字号与页数。
2. **视觉 seam**：`deckkit render` 生成的 PNG。agent 必须实际查看渲染图，确认没有检查器无法覆盖的视觉问题。
3. **判断性 seam**：`/deck-review` 的 Brief/Spec 与 Design/Standards 双轴。界面或版式的审美与叙事判断在这里处理。

## Red-green 循环

- **Red before green.** 先写 slide 文件与它的 claim，覆盖 `slides/<NN>-<slug>.md`，然后运行 `deckkit check` 与 `deckkit render`。Red 可能是命令失败（缺 notes、溢出、placeholder），也可能是渲染图显示这一页没有讲清楚 claim（信息不足、层级错误、证据缺失）。
- **One slice at a time.** 一次只处理一个 ticket、一张 slide、一个 seams。不要先把所有页的文字写完再统一做视觉。
- **Green.** 只做足够让这一页满足 claim 与验收标准的修改。内容装不下时，拆页、删冗余、把细节移到 notes 或附录，不要靠把字号压到 `min_font_pt` 以下，也不要把溢出藏进 notes。进入 green 前做密度自检：页面是否有具体证据对象与来源，是否没有因内容不足留下大片空白，是否由设计意图而非缩字或堆空白达到当前密度。
- **验证.** 每次修改后重跑 `deckkit check`，重渲染受影响的页面并再次目检。检查结果必须是命令实际输出，不能凭推理声称通过。
- **Refactoring 不属于 red-green 循环.** 更大的版式调整、design token 变化与全 deck 视觉统一放到 `/deck-review` 之后的修改轮次。

## 目检清单

查看 `dist/png/slide-*.png` 时检查：

- 文本是否溢出、被裁切或压到页脚
- 标题、要点与视觉元素是否对齐，留白是否失衡
- 对比度与字号层级是否清楚，颜色是否符合 `theme.yaml`
- 图表与表格是否有标题、caption、单位与 source；图片是否有 caption 或 alt；表格是否过于拥挤
- 图片是否变形、截断或分辨率不足；v1 下 `contain` / `cover`、`focus` 与角色 `styles` 是否匹配，AI 图片是否披露
- 每页 claim 是否可见且与内容一致；`statement`、`quote` 的主文本是否承担 claim；`image_full` 文字是否在安全区内
- 每页是否只有一个主视觉，信息密度是否适合演讲时长
- 页面是否有具体信息量，还是像提纲占位；是否存在大块未使用的空白
- speaker notes 是否与页面 claim 一致，是否包含口播时真正需要说的 context

## 反模式

- **跳过 red.** 写完页面直接说「完成了」，没有运行 `deckkit check` 或没有看渲染图。
- **Tautological check.** 把 `claim` 原样复制成标题，或者用「看起来没问题」代替实际检查，导致检查永远不会指出问题。
- **绕过检查.** 为了通过检查而删除 notes、关闭 `require_notes`、缩小字号、把超长内容塞进 notes 或改成图片。
- **Horizontal slicing.** 先批量写所有文案，再批量做版式，最后统一补图。
- **只修检查不修页面.** 修改 theme 让溢出消失，却没有解决内容过多这个根因。
- **Outline Deck.** 正文页只列几个短句要点，没有机制、指标、场景或例子，读起来像大纲。应补齐实质内容，或改用表格、图表、双栏并合并页面。
- **Empty Page.** 用 section、statement 或空洞口号页面凑页数与时长，造成大面积空白。删除无信息量的页面，把时间留给有证据与对比的内容。
- **缩字填版.** 为了把内容装进版式或让页面看起来更满而缩小字号、行距或间距，甚至压到 `min_font_pt` 以下或关闭溢出检查。应拆页、合并或改用更高密度载体。
- **巨型空面板.** 在固定高度的面板（如 `metrics`、`two_column`、`process`）里只放单个短块，周围留下大面积未使用区域。补实质证据、改用匹配载体，或把该页标为有叙事理由的 quiet 页。
- **无来源证据页.** 图表、表格、指标或数据型结论没有 `source`、单位或 `caption`，或图片缺少 `alt`、`caption`、`source`。补齐来源与读者可读说明，再进入 green。

## 完成标准

- `deckkit check` 退出码为 0，或所有 warning 已解释并接受。
- `deckkit render` 生成当前页 PNG，agent 已实际查看并确认无明显视觉缺陷。
- 页面满足 ticket 的 claim、证据与 notes 要求；证据对象与来源成对出现，页面密度符合设计意图，不存在靠缩字或大片空白掩盖的空版。
- v1 workspace 中角色声明完整且合法，slide 未使用禁止视觉字段；图片 `alt`、`caption`、`source`、manifest `style`/`focus` 与 CREDITS 记录齐全。
- 如果发现新的事实、术语或不可逆决策，按 `/narrative-modeling` 更新 `GLOSSARY.md` 或 ADR。

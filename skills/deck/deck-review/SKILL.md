---
name: deck-review
description: 从固定点或当前工作区审查 deck 变更，按 Brief/Spec 与 Design/Standards 两个轴线在并行 subagents 中运行，并并排报告。
---

# Deck 双轴审查

对指定的 deck 变更做双轴 review：

- **Brief/Spec**：deck 是否忠实实现 `BRIEF.md`、`.scratch/<slug>/spec.md` 与 ticket 的要求？
- **Design/Standards**：页面是否符合 `DESIGN.md`、`theme.yaml`、spec/ticket 设计字段、项目词汇与视觉编辑标准？

两个轴线作为**并行 subagents**运行，避免互相污染 context。每个 subagent 都必须使用全新的 context window 启动。然后聚合它们的 findings。

## 流程

### 1. 确定审查范围

用户提供的任何内容都算 fixed point：commit SHA、branch、`main`、ticket 路径或当前未提交的变更。如果没有指定：

- 如果工作区是 git repo，用当前 branch 相对 `main` 的 diff；告诉用户你使用的 fixed point。
- 如果不是 git repo，审查当前 `slides/`、`theme.yaml`、`assets/` 与最近一次渲染的 `dist/png/`，并在报告中说明范围。

如果工作区是 git repo，捕获一次 diff command：

```bash
git diff <fixed-point>...HEAD --stat
git diff <fixed-point>...HEAD
git log <fixed-point>..HEAD --oneline
```

确认 fixed point 能解析，并且 diff 或当前工作区非空。错误 ref 或空变更应当在这里失败，而不是进入两个 subagent 后才失败。

### 2. 运行确定性检查与渲染

在审查前运行：

```bash
deckkit check --json
deckkit render
```

记录检查结果与 PNG 路径。如果渲染工具缺失，明确在报告中说明视觉审查受限，不能声称视觉验证通过。把这组输出交给两个 subagent 作为共享事实。

### 3. 找到 spec 来源

按以下顺序寻找：

1. 用户传入的 ticket、spec 路径或 issue reference。
2. `.scratch/<slug>/spec.md` 与 `.scratch/<slug>/issues/` 中与 branch 或变更文件匹配的 ticket。
3. `BRIEF.md`。
4. 如果找不到 spec，询问用户；用户说没有 spec 时，Brief/Spec subagent 跳过并报告 “no spec available”。

### 4. 找到 standards 来源

阅读工作区中所有记录页面应该如何做的文件，至少包括：

- `DESIGN.md`
- `theme.yaml`
- `GLOSSARY.md`
- 项目已有的视觉规范或模板说明
- `.scratch/<slug>/spec.md` 的 Slide Plan 设计列：`版式`、`视觉载体`、`构图与层级`、`素材/图表规格`、`留白与节奏`
- `.scratch/<slug>/issues/` 中对应 ticket 的 `**Design:**` 段

Design/Standards subagent 必须逐页对照渲染 PNG 与 spec 的 Slide Plan 设计列、ticket 的 `**Design:**` 段，检查版式、视觉载体、构图与层级、素材/图表规格、留白节奏是否落实。

工作区启用 `theme.yaml` 的 `visual` v1 控制面时，Design/Standards 轴线还必须检查：

- **角色选择**：每页的 `composition_role`、`rhythm_role` 与图片页的 `image_role` 是否与 claim 形态、`DESIGN.md` 角色语义一致；slide 是否残留禁止视觉字段；是否绕过角色在 `theme.yaml` 临时加一次性角色。
- **claim 可见性**：渲染 PNG 中独立 claim 槽位是否真实显示并在安全区内；`statement` 与 `quote` 的主文本是否与 claim 语义一致；`image_full` 的 title、claim、caption、source 是否都在安全区且清楚可读。
- **图片处理与风格**：`contain` 或 `cover`、`focus` 是否保住主体；所选 `style` 是否适合内容；同一 deck 的明暗、噪点与风格是否协调；`photo`、`screenshot`、`illustration` 等混用是否有 `DESIGN.md` 依据；AI 图片是否在 `CREDITS.md` 与读者可见处如实披露且未作为事实证据。
- **说明与来源**：caption 是否支撑或补充 claim；`source` 是否读者可读且可信；`image_grid` 逐项来源与 slide 级来源是否清楚对应；`alt` 是否准确描述图像内容。
- **留白与节奏**：页面是否因内容不足出现可避免的大块空白，或使用低密度页面凑页数；图片页比例、连续图片页、peak 与 quiet 的节奏是否有叙事理由。quiet 或低密度页面只有在 `BRIEF.md`、`DESIGN.md` 或 spec 设计中写明强调、转折、回顾或情绪节拍的理由时才合法。
- **密度 warning**：检查 `deckkit check` 的 `underfilled-layout` warning（内容页版心填充不足）与 `missing-source` warning（`chart`、`table`、`metrics` 等证据载体缺少来源）。这两个 warning 是 deckkit 的预期检查契约；出现时逐页核对是否改用更密集载体、补来源或合并页面，不能静默接受。
- **标注与截图**：`image_annotate` 的标注落点是否指向正确对象，图例与页面语义一致；缩略图截图是否带入旧页脚或过时内容；第 10 页是否在源页面改版后重新截图并更新标注与 `CREDITS.md`。
- **字体与渲染**：渲染结果是否使用 theme 指定字体或可接受的无衬线 fallback；出现非预期衬线 fallback、字形缺失、变形或主体裁切时判为硬阻断。
- **关闭的 warning**：`rhythm_rules` 中用 `null` 或 `false` 关闭的 warning，或其他 `deckkit check` warning，是否在 review 报告中逐条解释并明确接受。

在 repo 自己的 standards 之外，Design/Standards 轴线始终带有下面的 **smell baseline**。三条规则：

- **The repo overrides.** 已记录的 repo standard 永远优先。
- **Always a judgement call.** 每个 smell 都是带 label 的 heuristic，不是硬性违规。
- **不重复报告确定性检查。** 跳过 `deckkit check` 已经覆盖的内容；如果用户按 deck 类型在 `deck.yaml` 关闭了某条检查规则，review 必须说明关闭理由以及由此留下的判断责任。

每个 smell 按 _what it is_ -> _how to fix_ 读取：

- **Wall of Text**：一页像段落或要点过多，听众无法扫读。-> 拆页、删冗余、移到 notes，或改用图表。
- **Mystery Claim**：标题是话题，claim 是空泛口号，或页面内容不支持 claim。-> 重写 claim 为可验证断言，补证据或换掉 claim。
- **Orphan Evidence**：数据和图表没有来源、单位或时间范围。-> 补来源、单位、口径或移到附录。
- **Layout Drift**：页面使用一次性间距、字号或颜色，偏离 `theme.yaml` 与其他页。-> 回到 theme token 或设计系统。
- **Duplicate Slide**：两页表达同一个 claim。-> 合并或删除其中一页。
- **Visual Noise**：多个强调色、装饰或不相关视觉元素竞争注意力。-> 保留一个主视觉与一个强调点。
- **Unsupported Visual**：图片或图表与 claim 无关，只是装饰。-> 换成支撑 claim 的视觉，或删除。
- **Jargon Leak**：使用了 `GLOSSARY.md` 未定义、或与 canonical term 冲突的词。-> 改成术语表词汇，或更新术语表。
- **Unpaced Deck**：页数或 notes 内容明显超出 `BRIEF.md` 的时长。-> 合并页面、删减内容或调整节奏。
- **Note Drift**：speaker notes 与页面 claim 不一致，或只是把页面文字读一遍。-> 重写 notes，让它补充口播所需的 context 与过渡。
- **Outline Page**：页面只有短句要点清单，缺少机制、指标、案例或对比，读起来像提纲而不是完整论证。-> 补充具体内容，改用表格、图表、双栏或密集要点；内容不够时合并页面或重写 claim。
- **Tiny Type Fill**：为了把内容塞进版式、消除空版或通过检查而缩小字号、行距或间距。-> 恢复 theme 字号与间距，改用拆页、合并、更高密度载体或删减内容。
- **Uncited Evidence**：图表、表格、指标或数据型结论没有读者可读的 `source`、单位或 `caption`。-> 补齐来源与口径；无法提供来源则换证据或降级 claim。
- **Empty Layout**：内容页存在大面积未使用区域，或只有单个短块放在大面板里，内容只使用了一部分版式区域，通常由内容过少、误用 section/statement、空泛口号或固定几何造成。-> 补齐实质内容或改用更密集的载体（指标、表格、图表、流程、卡片），合并页面或删除无信息量的页面。只有 `DESIGN.md` 或 spec 明确写明叙事理由并标注为 quiet 的强调、转折、回顾或情绪页才可保留舒展留白；不能用缩小字号或堆叠空白掩盖空版。若 `deckkit check` 报 `underfilled-layout` 或 `missing-source`，必须在报告中处理或解释。
- **Missing Design Decision**：内容页在 spec 的 Slide Plan 设计列或 ticket `**Design:**` 段缺字段、仍为 `待设计`，或只有 `未设计（遗留 spec）`。-> 回到 `/design-deck` 补齐五列设计，再同步更新 ticket。
- **Design Mismatch**：渲染页面偏离 spec/ticket 声明的设计，版式、视觉载体、构图与层级、素材/图表规格、留白节奏中至少一项未落实。-> 按声明设计修改页面，或先更新 spec 设计列与 ticket，再重新渲染核对。

### 5. 并行启动两个 subagents

把两个 subagent 调用一起发出，并聚合返回的报告。

**Brief/Spec subagent prompt** 包含：

- 审查范围与 diff command（如果有）或工作区文件列表。
- `BRIEF.md`、spec 与相关 ticket 的完整内容或路径。
- `deckkit check` 的结果与 PNG 路径列表。
- Brief："Report: (a) requirements the brief or spec asked for that are missing or partial; (b) content in the slides that wasn't asked for (scope creep); (c) claims that look present but are unsupported or wrong; (d) timing or audience mismatches. Quote the spec or brief line for each finding. Under 400 words."

**Design/Standards subagent prompt** 包含：

- 审查范围与变更文件列表。
- `DESIGN.md`、`theme.yaml`、`GLOSSARY.md` 的路径或内容，以及 `assets/manifest.yaml`、`assets/CREDITS.md` 在需要时用于核对风格、素材与授权。
- `.scratch/<slug>/spec.md` 的 Slide Plan 设计列与对应 ticket 的 `**Design:**` 段路径或内容。
- 上面的 smell baseline、v1 角色/claim/图片/节奏/标注/字体检查清单全文；subagent 没有其他方式读取它。
- `deckkit check` 结果与 PNG 路径列表；要求它实际查看 PNG，并逐页对照 spec/ticket 声明的设计，检查版式、视觉载体、构图与层级、素材/图表规格、留白节奏是否落实。
- Brief："Report, per slide where relevant, (a) every place the deck violates a documented standard or the design declared in the spec/ticket: cite the standard, spec row, or ticket line; and (b) any baseline smell you spot: name it and point to the slide or PNG. Check every rendered PNG against the declared layout, visual carrier, composition and hierarchy, asset/chart spec, and whitespace rhythm; flag `Missing Design Decision` and `Design Mismatch`. For visual v1 workspaces also check role semantic fit, claim visibility, image fit/focus/style consistency, AI disclosure, caption/source readability, annotation placement, thumbnail stale chrome, font fallback, and explanations for disabled or accepted check warnings. Distinguish hard violations from judgement calls: documented-standard breaches can be hard, but baseline smells are always judgement calls, and a documented repo standard overrides the baseline. Skip anything `deckkit check` enforces. Under 400 words."

### 6. 汇总

在 `## Brief / Spec` 和 `## Design / Standards` 标题下展示两个报告，可原样或轻微清理。**不要**合并或重新排序 findings；两个轴线刻意保持分离。

最后用一行总结：每个轴线的 findings 总数，以及每个轴线内最严重的问题（如果有）。不要跨轴线选一个总冠军。

## 为什么是两条轴线

一份 deck 可能通过其中一个轴线，但失败在另一个：

- 页面符合所有视觉标准，但讲错了内容或偏离受众目标：**Design pass, Brief/Spec fail.**
- 内容完全符合 brief 和 spec，但版式混乱、溢出或违反品牌规范：**Brief/Spec pass, Design fail.**

分开报告能避免一个轴线掩盖另一个轴线。

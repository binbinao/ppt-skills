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
- **Empty Layout**：页面存在大面积空白，内容只使用了一部分版式区域，通常由内容过少、误用 section/statement 或空泛口号造成。-> 补齐实质内容或改用高密度版式，删除无信息量的页面。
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
- `DESIGN.md`、`theme.yaml`、`GLOSSARY.md` 的路径或内容。
- `.scratch/<slug>/spec.md` 的 Slide Plan 设计列与对应 ticket 的 `**Design:**` 段路径或内容。
- 上面的 smell baseline 全文；subagent 没有其他方式读取它。
- `deckkit check` 结果与 PNG 路径列表；要求它实际查看 PNG，并逐页对照 spec/ticket 声明的设计，检查版式、视觉载体、构图与层级、素材/图表规格、留白节奏是否落实。
- Brief："Report, per slide where relevant, (a) every place the deck violates a documented standard or the design declared in the spec/ticket: cite the standard, spec row, or ticket line; and (b) any baseline smell you spot: name it and point to the slide or PNG. Check every rendered PNG against the declared layout, visual carrier, composition and hierarchy, asset/chart spec, and whitespace rhythm; flag `Missing Design Decision` and `Design Mismatch`. Distinguish hard violations from judgement calls: documented-standard breaches can be hard, but baseline smells are always judgement calls, and a documented repo standard overrides the baseline. Skip anything `deckkit check` enforces. Under 400 words."

### 6. 汇总

在 `## Brief / Spec` 和 `## Design / Standards` 标题下展示两个报告，可原样或轻微清理。**不要**合并或重新排序 findings；两个轴线刻意保持分离。

最后用一行总结：每个轴线的 findings 总数，以及每个轴线内最严重的问题（如果有）。不要跨轴线选一个总冠军。

## 为什么是两条轴线

一份 deck 可能通过其中一个轴线，但失败在另一个：

- 页面符合所有视觉标准，但讲错了内容或偏离受众目标：**Design pass, Brief/Spec fail.**
- 内容完全符合 brief 和 spec，但版式混乱、溢出或违反品牌规范：**Brief/Spec pass, Design fail.**

分开报告能避免一个轴线掩盖另一个轴线。

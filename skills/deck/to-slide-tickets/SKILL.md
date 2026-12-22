---
name: to-slide-tickets
description: 把 deck spec、计划或当前对话拆成可独立构建和验证的逐页任务，写明图片资产需求与 blockers，并写入本地 issues 目录。
disable-model-invocation: true
---

# 拆成逐页任务

把 deck spec 或当前对话拆成一组 **slide tickets**。每个 ticket 是一个可独立构建和验证的垂直切片，并标明开始之前必须完成的前置任务。

## 流程

1. **收集上下文。** 读取 `.scratch/<slug>/spec.md`、`BRIEF.md`、`GLOSSARY.md`、`DESIGN.md` 和 `theme.yaml`。如果 spec 不存在，先建议用户运行 `/to-deck-spec`。如果用户直接传入计划，完整阅读它。检查 spec 是否包含 Slide Plan 设计列；遗留 spec 与仍为 `待设计` 的行在第 3 步处理。

2. **探索工作区（可选）。** 查看现有 `slides/`、`assets/` 与 `assets/CREDITS.md`，避免 ticket 重复已有工作或遗漏素材依赖。使用项目术语表和 ADR 中的词汇。

3. **起草垂直切片。** 把工作拆成 slide-level 垂直切片：

<vertical-slice-rules>

- 一个 ticket 交付一张完整 slide，或一组共享同一个 claim、总时长不超过 2 分钟的紧密序列
- 每个 ticket 都包含内容、claim、speaker notes、所需素材与验证方式，完成后可以独立渲染和目检
- 图片页 ticket 要写明资产路径、素材规格（比例、最低分辨率、裁剪焦点、标注点与获取方式）、来源登记、`alt` 与 `caption` 要求
- 不要按技术图层拆任务（例如先写全部文字、再统一做版式、最后补图）
- 依赖关系只记录真正会阻止开始的 ticket，例如 design token 初始化、research 产出、图片或数据素材、前置页面提供的叙事上下文
- 需要先补的证据或素材排在消费它的页面之前
- 需要新图片素材但尚未获得联网搜索、AI 生图或人工截图授权时，把获取素材标为 blocker，或把已授权的前置获取步骤明确写进 ticket；不要假设 builder 可以自行联网、生图或伪造素材
- 每个 ticket 的 **Design:** 段从 spec 的 Slide Plan 原样复制五列设计字段，不重新发明设计决策；素材规格中的图片策略与限制原样保留

</vertical-slice-rules>

检查设计字段：

- 如果 spec 的 Slide Plan 没有设计列（五列都不存在），按遗留 spec 处理：ticket 的 `**Design:**` 段写 `未设计（遗留 spec）`，不阻断拆分。
- 如果 spec 有设计列，但任一内容页（`type` 不是 `title`、`section`、`closing`）的 `版式`、`视觉载体`、`构图与层级`、`素材/图表规格` 或 `留白与节奏` 仍为 `待设计` 或为空，先向用户发出警告，列出页面与缺失字段，并询问是返回 `/design-deck` 补齐还是在确认后按现状继续。只有用户确认继续后才写入 tickets；确认后原样复制 `待设计`，不要自行补设计。

为每个 ticket 标明 **blockers**。没有 blockers 的 ticket 可以立即开始。

4. **向用户快速确认。** 把建议的拆分列成编号清单。每项包含：

- **标题**：简短描述性名称
- **Slide**：页号、文件名与 slide 类型
- **Claim**：这一页要让听众记住的断言
- **Design**：五列设计摘要，或 `待设计` / `未设计（遗留 spec）`
- **Blocked by**：前置 ticket（如有）
- **交付结果**：完成后能看到或验证什么

询问用户：

- 粒度是否合适，太粗还是太细？
- blockers 是否正确，每项是否只依赖真正会阻止它开始的 ticket？
- 是否应该合并或拆分 ticket？

根据反馈调整，直到用户批准。

5. **写入 tickets。** 在 `.scratch/<slug>/issues/` 下每个 ticket 一个文件，按依赖顺序从 `01` 编号，blockers 优先。使用下面的模板。

<local-ticket-template>

# <NN>: <Ticket title>

**Claim:** <这一页要让听众记住或相信的断言>

**Slide:** `slides/<NN>-<slug>.md`（`type: <slide type>`）

**Design:**
- 版式：<原样复制>
- 视觉载体：<原样复制>
- 构图与层级：<原样复制>
- 素材/图表规格：<原样复制>
- 留白与节奏：<原样复制>

**What to build:** 按 **Design:** 中的版式与视觉载体构建页面，从听众视角说明这一页完成后能传达什么，包含必要的视觉、证据、具体机制/指标/场景与 speaker notes 要点；不要把“写几条短句”当作完成标准。图片页要写清资产路径、`assets/CREDITS.md` 登记、`alt` 与 `caption`、`source`、`fit`/`focus` 或标注点要求，并说明需要新素材时是先复用现有 `assets/` 还是按已授权的前置步骤获取。

**Blocked by:** 前置 ticket 的编号和标题，或 “无（可立即开始）”。

**Status:** ready-for-agent

验收标准：

- [ ] frontmatter 含 `type`、`title`、`claim`、`notes`（标题、章节、结语页按格式要求）
- [ ] 正文符合 `/claim-first` 的 `SLIDE-FORMAT.md`
- [ ] `deckkit check` 退出码为 0
- [ ] 版式与视觉载体已按 **Design:** 落地
- [ ] `deckkit render` 生成该页 PNG，目检无溢出、截断或错位，且实际页面与 **Design:** 一致
- [ ] speaker notes 与这一页的 claim 一致
- [ ] 引用的证据或素材在 spec、research notes 或 `assets/` 中可追溯
- [ ] 图片资产位于 `assets/`，并在 `assets/CREDITS.md` 登记；条目字段符合 `web-search`、`ai-generated`、`manual` 或 `reuse` 的必填要求
- [ ] 每张图片都写了 `alt` 与 `caption`，需要时写明 `source`、`fit`/`focus` 或归一化标注点
- [ ] AI 图片记录 provider、model、prompt 与 limitations，且未当作事实证据；未伪造素材或生成记录
- [ ] 渲染 PNG 目检确认图片无拉伸、溢出、截断或错位，cover 裁剪焦点与截图标注位置正确
- [ ] 正文页包含具体机制、指标、场景或对比，不是短句提纲，也没有大面积空白

</local-ticket-template>

如果用户配置了真实 issue tracker，把每个 ticket 发布为 issue，并用原生依赖或 `Blocked by` 记录依赖。发布顺序保持 blockers 优先。本步骤只发布 tickets，不开始构建。

如果 spec 是遗留格式、没有设计列，把 ticket 的整个 Design 段写成 `**Design:** 未设计（遗留 spec）`；否则把 spec 的五列设计字段原样复制到 `**Design:**` 段。

不要修改父 spec。完成标准：用户批准拆分，ticket 文件已写入，且每个 ticket 都包含 claim、slide 类型、Design 段与验收标准。

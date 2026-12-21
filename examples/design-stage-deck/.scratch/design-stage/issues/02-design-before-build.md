# 02: 设计判断要在构建前完成

**Claim:** 提前定下视觉载体，能减少页面返工

**Slide:** `slides/02-design-before-build.md`（`type: image_text`）

**Design:**
- 版式：左图右文 42:58，标题在顶部，右侧四条减少返工的理由
- 视觉载体：图片
- 构图与层级：左侧四步设计流程为主视觉，右侧说明设计前置如何减少返工
- 素材/图表规格：assets/design-flow.png，PNG，中文四步设计流程示意
- 留白与节奏：标准

**What to build:** 按 **Design:** 中的版式与视觉载体构建图文页，左侧放入 `assets/design-flow.png` 四步流程示意，右侧用四条说明逐一解释为什么先设计再构建；为图片提供准确 `alt` 与 `caption`。

**Blocked by:** 无（可立即开始）

**Status:** ready-for-agent

验收标准：

- [ ] frontmatter 含 `type`、`title`、`claim`、`notes`
- [ ] 正文符合 `/claim-first` 的 `SLIDE-FORMAT.md`
- [ ] `deckkit check` 退出码为 0
- [ ] 版式与视觉载体已按 **Design:** 落地
- [ ] `deckkit render` 生成该页 PNG，目检无溢出、截断或错位，且实际页面与 **Design:** 一致
- [ ] speaker notes 与这一页的 claim 一致
- [ ] 引用的证据或素材在 spec、research notes 或 `assets/` 中可追溯
- [ ] 正文页包含具体机制、指标、场景或对比，不是短句提纲，也没有大面积空白

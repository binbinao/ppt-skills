# 04: 设计阶段按四步推进

**Claim:** 每一步都留下可核对的产物

**Slide:** `slides/04-four-steps.md`（`type: process`）

**Design:**
- 版式：纵向四步编号流程，圆点连接线串联节点，节点文本左对齐
- 视觉载体：图示
- 构图与层级：编号圆点建立自上而下的阅读顺序，步骤标题第二层级，短说明在标题下方
- 素材/图表规格：无，纵向四步流程
- 留白与节奏：标准

**What to build:** 按 **Design:** 中的版式与视觉载体构建纵向四步流程页，步骤覆盖确认输入、生成方向、写回主题与确认设计，每一步用一行短说明写清留下的产物。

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

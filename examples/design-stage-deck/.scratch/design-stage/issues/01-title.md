# 01: 先把设计写进 spec，再构建页面

**Claim:** 封面，可省略

**Slide:** `slides/01-title.md`（`type: title`）

**Design:**
- 版式：全幅标题居左，左侧强调条作锚点，短副标题在下
- 视觉载体：纯文字
- 构图与层级：主标题为第一层级，副标题第二层级，其余留白
- 素材/图表规格：无
- 留白与节奏：舒展

**What to build:** 按 **Design:** 中的版式与视觉载体构建标题页，写清主题与副标题，让开场在一句话内说明这份示例要讲什么；保证 speaker notes 交代 7 页的整体路线。

**Blocked by:** 无（可立即开始）

**Status:** ready-for-agent

验收标准：

- [ ] frontmatter 含 `type`、`title`、`notes`
- [ ] 正文符合 `/claim-first` 的 `SLIDE-FORMAT.md`
- [ ] `deckkit check` 退出码为 0
- [ ] 版式与视觉载体已按 **Design:** 落地
- [ ] `deckkit render` 生成该页 PNG，目检无溢出、截断或错位，且实际页面与 **Design:** 一致
- [ ] speaker notes 与这一页的主题一致
- [ ] 引用的证据或素材在 spec、research notes 或 `assets/` 中可追溯

# 07: 先把设计写进 spec，再构建页面。

**Claim:** 结语

**Slide:** `slides/07-closing.md`（`type: closing`）

**Design:**
- 版式：全幅短句居左，副句在下方，保持大留白
- 视觉载体：纯文字
- 构图与层级：短句为主断言，副句为补充，不增加装饰
- 素材/图表规格：无
- 留白与节奏：舒展

**What to build:** 按 **Design:** 中的版式与视觉载体构建结语页，用一句话收束“先把设计写进 spec，再构建页面”，副句点明把五列设计字段写入 spec 并带入 ticket 的行动；notes 给出可执行的下一步。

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

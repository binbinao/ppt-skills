# 06: 把设计字段变成可验证的约束

**Claim:** spec 声明设计，ticket 与评审逐项核对

**Slide:** `slides/06-contract-to-review.md`（`type: two_column`）

**Design:**
- 版式：60:40 双栏面板，左侧设计声明 60%，右侧评审落点 40%
- 视觉载体：对比
- 构图与层级：左右两栏形成声明与核对的对照，左栏为主，右栏为检查清单
- 素材/图表规格：无，panel 双栏
- 留白与节奏：标准

**What to build:** 按 **Design:** 中的 60:40 双栏面板构建对比页，左栏列出 spec 中的设计声明，右栏列出 ticket 与双轴评审的核对动作，说明设计字段如何变成可验证的约束。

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

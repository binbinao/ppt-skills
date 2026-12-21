# 03: 三份约定先于页面文件

**Claim:** 视觉方向、版式规则与检查配置必须同步落盘

**Slide:** `slides/03-three-decisions.md`（`type: cards`）

**Design:**
- 版式：三栏等宽卡片，标题在顶部，卡片间用等宽间距
- 视觉载体：图示
- 构图与层级：三张卡片并列为第一层级，标题突出，正文说明每份约定的职责
- 素材/图表规格：无，三栏卡片
- 留白与节奏：标准

**What to build:** 按 **Design:** 中的版式与视觉载体构建三栏卡片页，分别说明 DESIGN.md、theme.yaml 与 deck.yaml 的职责，让听众理解三份约定为什么必须同步落盘。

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

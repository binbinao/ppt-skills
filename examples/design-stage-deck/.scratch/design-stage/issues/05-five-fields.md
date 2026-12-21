# 05: 设计契约包含五个字段

**Claim:** 五列设计字段，把视觉决策拆成可核对的约束

**Slide:** `slides/05-five-fields.md`（`type: metrics`）

**Design:**
- 版式：三列等宽指标面板，左侧强调条，数值最大，标签其次，说明最小
- 视觉载体：数字
- 构图与层级：三个指标并排，数值为第一层级，标签为第二层级，底部保留来源行
- 素材/图表规格：5 列、2 到 3 个方向变体、1 次用户确认；来源为仓库契约
- 留白与节奏：紧凑

**What to build:** 按 **Design:** 中的版式与视觉载体构建三列指标页，用三个数字说明五列设计字段、方向变体数量与用户确认次数，并填写 `caption` 与 `source` 说明读法和来源。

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

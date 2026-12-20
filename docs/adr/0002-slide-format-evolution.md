# 0002: Slide format 采用向后兼容的格式扩展与共享检查契约

- **Date:** 2026-12-20
- **Status:** accepted

## Context

在实际构建 deck 时，现有 slide format 暴露出几类摩擦：

- 5 列中文表格使用两个栏位的字号，列宽固定，长单元格只能靠目检发现断行或溢出。
- 图表与表格无法在格式里声明数据来源与单位，只能把来源写进标题或 speaker notes。
- `deckkit check` 的多数规则仍写死在代码里，不同时长的 deck 无法用配置落实更严格的规则。
- 检查与渲染在个别文本区域使用了不同的字号与几何，标题或次级要点可能在检查通过后溢出或低于最小字号。
- 字体是否存在依赖本机环境，把这种检查放进 `deckkit check` 会让结果随平台漂移。

## Decision

1. **向后兼容优先。** Slide format 只做 additive 扩展：新增字段与 theme token 全部可选，旧 deck 不改也能通过检查；不新增 slide 类型、不增加列宽覆盖字段、不引入新渲染后端或独立 `deckkit` 子命令。
2. **表格获得独立 token 与共享布局估算。** 新增可选 `sizes.table`，缺省回退 `sizes.column`；检查器与渲染器共享表格行高估算，新增 `table-overflow` error；单元格长度检查改用宽度估算；支持 Markdown 列对齐标记。
3. **视觉元数据进入格式。** `table` 与 `chart` 支持可选 `caption` 与 `source`，渲染为视觉下方一行 muted 小字；`image` 支持可选 `alt`，写入 PPTX 图片的 `descr`，缺失时回退 `caption`。缺失这些字段不新增 warning，由模板示范与 review 落地。
4. **图表数值格式与坐标轴可声明。** `chart` 支持可选 `unit`、`x_label`、`y_label` 与 `number_format`；缺省保留数据的小数位与百分号显示；`unit` 显示在数值轴标题上，不重复加到每个数据标签。
5. **检查规则可配置。** `deck.yaml` 的 `checks` 支持 `max_bullets`、`max_table_rows`、`max_table_cell_chars`、`max_title_lines`；字段缺省取默认值，`false` 或 `null` 关闭，数字覆盖阈值；`max_bullets` 默认 6，且 `bullets` 与 `two_column` 都按整页列表项合计计数。
6. **检查与渲染共享几何。** 标题、段落、表格与列表的溢出估算按 slide 类型使用真实渲染字号与区域；二级 bullet 字号下限遵循 `min_font_pt`，不再硬编码 12。
7. **字体探测属于初始化环境。** 本机字体可用性由 `setup-deck-skills` 与 `deckkit init` 的模板说明处理；`deckkit check` 只校验字体字段是非空字符串。
8. **模板示范新字段，showcase 保持旧格式。** 更新 `deckkit init` 模板的 `theme.yaml`、`DESIGN.md` 与示例 slide；`examples/showcase-deck` 保持不变，作为向后兼容回归样本。

## Consequences

- 旧 deck 和工作区模板不需要迁移；新字段按需采用。
- `claim-first/SLIDE-FORMAT.md`、模板文档与 `tests/` 必须随实现同步更新。
- 表格检查能提前拦截溢出，但列宽仍自动均分，复杂跨列表格仍可能需要拆页或减少列数。
- 缺失 `source` 或 `alt` 不会阻断构建，依赖 `/deck-review` 与模板示范保证质量。
- 字体问题仍可能出现在 `deckkit check` 之外，依赖初始化阶段的探测与记录。

## Alternatives considered

- **严格默认并立即警告缺失 source 与 alt：** 会让现有 deck 突然出现 warning，违反向后兼容目标。
- **为表格增加列宽声明或自动列宽求解：** 能解决断行，但扩大格式接口与渲染复杂度；先以独立字号 token 与溢出检查解决，等真实需求重复出现再评估。
- **新增 `deckkit doctor` 做字体探测：** 提供集中诊断入口，但本次约定不新增 CLI 命令；字体探测归入 setup skill 更符合当前工作流。
- **把自定义检查写进每个 deck 的脚本：** 灵活但难以复用；把常见规则收进 `deck.yaml` 的 `checks` 更容易测试与共享。

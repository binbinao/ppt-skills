---
name: to-deck-spec
description: 把当前对话与 BRIEF.md 综合成 deck spec，写入 .scratch/<slug>/spec.md；不做访谈。
disable-model-invocation: true
---

# 生成 Deck Spec

这个 skill 综合当前 conversation context、`BRIEF.md` 和工作区理解，产出可构建的 deck spec。**不要**访谈用户，只综合你已经知道的内容。

## 流程

1. **收集上下文。** 完整阅读 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`docs/adr/`、`theme.yaml`，以及对话中提到的 research notes 或素材。如果有文档缺失，先指出缺口，不要编造。

2. **确认 seams。** 这份 deck 的验证 seams 默认是：
   - 确定性检查：`deckkit check`（frontmatter、claim、notes、溢出、对比度、素材存在、页数）
   - 视觉 seam：`deckkit render` 生成的 PNG，由 agent 或人目检
   - 判断性评审：`/deck-review` 的 Brief/Spec 与 Design/Standards 双轴

   如果这个 deck 需要额外的确定性检查（例如特定数据必须带来源、图表单位必须出现），在写 spec 前用一小段话向用户确认。不要发明无法执行的检查。

3. **写 spec。** 写到 `.scratch/<slug>/spec.md`，slug 使用简短的 kebab-case 或项目现有命名约定。使用下面的模板。

<spec-template>

## Audience & Occasion

受众、场合、时长、交付形式，以及结束时希望听众记住或采取的行动。

## Problem & Goal

从听众视角描述这份 deck 要解决的问题，以及希望带来的变化。

## Throughline

一句话 throughline。听众只记住一句话时，应该是这一句。它必须是一个断言，不是话题。

## Narrative Arc

按顺序列出章节、每章目的、大约用时。例如：

1. 现状与代价（2 分钟）
2. 关键洞察（3 分钟）
3. 方案与证据（4 分钟）
4. 下一步与请求（1 分钟）

## Slide Plan

| 页 | 标题 | Claim | 类型 | 版式 | 视觉载体 | 构图与层级 | 素材/图表规格 | 留白与节奏 | 证据 | Notes 要点 | 分钟 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ... | 封面，可省略 | title | 待设计 | 待设计 | 待设计 | 待设计 | 待设计 | ... | ... | 0.5 |

要求：

- 每一页的 Claim 是一个可被反驳或记住的断言，不是话题。
- 类型必须是 `/claim-first` 的 `SLIDE-FORMAT.md` 支持的类型之一。
- 正文页要写清具体机制、指标、场景、案例或对比；不要把 slide plan 写成短句提纲。
- `section`、`statement`、`quote`、`big_number` 等低密度页面合计不超过总页数的 10% 到 15%；不要用它们凑页数或时长。
- 关键主张必须对应到证据、数据或 demo 来源。
- `版式`、`视觉载体`、`构图与层级`、`素材/图表规格`、`留白与节奏` 五列先全部填 `待设计`，留给 `/design-deck` 填写；不要自行猜测版式或视觉载体。
- 所有页的时间总和不超过 `BRIEF.md` 中的演讲时长。

## Evidence & Sources

已确认的数据、案例、demo、图片、研究文件路径或 URL。标注来源与是否需要补 research。

## Design & Constraints

主题与品牌约束、语言要求、术语要求、可访问性要求、必须包含或禁止的内容。

## Acceptance Criteria

- [ ] `deckkit check` 退出码为 0
- [ ] `deckkit render` 生成全部页面 PNG，并逐页目检
- [ ] `/deck-review` 的 Brief/Spec 轴通过
- [ ] `/deck-review` 的 Design/Standards 轴通过
- [ ] 总时长与页数符合 BRIEF
- [ ] 正文页包含具体机制、指标、场景或对比，不呈现为提纲，也没有大面积空白

## Out of Scope

明确不包含的内容。

## Further Notes

其他约束或已知风险。

</spec-template>

4. **自检。** 写完后检查：有没有 TBD、未确认的假设、自相矛盾的页数或时长、没有证据的强 claim、超出支持能力的 slide 类型、只有短句提纲或大面积空白的正文页、用低密度页面凑时长的倾向。直接修复这些问题。无法从已有信息解决的，列在 `Further Notes` 并明确告诉用户。

5. **停止。** 只产出 spec，不写 tickets，不写 slide 文件。向用户报告 spec 路径，简要说明任何风险，并建议下一步运行 `/design-deck` 选择视觉方向并填写逐页设计，之后再用 `/to-slide-tickets` 拆分。

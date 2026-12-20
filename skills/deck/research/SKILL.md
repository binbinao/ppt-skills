---
name: research
description: 对照高可信一手来源调研演示所需事实，并把带引用的发现保存为工作区中的 Markdown 文件。适用于用户需要核实数据、收集案例、确认行业事实，或把阅读工作委托给后台代理时。
---

# Research

启动一个使用**全新 context window** 的 **background agent** 做 research，这样你可以在它阅读时继续工作。

它的工作：

1. 对照 **primary sources** 调研问题：官方文档、原始报告、统计数据、论文、第一方公告或可核查的公开数据，而不是二手解读。每个 claim 都要追溯到拥有该事实的 source。
2. 把 findings 写入工作区中的 Markdown 文件，例如 `.scratch/<slug>/research/<topic>.md`。如果项目已有 notes 约定，遵循现有约定。
3. 为每个 claim 标注来源 URL 或文件路径、发布日期与访问日期。区分 **fact**、**interpretation** 与 **unknown**。
4. 对无法从 primary source 验证的内容，明确标为未验证，不要编造引用或数字。
5. 报告文件路径与最关键的 3 到 5 条发现，以及哪些主张仍缺证据。

## 在 deck flow 中的位置

- 调研结果通常喂给 `/to-deck-spec`、`/to-slide-tickets` 或 `/source-visuals`。
- 研究提供思考材料，不取代 `/grill-with-brief` 的决策访谈。
- 引用中如果出现新的专有名词或口径，交给 `/narrative-modeling` 更新 `GLOSSARY.md`。

完成标准：调研文件存在，每个事实有可追溯来源，未验证项被明确标记，调用者能据此写 spec 或 ticket。

# ADR 格式

```markdown
# NNNN: <简短决策标题>

- **Date:** YYYY-MM-DD
- **Status:** proposed | accepted | superseded

## Context

为什么现在必须做这个决定？受众、约束、证据或风险是什么？

## Decision

决定了什么？用可执行的陈述句写清楚。

## Consequences

这个决定带来的好处、代价、后续约束，以及什么情况下需要重新审视。

## Alternatives considered

考虑过的其他选项，以及为什么没有选。
```

编号从 `0001` 开始递增。一条 ADR 只记录一个决定。决策被推翻时保留原文，把 status 改为 `superseded` 并链接新 ADR。

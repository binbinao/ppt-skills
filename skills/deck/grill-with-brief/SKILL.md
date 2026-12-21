---
name: grill-with-brief
description: 用持续访谈打磨演示需求，并把受众、目标、约束与术语写入 BRIEF.md、GLOSSARY.md 和 ADR。
disable-model-invocation: true
---

# 带着 Brief 做访谈

通过持续访谈达成共同理解，并用工作区文档留下痕迹。这个 skill 是 `/grilling` 的 stateful wrapper。

## 流程

1. **确认工作区。** 检查当前目录是否有 `deck.yaml` 与 `BRIEF.md`。没有的话，建议用户先运行 `/setup-deck-skills`。读取已有的 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`docs/adr/` 和 `.scratch/` 下的 research notes，不要重复询问已经记录的事实。

2. **运行 `/grilling`。** 把演示需求映射成 design tree，按 frontier 逐轮提问。需要覆盖的分支至少包括：
   - 受众：谁在听、他们已经知道什么、他们关心什么
   - 场合与目标：在什么场合讲、结束时希望听众记住哪一句话、希望他们采取什么行动或做什么决定
   - 内容范围：必须覆盖什么、明确不覆盖什么；正文页要覆盖哪些具体机制、指标、案例或对比
   - 信息密度与版式：是否限制 section、statement 等低密度页面数量；是否明确禁止提纲式页面与大面积空白
   - 证据：关键主张依赖哪些数据、案例或 demo，哪些证据还不存在
   - 时长与节奏：演讲多少分钟、问答多少分钟、页数上限
   - 交付形式：现场演讲、异步阅读、handout、speaker notes
   - 约束：品牌模板、字体、语言、术语、法务或保密要求
   - 成功标准：什么样的 deck 算完成

3. **事实自己找。** 能从文件、现有 deck、网络或 repo 找到的 fact，派一个使用全新 context window 的 subagent 去查，不要问用户。只有 decisions 属于用户。

4. **维护叙事模型。** 调用 `/narrative-modeling` 的纪律：模糊或过载用语立即指出并确认 canonical term；把难逆转的决策写入 ADR，例如叙事结构、是否使用公司模板、claim-first 的标题风格。术语写进 `GLOSSARY.md`。

5. **就地更新 `BRIEF.md`。** 每当一个关键 decision 敲定，就更新对应章节，不等待访谈结束。不要替用户填写未确认的假设。

6. **判断下一步。**
   - 如果某个问题需要可运行的答案（故事顺序、版式、视觉对比），建议 `/storyboard`。
   - 如果 effort 巨大且模糊，超出单个 session，转 `/deck-wayfinder`。
   - 否则在 frontier 为空、用户确认已达成共同理解后，按顺序建议下一步：`/to-deck-spec` → `/design-deck` → `/to-slide-tickets`。

## 完成标准

- `BRIEF.md` 中的受众、场合、目标、throughline、时长、约束、成功标准都有明确答案，没有未决的空白项。
- `GLOSSARY.md` 和必要的 ADR 已更新。
- 用户明确确认共同理解。不要在没有确认前开始写 slide。

不要在这个 skill 中写 `slides/` 或生成 pptx。

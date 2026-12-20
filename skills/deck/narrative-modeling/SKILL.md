---
name: narrative-modeling
description: 打磨演示的受众、消息、术语与主张；维护 BRIEF.md、GLOSSARY.md，并把难逆转的叙事或格式决策记录为 ADR。适用于讨论演示措辞、修改 GLOSSARY.md 或记录演示决策时。
---

# 叙事建模

在访谈、写 spec 和构建页面时主动维护演示的 narrative model。这是 active discipline：挑战含糊术语、用具体受众场景压力测试 claim，并在概念成形时写入文档。

## 文件结构

```text
/
├── BRIEF.md             # 受众、场合、目标、throughline、约束
├── GLOSSARY.md          # 术语、含义、不要这样说
├── DESIGN.md            # 视觉约定
├── docs/
│   └── adr/
│       ├── 0001-claim-first-titles.md
│       └── 0002-use-corporate-template.md
└── slides/
```

按需懒创建文件：只有出现内容要写时才创建 ADR 或术语条目。ADR 格式见 [ADR-FORMAT.md](ADR-FORMAT.md)。

## Session 期间

### 对照术语表质询

当用户或 slide 文本使用的术语与 `GLOSSARY.md` 冲突时，立即指出并确认哪一个正确。例如：“术语表把 cancellation 定义为 X，你现在似乎指 Y，是哪一个？”

### 打磨模糊用语

当用户使用模糊或过载术语时，提出精确的 canonical term。例如：“你说 customers，指的是付费客户、试用用户，还是内部团队？他们的痛点和证据不同。”把 resolved term 写进 `GLOSSARY.md` 的「术语」「含义」「不要这样说」三列。

### 用具体场景压力测试 claim

讨论消息时，发明具体的听众场景来测试 claim 是否成立：

- 如果听众只看到这一页，他们会记住什么？会不会理解反了？
- 这个 claim 被哪条证据支持？如果没有证据，它应该降级为假设还是删除？
- 听众在听到这句话后，最可能提出的反对意见是什么？

把经不起压力的 claim 改成可验证断言，或标为待补证据。

### 与证据交叉对照

当用户或 slide 声称某个数字、案例或结论时，检查 research notes、`assets/CREDITS.md` 或提供的数据是否支持。发现矛盾时指出，不要默默改写。

### 维护 `BRIEF.md`

把确认的受众、场合、目标、throughline 与约束写进 `BRIEF.md`。不要替用户填写尚未确认的内容。

### 记录 ADR

以下类型的决策应当写成 ADR：

- 叙事结构与顺序（例如 SCQA、问题-方案-收益）
- 标题风格（claim-first 还是 topic-first）
- 是否使用、或在多大程度上偏离公司模板
- 语言、术语与数据口径
- 对外承诺或难以撤回的内容

### 就地更新

每次解决一个术语或决策，立即更新文件，不要等 session 结束。保持 `GLOSSARY.md` 精简，只保留对当前演示真正有影响的术语。

## 完成标准

- 新出现的模糊术语要么被解决并写入术语表，要么明确标为 open question。
- 关键 claim 有证据或明确标注缺口。
- 不可逆决策有对应 ADR，并说明 alternatives。

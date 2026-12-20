---
name: improve-deck-system
description: 扫描现有 deck、模板库或 deckkit 工作区，找出 deepening opportunities：重复的一次性版式、缺失的 token、浅层 slide 类型与检查缺口。
disable-model-invocation: true
---

# 改进 Deck 系统

这不是 feature work，而是维护 deck 的 **environment**，让它和 agent 都更容易工作。

## 流程

1. **探索范围。** 阅读 `slides/`、`theme.yaml`、`DESIGN.md`、`docs/adr/`、`assets/`、`deckkit/` 的 layout 与 checks 代码，以及 `.scratch/` 中的 spec、tickets 与 retro 记录。如果有多个示例 deck 或模板，逐一查看。

2. **寻找 deepening opportunities。** 使用 `/deck-design` 的词汇，寻找以下信号：
   - 多个页面重复出现同一种手工版式调整，说明缺少 layout primitive 或 token
   - slide 文件中出现本应由 theme 管理的颜色、字号或间距
   - 同一类内容被强行塞进 `bullets` 或图片，说明需要新的 slide 类型或更好的 body 语法
   - `deckkit check` 反复漏掉同一类机械错误
   - 溢出估算与渲染几何不一致，或者检查规则散落在多个 skill 文档中
   - `theme.yaml` 的 token 使用不一致，层级重复
   - 新页面类型接口很浅，只包装了一个小差异
   - 模板或导出流程需要多步手工操作

3. **形成候选项。** 每个候选项包含：
   - **Symptom**：观察到的具体重复或摩擦
   - **Evidence**：涉及的 slide 文件、theme 字段、deckkit 文件或 retro 条目
   - **Deepening proposal**：加 token、加 primitive、新增或合并 slide 类型、加确定性检查、调整 renderer adapter
   - **Leverage**：改动后哪些页面或未来工作受益
   - **Cost/Risk**：需要改哪些接口、是否需要迁移现有 slide

4. **排序并呈现。** 按收益与风险排序，最多给出 5 个高信号候选项。不要一次把所有改进都实施。

5. **选一个进入流程。** 用户选择候选项后：
   - 涉及叙事、范围或设计方向的选择，带入 `/grill-with-brief` 或写入 ADR。
   - 涉及 `deckkit` 或 schema 的改动，按普通代码工作处理：修改实现与测试，同步更新 `claim-first/SLIDE-FORMAT.md`。
   - 纯视觉标准调整，更新 `DESIGN.md` 与 `/deck-review` baseline。

## 完成标准

- 报告基于实际文件证据，不包含凭空猜测的改进项。
- 每个候选项都有明确的 deepening proposal 与影响范围。
- 用户选定一个候选项并明确下一步去向，而不是直接开始大规模重构。

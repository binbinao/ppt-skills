---
name: deck-triage
description: 处理收到的 deck 请求、对现有演示的反馈或坏掉的旧 deck，判断优先级与下一步，并产出 agent-ready 的 slide tickets。
disable-model-invocation: true
---

# Deck Triage

Triage 只用于**不是你通过主流程创建的**输入：客户的演示请求、同事对现有 deck 的反馈、bug 报告、旧 deck 的修改需求，以及任何原始进入的工作。

`/to-slide-tickets` 产出的 tickets 已经是 agent-ready，不要再 triage。

## Labels

使用以下 canonical triage roles。若项目已有标签映射，使用项目配置的名称。

- `needs-triage`：刚进入，尚未分类
- `needs-info`：缺少关键信息，无法行动
- `ready-for-agent`：信息完整，agent 可以领取并构建
- `ready-for-human`：需要人做决定、审批或只有人能执行的步骤
- `wontfix`：明确不做

本地 markdown 模式下，在 `.scratch/triage/` 中为每个输入建立一个文件，记录标签与处理结果；真实 tracker 使用原生 labels。

## 流程

1. **读取完整输入。** 包括请求正文、评论、附件、被指的现有 deck、相关 slide 文件或旧版输出。不要只看标题。

2. **复现或核实。** 如果输入说现有 deck 有问题，先在当前工作区运行 `deckkit check` 与 `deckkit render`，查看相关页面 PNG 或 pptx 结构。记录实际观察到的现象。

3. **分类。** 判断它属于哪一类：
   - **Bug 或回归**：deck 已存在且行为坏了。如果原因不明显，转 `/diagnosing-decks`；原因明确时建一个修复 ticket。
   - **修改请求**：在现有 deck 上增删改页面或视觉。拆成逐页的改动 ticket，引用现有 slide 文件。
   - **新演示需求**：需要走完整流程的，标记 `ready-for-human` 或提示用户运行 `/grill-with-brief`；需求已经足够清晰时，可直接整理成 spec 素材并交给 `/to-deck-spec`。
   - **反馈**：把对的赞美信息去掉，把可行动问题按 slide 归组，转成 tickets。
   - **信息不足**：标记 `needs-info`，只问最小必要问题，不要一次列出长问卷。

4. **产出 agent-ready tickets。** 对可以立即构建的项目，按 `/to-slide-tickets` 的格式写 ticket：claim、slide 文件、验收标准、blockers。每个 ticket 必须是一个垂直切片。更新 triage 文件或 issue 的标签与链接。

5. **交给用户确认。** 总结每个输入的分类、理由、标签和生成的 ticket 链接。需要人决定的事项明确列为 `ready-for-human`。

## 完成标准

- 每个处理的输入都有明确分类与标签。
- 可以直接构建的工作都有 agent-ready ticket；需要人处理的项有清晰问题和下一步。
- 没有重复 triage 主流程已经产出的 tickets。

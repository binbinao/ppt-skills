---
type: table
title: 每个文件只承担一种状态
claim: 清晰的状态边界让协作与回溯更可靠
source: PPT Skills 工作区约定
notes: 这五个文件对应五个不同问题。把状态分开之后，改文案、改版式和改叙事不会互相污染，agent 每次也能只加载真正需要的上下文。
---
| 文件 | 回答的问题 | 读取时机 |
| --- | --- | --- |
| BRIEF.md | 为谁讲、要什么结果 | 访谈与 spec 前 |
| spec.md | 故事弧线与逐页计划 | 拆 tickets 前 |
| issues/*.md | 这一页交付什么 | 构建每页时 |
| slides/*.md | 这一页的 claim 与内容 | 构建与修改时 |
| DESIGN.md | 什么算合格的视觉 | 评审与调主题时 |

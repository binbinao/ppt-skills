---
name: deck-retro
description: 对一次 deck 构建 session 做 retrospective，改进 template、checks、standards 与 steering files，而不是直接改页面。
disable-model-invocation: true
---

# Deck Retro

用户要求做一次 **retrospective**。你要针对 deck agent 的 **environment** 提出改进建议，让下一次构建结果更好。

## 步骤

1. 调用 Skill 工具并指定 `writing-for-agents`，获取写作风格指南。

2. 阅读用户指定 session 的 primary sources。可以是当前 session、`.scratch/<slug>/` 下的 spec 与 tickets、git log，或本机保存的 session logs。没有指定时默认当前 session。

3. 在以下类别中寻找改进候选项：

- **Navigation**：agent 找到 `BRIEF.md`、spec、ticket、theme token 或素材有多容易？是否存在隐藏依赖？navigation pointer 能否让定位更容易？
- **Automated checks**：是否有错误可以被 `deckkit check` 捕获，却目前靠人眼发现？例如漏了来源、图表单位缺失、notes 过长、页面顺序与 spec 不一致。先阅读已有的 `deckkit check` 实现与测试，再决定是新增检查还是修复已有检查。
- **Design standards**：是否应该给 `/deck-review` 一条新规则，或删除、澄清现有规则？先对问题分类：机械性违规（固定格式、位数、禁用词）交给 deterministic check；判断性问题（版式平衡、叙事节奏、语气）才写进 `DESIGN.md` 或 review baseline。
- **Templates 与 tokens**：是否反复出现同一种手工版式调整？是否应该沉淀成 theme token、layout primitive 或新的 slide 类型？这通常是 `/improve-deck-system` 的输入。
- **Steering files**：`CLAUDE.md`、`AGENTS.md`、`BRIEF.md` 模板是否太长？是否有应该移到 docs 或删除的 no-op？
- **Tool economy**：agent 是否运行了昂贵且重复的 `deckkit render`？是否可以用更高 DPI 一次渲染多页，或只检查改动页？
- **Information access**：是否缺少关键数据来源、品牌资产、客户反馈或旧 deck 的访问权限？
- **No-ops**：steering files 或 ticket 模板中是否有不改变 agent 行为的 instructions？

4. 区分机械性与判断性：

- **Mechanical** 违规优先改成 deterministic check：修改 `deckkit/` 实现、补测试、在 `deckkit check` 中输出 error 或 warning。
- **Judgement calls** 写进 `DESIGN.md`、`GLOSSARY.md` 或 `/deck-review` 的 baseline，并确保不是重复已有标准。
- **设计阶段缺口**：如果反馈指向缺少视觉方向或逐页设计决策，例如构建时反复猜版式、视觉载体单一或页面偏离 `DESIGN.md`，建议回到 `/design-deck` 补齐设计；retro 不直接重做 deck 内容。
- **未验证的猜想** 标为假设，不要直接写成规则。

5. 按严重程度顺序向用户呈现候选项。每项写明：问题、证据（文件或 session 片段）、建议改哪里、为什么能防止再次发生。

## 完成标准

- 候选项按严重程度排序，机械性问题有明确的检查实现路径，判断性问题有明确的标准落点。
- 不在 retro 中顺手重写 deck 内容；deck 内容问题应回到 `/deck-review` 或 ticket。

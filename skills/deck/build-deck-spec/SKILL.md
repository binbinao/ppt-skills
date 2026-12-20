---
name: build-deck-spec
description: 把 deck spec 和 slide tickets 当作 task graph，在 ready frontier 上并行构建，最后在 integration branch 上统一审查。
disable-model-invocation: true
---

# 按 Spec 构建 Deck

你已经获得一份 deck spec 和与之关联的 slide tickets。

目标是在单个 **integration branch** 上实现整份 spec，并解决每一个 ticket。

Tickets 不是步骤清单，而是一个 **task graph**，包含 blocking relationships。始终存在一个由可领取 tickets 组成的 **frontier**。

每个 subagent 都必须使用全新的 context window 启动。与 subagents 的通信保持简洁，主要通过 **context pointers**：指向 spec、ticket、research notes、assets 与之前的 commits。不要重复 pointers 已经提供的信息。

## 步骤

1. **读取 spec 与 tickets，理解 task graph。** 确认 `deckkit check` 在初始状态可用，并读取 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`。

2. **准备 integration branch。** 如果 deck 工作区是 git repo，从当前 branch 创建 integration branch；如果不是 git repo，在 `.scratch/<slug>/integration.md` 记录当前构建状态。不要在 main 上直接并行写入。

3. **按 frontier 启动 implementer subagents。** 每个 subagent 使用全新 context window，负责一个 ready ticket：
   - 给它的 context pointers：spec 路径、ticket 路径、相关 research 与 assets、integration branch 名称。
   - 明确告诉它调用 Skill 工具并指定 `claim-first`，按 ticket 构建 slide 文件，运行 `deckkit check` 与 `deckkit render`，查看 PNG 并修复问题；要求正文页写清具体机制、指标、场景或对比，不能只交短句提纲或大面积空白页面。
   - 明确它只能修改 ticket 指定的 slide 文件，避免并行冲突。
   - 如果工作区是 git repo，每个 implementer 在自己的 worktree 与 branch 上工作，开始时确认基于 integration branch。
   - 报告完成前，implementer 必须运行 `deckkit check` 并把 integration branch 的最新变化合入自己的 branch。

4. **合并已完成工作。** 每个 implementer 完成后，使用一个 merger subagent 或当前 agent 把它的改动合入 integration branch，运行 `deckkit check` 与 `deckkit render` 确认没有破坏其他页面。

5. **推进 frontier。** 合并完成后重新计算 ready tickets，启动新的 implementer subagents。最大化并发，但不要启动有未完成 blockers 的 ticket。

6. **统一审查。** 所有 tickets 完成后，在 integration branch 上运行 `deckkit check` 与 `deckkit render`，然后调用 Skill 工具并指定 `deck-review`。由一个 subagent 修复 review 提出的问题。

7. **收尾。** 更新每个 ticket 的状态与验收复选框，清理 implementer worktrees，汇报 integration branch、最终 pptx 与 PNG 路径。

## 约束

- subagents 不得调用 user-invoked skill，只使用 `claim-first`、`deck-review` 等 model-invoked skill 与 `deckkit` 命令。
- 不要让多个 subagent 同时修改同一个 slide 文件或 `theme.yaml`。theme 或 layout 变更应当是一个显式 ticket，并在它完成后再处理依赖它的 tickets。
- 正文页信息密度不足或出现大面积空白时，回到 spec 或 review 处理，不要直接交付。
- 完成标准：整个 spec 的 tickets 全部完成，`deckkit check` 退出码为 0，所有页面已渲染并目检且无明显空白或提纲式页面，`deck-review` 已完成。

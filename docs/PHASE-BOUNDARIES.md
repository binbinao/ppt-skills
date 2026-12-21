# Phase 边界

**phase** 是 session 内的一段工作：访谈、写 spec、构建页面、视觉评审。在两个 phase 之间的 boundary，有五个选项。

## 五个问题

1. **继续是否仍然有效？** 如果接下来的工作直接建立在当前 context 上，选 Continue。它不花成本，也不丢失任何东西。
2. **接下来是否完全不需要当前 context？** 选 `/clear`。例如一个 ticket 已提交，下一个 ticket 从 fresh session 开始。
3. **是否需要把工作搬到别处？** 换 harness、换目录、交给同事、阶段中途分叉 side task，选 `/handoff`。它写一个临时 markdown 文件，买到可移植性。
4. **是否有一个 tightly-scoped task 可以隔离？** 选 Subagent，让它在自己的 context window 中完成并返回报告。所有 subagent 必须使用全新的 context window。
5. **以上都不是，但 context 太长？** 选 `/compact`。它是默认压缩选项，不是最先伸手可及的选择。

## 在 deck flow 中的边界

- `grill-with-brief` 到 `design-deck` 再到 `to-slide-tickets` 尽量保持在同一 context window，不要 compact 或 clear，让 brief、spec、设计决策和 tickets 建立在同一组思考上。
- `design-deck` 的视觉方向变体在 `prototype/design-<direction>/` 中完成，选定方向后再把结论写回 `DESIGN.md`、`theme.yaml` 与 spec，然后进入 tickets。
- 每个 `build-deck` 使用 fresh session 和对应 ticket。
- 在 clear 之前运行 `deck-retro`；clear 之后让它读取 session log。
- `storyboard` 原型通常在独立 session 或目录中完成，用 `/handoff` 把 verdict 带回来。
- `deck-wayfinder` 的每个 session 最多 resolve 一个 ticket，通过 map 文件在 session 之间传递状态。

阶段中途要么继续，要么把剩余工作拆成 subagents。不要在 phase 中途随手 clear。

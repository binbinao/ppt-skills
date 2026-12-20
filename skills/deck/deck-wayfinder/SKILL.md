---
name: deck-wayfinder
description: 把单个 session 装不下的巨大模糊演示需求规划成 decision tickets 的 shared map，逐个解决，直到路线清晰后交给 to-deck-spec。
disable-model-invocation: true
---

# Deck Wayfinder

一个想法出现了，但它太大，单个 agent session 装不下，而且被 fog 包围：从这里到 **destination** 的路还看不见。Wayfinder 的目标是找到这条路，不是直接开始做页面。

默认使用本地文档：`.scratch/<effort>/map.md` 与 `.scratch/<effort>/decisions/`。如果用户配置了真实 issue tracker，也可以映射为 issue 与原生 blocking links。

## 只规划，不动手

每个 ticket 解决一个 decision。当别人开始写 slide 前已经没有任何事情需要决定、路径完全清晰时，map 才算完成。想直接写页面的冲动通常表示已经到达 map 边缘，该 hand off 了。Wayfinder 产出 decisions，不产出 slides。

## 共享地图

Map 是低分辨率全局视图，每个 session 加载一次。

```markdown
# <Effort name>

## Destination

<到达 map 终点时应该得到什么：一份可交给 /to-deck-spec 的清晰故事线、受众与素材决策，或一个关键决定。一两行。>

## Notes

<领域、每个 session 应查阅的 skills、这个 effort 的长期偏好>

## Decisions so far

- [<closed ticket title>](decisions/NN-slug.md): <一行答案摘要>

## Not yet specified

<在 scope 内、但现在还看不清的 fog>

## Out of scope

<刻意排除在 destination 之外的工作>
```

Map 是 index，不是 store。每个 decision 的细节只存在它的 ticket 文件里；map 只放 gist 和链接。

## Decision tickets

每个 ticket 只问一个问题，规模控制在一个 session 内。

```markdown
# <NN>: <question title>

**Type:** research | prototype | grilling | task
**Blocked by:** <前置 decision ticket> 或 无（可立即开始）
**Status:** open | resolved | out-of-scope

## Question

<需要做出的 decision 或需要查清的事实>

## Resolution

<!-- resolved 时填写：答案、证据、影响到的后续 tickets -->
```

类型含义：

- **research**（AFK）：阅读文档、报告或外部资料，查清一个等待中的 fact。派一个使用全新 context window 的 subagent，调用 Skill 工具并指定 `research` 解决。
- **prototype**（HITL）：通过粗糙 storyboard 或版式变体提高讨论保真度。调用 `storyboard`。
- **grilling**（HITL）：与人对话做决定。默认类型，调用 `grilling` 与 `narrative-modeling`。
- **task**（HITL 或 AFK）：做决定前必须完成、但本身没有要 decide 的手动工作，例如拿到品牌模板、确认法务口径、获取数据访问权。完成后记录事实与后续依赖。

HITL ticket 只能通过 live exchange 解决。Agent 绝不能替人类回答。

## 调用

### 绘制地图

用户带着松散想法调用。

1. **Name the destination.** 调用 Skill 工具，分别指定 `grilling` 与 `narrative-modeling`，确定 map 要找到的 spec、decision 或交付物。Destination 固定 scope。
2. **Map the frontier.** 再做一轮 breadth-first 访谈，覆盖整个空间。浮现当前可说明的 decisions，以及还看不清的 fog。如果完全没有 fog、路径一个 session 就能走完，停止并告诉用户不需要 map。
3. **创建 map 与 tickets。** 写入 `.scratch/<effort>/map.md`，只在 `decisions/` 中创建现在就能说清楚的 tickets，登记 blocking edges。当前说不清的留在 `Not yet specified`。
4. **启动 research subagents。** 对每个无 blockers 的 research ticket，并行启动使用全新 context window 的 subagent，调用 `research` 解决；findings 写进 `.scratch/<effort>/research/`。
5. **停止。** Charting 是一个 session 的工作；不要在同一 session 中手动 resolve tickets。

### 沿地图推进

用户用 map 调用。

1. **加载 map。** 只读低分辨率视图，不要一次加载所有 ticket。
2. **选择 ticket。** 用户点名就用它；否则拿第一个 frontier ticket，即 open、unblocked、未在处理中的 ticket。开始前更新它的状态。
3. **解决它。** 按 ticket 类型处理：research 派 subagent，prototype 调用 `storyboard`，grilling 调用 `grilling` 与 `narrative-modeling`，task 直接执行或给人 checklist。每个 session 最多 resolve 一个 ticket，research tickets 除外。
4. **记录 resolution。** 把答案、证据与影响写进 ticket 的 `## Resolution`，状态改为 `resolved`，并在 map 的 `Decisions so far` 加一行 pointer。
5. **更新 map。** 把新说清楚的 fog 升级成 tickets；把落在 destination 之外的工作移进 `Out of scope` 并关闭对应 ticket；如果答案让旧 ticket 失效，更新或删除它们。

## Hand off

当 frontier 为空且没有待解决的 fog 时，map 完成。把 `Decisions so far` 链接到的决定综合后交给 `/to-deck-spec`，不要直接跳到 `/build-deck`。

完成标准：destination 清晰，所有 in-scope decisions 已 resolved 或明确 blocks 已解除，map 无 open frontier tickets，且已指引用户进入 `/to-deck-spec`。

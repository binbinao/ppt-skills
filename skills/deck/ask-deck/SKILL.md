---
name: ask-deck
description: 询问当前情境适合哪个 PPT 技能或流程；它是本仓库所有 skills 的路由器。
disable-model-invocation: true
---

# 问 deck

你不需要记住每个 skill，直接问即可。

在断言某个 skill 做什么、或建议跳过某个步骤之前，先读那个 skill 的 `SKILL.md`。这里的摘要只用于定向。

**Flow** 是穿过 skills 的一条路径。大多数路径沿着一条 **main flow** 前进，几个 **on-ramps** 会并入它。其他内容要么是 standalone，要么是在下层运行的 vocabulary layer。

## 主流程：idea 到可交付 PPT

1. **`/grill-with-brief`**：通过访谈打磨演示需求。在 deck 工作区中工作时从这里开始。它是有状态的，会把学到的内容保存在 `BRIEF.md`、`GLOSSARY.md` 和 ADR 中。
2. **分支**：能否在对话里解决所有问题？如果某个问题需要可运行的答案（故事线是否成立、版式是否让人一眼看懂），通过 **`/storyboard`** 绕行，并用 **`/handoff`** 在两个方向桥接。原型住在 `prototype/<name>/` 或独立 branch，答案折回主流程。
3. **分支**：这是跨 session 的构建吗？
   - **是**：先用 **`/to-deck-spec`** 把对话收束成 spec，再用 **`/design-deck`** 选择视觉方向并填写逐页设计，再用 **`/to-slide-tickets`** 拆成逐页垂直切片，每个 ticket 标明 blockers。然后：
     - 逐个 ticket 运行 **`/build-deck`**，ticket 之间用 `/clear` 清空 context。
     - 或运行 **`/build-deck-spec`**，把 tickets 当作 task graph，在 ready frontier 上并行启动 builder subagents，最后在 integration branch 上统一审查。
   - **否**：在当前 context window 里直接运行 **`/build-deck`**。
   
   构建页面时由 **`/claim-first`** 驱动：先写 claim 与验收标准，再用 `deckkit check`、`deckkit render` 和目检完成 red-green 循环。图片页由 **`/source-visuals`** 负责素材来源、授权、AI 标注与 `assets/CREDITS.md`，只有获用户或 ticket 授权时才运行 `deckkit image` 搜索或生图。收尾用 **`/deck-review`**，对变更做 Brief/Spec 与 Design/Standards 双轴审查。交付前用 **`/deck-package`** 组织交付包与证据。
4. **`/deck-retro`** 闭合循环。一次 build 之后回看 session，改进 **environment** 而不是页面本身：问题清单、deckkit 检查、模板、编辑标准、steering files。机械性错误变成确定性检查；判断性问题变成 review 标准。

### Context 卫生

从 `/grill-with-brief` 到 `/design-deck` 再到 `/to-slide-tickets` 尽量留在同一个未中断的 context window 中，让访谈、spec、设计决策和 tickets 建立在同一组思考上。之后每个 `/build-deck` 从 fresh session 开始，只带着对应 ticket 工作。在 clear 之前运行 `/deck-retro`；clear 之后改为让它读取 session log。

## 入口匝道

起点会产生工作，然后并入 main flow。

- **收到的 deck 请求、反馈或坏掉的旧 deck**：用 **`/deck-triage`**。它把原始输入处理成 agent-ready 的 slide tickets，之后由 `/build-deck` 领取。`/to-slide-tickets` 产生的 tickets 已经 agent-ready，不要再 triage。
- **现有 deck 出了问题**：用 **`/diagnosing-decks`**。适用于导出损坏、字体替换、版式溢出、叙事不成立等第一眼看不出原因的问题。它要求先拿到 tight feedback loop，也就是一个能在 _这个_ 问题上变红的检查或渲染对比命令，再修复并留下回归检查。修复后在同一 session 运行 `/deck-retro`。
- **一个 session 装不下的巨大模糊 effort**（keynote、发布会、整套课程）：用 **`/deck-wayfinder`**。它在 issue tracker 或 `.scratch/<effort>/map.md` 上绘制 **decision tickets** 的 shared map，逐个解决，产出 decisions 而不是 slides。雾散开后先并入 **`/to-deck-spec`**，不要直接跳到 `/build-deck`。
- **现有模板或 deck 系统需要整理**：用 **`/improve-deck-system`**。它找 deepening opportunities，例如重复的一次性版式 hack、缺失的 theme token、反复手工调整的间距。选中的机会可以带入 `/grill-with-brief`，设计时用 `/deck-design`。

## 词汇层

两个 model-invoked reference 在其他 skills 下层运行，是各自词汇的 single source of truth。问题在**词语**而不是流程时直接使用它们。

- **`/narrative-modeling`**：打磨受众、消息、术语与主张。挑战模糊或过载用语，把难逆转的叙事与格式决策记录为 ADR，维护 `GLOSSARY.md` 与 `BRIEF.md`。
- **`/deck-design`**：slide system 的 deep-module 词汇，包括 theme token、layout primitive、renderer adapter，以及内容与渲染之间的 seam。单份 deck 的视觉方向与逐页设计使用 `/design-deck`。

## 独立 skills

- **`/grill-me`**：与 `/grill-with-brief` 相同的持续访谈，但无状态。不在 working directory 中工作时使用。
- **`/grilling`**：访谈 primitive 本身。只有需要不带 wrapper 的访谈时直接使用。
- **`/storyboard`**：一次性故事板或低精度版式，回答叙事或视觉设计问题。答案折回真实 deck，原型作为 primary source 保留。
- **`/research`**：把阅读工作委托给后台 agent，对照 primary sources 调研，并在 repo 中留下带引用的 Markdown。
- **`/source-visuals`**：图片、截图与图表素材的单一 owner，负责来源、授权、AI 标注、`assets/CREDITS.md`、分辨率、alt text 与图表诚信；构建图片页时由 `/build-deck` 调用。
- **`/rehearse`**：做一次交付前预演：每页时间预算、口播节奏、Q&A 准备、handout 取舍。
- **`/to-questionnaire`**：当阻塞信息在别人头脑里时，写一份问卷让对方填写。
- **`/wizard`**：用于只有人能完成的步骤，例如品牌资产获取、字体授权、审批流或上传凭据。
- **`/wait-what`**：反馈没有落地时，让 agent 用缺失的 context 和 `GLOSSARY.md` 词汇重新表述。
- **`/teach`**：把当前目录当作 stateful workspace，跨 session 学习一个演示或写作概念。
- **`/writing-for-agents`**：编写 agent 消费文档的 reference，用于创建或修改 skills、AGENTS.md、CLAUDE.md。

## 前置条件

**`/setup-deck-skills`**：第一次使用 deck flow 前运行。它安装 `deckkit`，初始化 deck 工作区，配置渲染工具、模板、字体与检查命令。`/setup-deck-checks` 可把检查接入 pre-commit 或 CI。

## Phase 边界

**phase** 是 session 内的一段工作：访谈、写 spec、构建页面、视觉评审。在边界处有五个选项：

- **Continue**：原地继续，不花成本，也不丢失任何东西。
- **`/clear`**：当前内容对接下来不再重要时，清空 context window。
- **`/handoff`**：写一份便携 markdown 文件。用于换 harness、换目录、交给同事，或阶段中途分叉 side task。
- **Subagent**：把 tightly-scoped task 放到自己的 context window，拿回报告。
- **`/compact`**：压缩当前 context，并用 summary 播种 fresh session。它是默认选项，不是最先伸手可及的选择。

在 boundary 处做决定；阶段中途要么继续，要么把剩余工作拆成 subagents。

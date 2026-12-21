# 0003: 在 spec 与 slide tickets 之间加入设计阶段

- **Date:** 2026-12-21
- **Status:** accepted

## Context

现有流程从 `to-deck-spec` 直接进入 `to-slide-tickets` 与 `build-deck`。spec 的 Slide Plan 只描述每页的标题、claim、类型和证据，没有说明这些内容应如何被看见。结果是构建阶段倾向把所有内容塞进 bullets，产出“把书的大纲写成 PPT”的页面。

问题的根源不在生成页面的实现，而在 spec 与 ticket 缺少显式视觉设计决策，且 deckkit 只有少数文本与基础图表版式，检查规则也没有约束信息密度与纯文字堆叠。仅靠 `/deck-review` 事后指出问题无法替代构建前的设计，也不能把可客观化的规则留给人眼。

`deck-design` 已提供视觉词汇与评判标准，`storyboard` 已提供 throwaway 原型与变体流程，但缺少一份连接两者的单 deck 设计阶段。本仓库采用小、可组合的 skill 组织方式，新增阶段应复用现有 skill，而不是另造一套设计系统。

## Decision

1. **流程位置。** 在 `/to-deck-spec` 与 `/to-slide-tickets` 之间加入 user-invoked skill `design-deck`，流程变为 `grill-with-brief` → `to-deck-spec` → `design-deck` → `to-slide-tickets` → `build-deck` → `deck-review`。`deck-design` 保持为系统词汇 reference，不重命名；`design-deck` 先读 `/deck-design`，`deck-design` 指向 `/design-deck` 作为单份 deck 的设计入口。
2. **设计方法与确认。** deck 级用 2 到 3 个视觉方向变体供用户选择，变体复用 `storyboard` 在 `prototype/design-<direction>/` 中生成临时工作区，差异同时覆盖色彩与字体 token、版式节奏与视觉载体倾向。方向选定后由 `design-deck` 推导全部逐页设计并一次性请用户确认。`design-deck` 不修改已确认的 claim、叙事弧线与 spec 的叙事结构，发现内容或证据缺口时回退给用户或 `grill-with-brief`。重跑时读取已有 `DESIGN.md`、`theme.yaml` 与 spec 设计列，只补缺失设计，覆盖已有设计需要用户确认。
3. **设计产物写入位置。** 可渲染的 token 写入 `theme.yaml`；视觉方向名称、设计原则、版式规则、视觉载体策略、字体层级用途、强调色使用规则、留白与密度约定、禁止事项写入 `DESIGN.md`；难以撤回的 deck 专属例外记录 ADR。
4. **摘要与 ticket 契约。** spec 的 Slide Plan 列固定为 `页 | 标题 | Claim | 类型 | 版式 | 视觉载体 | 构图与层级 | 素材/图表规格 | 留白与节奏 | 证据 | Notes 要点 | 分钟`。`to-deck-spec` 预建设计列并填写 `待设计`；`design-deck` 填充；`to-slide-tickets` 原样带入 ticket 的 `Design` 段。`版式` 必须给出一行构图或使用 `待新增:<name>（<构图描述>）`；`视觉载体` 取值为 `图表`、`表格`、`图片`、`数字`、`图示`、`对比`，仅标题页、章节页、结尾页可不选；`素材/图表规格` 可为 `无`；`留白与节奏` 取值为 `紧凑`、`标准`、`舒展`。内容页设计字段仍为 `待设计` 时 `to-slide-tickets` 必须警告并要求用户确认。没有设计列的遗留 spec 标记为 `未设计（遗留 spec）`，不阻断构建；`design-deck` 可以补填。`deckkit` 不读取 spec 或 ticket。
5. **deckkit 以 additive 方式扩展。** 在保持旧 deck 无需修改的前提下：
   - 新增 theme token：`layout.margin_x`（默认 0.7in）、`layout.gap`（0.5in）、`layout.card_gap`（0.35in）、`layout.card_padding`（0.3in）、`layout.card_radius`（0.12in）、`colors.border`（`#E2E8F0`）。
   - 新增内部 layout primitive：`split(ratio)`、`card`、`connector`、`metric_block`，由检查器与渲染器共享几何。
   - 新增 slide 类型：
     - `image_text`：左右分栏，`image_side` 取 `left` 或 `right`（默认 `left`），`image_ratio` 默认 45、范围 35 至 55，可带 `alt` 与 `caption`；正文为短 bullet，最多 4 条；缺失 `alt` 产生 warning。
     - `cards`：`columns` 取 2、3、4（默认 3），正文用 `## 卡片标题` 分段，每段为短文本或最多 2 条 bullet；卡片套用 `card` primitive，标题过长产生 warning，空卡片为 error。
     - `process`：`direction` 取 `horizontal` 或 `vertical`（默认 `horizontal`），正文用 `## 步骤标题` 分段，步骤数 2 至 5 且每步一行短文本；步骤间用 `connector` 连接，注释超过 2 行产生 warning，空步骤或步骤数越界为 error。
     - `metrics`：正文为 `- 数值 | 标签 | 可选说明`，2 至 4 项；支持 `caption` 与 `source`，缺失 `source` 产生 warning；数值越界或项数越界为 error。
   - 扩展 `two_column`：可选 `ratio`（默认 50:50，允许 30:70 至 70:30）与 `variant: plain|panel`（默认 plain，panel 给两栏套 card）。
   - 图标网格、全幅背景图、更多图表类型与表格列宽覆盖暂缓；表格列宽沿用 ADR 0002。
6. **反提纲规则的归属。**
   - `deckkit check` 在 `check_workspace` 新增四条规则，并沿用 `deck.yaml` 的 `checks` 语义：键缺省取默认值，`false` 或 `null` 关闭，数字覆盖阈值。
     - `low-density-ratio`（error，`max_low_density_ratio: 0.15`）：`section`、`statement`、`quote`、`big_number` 数量超过 `ceil(总页数 * 阈值)`，`title` 与 `closing` 不计入。
     - `consecutive-text-pages`（warning，`max_consecutive_text_pages: 2`）：连续超过两页纯文字内容页，纯文字页为 `bullets` 与 `two_column`，非内容页打断连续性。
     - `visual-page-ratio`（warning，`min_visual_page_ratio: 0.4`）：内容页至少四页时，硬视觉载体页（`chart`、`table`、`image`、`image_text`、`cards`、`process`、`metrics`）占比低于阈值。
     - `short-bullet`（warning，`min_bullet_chars: 12`）：`bullets` 或 `two_column` 中任一要点短于阈值，按宽度单位估算。
   - 不新增 caption、source、alt 必填与图片分辨率检查。
   - spec 与 ticket 设计字段完整性由 `design-deck` 自检、`to-slide-tickets` 警告与 `/deck-review` 负责，不进入 `deckkit check`。
7. **`/deck-review` 的 Design/Standards 轴。** standards 来源加入 spec 的 Slide Plan 设计列与 ticket `Design` 段；subagent 对照渲染 PNG 检查每页版式、视觉载体、构图层级、素材或图表规格与留白节奏是否落实。smell baseline 新增 `Missing Design Decision`（内容页缺设计字段或仍为 `待设计`）与 `Design Mismatch`（实际页面偏离声明设计）。smell 始终是 judgement call，仓库文档标准优先于 baseline；确定性规则可按 deck 类型在 `deck.yaml` 关闭，并在 review 中说明理由。
8. **引用范围与验证。** `ask-deck` 路由、`grill-with-brief` 下一步、`to-deck-spec` 结尾、`to-slide-tickets` 输入与产出、`deck-review` 设计轴、`deck-design` 入口互相引用新阶段；`build-deck` 与 `build-deck-spec` 行为不变，`deck-retro` 仅在发现设计阶段缺口时建议回到 `/design-deck`。`examples/showcase-deck` 保持不变作为旧格式回归样本；更新 `deckkit/templates/workspace` 的 `DESIGN.md` 与 `theme.yaml`；新增小型 `examples/design-stage-deck/`，包含设计列已填写的 spec、ticket 与新 slide 类型，通过 `deckkit check`、渲染 PNG 与 `/deck-review` 做端到端验证。

## Consequences

- 新建 deck 在设计阶段显式产出视觉方向与逐页设计决策，构建阶段不再自行猜测版式。
- 现有 deck 与 workspace 模板保持兼容；新增 token、slide 类型和检查规则都有默认值与关闭方式。
- 需要同步修改 `deckkit/model.py`、`layout.py`、`renderer.py`、`checks.py`、`claim-first/SLIDE-FORMAT.md`、`tests/`、工作区模板以及新增 skill 的 README 与 plugin 注册。
- 启发式规则是 warning，仍可能对合理的文字密集 deck 给出提醒，需要用户或 review 判断。
- 实现时只保留具体视觉微调作为实现期决定，包括 card padding、圆角、connector 粗细与溢出时的字号缩写；架构与契约已锁定。

## Alternatives considered

- **只在 `/deck-review` 增加设计检查：** 不改变 spec 缺少设计决策的根因，问题到审查阶段才暴露，返工成本高。
- **让 `design-deck` 使用固定 theme 预设而不渲染变体：** 实现轻，但用户看不到真实风格差异，无法验证版式节奏与载体倾向。
- **把设计决策全部写进 `DESIGN.md`：** 会导致逐页信息与叙事 spec 分离，ticket 无法按页携带设计上下文。
- **把 spec 解析加入 `deckkit check`：** 扩大 deckkit 的职责边界，把 Markdown 工作流状态耦合进渲染工具，而字段完整性由工作流与 review 检查更直接。
- **一次性改为严格 slide format 或新增独立 design 命令：** 破坏旧 deck 向后兼容，且与 ADR 0002 的 additive 演进原则冲突。

# Spec: 先把设计写进 spec，再构建页面

## Audience & Occasion

产品、设计与工程负责人，5 分钟内部方法分享，现场演讲。听众熟悉用模型生成页面，但常在构建阶段反复猜版式。

## Problem & Goal

页面返工往往来自设计判断被推迟到构建阶段。目标是用一份 7 页小示例说明：设计阶段如何在 spec 与 ticket 之间落下一份可核对的设计契约。

## Throughline

先把设计写进 spec，再构建页面，渲染检查才有明确对象。

## Narrative Arc

1. 开场与问题（约 1.2 分钟）：设计判断应在构建前完成
2. 约定与流程（约 2.5 分钟）：三份约定与四步推进
3. 契约与收束（约 1.3 分钟）：五个字段让 spec、ticket 与评审对齐

## Slide Plan

| 页 | 标题 | Claim | 类型 | 版式 | 视觉载体 | 构图与层级 | 素材/图表规格 | 留白与节奏 | 证据 | Notes 要点 | 分钟 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 先把设计写进 spec，再构建页面 | 封面，可省略 | title | 全幅标题居左，左侧强调条作锚点，短副标题在下 | 纯文字 | 主标题为第一层级，副标题第二层级，其余留白 | 无 | 舒展 | BRIEF.md 的主题与受众 | 开场点明示例目标：共 7 页，覆盖设计字段与多类视觉载体 | 0.4 |
| 2 | 设计判断要在构建前完成 | 提前定下视觉载体，能减少页面返工 | image_text | 左图右文 42:58，标题在顶部，右侧四条减少返工的理由 | 图片 | 左侧四步设计流程为主视觉，右侧说明设计前置如何减少返工 | assets/design-flow.png，PNG，中文四步设计流程示意 | 标准 | BRIEF.md 的设计阶段原则 | 图片示意四步流程，逐条解释为什么先设计再构建 | 0.8 |
| 3 | 三份约定先于页面文件 | 视觉方向、版式规则与检查配置必须同步落盘 | cards | 三栏等宽卡片，标题在顶部，卡片间用等宽间距 | 图示 | 三张卡片并列为第一层级，标题突出，正文说明每份约定的职责 | 无，三栏卡片 | 标准 | DESIGN.md 与 deckkit/templates/workspace | 说明 DESIGN.md、theme.yaml 与 deck.yaml 的分工 | 0.8 |
| 4 | 设计阶段按四步推进 | 每一步都留下可核对的产物 | process | 纵向四步编号流程，圆点连接线串联节点，节点文本左对齐 | 图示 | 编号圆点建立自上而下的阅读顺序，步骤标题第二层级，短说明在标题下方 | 无，纵向四步流程 | 标准 | design-deck SKILL.md 的流程 | 逐步讲清从确认输入到一次性确认的闭环 | 0.9 |
| 5 | 设计契约包含五个字段 | 五列设计字段，把视觉决策拆成可核对的约束 | metrics | 三列等宽指标面板，左侧强调条，数值最大，标签其次，说明最小 | 数字 | 三个指标并排，数值为第一层级，标签为第二层级，底部保留来源行 | 5 列、2 到 3 个方向变体、1 次用户确认；来源为仓库契约 | 紧凑 | SLIDE-FORMAT.md 与 to-deck-spec SKILL.md | 五个字段分别是版式、视觉载体、构图与层级、素材/图表规格、留白与节奏 | 0.8 |
| 6 | 把设计字段变成可验证的约束 | spec 声明设计，ticket 与评审逐项核对 | two_column | 60:40 双栏面板，左侧设计声明 60%，右侧评审落点 40% | 对比 | 左右两栏形成声明与核对的对照，左栏为主，右栏为检查清单 | 无，panel 双栏 | 标准 | to-slide-tickets SKILL.md 与 deck-review SKILL.md | 解释设计列如何原样进入 ticket 的 Design 段，并被双轴评审检查 | 0.9 |
| 7 | 先把设计写进 spec，再构建页面。 | 结语 | closing | 全幅短句居左，副句在下方，保持大留白 | 纯文字 | 短句为主断言，副句为补充，不增加装饰 | 无 | 舒展 | BRIEF.md 的成功标准 | 用一句话收束：把五列设计字段写进 spec 并带入 ticket，渲染检查才有明确对象 | 0.4 |

## Evidence & Sources

- `BRIEF.md`：受众、场合、范围与成功标准。
- `assets/design-flow.png`：本示例自绘的四步设计流程示意图。
- `skills/deck/design-deck/SKILL.md`：设计阶段流程与视觉方向变体规则。
- `skills/deck/claim-first/SLIDE-FORMAT.md`：`image_text`、`cards`、`process`、`metrics` 与 `two_column` 的格式与检查规则。
- `skills/deck/to-deck-spec/SKILL.md` 与 `skills/deck/to-slide-tickets/SKILL.md`：五列设计字段契约。

## Design & Constraints

- 视觉方向：清晰编辑风。
- 主题 token 位于 `theme.yaml`，设计规则与理由位于 `DESIGN.md`。
- 所有内容页使用非纯文字视觉载体；不使用低密度页面凑时长。

## Acceptance Criteria

- [ ] `deckkit check` 退出码为 0，且无 warning
- [ ] `deckkit render` 生成 7 页 PPTX、PDF 与 PNG，并逐页目检
- [ ] `/deck-review` 的 Brief/Spec 轴通过
- [ ] `/deck-review` 的 Design/Standards 轴通过，无 `Missing Design Decision` 或 `Design Mismatch`
- [ ] 总时长约 5 分钟，符合 BRIEF

## Out of Scope

- deckkit 安装步骤与字体配置细节
- 具体代码实现与测试结构
- 图表或外部数据的深度分析

## Further Notes

本示例用于验证设计字段契约与新 slide 类型，数据和流程均为仓库内的示意内容。

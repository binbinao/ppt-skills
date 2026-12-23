---
name: deck-design
description: 为 deck 系统提供 deep-module 词汇与设计判断：theme token、layout primitive、slide 文件接口、renderer adapter 与 seam。适用于决定新增 slide 类型、调整 theme 或整理模板时。
---

# Deck 设计

> 单份 deck 的视觉方向选择与逐页设计使用 `/design-deck`。本 skill 是系统层词汇 reference，不是单份 deck 的设计流程。

这是一份共享词汇 reference，不是要运行的 session。用于讨论 slide system 的 *shape*：如何用干净的 interface 承载更多行为，让内容作者和 agent 都不需要理解渲染细节。

## 词汇映射

| 概念 | 在这里指什么 |
| --- | --- |
| **Module** | `slides/*.md`、`theme.yaml`、`deckkit` 的 layout primitive、`deckkit check` 规则集 |
| **Interface** | slide 文件的 frontmatter 与正文语法、`theme.yaml` token、`deckkit` CLI |
| **Depth** | 一个简短声明式 slide 文件就能得到排版完整、可访问、可编辑的页面，不需要逐页 hacks |
| **Seam** | 内容（`slides/*.md`）与渲染（`deckkit/`）之间的边界；检查器也挂在这条 seam 上 |
| **Adapter** | 渲染后端或品牌模板适配层，例如 `python-pptx` 渲染器、未来的其他导出器 |
| **Leverage** | 改一个 theme token 或一个 layout primitive，整套 deck 一起更新 |
| **Locality** | 改一页内容只动一个 slide 文件；改全 deck 视觉只动 theme |
| **Visual control plane** | `theme.yaml` 的 `visual` 区块把图片处理、构图与节奏收成语义角色；slide 只引用 `image_role`、`composition_role`、`rhythm_role`，不携带逐页视觉覆盖参数 |
| **视觉载体（evidence carrier）** | 承载 claim 证据的图表、表格、图片、数字、图示或对比结构；内容页不使用纯文字，载体必须匹配证据形态 |
| **证据配对** | 结论与证据对象同屏，数据、图表、表格与指标带可读的 `source`、单位与 `caption`，图片带 `alt`、`caption` 与 `source` |
| **留白意图** | 留白承担分组、强调、转折、回顾或呼吸功能，而不是内容不足留下的意外空白；低密度页必须有叙事理由 |
| **密度锚点** | 咨询证据型（结论标题、证据网格、来源行）与编辑叙事型（单页一个观点、主视觉、有意留白）两类参照，按 claim 与场合选择 |

## 设计判断

- **先加 token，再加 primitive，最后才加 slide 类型。** 一次性的需求优先用现有类型与 notes 解决；多个页面重复出现同一种需求时，才考虑新增 token 或 layout primitive；只有语义稳定的新页面形态才新增 slide 类型。
- **保持 interface 浅。** 内容作者只应填 `type`、`title`、`claim`、`notes`、类型特定字段与三个语义角色，不应该在 slide 文件里写像素坐标、颜色、字体、fit、focus、scrim、columns、direction 等视觉参数。
- **把行为放进 module。** 溢出估算、对比度校验、notes 要求应放在 `deckkit check`，不要靠在每个 ticket 里重复提醒。
- **Adapter 隔离渲染细节。** 品牌模板或渲染引擎差异应落在 adapter 或 theme，不污染 slide 内容。
- **检查与渲染共享几何。** 估算溢出与真实渲染区域必须使用同一套参数，避免检查通过但页面仍溢出。
- **密度与留白是设计意图，不是填充率游戏。** 用视觉载体、证据配对与留白意图描述页面为什么这样稀疏或密集；内容不足时换密集载体或合并页面，不缩小字号、不堆空白。单份 deck 的锚点选择、逐页载体与留白判断使用 `/design-deck`，其同目录 `REFERENCES.md` 给出两类范本锚点、决策表与反模式。

## 常见坏味道

- **Shallow slide type**：新增类型只包装一个很小的字段差异，却增加了格式与测试负担。
- **Leaky token**：在 slide 文件里硬编码颜色、字号、间距或视觉覆盖参数，绕过 `theme.yaml` 与 `visual` 角色。
- **Check duplication**：在多个 skill 里重复描述同一个确定性规则，而不是指向 `deckkit check`。
- **One-off layout**：每个页面都手工调整间距或文本框，说明缺少 layout primitive。
- **Speculative abstraction**：为尚未出现的品牌模板提前抽象 adapters，却没有真实第二个 adapter 验证。
- **Role alias by name**：在渲染器或检查器里识别某个角色名来改变行为，而不是读取角色体内的受控轴值。

## 与流程的关系

- `/design-deck` 用它选择范本锚点、视觉载体与留白意图，具体判断见该 skill 的 `REFERENCES.md`；
- `/claim-first` 用它判断如何修改页面；
- `/deck-review` 用它解释版式漂移；
- `/improve-deck-system` 用它寻找 deepening opportunities；
- 修改 `deckkit/` 的接口或新增 slide 类型时，同步更新 `claim-first/SLIDE-FORMAT.md` 与测试。

# 范本参照与密度判断

本文件是 `/design-deck` 的参照材料，把 `docs/research/visual-exemplars.md` 中的范本原则转成设计阶段可执行的判断。它只借用版式语法与判断原则，不复制任何公司或作者的模板、品牌视觉、版式文件、图片、图标或字体。

## 两类范本锚点

### 锚点 A：咨询证据型（MGI / BCG 风格）

适合证据密集、需要读者只看标题序列就能理解论证的页面。

- **action title 写结论。** 标题是整页最重要的判断，写成短而完整的句子，带关键数字或方向，而不是话题标签；尽量两行以内，超限时拆页而不是缩小字号（[Slideworks, Action Titles](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。MGI 展品标题本身就是完整判断句（[MGI, Outperformers](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）。
- **每页有证据闭环。** 结论标题 + 证据对象 + 结论标注 + 来源脚注/SOURCE 行；大数字与关键标注放在证据附近（[MGI, Outperformers](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）。
- **按证据形态选主体。** 趋势与关系用图表，详细对比用表格，概念解释用简短文字，流程与时间线用过程条或时间线（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。
- **密度有结构。** 宽边距、栏间距、证据块分隔、颜色只强调关键信息；用眯眼测试检查关键信息是否仍然显著（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。
- **关键证据不上 notes。** notes 承载机制与口径补充，页面关键数字与对比要转化为可读证据块，不能只留在讲稿里。

### 锚点 B：编辑叙事型（Duarte / Presentation Zen）

适合单点主张、情绪转折、主视觉驱动的页面。

- **单页一个观点。** Duarte 要求先定 Big Idea，每页只表达一个想法，并检查每个元素是否支持该页标题（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。YC 用 `legible`、`simple`、`obvious` 概括标准，简单页面只表达一个想法，结论直接标注在图表旁（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。
- **陈述句标题。** 用陈述句标题直接说出要点，而不是模糊标签（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。
- **视觉优先与有限视觉系统。** 整屏摄影或图文对照作为主视觉，全 deck 维持少量颜色与字体（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。
- **留白有明确作用。** 留白（`Ma`/`Mu`）承担分组、强调、节奏或聚焦功能，不是把内容抽空（[Presentation Zen](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)）。设计取决于情境，固定规则可能变成束缚（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。
- **低调页有叙事职责。** 低密度/quiet 页用于强调、转折、回顾或情绪节拍，不用于凑页数或掩盖内容不足。

### 共享原则与分歧

- 两类锚点共享 claim-first、清晰层级、对齐网格、可读性、可核验来源与按场合调节密度。
- 分歧只在密度与视觉重心，不在是否需要明确主张（见仓库调研文档 `docs/research/visual-exemplars.md`）。同一 claim 可以选证据网格，也可以选主视觉，取决于受众、场合与时长。
- 密度由 `BRIEF.md` 的受众、场合与时长驱动，不设跨场景的唯一正确答案。

### Tufte 的数据墨水与装饰

- Tufte 的 data-ink ratio 与 chartjunk 原则要求减少非数据墨水与装饰性图表元素，让数据本身成为视觉主体（[Edward Tufte, Chartjunk](https://www.edwardtufte.com/notebook/chartjunk)；[The Visual Display of Quantitative Information](https://www.edwardtufte.com/book/the-visual-display-of-quantitative-information)）。
- 迁移到图表与表格：删除无信息量的网格线、渐变、3D 与装饰图标，直接标注关键点，保留单位、口径与来源。
- 极简不是通用硬约束。欧盟数据可视化指南记录了更丰富图表风格的取向（[data.europa.eu](https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins)），因此 Tufte 只作为图表/表格的可选清晰化方向，不写成 deckkit 的强制美学。

## 决策表：按 claim 类型选择锚点与视觉载体

| claim 的证据形态 | 锚点 | 视觉载体 | 版式候选 | 留白与节奏 | 必备约束 |
| --- | --- | --- | --- | --- | --- |
| 趋势、比较、归因数据 | A | 图表 | `chart` | 紧凑或标准 | 单位、caption、source、结论标注 |
| 多指标规模或关键数字 | A | 数字 | `metrics`、`big_number` | 标准 | 2 到 4 个指标，每个有说明与口径，配 source |
| 多维详细对比或字段清单 | A | 表格 | `table` | 紧凑 | 行列与单元格受限，caption 与 source |
| 流程、阶段、因果链 | A | 图示 | `process`、`cards` | 标准 | 每步有机制说明，不只标题 |
| 概念解释或单一洞见 | A 或 B | 图示、对比、数字 | `two_column`、`cards` | 标准 | 要点写具体机制，不列短句提纲 |
| 真实场景、人物、产品主视觉 | B | 图片 | `image_full`、`image`、`image_text` | 舒展或标准 | alt、caption、source、合法授权 |
| 案例证据加图片标注 | B 或 A | 图片 | `image_annotate`、`image_text` | 标准 | 标注指向正确对象，配 caption 与 source |
| 情绪转折、宣言、开场或收束 | B | 图片或低密度纯文字 | `image_full`、`section`、`statement`、`quote`、`closing` | 舒展 | 必须写明叙事理由，见低密度页规则 |

## 内容页最低证据期望

每个内容页至少满足：

1. 一个可验证的 claim，写成结论句，而不是话题。
2. 一个非纯文字视觉载体，只有 `title`、`section`、`closing` 例外。
3. 证据对象承载具体机制、指标、场景、案例或对比，不能只有几个短句组成的提纲。
4. 图表、表格、指标与数据型结论有 `source`；图表有单位与 `caption`；表格有 `caption` 与 `source`；图片有 `alt`、`caption`、`source`。
5. `notes` 补充口播 context，但不替代页面上的关键证据。
6. 版心被有意图地使用，不因内容不足留下可避免的大块空白。

内容无法满足时，优先补证据（不得补造）、改用更密集的视觉载体、合并页面或重写 claim。

## 低密度与 quiet 页面何时合法

低密度页面包括 `section`、`statement`、`quote`、`big_number`，以及 `image_full`、`closing` 等以单一主视觉或断言为主的页面。它们只在承担明确叙事职责时合法：

- 强调（emphasis）：把核心断言单独放大。
- 转折（transition）：章节切换或论点转向。
- 回顾（recap）：收束前重述关键判断。
- 情绪节拍（emotional beat）：主视觉或引语制造停顿与共鸣。

要求：

- spec 该页的 `留白与节奏` 写 `舒展`，并在 `构图与层级` 或 `证据`/`Notes 要点` 中写明上述叙事功能。
- `DESIGN.md` 记录本 deck 的 quiet 页面策略与比例约定；`section`、`statement`、`quote`、`big_number` 合计默认不超过总页数的 10% 到 15%。
- 不连续堆叠多个无理由的 quiet 页，不用它们凑页数或时长。
- 一个内容很少但排布失衡、焦点散落的页面，是意外空白，不是有意图的留白。

## 反模式

- **单个短块放在大面板里**：内容只占版式区域一小部分，其余是固定几何留下的空白。
- **内容页缺来源或说明**：图表、表格、指标、数据型结论没有 `source`，或缺少 `caption`、单位与口径。
- **巨型空面板**：面板或分栏因内容过少出现大面积未使用区域，尤其是固定高度的 `metrics`、`two_column`、`process`。
- **缩小字号或挤压间距**：为把内容塞进版式或让页面“看起来填满”而压到 `min_font_pt` 以下、改行距或关闭溢出检查。
- **用装饰填版**：添加与 claim 无关的图片、图表、图标或重复页面来占据空白。
- **补造证据**：为了让页面更满而编造数据、口径或案例，或把关键数字只藏在 notes 里。
- **把留白面积当唯一标准**：只看空白比例，不看焦点、分组与视觉平衡。
- **照搬模板**：复制咨询公司或作者的模板、品牌色、图标、字体、页脚版式或整页构图。

## 设计表字段如何编码证据载体与留白意图

`/design-deck` 的逐页设计列固定为 `版式 | 视觉载体 | 构图与层级 | 素材/图表规格 | 留白与节奏 | 证据`，各列职责：

| 字段 | 编码的证据或留白信息 | 写作要求 |
| --- | --- | --- |
| `版式` | 主视觉与支撑区的空间关系 | 一行构图描述；无法用现有 primitive 表达时写 `待新增:<name>` |
| `视觉载体` | 证据载体类型 | 非纯文字；证据密集时选图表、表格、指标、流程或双栏，不能只写纯文字 |
| `构图与层级` | 阅读顺序、主张与证据的闭合 | 写清听众先看什么、什么支撑 claim、强调点在哪；quiet 页在此写叙事功能 |
| `素材/图表规格` | 图表的字段、单位、口径、caption、source；图片规格与获取方式 | 没有额外素材时写 `无`；图片写主题、比例、分辨率、焦点、标注与 AI 限制 |
| `留白与节奏` | 密度档位与留白意图 | 取 `紧凑`、`标准`、`舒展`；低密度页写 `舒展` 并说明分组、强调、转折或呼吸理由 |
| `证据` | 证据来源、数据口径或缺口 | 与 `source` 对应；缺证据时标记缺口而不是补造 |

自检：内容页五列都填写且不是 `待设计`；每个内容页能指出证据对象与留白意图；低密度页有明确理由；证据密集页没有用空白或缩字替代证据。

## 借用边界

- 只抽象版式语法与判断原则，不复制任何公司的 slide master、模板、图标库、品牌色、字体、页脚版式或整页构图。
- 公开报告本身保留版权，例如 BCG 报告注明 `All rights reserved`（[BCG, Beyond Payments](https://web-assets.bcg.com/pdf-src/prod-live/beyond-payments-unlocking-africas-second-fintech-wave.pdf)）。只学习“结论标题、来源行、网格”等抽象做法。
- 不使用公开演示中的照片、插图、品牌标志或截图；素材必须自有或合法授权并记入 `assets/CREDITS.md`（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。
- 字体只用系统字体、开源字体或已授权字体，不复制企业专有字体。
- 尊重版权与品牌资产；不把公开 deck 的版式作为公司模板再分发。
- 不为了“看起来有设计感”而缩小文字或堆砌留白；密度与留白必须服务 claim 与叙事。

## 参考来源

- McKinsey Global Institute, Outperformers: High-growth emerging economies and the companies that propel them, September 2018: https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf
- Boston Consulting Group, Beyond Payments: Unlocking Africa's Second FinTech Wave, March 13, 2026: https://web-assets.bcg.com/pdf-src/prod-live/beyond-payments-unlocking-africas-second-fintech-wave.pdf
- Slideworks, BCG's Approach to Great Slides: A Practical Guide From a Former Consultant: https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant
- Slideworks, How to Write Slide Action Titles Like McKinsey: https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey
- Barbara Minto, The Minto Pyramid Principle Concept: https://www.barbaraminto.com/concept
- Y Combinator, Kevin Hale, How to design a better pitch deck: https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck
- Nancy Duarte / Duarte, 7 ways to make your best PowerPoint presentations: https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/
- Garr Reynolds, Presentation Zen, What is Good Presentation Design?: https://presentationzen.com/blog/what-is-good-presentation-design
- Garr Reynolds, Presentation Zen, Steve Jobs and the Zen Aesthetic on Stage: https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic
- Martin Fowler, Slideument: https://martinfowler.com/bliki/Slideument.html
- Edward Tufte, The Visual Display of Quantitative Information: https://www.edwardtufte.com/book/the-visual-display-of-quantitative-information
- Edward Tufte, Chartjunk: https://www.edwardtufte.com/notebook/chartjunk
- Publications Office of the European Union / data.europa.eu, Chart junk and data ink origins: https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins
- 仓库调研原文：`docs/research/visual-exemplars.md` 与 `docs/research/whitespace-audit-2027.md`

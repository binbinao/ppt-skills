# 公认优秀 PPT 范本与可迁移版式原则

- 研究问题：哪些公开、可核验的演示范本与设计原则，足以作为 `ppt-skills` 的分层参照；其中哪些模式可直接转成 `deckkit` 或 skills 的约束，哪些必须保留编辑判断。
- 调研日期：2026-12-22。
- 范围：咨询与商业证据型 deck、编辑与叙事图片型演示、公开 pitch deck 与演示设计权威原则。
- 版权立场：只抽象版式语法与判断原则，不复制任何公司的模板、品牌视觉、版式文件、图片、图标或字体。本文只引用公开链接与极短的展品标题事实，不嵌入受版权保护的幻灯片截图。

## 结论摘要

1. 咨询与商业证据型 deck 的稳定语法是“结论先行、action title、证据网格、来源可追溯”。公开的 McKinsey Global Institute 展品标题本身就是完整结论句，并配有脚注与来源行（[MGI, Outperformers, 2018](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）。
2. 编辑与叙事图片型的稳定语法是“单页一个观点、视觉优先、留白有明确作用”。YC 的官方设计指南把“legible, simple, obvious”作为三条标准，并要求每页只表达一个想法（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）；Duarte 建议用网格、有限视觉系统与整屏摄影服务单页观点（[Duarte, 2020](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。
3. 两条谱系共享的底层原则是 claim-first、清晰层级、对齐网格、可读性、可核验来源与按场合调节密度。它们的分歧在于密度与视觉重心，不在是否要有明确主张。
4. 可直接转为规则的部分包括：标题行数上限、单页 claim、数据来源提示、字号与对比度下限、图片分辨率、图片 alt 与 caption、主题 token 数量提示。必须保留编辑判断的部分包括：证据网格还是主视觉、留白是否有意图、图片选择与裁切焦点、叙事弧线、证据充分性与可信度。
5. “留白”不等于“空白”，“极简”也不是唯一正确风格。Presentation Zen 明确说设计取决于情境，规则可能变成束缚（[Presentation Zen, 2025](https://presentationzen.com/blog/what-is-good-presentation-design)）；欧盟数据可视化指南也记录了反对极简 Tufte 风格的另一种设计取向（[data.europa.eu](https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins)）。

## 1. 研究范围与证据质量

### 1.1 证据分层

| 层级 | 来源类型 | 本报告如何使用 | 局限 |
| --- | --- | --- | --- |
| 一手范本或原文 | 公开报告 PDF、官方机构指南、作者原文 | 提取可核验的标题、图表、版式与原则原话 | 公开报告不等于完整客户 deck；部分页面受地区或反爬限制 |
| 前从业者方法总结 | 前 McKinsey、BCG 顾问的公开文章 | 补充 action title、storyline、slide writing 的具体做法 | 属于商业博客，带模板销售动机，不是公司官方规范 |
| 二手索引与整理 | 公开 deck 链接合集 | 发现可进一步查看的公开 deck | 部分链接会失效、改址或无法抓取，需逐条核验 |

公开的完整 McKinsey、BCG、Bain 客户 deck 很少。可获取的公开材料更多是研究报告、政府或公共项目附件、演讲节选，以及前顾问总结的方法论。Slideworks 整理的公开 McKinsey deck 清单也说明其来源主要是公开出版物与公开演示，且包含较早期或外部材料，而不是内部客户文件（[Slideworks, 160+ Real McKinsey Presentations](https://slideworks.io/resources/47-real-mckinsey-presentations)）。

### 1.2 本次可访问性与核验说明

- 已直接读取并核验：MGI `Outperformers` 报告 PDF、BCG `Beyond Payments` 报告 PDF、YC Kevin Hale 原文、Duarte 原文、Presentation Zen 原文、仓库内 `AGENTS.md` 与 `GLOSSARY.md`。
- 通过检索摘要或索引间接引用：部分 McKinsey、BCG 页面，以及公开 deck 清单中的链接。
- 未能直接抓取：Business Insider 的 Airbnb 早期 pitch deck 页面、SlideShare 的 Airbnb 重制版、若干政府网站的公开 deck PDF 在本次环境中返回 403 或超时。因此本报告不依据 Airbnb deck 的具体版式细节下结论，只将 YC 官方指南和公开报告作为可核验依据。
- 证据性质：本报告中的设计原则来自一手范本与专家实践总结，不是受控实验结论。任何比例、字号或留白规则都应作为分层参照，而不是跨场景的绝对定律。

## 2. 咨询与商业证据型：稳定版式语法

### 2.1 结论先行与 action title

Barbara Minto 对 Pyramid Principle 的说明是：这是一种组织思考的过程，让想法更容易从页面跳出来并留在读者脑中（[Barbara Minto](https://www.barbaraminto.com/concept)）。McKinsey 校友文章也把 Minto 与 Pyramid Principle 视为她留给公司的重要方法资产（[McKinsey Alumni](https://www.mckinsey.com/alumni/news-and-events/global-news/alumni-news/barbara-minto-mece-i-invented-it-so-i-get-to-say-how-to-pronounce-it)）。前 BCG 顾问把这套逻辑落到演示结构上：先用 Pyramid Principle 明确主问题与主结论，再做 audience orientation、executive summary、用 action title 搭出 slide flow，最后评审迭代（[Slideworks, BCG's Approach to Great Slides](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。

Slideworks 对 action title 的定义很具体：action title 是整页最重要的点，写成短而完整的句子；它应该给出 takeaway，而不是只命名话题；读者只读标题序列就能理解整份 deck 的核心论证（[Slideworks, How to Write Slide Action Titles](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。该文给出的实操约束包括：

- 尽量控制在 15 个英文词以内，最多两行，超过两行应拆页而不是缩小字号（[Slideworks, Action Titles](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。
- 标题要具体、带关键数字或方向、使用主动语态、简单直接、全 deck 风格一致（[Slideworks, Action Titles](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。
- 如果标题难以概括，往往说明页面同时承载多个观点，或页面内容需要删减（[Slideworks, Action Titles](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。

MGI 的公开报告提供了直接的一手证据。其展品标题本身就是判断句，并且把核心动作或数字放在前半句：

- `GDP per capita growth among outperforming economies has far exceeded that of other emerging economies.`（[MGI, Outperformers, Exhibit E1](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）
- `Eighteen emerging economies sustained long-term GDP per capita growth, outperforming their peers.`（[MGI, Outperformers, Exhibit E2](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）
- `Outperformers lifted approximately 1.1 billion people out of extreme poverty and increased household consumption by about $3.2 trillion.`（[MGI, Outperformers, Exhibit E3](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）
- `Capital accumulation and total factor productivity have been major drivers of economic growth for outperforming economies.`（[MGI, Outperformers, Exhibit E4](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）

需要区分公开报告与客户 deck 的形态差异。BCG 的公开报告 `Beyond Payments` 使用断言式章节标题，例如 `The Next Phase Requires Moving Beyond Peer to Peer (P2P) Scale` 与 `Five Institutional Priorities to Turn Payment Scale to Financial Depth`，同时图表使用描述式图题，例如 `Figure 1: Projected FinTech revenue growth by region (2021–2030)`（[BCG, Beyond Payments, 2026](https://web-assets.bcg.com/pdf-src/prod-live/beyond-payments-unlocking-africas-second-fintech-wave.pdf)）。这说明“标题写结论”在演示页上最强，但报告式材料常把结论放在章节标题，把图题保留为描述性标签。迁移时不应把报告图题当作幻灯片 action title 的标准。

### 2.2 证据网格、图表旁结论与来源层

咨询型页面的典型结构不是“大标题加整段文字”，而是“结论标题 + 证据对象 + 结论标注 + 来源脚注”：

- MGI 的每个展品都有判断式标题、脚注，以及明确的 `SOURCE` 行，例如世界银行与 McKinsey Global Institute analysis（[MGI, Outperformers](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）。
- MGI 的页面把大数字与色块标注直接放在图表附近，例如 18 个经济体、约 11 亿人脱贫、约 3.2 万亿美元消费增量，让结论与证据在同一视觉区域内闭合（[MGI, Outperformers](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)）。
- 前 BCG 顾问建议按页面目的选择主体格式：关系与趋势用图表，详细对比用表格，概念解释用简短文字，流程与时间线用过程条、时间线或图形（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。
- 质量控制包括检查脚注和来源、拼写、字体与母版一致、对齐，以及附录承载支撑细节（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。
- 该文还给出一个具体但属于经验值的做法：主体正文使用两种字号，例如标题 16 磅与正文 14 磅，相差约 2 磅（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。这适合作为设计启发，不应作为硬性质检阈值。

### 2.3 信息密度与留白的咨询式用法

咨询型 deck 可以信息密度较高，但它的密度是有结构的：每页有明确结论标题，证据对象按网格排列，颜色只用来强调关键信息，页面保留宽边距与空白，并用“眯眼测试”检查关键信息是否仍然显著（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。文中列出的视觉最佳实践包括去除 chart junk、策略性使用颜色、全 deck 格式一致、后排可读、保留宽边距与留白（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。

这里的留白主要是结构性的：页边距、栏间距、证据块之间的分隔、结论标注周围的呼吸空间。它的作用是让读者快速分组与定位，而不是营造极简风格。高密度页面常见于阅读型或留档型材料，不能直接套用到现场演讲型 keynote。

## 3. 编辑与叙事图片型：图文关系、主视觉与留白边界

### 3.1 单页一个观点与显式结论

YC 的 Kevin Hale 用三个词概括演示设计标准：`legible`、`simple`、`obvious`（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。展开来看：

- Demo Day 只需要传达 5 到 7 个最重要的想法，通常对应 5 到 7 页（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。
- 简单的幻灯片只表达一个想法。作者用词源解释：`plex` 意为编织或折叠，简单想法只有一折；把多个想法塞进一页会让页面复杂（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。
- 让页面“显而易见”的办法包括把结论直接写成图表旁边的说明，例如在一张增长曲线图上直接标出结论，而不是让观众自己研究图表（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。该文附有前后对比图，例如 `ddaytips.076.png`，可直接查看显式标注的示例（[YC 示例图](https://blog.ycombinator.com/wp-content/uploads/2016/11/ddaytips.076.png)）。
- 可读性要求大字号、粗体、简单字体、高对比度，并把文字放在更易读的顶部位置（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。
- 该文把过多文字、过度解释与限定条件、每页过多品牌元素、没有标题或说明的照片、动画转场、截图等列为干扰项（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。

YC 的规则带有明确的场景边界：2 分 30 秒的 Demo Day、观众容易分心、需要立刻理解。它不是要求所有商业汇报都只有 5 页。该文也给出一个例外：当页面目的就是展示问题复杂度时，可以用大量图标或服务列表故意制造信息过载（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。

Duarte 的表述更接近通用的编辑原则：先确定 Big Idea，即独特观点加上利害相关之处；每一页只表达一个想法；为每页写出标题，再检查页面上的每个元素是否支持这个标题，不支持的内容移到别处（[Duarte, 7 ways to make your best PowerPoint presentations](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。

Presentation Zen 也把“页面标题”当作观点装置：它建议用陈述句标题直接说出页面要点，而不是模糊的标签；以“日本 72% 的兼职工作者是女性”为例，重设计后的页面使用清晰的陈述句标题、大字号与简洁视觉，而不是装饰性模板与 3D 饼图（[Presentation Zen, What is Good Presentation Design?](https://presentationzen.com/blog/what-is-good-presentation-design)）。该文同时提醒，面向渴求数据的技术观众时，页面可能看起来不同，但清晰与简洁仍然是目标（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。

### 3.2 图文关系与主视觉

- Duarte 建议把摄影纳入演示：照片可以单独占满整页，也可以作为背景并在其上放置文字；照片必须自有或合法使用；全 deck 维持有限视觉系统，例如只用少数颜色与两种字体（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。
- Presentation Zen 用 Steve Jobs 的发布会页面说明：当需要表达过去、现在、未来时，Jobs 用几页简单视觉而不是项目符号列表；他还允许屏幕在短时间内完全空白，以聚焦注意力并形成张力（[Presentation Zen, Steve Jobs and the Zen Aesthetic](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)）。
- 同一篇文章批评 Bill Gates 某页同时放入过多图片与文字、标题不是简短陈述句、视觉层级不清、渐变使用过度；作者认为这会削弱主视觉与观点的清晰度（[Presentation Zen](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)）。
- YC 把“没有标题或说明的照片”列为干扰，并强调图表要直接写出结论；截图、录屏与视频往往同时违反可读、简单、显而易见三条标准（[Y Combinator, Kevin Hale](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。

主视觉占比没有可靠来源支持一个通用百分比。可迁移的判断是：主视觉应当成为 claim 的主要证据或情绪锚点，标题与说明保持短小，文字叠加时仍需保证对比度与可读性。不要从“整屏照片”推导出“每页都必须整屏照片”。

### 3.3 留白：有意图的负空间，还是意外空白

Presentation Zen 对留白的解释最完整：它引用 `Ma`（間）表示空间、间隔或负空间，引用 `Mu` 表示空无也可以是有意义的表达元素；很多人害怕空白，习惯把每一寸都塞满文字、图表、标志和颜色（[Presentation Zen, Steve Jobs and the Zen Aesthetic](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)）。文章还把 `kanso` 解释为以最少手段达到最大效果，并列出禅意美学的几个方向：简洁、含蓄、优雅、暗示而非说尽、自然、留白、减少非必要元素（[Presentation Zen](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)）。

但该文并没有把留白写成公式。另一篇文章明确说设计“取决于情境”，简洁不等于简单化，静态规则可能变成束缚，设计师需要运用判断（[Presentation Zen, What is Good Presentation Design?](https://presentationzen.com/blog/what-is-good-presentation-design)）。因此，留白的判据不是“空白面积大”，而是空白是否承担了分组、强调、节奏或聚焦功能。一个内容很少但排布失衡、焦点散落的页面，仍然是意外空白，不是有意图的留白。

Martin Fowler 从媒介分工角度给出另一个边界：幻灯片是演讲的视觉通道，不是独立文档；把幻灯片与文档混在一起的 `Slideument` 对两种用途都不好（[Martin Fowler, Slideument](https://martinfowler.com/bliki/Slideument.html)；[Martin Fowler, Slide Principles](https://martinfowler.com/articles/never-send-slides/slide-principles.html)）。

Tufte 的 data-ink ratio 与 chartjunk 原则批判装饰性图表元素（[Edward Tufte, Chartjunk](https://www.edwardtufte.com/notebook/chartjunk)）。但欧盟数据可视化指南也记录了另一类取向：对 Tufte 式极简主义的反思，以及信息更丰富的图表设计风格（[data.europa.eu](https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins)）。因此，极简只应作为可选视觉方向，不应成为 deckkit 的通用硬性美学约束。

## 4. 可迁移模式清单

下表中的“约束类型”分为两类：`可自动检查` 表示可以通过确定性检查或主题 token 校验；`编辑判断` 表示需要在 spec、设计评审或逐页视觉检查中由人或 agent 判断。

| 模式 | 可核验依据 | deckkit 或 skills 落点 | 约束类型 |
| --- | --- | --- | --- |
| 标题写成结论句，而不是话题标签 | MGI 展品标题与 Slideworks action title 指南（[MGI](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)；[Slideworks](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)） | slide 标题字段与 `max_title_lines`；skills 中的 claim-first 写作指引 | 可自动检查行数，句子质量属编辑判断 |
| 每页只表达一个 claim | YC 单页一想法与 Duarte 一页一观点（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)；[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)） | `claim` 字段与 spec 的逐页 Slide Plan；当标题无法概括或内容冲突时拆页 | 编辑判断为主 |
| 证据网格与图表旁结论 | MGI 展品的数字标注与来源行；Slideworks 按目的选格式（[MGI](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)；[Slideworks](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)） | 图表、metrics、table 等 slide 类型的布局与说明字段；证据对象与结论相邻 | 编辑判断 |
| 数据页保留来源行 | MGI 展品的 `SOURCE` 行；deckkit 已对 metrics 给出缺失 source 提示 | 把 source 提示扩展到 chart、table 与含数字结论的 slide | 可自动检查，建议 warning |
| 标题最多两行，超限拆页而不是缩字 | Slideworks action title 规则；deckkit 默认 `max_title_lines=2` | 已有标题行数检查；skills 指导拆页 | 可自动检查 |
| 字号下限、对比度、文本溢出与列表项上限 | YC 可读性要求；deckkit 现有字号、对比度、溢出与 `max_bullets` 检查（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)） | deckkit 已有 checks，可调阈值但不应取消 | 可自动检查 |
| 有限视觉系统：少量颜色与字体 | Duarte 建议只用两种颜色与两种字体；咨询式页面强调全 deck 一致（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)；[Slideworks](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)） | theme token 与 `theme.yaml` 字体、颜色清单；可做 soft warning | 可自动检查数量，审美选择属编辑判断 |
| 主视觉优先：整屏图或图文对照 | Duarte 整屏摄影建议；deckkit 已有 `image_full`、`image`、`image_text` 类型（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)） | 视觉方向与 Slide Plan；hero 页用 `image_full` 并保留 `scrim`、`caption`、`alt` | 可自动检查素材与分辨率，选图属编辑判断 |
| 图片必须有标题、说明与授权信息 | YC 提醒无标题照片是干扰；Duarte 强调照片自有或合法使用；deckkit 有 alt、caption 与 credit manifest 检查 | 已有 `assets/CREDITS.md` 与图片元数据检查 | 可自动检查 |
| 留白承担分组、强调或节奏功能 | Presentation Zen 的 `Ma`、`Mu` 与 `kanso`（[Presentation Zen](https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic)） | 视觉评审清单：页边距、栏间距、结论周围呼吸空间、页面平衡 | 编辑判断为主；避免硬性留白比例 |
| 按场合调节密度 | YC Demo Day 的 5 到 7 页与例外；Presentation Zen 的情境依赖（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)；[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)） | `BRIEF.md` 中记录受众、场合、时长；spec 选择页面类型 | 编辑判断 |
| 读屏版与演讲版分开 | Martin Fowler 的 Slideument 警告（[Martin Fowler](https://martinfowler.com/bliki/Slideument.html)） | 若需要讲义，另做详细文档或 talk notes，不把完整段落塞进幻灯片 | 编辑判断 |

## 5. 可直接转成 deckkit 与 skills 规则的模式

以下建议只涉及约束层与写作指引，不改变任何品牌模板或引用受版权保护素材。

1. **标题约束以行数为准，不以英文词数为准。** deckkit 默认 `max_title_lines=2`，与咨询 action title 的最多两行一致（`deckkit/model.py`；[Slideworks](https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey)）。中文一个“词”的字数差异大，不应直接照搬“15 个英文词”的阈值。`skills` 侧应强调标题写结论、写 takeaway、避免话题标签，并把“标题无法概括时拆页”写成明确指引。
2. **数据来源提示从 metrics 扩展到 chart、table 与数据型结论。** MGI 展品均带来源行（[MGI](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf)），deckkit 目前对 metrics 缺少 source 已给出 warning（`deckkit/checks.py`）。把同类 warning 延伸到图表与表格页，风险低且容易验证。
3. **图表页的标题与结论应显式写出。** YC 建议把结论直接标注在图表旁（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）；skills 可以在 chart 或 number 页的写作模板中检查“标题是否陈述发现”“结论是否在视觉对象附近”，但不需要自动判断句子的洞察力。
4. **保留并强化字号、对比度、溢出、列表项与图片分辨率检查。** 这些约束直接对应 YC 的可读性要求与 Duarte 的网格、视觉系统建议（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)；[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)），且 deckkit 已有确定性检查（`deckkit/checks.py`）。
5. **对 theme token 做软提示，而不是硬性审美裁决。** Duarte 建议有限颜色与两种字体（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)），可以在 `theme.yaml` 校验中对字体族与颜色数量给出 warning，但不要把“必须两种颜色”当作普遍规则。
6. **把 hero 视觉纳入 slide 类型契约。** deckkit 已有 `image_full` 及 fit、focus、scrim、caption、alt 支持，以及 `image`、`image_text`、`image_grid`、`image_annotate`。这与“主视觉优先、结论显式、来源与授权可追溯”的范本一致（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)；[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。检查重点应是图片分辨率、alt/caption、授权登记与文字叠加可读性。
7. **不要新增“留白面积百分比”硬检查。** 留白是否有效取决于分组、层级与视觉平衡，不能靠单一比例判定。可把页边距、安全区、元素碰撞与溢出作为确定性边界，把留白意图放入逐页视觉评审。
8. **把“只读标题序列”作为 deck 级评审动作。** 咨询方法用标题序列检验 storyline（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。可以做成 skills 的 review prompt 或人工检查清单，而不是自动断言标题质量。

## 6. 必须保留编辑判断的模式

以下内容不适合写成 deckkit 的硬性规则，否则会把一种场景的正确答案强加给所有 deck：

- **页面形态选择。** 同一份 claim 可以用证据网格、对比图、数字页、整屏图片或引语页表达。咨询 evidence grid 与编辑型 hero 页面都成立，取决于受众、场合、时长与内容性质（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)；[Slideworks](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。
- **信息密度。** 读屏型报告、技术评审与 2 分 30 秒 Demo Day 的合适密度不同；YC 还允许为了表达复杂度而故意密集（[YC](https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck)）。应由 `BRIEF.md` 的受众与场合驱动选择，而不是全局上限。
- **留白是否有意图。** 留白是主动的视觉元素还是布局失衡，需要看焦点、对齐、分组、页面重量分布。Presentation Zen 主张情境依赖与判断（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。
- **图片选择、裁切焦点与情绪。** Duarte 建议整屏照片与图文叠加（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)），但选择哪张图、裁切中心在哪里、人物视线与 claim 是否匹配，属于编辑判断，无法由分辨率或对比度检查替代。
- **叙事弧线与页面顺序。** Pyramid Principle 建议结论先行（[Barbara Minto](https://www.barbaraminto.com/concept)），但技术受众可能更适合逐步建立论证，混合受众需要清晰的路标（[Slideworks, BCG's Approach](https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant)）。顺序不是固定模板。
- **证据是否充分、可信与相关。** 来源行可以检查是否填写，无法检查来源是否权威、样本是否足够、结论是否被数据支持。这些必须由作者与评审判断（[MGI](https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf) 的展品同时需要解释与来源）。
- **审美方向与例外。** 极简、留白、少色、两字体是可选方向，不是普遍标准。Tufte 式 data-ink 极简有批评与替代风格（[data.europa.eu](https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins)）；Presentation Zen 也说规则可能成为束缚（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。

## 7. 版权、品牌与素材边界

- 不复制 McKinsey、BCG、Bain 或任何公司的 slide master、模板、图标库、品牌色、字体、页脚版式或整页构图。公开报告本身标注版权保留，例如 BCG 报告注明 `All rights reserved`（[BCG, Beyond Payments](https://web-assets.bcg.com/pdf-src/prod-live/beyond-payments-unlocking-africas-second-fintech-wave.pdf)）。只学习“结论标题、来源行、网格”等抽象语法。
- 不把公开演示中的照片、插图、品牌标志或截图直接放入 deck 或模板。Duarte 明确要求使用自有或合法授权的照片（[Duarte](https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/)）。工作区素材应通过 `assets/CREDITS.md` 记录来源、许可与哈希。
- 字体使用系统字体、开源字体或已授权字体，不复制企业专有字体。本文只引用公开链接与展品标题事实，不嵌入受版权保护的幻灯片图片。
- 对公开 deck 只保留链接与高层模式描述，不把其版式作为公司模板再分发。

## 8. 局限与后续验证

1. 本次无法稳定访问多个公开 deck 链接，包括 Business Insider 的 Airbnb 原始 pitch deck 页面与若干政府附件 PDF。因此报告主要依赖可核验的 MGI、BCG 公开 PDF、YC 官方指南与设计作者原文，未对 Airbnb 等早期 pitch deck 的每页版式作断言。
2. 设计原则多为专家实践与案例总结，缺少受控实验。Presentation Zen 本身也强调情境依赖（[Presentation Zen](https://presentationzen.com/blog/what-is-good-presentation-design)）。
3. 中文排版尚未有一手公开范本给出同等细密的 action title 长度阈值。建议后续用仓库真实 deck 做小样本校准：观察两行标题在 16:9 页面上的平均字数、拆页频率与可读性，而不是直接移植英文词数。
4. 若要核对公开 deck 的视觉细节，建议在可正常访问这些政府或机构站点的网络环境中，逐页检查 MGI、BCG 公开展品、政府项目 deck 与 YC 示例图，并记录截图来源与访问日期。

## 9. 主要来源

### 一手或机构来源

- Barbara Minto, The Minto Pyramid Principle Concept: https://www.barbaraminto.com/concept
- McKinsey Alumni, Barbara Minto 与 MECE / Pyramid Principle: https://www.mckinsey.com/alumni/news-and-events/global-news/alumni-news/barbara-minto-mece-i-invented-it-so-i-get-to-say-how-to-pronounce-it
- McKinsey Global Institute, Outperformers: High-growth emerging economies and the companies that propel them, September 2018, 公开报告 PDF: https://www.mckinsey.com/~/media/mckinsey/industries/public%20and%20social%20sector/our%20insights/outperformers%20high%20growth%20emerging%20economies%20and%20the%20companies%20that%20propel%20them/mgi-outperformers-full-report-sep-2018.pdf
- Boston Consulting Group, Beyond Payments: Unlocking Africa's Second FinTech Wave, March 13, 2026, 公开报告 PDF: https://web-assets.bcg.com/pdf-src/prod-live/beyond-payments-unlocking-africas-second-fintech-wave.pdf
- Y Combinator, Kevin Hale, How to design a better pitch deck: https://www.ycombinator.com/library/2u-how-to-design-a-better-pitch-deck
- Y Combinator, 显式结论示例图 ddaytips.076.png: https://blog.ycombinator.com/wp-content/uploads/2016/11/ddaytips.076.png
- Nancy Duarte / Duarte, 7 ways to make your best PowerPoint presentations, updated October 19, 2020: https://www.duarte.com/blog/7-ways-to-make-your-best-powerpoint-presentations/
- Duarte, Ultimate Guide to Contrast: https://www.duarte.com/blog/ultimate-guide-to-contrast
- Garr Reynolds, Presentation Zen, What is Good Presentation Design?, October 25, 2025: https://presentationzen.com/blog/what-is-good-presentation-design
- Garr Reynolds, Presentation Zen, Steve Jobs and the Zen Aesthetic on Stage, January 3, 2026: https://presentationzen.com/blog/steve-jobs-and-the-zen-aesthetic
- Martin Fowler, Slide Principles: https://martinfowler.com/articles/never-send-slides/slide-principles.html
- Martin Fowler, Slideument: https://martinfowler.com/bliki/Slideument.html
- Edward Tufte, The Visual Display of Quantitative Information: https://www.edwardtufte.com/book/the-visual-display-of-quantitative-information
- Edward Tufte, Chartjunk: https://www.edwardtufte.com/notebook/chartjunk
- Publications Office of the European Union / data.europa.eu, Chart junk and data ink origins: https://data.europa.eu/apps/data-visualisation-guide/chart-junk-and-data-ink-origins

### 前从业者分析与公开 deck 索引

- Slideworks, BCG's Approach to Great Slides: A Practical Guide From a Former Consultant, updated February 11, 2025: https://slideworks.io/resources/bcg-approach-to-great-slides-practical-guide-from-former-consultant
- Slideworks, How to Write Slide Action Titles Like McKinsey, updated September 20, 2023: https://slideworks.io/resources/how-to-write-action-titles-like-mckinsey
- Slideworks, 160+ Real McKinsey Presentations, Deconstructed by Ex-MBB Consultants: https://slideworks.io/resources/47-real-mckinsey-presentations
- Slideworks, 公开 Bain 与 BCG deck 索引: https://slideworks.io/resources/30-real-bain-presentations ; https://slideworks.io/resources/54-real-bcg-presentations

### 公开 pitch deck 相关入口与可访问性说明

- Business Insider, Airbnb's First-Ever Pitch Deck（本次抓取超时，未据此下结论）: https://www.businessinsider.com/bi-prime-airbnb-first-pitch-deck
- SlideShare, Pitch Deck Airbnb (2009) 重制版（本次抓取超时，仅作为入口记录）: https://www.slideshare.net/slideshow/pitch-deck-airbnb-2009/72719483
- Sequoia Capital, Writing a Business Plan（搜索摘要提到以尽量少的文字提供大量信息、15 至 20 页；正文抓取未完成，故未作为核心证据）: https://articles.sequoiacap.com/writing-a-business-plan

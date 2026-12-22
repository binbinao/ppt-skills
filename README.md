# PPT Skills

面向演示文稿（PPTX）写作的 agent skills 与声明式渲染工具链。借鉴 [`mattpocock/skills`](https://github.com/mattpocock/skills) 的思路：小、可组合、stateful workspace，以及从 idea 到交付的完整 flow，而不是一堆互不相关的写作 prompt。

核心差别在于 **tight feedback loop**：每个页面都用 [`claim-first`](./skills/deck/claim-first/SKILL.md) 驱动，先写 claim 与验收标准，再运行 `deckkit check`、`deckkit render` 并用渲染图目检。机械性错误变成确定性检查，判断性问题交给 [`deck-review`](./skills/deck/deck-review/SKILL.md) 的双轴评审。

![15 页 Showcase Deck 预览](./examples/showcase-deck/final/preview-contact-sheet.png)

上图来自仓库内的完整示例 [`examples/showcase-deck`](./examples/showcase-deck)。可直接打开 [`showcase-deck.pptx`](./examples/showcase-deck/final/showcase-deck.pptx) 或 [`showcase-deck.pdf`](./examples/showcase-deck/final/showcase-deck.pdf)。

## 安装

### 1. 准备环境

- Python 3.10+
- 推荐安装 [`uv`](https://docs.astral.sh/uv/)
- 视觉预览需要 LibreOffice（`soffice`）与 poppler（`pdftoppm`）；没有它们时仍可运行 `check` 与 `build`

### 2. 安装 deckkit

```bash
git clone https://github.com/binbinao/ppt-skills.git
cd ppt-skills
uv tool install -e .
deckkit --version
```

如果偏好 venv：

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/deckkit --version
```

或者完全跳过安装，直接使用仓库自带的启动脚本 `./bin/deckkit`（需要系统 Python 已安装 `python-pptx`、`PyYAML`、`Pillow`）。示例：`./bin/deckkit init my-deck && cd my-deck && ./bin/deckkit check`。

### 3. 接入 skills

在 Claude Code 中可以把本仓库作为本地 plugin 加载：

```bash
/plugin marketplace add /absolute/path/to/ppt-skills
/plugin install deck-skills@ppt-skills
```

在 omp 中安装到用户层：

```bash
omp plugin marketplace add /absolute/path/to/ppt-skills
omp plugin install deck-skills@ppt-skills --scope user
```

安装后可用 `omp skill list` 确认 `design-deck` 等技能已加载。如果你的 harness 使用 skills.sh 约定，也可以尝试：

```bash
npx skills@latest add binbinao/ppt-skills
```

注意：`npx skills` 只安装 skills，不会安装 `deckkit`；上面的第 2 步仍需执行，或改走 `./bin/deckkit`。

## 快速开始

先确认 `deckkit --version` 可以运行，然后初始化工作区并渲染示例：

```bash
deckkit init my-deck
cd my-deck
deckkit check
deckkit build
deckkit render
```

使用 `./bin/deckkit` 时，把命令替换为 `/path/to/ppt-skills/bin/deckkit`。

`deckkit init` 会生成一个示例 deck 工作区，包含 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`slides/*.md` 与 `.scratch/`。在 agent 中打开工作区后，推荐按下面的顺序开始：

1. 运行 `/setup-deck-skills` 检查字体、deckkit 与预览工具
2. 运行 `/grill-with-brief`，把受众、目标与约束写进 `BRIEF.md`
3. 运行 `/to-deck-spec`，收束故事弧线与逐页计划
4. 运行 `/design-deck`，选择视觉方向并填写逐页设计字段
5. 运行 `/to-slide-tickets`，拆成逐页垂直切片
6. 按 ticket 运行 `/build-deck`，或运行 `/build-deck-spec` 并行推进整份 spec
7. 由 `deck-review` 做双轴评审，由 `deck-package` 整理交付证据，再用 `/deck-retro` 回顾

复现完整示例的检查与渲染：

```bash
cd examples/showcase-deck
deckkit check
deckkit render
```

生成结果位于 `examples/showcase-deck/dist/`；已提交的成品副本位于 `examples/showcase-deck/final/`，包含 `.pptx`、`.pdf` 与预览拼图。该示例同时演示 `image`、`image_full`、`image_grid` 与 `image_annotate` 的 `alt`、`caption`、`source` 与 `assets/CREDITS.md` 登记流程。

设计阶段示例位于 [`examples/design-stage-deck`](./examples/design-stage-deck)，展示已填写的 spec 设计列、带 `**Design:**` 的 ticket 以及 `image_text`、`cards`、`process`、`metrics`、`two_column` 页面：

```bash
cd examples/design-stage-deck
deckkit check
deckkit render
```

视觉预览依赖 LibreOffice `soffice` 与 poppler `pdftoppm`。没有这些工具时仍可执行 `deckkit check` 与 `deckkit build`，但不能声称视觉验证通过。macOS 上 `deckkit render` 会自动生成包含系统字体目录的临时 fontconfig 配置并传给 LibreOffice，无需手动设置 `FONTCONFIG_FILE`；如果调用方已经设置该变量则保持原值。渲染后可用 `pdffonts dist/<name>.pdf` 确认中文字体已嵌入。

## 主流程

```mermaid
flowchart LR
  A[想法或需求] --> B["/grill-with-brief"]
  B -->|需要验证故事线或版式| P["/storyboard"]
  P --> B
  B --> C{跨 session?}
  C -->|是| D["/to-deck-spec"]
  D --> DD["/design-deck"]
  DD --> E["/to-slide-tickets"]
  E --> F1["/build-deck<br/>每 ticket fresh session"]
  E --> F2["/build-deck-spec<br/>按 task graph 并行"]
  C -->|否| F1
  F1 --> G["/deck-review<br/>Brief + Design 双轴"]
  F2 --> G
  G --> H["/deck-package"]
  H --> I["/deck-retro"]
```

入口匝道：`/deck-triage` 处理外部请求与反馈，`/diagnosing-decks` 诊断坏掉的 deck，`/deck-wayfinder` 处理一个 session 装不下的巨大模糊 effort，`/improve-deck-system` 整理模板与 deck 系统。

图中带 `/` 的入口多数是 user-invoked；`claim-first`、`deck-review`、`deck-package`、`source-visuals` 等 model-invoked skill 可以由 agent 自动触发，也可以直接点名调用。`build-deck` 与 `build-deck-spec` 在构建时都会调用 `claim-first`；构建图片页时调用 `source-visuals`，由它负责素材来源、授权、AI 标注与 `assets/CREDITS.md`，只有获用户或 ticket 授权时才运行 `deckkit image` 搜索或生图。

## Skills

下表按 invocation 分组列出全部 skills。术语定义见 [GLOSSARY.md](./GLOSSARY.md)，bucket 说明见 [skills/README.md](./skills/README.md)，调用规则见 [docs/invocation.md](./docs/invocation.md)。

### User-invoked

| 分类 | Skill | 一行描述 |
| --- | --- | --- |
| deck | [`ask-deck`](./skills/deck/ask-deck/SKILL.md) | 按当前情境推荐合适的 PPT 技能或流程 |
| deck | [`setup-deck-skills`](./skills/deck/setup-deck-skills/SKILL.md) | 首次装配 deck 工作区、deckkit 与预览工具 |
| deck | [`grill-with-brief`](./skills/deck/grill-with-brief/SKILL.md) | 通过访谈把演示需求写入 BRIEF、GLOSSARY 与 ADR |
| deck | [`to-deck-spec`](./skills/deck/to-deck-spec/SKILL.md) | 把当前对话收束成可构建的 deck spec |
| deck | [`design-deck`](./skills/deck/design-deck/SKILL.md) | 选择视觉方向并填写 spec 的逐页设计字段 |
| deck | [`to-slide-tickets`](./skills/deck/to-slide-tickets/SKILL.md) | 把 spec 拆成逐页垂直切片与 blockers |
| deck | [`build-deck`](./skills/deck/build-deck/SKILL.md) | 按单个 ticket 构建页面并完成检查、渲染与评审 |
| deck | [`build-deck-spec`](./skills/deck/build-deck-spec/SKILL.md) | 按 task graph 并行构建整份 spec，在 integration branch 上收尾 |
| deck | [`deck-retro`](./skills/deck/deck-retro/SKILL.md) | 回顾一次 deck session，改进环境而不是页面 |
| deck | [`deck-wayfinder`](./skills/deck/deck-wayfinder/SKILL.md) | 把巨大模糊演示需求画成 decision map，逐个解决后交给 spec |
| deck | [`deck-triage`](./skills/deck/deck-triage/SKILL.md) | 分拣外部 deck 请求、反馈与旧 deck 问题，产出 ready tickets |
| deck | [`improve-deck-system`](./skills/deck/improve-deck-system/SKILL.md) | 寻找模板、token 与检查规则的深化机会 |
| deck | [`rehearse`](./skills/deck/rehearse/SKILL.md) | 预演时间预算、口播节奏与 Q&A |
| productivity | [`grill-me`](./skills/productivity/grill-me/SKILL.md) | 无状态的持续追问访谈 |
| productivity | [`handoff`](./skills/productivity/handoff/SKILL.md) | 把当前对话压缩成交接文档 |
| productivity | [`teach`](./skills/productivity/teach/SKILL.md) | 在当前目录跨 session 学习一个概念 |
| productivity | [`to-questionnaire`](./skills/productivity/to-questionnaire/SKILL.md) | 把阻塞信息整理成供他人填写的问卷 |
| productivity | [`wait-what`](./skills/productivity/wait-what/SKILL.md) | 用缺失的 context 与术语表重新表述不理解的内容 |

### Model-invoked

| 分类 | Skill | 一行描述 |
| --- | --- | --- |
| deck | [`claim-first`](./skills/deck/claim-first/SKILL.md) | 用 red-green 循环构建单页，`SLIDE-FORMAT.md` 的 owning skill |
| deck | [`deck-review`](./skills/deck/deck-review/SKILL.md) | 并行 subagents 的 Brief/Spec 与 Design/Standards 双轴评审 |
| deck | [`deck-design`](./skills/deck/deck-design/SKILL.md) | slide system 的 deep-module 设计词汇；单份 deck 设计走 `/design-deck` |
| deck | [`narrative-modeling`](./skills/deck/narrative-modeling/SKILL.md) | 打磨受众、术语与 claim，维护 GLOSSARY 与 ADR |
| deck | [`storyboard`](./skills/deck/storyboard/SKILL.md) | 用一次性故事板或版式变体回答设计问题 |
| deck | [`research`](./skills/deck/research/SKILL.md) | 对照一手来源调研并留下带引用的 Markdown |
| deck | [`deck-package`](./skills/deck/deck-package/SKILL.md) | 组织 deck 摘要、验证证据、交付物与 door 判断 |
| deck | [`diagnosing-decks`](./skills/deck/diagnosing-decks/SKILL.md) | 诊断渲染、版式、字体或叙事的坏掉状态 |
| deck | [`source-visuals`](./skills/deck/source-visuals/SKILL.md) | 图片素材来源、授权、AI 标注与 CREDITS 的单一 owner，检查分辨率、alt 与图表诚信 |
| productivity | [`grilling`](./skills/productivity/grilling/SKILL.md) | 持续追问的访谈 primitive |
| productivity | [`wizard`](./skills/productivity/wizard/SKILL.md) | 生成交互式 bash 向导完成只有人能做的步骤 |
| productivity | [`writing-for-agents`](./skills/productivity/writing-for-agents/SKILL.md) | 编写 agent 消费文档的 reference |
| misc | [`setup-deck-checks`](./skills/misc/setup-deck-checks/SKILL.md) | 把 deckkit 检查接入 pre-commit 或 CI |
| misc | [`git-guardrails-claude-code`](./skills/misc/git-guardrails-claude-code/SKILL.md) | 阻止危险 git commands 的 Claude Code hook |

## 工作区结构

```text
<deck-workspace>/
├── BRIEF.md              # 受众、场合、目标、约束
├── GLOSSARY.md           # 术语与统一措辞
├── DESIGN.md             # 视觉约定与理由
├── theme.yaml            # 颜色、字体、字号、版式间距与 slide 尺寸 token
├── deck.yaml             # deck 名称、时长、页数上限与检查配置
├── slides/NN-slug.md     # 每页内容，按文件名排序
├── assets/               # 图片、素材与 CREDITS.md
├── docs/adr/             # 叙事与格式决策记录
├── .scratch/<slug>/      # spec、slide tickets、research、rehearsal
└── dist/                 # pptx、pdf 与 png 输出
```

## deckkit 命令

```bash
deckkit init <dir>      # 初始化示例工作区
deckkit check [dir]     # 确定性检查
deckkit check --json    # 输出机器可读 JSON，用于 CI 与 agent
deckkit build [dir]     # 检查通过后生成 dist/<name>.pptx
deckkit render [dir]    # 构建并生成 PDF 与 dist/png/slide-*.png；macOS 自动处理系统中文字体
```

`deckkit render` 在 macOS 上会自动生成包含系统字体目录的临时 fontconfig 配置并传给 LibreOffice，无需手动设置 `FONTCONFIG_FILE`；调用方已设置时保持原值，非 macOS 平台不做改动。渲染后可用 `pdffonts dist/<name>.pdf` 确认中文字体已嵌入。

确定性检查覆盖 frontmatter、claim、speaker notes、占位符、标题与正文溢出估算、表格密度、图片存在、主题对比度、最小字号、页数上限，以及低密度页比例、连续纯文字页、视觉页比例与短要点等节奏规则。完整 slide 语法与配置见 [`claim-first/SLIDE-FORMAT.md`](./skills/deck/claim-first/SLIDE-FORMAT.md)。

## 仓库文档

- [SCOPE.md](./SCOPE.md)：什么属于这个仓库
- [docs/usage.md](./docs/usage.md)：deckkit 使用说明与格式配置指南
- [docs/invocation.md](./docs/invocation.md)：User-invoked 与 Model-invoked 规则
- [docs/PHASE-BOUNDARIES.md](./docs/PHASE-BOUNDARIES.md)：phase 边界与上下文卫生
- [GLOSSARY.md](./GLOSSARY.md)：仓库术语
- [AGENTS.md](./AGENTS.md)：仓库维护规则
- [skills/README.md](./skills/README.md)：按 bucket 浏览全部 skills
- [CREDITS.md](./CREDITS.md) 与 [LICENSE](./LICENSE)：来源与许可证

## 开发

```bash
python3 -m unittest discover -s tests -t .
```

修改 plugin manifest 后运行：

```bash
claude plugin validate . --strict
```

## Credits 与 License

- 通用工作流 skills 与仓库组织方式借鉴自 [`mattpocock/skills`](https://github.com/mattpocock/skills) 与 [`mattpocock-skills-zh-CN`](https://github.com/vinvcn/mattpocock-skills-zh-CN)（MIT）。详见 [CREDITS.md](./CREDITS.md)。
- 本仓库使用 MIT License，见 [LICENSE](./LICENSE)。

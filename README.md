# PPT Skills

面向演示文稿（PPTX）写作的 agent skills 与声明式渲染工具链。借鉴 [`mattpocock/skills`](https://github.com/mattpocock/skills) 的思路：小、可组合、stateful workspace，以及从 idea 到交付的完整 flow，而不是一堆互不相关的写作 prompt。

核心差别在于 **tight feedback loop**：每个页面都用 `claim-first` 驱动，先写 claim 与验收标准，再运行 `deckkit check`、`deckkit render` 并用渲染图目检。机械性错误变成确定性检查，判断性问题交给 `/deck-review` 的双轴评审。

## 30 秒安装

```bash
git clone <你的仓库地址> ppt-skills
cd ppt-skills
uv tool install -e .        # 推荐：隔离环境，可直接使用 deckkit
```

如果偏好 venv：

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

或者完全跳过安装，直接使用仓库自带的启动脚本 `./bin/deckkit`（需要系统已安装 `python-pptx`、`PyYAML`、`Pillow`）。示例：`./bin/deckkit init my-deck && cd my-deck && ./bin/deckkit check`。

在 Claude Code 中可以把本仓库作为本地 plugin 加载：

```bash
/plugin marketplace add /absolute/path/to/ppt-skills
/plugin install deck-skills@ppt-skills
```

或者只安装 skills：

```bash
npx skills@latest add <owner>/ppt-skills
```

## 快速开始

```bash
deckkit init my-deck
cd my-deck
deckkit check
deckkit build
deckkit render
```

使用 `./bin/deckkit` 时，把命令替换为 `/path/to/ppt-skills/bin/deckkit`。

`deckkit init` 会生成一个示例 deck 工作区，包含 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`slides/*.md` 与 `.scratch/`。在 agent 中先运行 `/setup-deck-skills` 完成字体与工具链配置，然后运行 `/grill-with-brief` 开始访谈。

仓库内自带一份完整示例 [`examples/showcase-deck`](./examples/showcase-deck)，包含 12 页完整演示、主题、流程图素材与 spec。运行：

```bash
cd examples/showcase-deck
deckkit check
deckkit render
```

生成结果位于 `examples/showcase-deck/dist/`；已提交的成品副本位于 `examples/showcase-deck/final/`，包含 `.pptx`、`.pdf` 与预览拼图。

视觉预览依赖 LibreOffice `soffice` 与 poppler `pdftoppm`。没有这些工具时仍可执行 `deckkit check` 与 `deckkit build`，但不能声称视觉验证通过。

## 主流程

```mermaid
flowchart LR
  A[想法或需求] --> B["/grill-with-brief"]
  B -->|需要验证故事线或版式| P["/storyboard"]
  P --> B
  B --> C{跨 session?}
  C -->|是| D["/to-deck-spec"]
  D --> E["/to-slide-tickets"]
  E --> F["/build-deck<br/>每 ticket fresh session"]
  C -->|否| F
  F --> G["/deck-review<br/>Brief + Design 双轴"]
  G --> H["/deck-package"]
  H --> I["/deck-retro"]
```

入口匝道：`/deck-triage` 处理外部请求与反馈，`/diagnosing-decks` 诊断坏掉的 deck，`/deck-wayfinder` 处理一个 session 装不下的巨大模糊 effort，`/improve-deck-system` 整理模板与 deck 系统。

## Skills

### User-invoked

| 分类 | Skill | 一行描述 |
| --- | --- | --- |
| deck | [`ask-deck`](./skills/deck/ask-deck/SKILL.md) | 按当前情境推荐合适的 PPT 技能或流程 |
| deck | [`setup-deck-skills`](./skills/deck/setup-deck-skills/SKILL.md) | 首次装配 deck 工作区、deckkit 与预览工具 |
| deck | [`grill-with-brief`](./skills/deck/grill-with-brief/SKILL.md) | 通过访谈把演示需求写入 BRIEF、GLOSSARY 与 ADR |
| deck | [`to-deck-spec`](./skills/deck/to-deck-spec/SKILL.md) | 把当前对话收束成可构建的 deck spec |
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
| deck | [`deck-design`](./skills/deck/deck-design/SKILL.md) | slide system 的 deep-module 设计词汇 |
| deck | [`narrative-modeling`](./skills/deck/narrative-modeling/SKILL.md) | 打磨受众、术语与 claim，维护 GLOSSARY 与 ADR |
| deck | [`storyboard`](./skills/deck/storyboard/SKILL.md) | 用一次性故事板或版式变体回答设计问题 |
| deck | [`research`](./skills/deck/research/SKILL.md) | 对照一手来源调研并留下带引用的 Markdown |
| deck | [`deck-package`](./skills/deck/deck-package/SKILL.md) | 组织 deck 摘要、验证证据、交付物与 door 判断 |
| deck | [`diagnosing-decks`](./skills/deck/diagnosing-decks/SKILL.md) | 诊断渲染、版式、字体或叙事的坏掉状态 |
| deck | [`source-visuals`](./skills/deck/source-visuals/SKILL.md) | 检查图片与图表素材的授权、分辨率与诚信 |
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
├── theme.yaml            # 颜色、字体、字号与 slide 尺寸 token
├── deck.yaml             # deck 名称、时长、页数上限与检查配置
├── slides/NN-slug.md     # 每页内容，按文件名排序
├── assets/               # 图片与素材
├── docs/adr/             # 叙事与格式决策记录
├── .scratch/<slug>/      # spec、slide tickets、research、rehearsal
└── dist/                 # pptx、pdf 与 png 输出
```

## deckkit 命令

```bash
deckkit init <dir>      # 初始化示例工作区
deckkit check [dir]     # 确定性检查，--json 输出机器可读结果
deckkit build [dir]     # 检查通过后生成 dist/<name>.pptx
deckkit render [dir]    # 构建并生成 PDF 与 dist/png/slide-*.png
```

确定性检查覆盖 frontmatter、claim、speaker notes、占位符、标题与正文溢出估算、表格密度、图片存在、主题对比度、最小字号与页数上限。完整 slide 语法与配置见 [`claim-first/SLIDE-FORMAT.md`](./skills/deck/claim-first/SLIDE-FORMAT.md)。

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

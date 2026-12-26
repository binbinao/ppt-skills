# 仓库规则

本仓库是一组面向演示文稿（PPTX）写作的 agent skills 与配套渲染工具 `deckkit`，借鉴 [`mattpocock/skills`](https://github.com/mattpocock/skills) 的小、可组合、stateful workspace 设计。

## Skills 组织

Skills 按 bucket folder 组织在 `skills/` 下：

- `deck/`：演示文稿主流程、入口匝道与词汇层
- `productivity/`：跨领域的通用工作流工具，复用自 mattpocock-skills 的中文版
- `misc/`：保留但很少使用的工具，例如 git guardrails 与 CI 接入

`deck/`、`productivity/`、`misc/` 中的每个 skill 都必须在顶层 `README.md` 中有引用，并在 `.claude-plugin/plugin.json` 中有条目。顶层 `README.md` 中的每个 skill 条目都必须把 skill 名称链接到对应的 `SKILL.md`。

每个 bucket folder 都有一个 `README.md`，列出该 bucket 中的所有 skills，并给出一行描述；skill 名称需要链接到对应的 `SKILL.md`。Bucket `README.md` 和顶层 `README.md` 都按 **User-invoked** 与 **Model-invoked** 分组。`skills/README.md` 汇总三个 bucket 并链接到各自的 `README.md`。

每个 `SKILL.md` 的 frontmatter 必须包含与目录同名的 `name` 和非空 `description`，且每个 skill 目录都包含 `agents/openai.yaml`，其中 `interface.display_name` 与 `interface.short_description` 非空。

每个 `SKILL.md` 要么是 user-invoked（frontmatter 中设置 `disable-model-invocation: true`，并在 `agents/openai.yaml` 中设置 `policy.allow_implicit_invocation: false`），要么是 model-invoked，两者必须一致。完整定义见 [docs/invocation.md](./docs/invocation.md)。

本仓库也是一个单 plugin 的 marketplace：`.claude-plugin/marketplace.json` 列出唯一的 `deck-skills` plugin。修改 `.claude-plugin/plugin.json` 或 marketplace manifest 后，运行 `claude plugin validate . --strict`。

## deckkit 与工作区

- `deckkit/` 是渲染、检查与预览工具，入口为 `python3 -m deckkit` 或安装后的 `deckkit`。
- 环境要求 Python 3.10+，依赖为 `python-pptx`、`PyYAML`、`Pillow`（见 `pyproject.toml`）；可用 `pip install -e .`、`uv tool install -e .` 或仓库自带的 `./bin/deckkit`。
- 视觉预览依赖 LibreOffice（`soffice`）与 poppler（`pdftoppm`）；缺少时仍可运行 `deckkit check` 与 `deckkit build`，但不得声称视觉验证通过。
- 用户 deck 工作区由 `deckkit init <dir>` 从 `deckkit/templates/workspace/` 初始化，与 skills 仓库分离。
- 新增或修改 slide 类型、检查规则、CLI 行为时，同步更新 `skills/deck/claim-first/SLIDE-FORMAT.md` 与 `tests/`。
- `examples/showcase-deck/` 是完整示例，可运行 `deckkit check` 与 `deckkit render` 验证主流程；已提交成品在 `examples/showcase-deck/final/`。
- 测试命令：`python3 -m unittest discover -s tests -t .`；单个文件用 `python3 -m unittest tests.test_repo_structure`。`tests/test_repo_structure.py` 校验 skill frontmatter 与 metadata、invocation 一致性、plugin manifest 与 skills 清单一致、README 链接、无 em-dash 与 plugin 图标。

## 写作约定

- 文档使用简体中文；命令、代码标识符、文件路径与配置值保持原样。
- 行文不使用破折号，包括中文破折号与英文 em-dash，改用逗号、冒号、分号、括号或拆句。`tests/test_repo_structure.py` 会检查 `.md`、`.py`、`.yaml`、`.yml`、`.toml` 中的 U+2014 字符。
- 术语以根目录 `GLOSSARY.md` 为准；架构决策记录在 `docs/adr/`；范围与设计原则见 `SCOPE.md`；复用的外部 skills 归属记录在 `CREDITS.md`。
- 派发 subagent 的 skill 必须明确要求使用全新的 context window 启动它，避免继承父对话上下文。
- 共享 reference docs 存放在拥有它的 skill 内，其他 skills 通过 `/skill` 风格的 prose invocation 触达，不使用深层 `../` 交叉引用。
- `claim-first/SLIDE-FORMAT.md` 是 slide 文件格式的 single source of truth。

## Agent skills

### Issue tracker

Issues 存放在 GitHub Issues（`binbinao/ppt-skills`），通过 `gh` CLI 操作。见 `docs/agents/issue-tracker.md`。

### Triage labels

使用五个默认 triage labels：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。见 `docs/agents/triage-labels.md`。

### Domain docs

single-context 布局：根目录 `GLOSSARY.md` 与 `docs/adr/`。见 `docs/agents/domain.md`。

### 中文输出

使用简体中文交流时，表达应自然、直接。普通叙述使用完整中文；专用概念首次出现时可附英文，后文沿用一致的中文称呼。产品名、命令、代码标识符和配置值保持原样。提问、任务和状态汇报应清楚说明实际行动与结果，不逐字直译英文，不堆砌术语。涉及状态、条件和操作时，保持含义准确。

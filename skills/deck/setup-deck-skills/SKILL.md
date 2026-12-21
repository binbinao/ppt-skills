---
name: setup-deck-skills
description: 首次使用 deck flow 前配置 deck 工作区：安装 deckkit，初始化 BRIEF、主题、slide 目录与检查、构建、预览命令。
disable-model-invocation: true
---

# 配置 Deck Skills

这个 skill 搭建其他 deck skills 假定存在的每工作区配置：

- **渲染工具**：`deckkit` 命令与 Python 依赖（`python-pptx`、`PyYAML`、`Pillow`）
- **预览工具**：LibreOffice `soffice` 与 poppler `pdftoppm`
- **工作区骨架**：`BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`deck.yaml`、`slides/`
- **检查约定**：`deckkit check`、`deckkit build`、`deckkit render`

这是 prompt-driven skill。先探索，展示发现，与用户确认后再写入。

## 流程

### 1. 探索当前状态

查看工作目录和工具链，不要假设：

- 当前目录是否已经有 `deck.yaml` 或 `slides/`？如果有，这是已有工作区，不要覆盖。
- `deckkit --version` 是否能运行？如果不能，确认 Python 版本与依赖。
- `python3 -c "import pptx, yaml, PIL"` 是否成功。
- `command -v soffice` 或 `command -v libreoffice`，以及 `command -v pdftoppm`。
- 系统是否有可用的中文无衬线字体。macOS 可检查 `PingFang SC` 或 `Hiragino Sans GB`；Linux 常使用 `Noto Sans CJK SC`；Windows 常使用 `Microsoft YaHei`。不要假设 `PingFang SC` 一定存在，读取系统字体列表或向用户确认实际可用字体；如果模板默认字体不可用，在初始化后立即替换 `theme.yaml` 的 `fonts.heading` 与 `fonts.body`。

### 2. 展示发现并询问关键选择

总结已有内容和缺失内容，只问真正分叉的决定：

- **工作区位置**：在当前目录初始化，还是指定子目录？默认当前目录。
- **主题字体**：使用默认字体还是用户品牌字体？给出你检测到的可用字体作为推荐值。
- **品牌约束**：是否有必须使用的企业模板、颜色、时长限制？默认使用模板自带的 `theme.yaml`。

只有 choice 真正分叉时才给解释。用户没有特别要求时，采用保守默认值并继续。

### 3. 安装 deckkit

如果 `deckkit --version` 不成功，从本 skills 仓库根目录安装。`<skills-repo-root>` 是包含 `pyproject.toml` 与 `deckkit/` 的那个仓库根目录。按环境选择一种方式：

```bash
# 推荐：隔离环境并暴露 deckkit 命令
uv tool install -e <skills-repo-root>
```

```bash
# 或者：本地 venv
python3 -m venv <skills-repo-root>/.venv
<skills-repo-root>/.venv/bin/pip install -e <skills-repo-root>
```

```bash
# 或者：不安装，直接使用仓库自带启动脚本
<skills-repo-root>/bin/deckkit --version
```

直接使用启动脚本时，后续所有 `deckkit ...` 命令替换为 `<skills-repo-root>/bin/deckkit ...`，并需要系统 Python 已有 `python-pptx`、`PyYAML`、`Pillow`。PEP 668 管理的系统 Python 通常会拒绝 `pip install -e .`，此时优先用 `uv tool install`、venv 或启动脚本。

安装后确认：

```bash
deckkit --version
```

如果以上都不可用，至少确认可以使用 `PYTHONPATH=<skills-repo-root> python3 -m deckkit --version`。

### 4. 初始化工作区

如果还没有 `deck.yaml`：

```bash
deckkit init <workspace-dir>
```

如果已经有 `deck.yaml`，跳过初始化，只补齐缺失的主题或检查配置，绝不覆盖已有 `slides/`、`BRIEF.md` 或 `assets/`。

按用户回答修改 `theme.yaml` 的 `fonts`、`colors` 或 `sizes`。确认 `fonts.heading` 与 `fonts.body` 都是本机可用字体，不要保留未验证的模板默认字体；表格字号可通过 `sizes.table` 独立设置，缺省回退到 `sizes.column`。如果用户提供品牌模板，把颜色与字体落到 `theme.yaml`，把理由写进 `DESIGN.md`。

写一份 `docs/agents/deck-workspace.md`，记录：

- 检查、构建与预览命令
- slide 文件格式的权威来源是 `/claim-first` 拥有的 `SLIDE-FORMAT.md`
- 工作区状态文件：`BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`slides/`、`.scratch/<slug>/`
- 字体与渲染工具的特殊说明（例如 Linux 需要安装 `fonts-noto-cjk` 与 LibreOffice；macOS 上 `deckkit render` 会自动把系统字体目录传给 LibreOffice，无需手动设置 `FONTCONFIG_FILE`）

### 5. 验证

在示例工作区运行：

```bash
deckkit check
deckkit build
deckkit render
```

期望结果：

- `check` 退出码 0
- `build` 生成 `dist/<name>.pptx`
- `render` 生成 `dist/<name>.pdf` 与 `dist/png/slide-*.png`

如果缺少 `soffice` 或 `pdftoppm`，告诉用户安装 LibreOffice 与 poppler，并说明在缺少预览工具时只能完成确定性检查，不能声称视觉验证通过。

### 6. 收尾

汇报已创建或修改的文件、使用的字体与命令。建议用户下一步运行 `/grill-with-brief`；如果需要把检查接进提交或 CI，运行 `/setup-deck-checks`。

完成标准：`deckkit check` 与 `deckkit build` 通过；有预览工具时 `deckkit render` 也通过；`docs/agents/deck-workspace.md` 存在。

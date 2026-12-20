---
name: setup-deck-checks
description: 把 deckkit 检查接入 pre-commit hook 或 CI：提交前或合并前运行 deckkit check 与 deckkit build，失败时阻止通过。适用于用户想给 deck 仓库添加自动检查或质量门禁时。
---

# 设置 Deck 检查

先读仓库已有检查，不要覆盖现有 hook 或 CI 配置。

## 流程

1. **检测工作区。** 确认当前目录是 deck 工作区（有 `deck.yaml` 与 `slides/`），以及是否是 git repo。检查 `.git/hooks/`、`.husky/`、`.github/workflows/` 是否已有配置。

2. **询问安装位置。** 推荐同时提供 pre-commit hook 与 CI workflow，但按用户需要选择：
   - **Pre-commit**：本地提交前快速反馈
   - **CI**：在远端合并前强制检查

3. **Pre-commit 配置。** 如果已有 hook，把检查追加进去，不要覆盖。没有时创建 `.githooks/pre-commit`：

```bash
#!/usr/bin/env bash
set -euo pipefail
deckkit check
```

然后执行：

```bash
chmod +x .githooks/pre-commit
git config core.hooksPath .githooks
```

如果项目使用 Husky，把 `deckkit check` 加到已有 hook 中。

4. **CI 配置。** 没有 `.github/workflows/deck-check.yml` 时创建：

```yaml
name: deck-check

on:
  pull_request:
  push:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install deckkit
      - run: deckkit check
      - run: deckkit build
```

如果 `deckkit` 尚未发布到包索引，改为检查仓库路径或 vendored 脚本，并告诉用户需要提供安装来源。不要生成无法运行的 workflow。

5. **验证。**

```bash
deckkit check
deckkit build
```

确认命令退出码为 0。如果需要测试失败路径，可以临时在 notes 中放入 `TODO`，确认 hook 或 CI 会失败，然后移除。

## 完成标准

- 检查命令真实运行并通过。
- 已存在的 hook 或 workflow 被合并而非覆盖。
- 失败时给出清晰提示，指向 `deckkit check` 的具体 error。

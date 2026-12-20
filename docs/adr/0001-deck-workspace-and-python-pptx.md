# 0001: 分离 skills 仓库与 deck 工作区，使用 Markdown 声明式 slide 与 python-pptx

- **Date:** 2026-12-20
- **Status:** accepted

## Context

这套工作流要服务两类不同的状态：可复用的 workflow 说明（skills），以及某一份具体演示文稿的内容、主题、素材与任务。如果两者混在一起，更新 skill 会影响已有 deck，换一个 deck 又要复制一套流程文档。

演示文稿需要可编辑的 `.pptx` 交付物，同时 agent 需要一个能确定性检查、能渲染图片目检的 tight feedback loop。纯 HTML 或 PDF 路线预览快，但最终 `.pptx` 的保真度和可编辑性差。

## Decision

1. Skills 仓库只包含 `SKILL.md`、metadata、文档与配套工具 `deckkit`。
2. 每份 deck 有自己的工作区，由 `deckkit init` 从模板生成，保存 `BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`slides/`、`.scratch/` 与 `assets/`。
3. Slide 使用 Markdown + YAML frontmatter 声明，渲染器把内容与 `theme.yaml` 组合成 `.pptx`。
4. 主渲染后端使用 Python 与 `python-pptx`，预览通过 LibreOffice 转 PDF、`pdftoppm` 转 PNG。
5. 内容与渲染之间保持 seam：slide 文件不写坐标、颜色或字体，检查器与渲染器共享布局几何。

## Consequences

- 同一套 skills 可用于任意 deck 工作区；主题与模板差异落在工作区配置。
- `.pptx` 为原生可编辑形状，不依赖外部在线服务。
- 需要本机安装 Python 依赖、LibreOffice 与 poppler 才能完成视觉预览。
- 新增 slash 类型、检查规则或 theme token 需要修改 `deckkit` 并补测试，同时更新 `claim-first/SLIDE-FORMAT.md`。

## Alternatives considered

- **Marp、Reveal 等 HTML 路线转 PPTX**：预览与网页分享方便，但转换为 pptx 后版式和编辑体验不可控。
- **直接编辑现有 `.pptx` 模板**：品牌保真度高，但实现复杂且容易与 agent 的声明式内容模型冲突。后续可作为 adapter 引入。
- **技能与 deck 共用一个仓库**：减少初始步骤，但会混淆可复用工作流与单份 deck 状态，也让升级困难。

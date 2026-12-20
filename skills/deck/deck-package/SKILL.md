---
name: deck-package
description: 为交付或评审准备 deck 的摘要与证据包：最小可视化、before/after 渲染证据、交付物清单、one-way 还是 two-way door 判断。适用于用户要求整理演示文稿交付、写评审说明或准备 handoff 时。
---

# Deck 交付包

使用下面的模板组织交付包。保留 `GLOSSARY.md` 中的领域语言，跳过开场白，文字简短。

```markdown
## 摘要

<throughline、叙事弧线或最少的 slide 树>

## 证据

- **Before:** <初稿 outline 或早期渲染图路径>
  **After:** <最终渲染 PNG 路径>
- **检查:** <deckkit check 输出>
- **交付物:** <pptx、pdf、speaker notes、handout 路径>

## 交付风险

**Door:** <one-way 或 two-way>

<可选说明>

**Blast Radius:** <一个词>

<可选的潜在影响>
```

## 各部分

### 摘要

选择能清楚表达要点且信息量最小的视图：

- **叙事弧线**：用短文本或 Mermaid 展示章节 Flow 与时间分配
- **slide 树**：按页面列出一句话 claim，帮助 reviewer 快速判断结构
- **最少的 before/after diff**：只展示发生关键变化的页面或提纲

把每个可视化放在它所支持的简短文字旁边。不要重复完整 slide 内容。

### 证据

提供具体、可核查的证据：

- **S-tier**：最终渲染 PNG 或 PDF 页面与修改前对比，直接展示视觉结果
- **A-tier**：`deckkit check` 命令输出，例如从失败到通过
- **交付物清单**：`dist/<name>.pptx`、`dist/<name>.pdf`、`dist/png/`、speaker notes、handout（如果有）

如果没有实际查看渲染图，不要写视觉证据为通过。缺少渲染工具时明确说明。

### 交付风险

- **Door**：two-way door 可以低成本修改或撤回；one-way door 涉及难以逆转的决定，例如锁定发布日期、对外承诺、法务审批过的数字、公开传播的内容。
- **Blast Radius**：这个 deck 会影响谁或什么，例如销售提案的客户、发布会的外部观众、内部季度决策、品牌或数据口径。

## 流程

1. 阅读 `BRIEF.md`、`.scratch/<slug>/spec.md`、`GLOSSARY.md` 和最近一次 `deckkit check` / `deckkit render` 输出。
2. 确认最终交付物路径存在；如果缺失，运行 `deckkit build` 与 `deckkit render`。
3. 把结果写入 `.scratch/<slug>/DECK-PACKAGE.md`，或直接作为回复给用户。保持简短，把证据路径写清楚。

完成标准：摘要、证据、交付物与风险四部分齐全，所有路径真实存在，没有未验证的视觉通过声明。

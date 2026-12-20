# Deck Package

## 摘要

Throughline：质量不来自一次生成，而来自更早的约束和更短的反馈回路。

叙事弧线：问题（第 2 到 4 页）→ 方法（第 5 到 9 页）→ 交付（第 10 到 12 页）。

## 证据

- **检查:** `deckkit check --json` 输出 `ok: true`，0 errors，0 warnings。
- **渲染:** `dist/showcase-deck.pptx`、`dist/showcase-deck.pdf`、`dist/png/slide-01.png` 到 `slide-12.png`。
- **视觉目检:** 已逐页查看 12 页 PNG。修复了 statement 页标题重复与图片页 caption 间距问题后重新渲染。
- **示意说明:** 第 11 页柱状图数字为示意量级，标题与 notes 已标注。

## 交付风险

**Door:** two-way

内部方法分享，可直接基于反馈修改内容与版式。

**Blast Radius:** 低

仅作为工作流示例与展示，不包含对外承诺或未经核实的数据。

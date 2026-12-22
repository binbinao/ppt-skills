# Deck Package

## 摘要

Throughline：质量不来自一次生成，而来自更早的约束和更短的反馈回路。

叙事弧线：问题（第 2 到 4 页）→ 方法（第 5 到 9 页）→ 交付（第 10 到 15 页）。

## 证据

- **检查:** `deckkit check --json` 输出 `ok: true`，0 errors，0 warnings。
- **构建:** `deckkit build` 生成 15 页 `dist/showcase-deck.pptx`。
- **渲染:** `dist/showcase-deck.pptx`、`dist/showcase-deck.pdf`、`dist/png/slide-01.png` 到 `slide-15.png`。
- **视觉目检:** 已逐页查看 15 页 PNG。第 12 页全幅章节页、第 13 页 6 图网格与第 14 页截图标注均检查了裁剪焦点、图注与标注位置；修复了会议图注换行、标注点遮挡文字与第 11 页截图页码过期后重新渲染。
- **素材:** `assets/CREDITS.md` 登记 8 张素材（2 张 AI 生成、2 张网络实拍、2 张复用/裁切、1 张手动渲染截图、1 张原始 workflow.png）；AI 图记录 provider、model、prompt、limitations 并声明仅作概念示意，网络图记录作者、许可与来源链接。
- **示意说明:** 第 11 页柱状图数字为示意量级，标题与 notes 已标注；第 13 页 AI 图与第 14 页手动截图均在图注中标明用途。

## 交付风险

**Door:** two-way

内部方法分享，可直接基于反馈修改内容与版式。

**Blast Radius:** 低

仅作为工作流示例与展示，不包含对外承诺或未经核实的数据。AI 图片来自 Pollinations 公共端点，商用前须复核服务条款与模型许可；网络实拍为 CC BY-SA 4.0，再分发需保留署名与相同方式共享。

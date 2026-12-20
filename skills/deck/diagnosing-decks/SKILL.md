---
name: diagnosing-decks
description: 诊断坏掉的 deck：导出损坏、字体替换、版式溢出、图片消失、渲染与检查不一致或叙事回归。适用于第一眼看不出原因的 bug、间歇性失败，或夹在两个已知良好状态之间的回归。
---

# 诊断 Deck 问题

## 先拿到 tight feedback loop

在提出任何修复假设前，必须有一个能在 _这个_ 问题上变红的命令或可重复观察。例如：

- `deckkit check` 的失败输出
- `deckkit render` 后某页 PNG 的可见缺陷
- 对比两个版本的 PDF 或 PNG 差异
- 一个检查 pptx 结构的小脚本，例如确认字体、图片尺寸、文本框位置
- 如果问题是叙事或判断性的，写出可重复的评审标准，并交给 `/deck-review`

如果现有命令抓不到这个问题，先写一个最小可重复检查。没有 failing loop 就不要开始猜原因。

## 流程

1. **复现一次。** 记录精确的触发步骤或输入：哪个 slide 文件、哪次 commit、哪组 theme token、哪个输出文件。确认问题可以重复出现。

2. **定位层级。** 按顺序检查：
   - 内容层：slide 正文是否超长、表格是否过密、claim 是否缺失
   - 主题层：字体是否本机可用、颜色是否满足对比度、字号是否低于下限
   - 渲染层：`deckkit` layout 是否存在 bug，图片路径与尺寸是否正确
   - 导出层：LibreOffice 与 poppler 是否可用，PDF 转换是否产生字体替换或裁切
   - 叙事层：页面是否符合 spec 与 brief，是否缺少证据或重复 claim

3. **找根因。** 区分症状与原因。例如“字号被调小”不是修复溢出，根因是内容过多；先改内容或拆页。不要直接编辑 `dist/` 下的 pptx 或 PDF。

4. **修复并锁定。**
   - 内容问题：修改 slide 文件或 spec。
   - 主题问题：修 `theme.yaml` 或 `DESIGN.md` 标准。
   - 渲染器或检查器 bug：修改 `deckkit/` 代码，并在 `tests/` 中补一个会在旧代码上失败的 regression test。
   - 导出环境问题：修复依赖或记录明确的工具限制，并在报告中说明无法完成的验证。
   - 视觉判断问题：如果无法确定性检查，把标准写进 `DESIGN.md` 与 `/deck-review` baseline。

5. **验证。** 重跑 `deckkit check`、`deckkit render`，查看相关页面 PNG。确认修复没有让其他页面回归。

6. **Retro。** 修复后在同一个 session 调用 `/deck-retro`，追问什么本可以预防这个问题。如果真正的问题是缺少 seam 或 layout primitive，那就是 `/improve-deck-system` 的工作。

## 完成标准

- 有可重复的失败证据与修复后的通过证据。
- 根因已修复，并留下确定性检查、测试或 review 标准，防止复发。
- 报告明确区分实际验证过的内容与受环境限制未能验证的内容。

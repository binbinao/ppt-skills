---
name: build-deck
description: 基于一份 slide ticket 或 spec 构建一段页面，驱动 claim-first 循环，图片页调用 source-visuals，运行检查与渲染，并在完成前做 deck-review。
disable-model-invocation: true
---

# 构建 Deck

实现用户指定的 slide ticket 或工作片段。

## 流程

1. **定位 ticket。** 如果用户传入 ticket reference，先从 `.scratch/<slug>/issues/` 或已配置的 issue tracker 获取它，并在开始前复述它的标题与 claim。如果 reference 有歧义，先询问。

2. **读取上下文。** 读取该 ticket 关联的 `.scratch/<slug>/spec.md`、`BRIEF.md`、`GLOSSARY.md`、`DESIGN.md`、`theme.yaml`、`assets/` 与 `assets/CREDITS.md`，以及 `/claim-first` 的 `SLIDE-FORMAT.md`。使用项目术语表中的词汇，遵守相关 ADR。

3. **确认构建范围。** 只构建 ticket 指定的 slide 文件，不要顺手改其他页面或 theme，除非 ticket 明确要求或检查器指出 theme 本身有问题。

4. **逐页构建。** 对 ticket 中的每一张 slide，调用 Skill 工具并指定 `claim-first`，按 red-green 循环完成：
   - 先写 claim 与 slide 文件
   - 按 spec 补齐具体机制、指标、场景或对比；如果 ticket 只有短句，先回看 spec 与 BRIEF，不要直接把短句清单写成成品
   - 运行 `deckkit check`
   - 运行 `deckkit render`
   - 查看生成的 PNG，修复检查、信息密度与视觉问题

5. **处理图片素材。** 当 ticket 包含图片页时，调用 Skill 工具并指定 `source-visuals`。先复用 `assets/` 中已有且合规的素材；需要新素材时，只有在 ticket 或用户明确授权后才运行 `deckkit image` 的 `search/fetch/generate/import`，不得自动批量抓图或生图。不得伪造素材、占位图、CREDITS 记录或生成记录；provider 不可用或未获授权时暂停并把缺口写回 ticket。图片页必须写 `alt` 与 `caption`，并按 `source-visuals` 更新 `assets/CREDITS.md`。

6. **补齐证据。** 如果 ticket 依赖的证据、数据或素材缺失，先指出缺口。可以由本轮补齐时，用可追溯来源补齐；不能补齐时，暂停并告诉用户缺少什么，不要把未经验证的内容写进页面。

7. **审查。** 完成 ticket 后，调用 Skill 工具并指定 `deck-review`，审查范围限定为这个 ticket 的变更和对应的渲染页面。

8. **收尾。** 更新 ticket 中的验收复选框与状态。运行一次完整的 `deckkit check` 与 `deckkit render`，确认没有回归。提交到当前 branch（如果工作区是 git repo），并简要汇报修改的 slide 文件、检查结果与渲染路径。

## 约束

- 不要在一个 session 中继续构建下一张 ticket，让下一个 ticket 从 fresh session 开始。
- 不要绕过 `deckkit check`，也不要修改 `deck.yaml` 中的限制来让失败的检查通过。
- 图片页必须调用 `source-visuals`；不要绕过 `assets/CREDITS.md` 检查或手改图片检查结果。
- 没有 ticket 或用户明确授权时，不运行联网搜索或 AI 生图；不伪造图片、占位图或生成记录，也不把非 AI 图片标成 AI 图片。
- 不要把正文页做成提纲或留下大面积空白；内容不够时补证据、改用高密度版式或合并页面，不要用低密度页面凑页数。
- 完成标准：ticket 验收标准全部满足，`deckkit check` 退出码为 0，图片页的 `assets/CREDITS.md` 完整且 alt、caption 与 AI 标注齐全，受影响页面已渲染并目检，`deck-review` 已完成。

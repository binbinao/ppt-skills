---
name: storyboard
description: 构建一次性 storyboard 或低精度页面变体来回答设计问题：故事顺序是否成立、版式感觉是否对、口播节奏是否清楚。适用于需要看到可运行答案而非纸上讨论时。
---

# Storyboard

Storyboard 是**用来回答一个问题的 throwaway artifact**。问题决定形状。

## 选择分支

先识别正在回答哪个问题：来自用户 prompt、spec、ticket，或直接询问用户：

- **“这个故事顺序成立吗？”**：产出 `prototype/<name>/STORYBOARD.md`，逐页列 claim、证据、预计时长与过渡。需要看渲染效果时，在 `prototype/<name>/` 内用 `deckkit init` 建一个独立 throwaway 工作区，写粗糙 slide 并运行 `deckkit render`。
- **“这个版式或视觉方向应该是什么样？”**：在同一内容上生成 2 到 3 个差异明显的版式变体。可以用单个 HTML 文件并排展示，也可以在 `prototype/<name>/` 的 throwaway 工作区里生成多个变体页面。不要在正式 `slides/` 中制造变体。

两个分支产出的 artifact 很不同；选错会浪费整个 prototype。问题确实模糊且用户不可达时，选择更贴近当前讨论的分支，并在 prototype 顶部写明假设。

## 通用规则

1. **从第一天就是 throwaway，并明确标记。** 放在 `prototype/<name>/` 或独立 git branch `prototype/<name>`，并在文件顶部写明“一次性原型，不要直接合并”。命名让人一眼看出它不是正式 deck。
2. **运行毫无负担。** 一个命令就能看到结果：`deckkit render` 或直接打开单个 HTML 文件。
3. **默认不持久化。** 状态放在内存或 scratch 文件，不污染正式 `slides/`、`BRIEF.md` 或 `theme.yaml`。
4. **跳过 polish。** 不写完整 notes，不做品牌级排版，不做超出“能回答问题”的抽象。重点是快速学到东西。
5. **暴露差异。** 变体切换后清楚展示完整布局与关键 token，让用户看到每个选择改变了什么。
6. **完成后 capture。** 把验证过的 decision 折回正式文件：更新 `BRIEF.md`、spec、ADR 或 ticket。把 prototype 本身作为 **primary source** 保存：留在 `prototype/<name>` branch 或目录，并在实现 ticket 中留下 context pointer。记录 verdict 与它回答的问题。正式文件中只保留验证过的 decision。

## 完成标准

- 回答问题所需的最小 artifact 已生成并可打开或渲染。
- 用户已确认 verdict。
- verdict 已写回 `BRIEF.md`、spec 或 ADR，实现 ticket 指向 prototype 的位置。
- 没有改动正式 `slides/`，除非用户明确要求把选中的方案搬过去。

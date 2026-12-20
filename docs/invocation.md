# Model-invoked 与 user-invoked

本仓库中的每个 `SKILL.md` 都是一个 skill。它们只按一个维度区分：**invocation**，也就是谁能调用它。

- **User-invoked**：只能由人类输入名称来调用。在 frontmatter 中设置 `disable-model-invocation: true`（Claude Code），并在 `agents/openai.yaml` 中设置 `policy.allow_implicit_invocation: false`（Codex）。`description` 面向人类，是一行摘要，不堆触发词。
- **Model-invoked**：模型和用户都可以调用。默认是这种形式：省略 `disable-model-invocation`，并在 `agents/openai.yaml` 中省略 `policy` block。`description` 面向模型，保留丰富的触发措辞，让自动调用能命中。判断一个 skill 是否应保持 model-invoked 的测试是：模型能否有意义地自行想到要用它？

每个 agent harness 都用自己的方式把 user-invoked skill 排除在模型可调用范围之外，因此只有人类能触发它，其他 skill 也不能调用它。User-invoked skill 可以调用 model-invoked skills，但永远不能调用另一个 user-invoked skill。

每个 skill 的 `SKILL.md` 旁都必须有 `agents/openai.yaml`，保存 Codex UI metadata：`interface.display_name`、`interface.short_description`，以及 user-invoked skill 的 `policy.allow_implicit_invocation: false`。两边必须保持同步：一个 skill 要么在两个 harness 中都是 user-invoked，要么都不是。

Bucket `README.md` 和顶层 `README.md` 都按 **User-invoked** 与 **Model-invoked** 分组。

## 依赖表达

依赖用 **`/skill` 风格的 prose invocation** 表达，例如 “调用 Skill 工具并指定 `claim-first`”，而不是深层 `../other-skill/FILE.md` 交叉引用。共享 reference docs 存放在拥有它的 skill 内，其他 skills 通过调用该 skill 触达这些资料。slide 文件格式的权威文档是 `claim-first/SLIDE-FORMAT.md`。

## 被动与主动的建模工作

只是为了词汇而读取 `GLOSSARY.md`，是一条普通 prose pointer，不是 `narrative-modeling` skill。只有主动构建和打磨叙事模型、挑战术语、记录 ADR 的纪律才是 `narrative-modeling`。

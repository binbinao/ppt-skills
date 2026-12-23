# AI 生图接入方式与凭据约束调研

- Issue: #16
- 调研日期: 2026-12-22
- 归档: 原分支 `research/ai-image-generation`（commit `8c6a181`），2026-12-23 迁入 `docs/research/`
- 范围: deckkit CLI 非交互调用 AI 生图，比较 provider、模型、CLI 或 HTTP API、输出尺寸与格式、成本、凭据环境变量、内容限制、可商用与标注要求、超时与失败行为
- 证据标记: [事实] 有 primary source 链接；[解读] 基于事实的建议；[未知] 当前无法从一手来源确认

## 1. 结论摘要

- [解读] 首选通过 inference.sh CLI 接入。一个 `INFERENCE_API_KEY` 覆盖 Google Gemini 3.1 Flash Image、OpenAI GPT Image 2.5、BFL FLUX 3.1 等多个模型，CLI 提供 `--json`、`--no-wait`、`--download`、退出码、任务查询和预估成本，适合 deckkit 这类需要稳定自动化契约的工具。
- [解读] 备选直接 HTTP：OpenAI Images API 使用 `OPENAI_API_KEY`，Google Gemini API 使用 `GEMINI_API_KEY` 或 `GOOGLE_API_KEY`。直接 HTTP 的控制更细，但需要 deckkit 自己承担每个 provider 的认证、重试、限流、计费与模型差异。
- [解读] 不建议把 Stability 当作当前主接入点。Stability 的 Image 与 3D API 已于 2026-12-10 迁移到 Comfy，旧 image/3D API 不可用，且剩余 Stability credits 不会转入 Comfy。
- [解读] 不把 fal、Replicate、本地开源模型作为首期主路径。它们各有价值：fal 的队列更健壮，Replicate 的 token 认证与预测接口简单，本地模型可控且无按次费用，但都会增加一套凭据、部署或运维面。
- [解读] provider 抽象应把凭据、模型能力、尺寸与比例、输出格式、成本预估、错误分类、超时与取消、标注与溯源元数据分开，而不是让每条调用直接拼 HTTP。
- [事实] 当前调研环境未安装 `infsh` 或 `belt` 二进制；接入前需要安装 CLI 或由 deckkit 检测并给出清晰错误。
- [未知] 一手文档访问受限：`developers.openai.com` 返回 403，`ai.google.dev` 直连超时。OpenAI 与 Gemini 的部分参数、价格来自 Context7 索引到的官方文档与官方搜索摘要，落地前应通过 provider 的 schema 或控制台再次确认。

## 2. 候选接入方式比较

| 接入方式 | 代表模型 | 凭据与环境变量 | 输出尺寸与格式 | 成本 | 失败与超时 | 可商用与标注 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| inference.sh CLI | Gemini 3.1 Flash Image、GPT Image 2.5、FLUX 3.1、Seedream 5.5、Qwen-Image-2.0 | `INFERENCE_API_KEY`（旧 `INFSH_API_KEY` 已弃用） | 随 app 而定；如 0.5K 至 4K、宽幅比例、PNG/JPEG/WebP | 预付费 credits；图像约 $0.005 至 $0.3402 每张 | 明确退出码、`--no-wait`、任务日志；排队最长可能到约 24 小时 | 条款将 Output 的商业使用权授予用户，但仍受 Model Terms 约束；要求在披露具有实质意义的场景中不得把 AI 内容冒充人类创作 | 首选 |
| OpenAI Images API | gpt-image-2.6/2.5/2、gpt-image-1.5、gpt-image-1-mini | `OPENAI_API_KEY` | 1024 三档；gpt-image-2/2.5 支持自定义宽高（16 的倍数，宽高比 1:3 至 3:1，最大 3840x2160）；PNG/WebP/JPEG 等 | 图像输出 token 约 $30/1M；方图约 $0.02/$0.07/$0.19 对应旧 gpt-image-1 的 low/medium/high | 429 可能来自限流或额度；遵循 `Retry-After`，指数退避 | C2PA 元数据；Usage Policies；服务条款含 API Output 知识产权侵权赔偿承诺 | 备选，适合已有 OpenAI 合同或需要 OpenAI 风格与 C2PA 的团队 |
| Google Gemini API | Nano Banana 2.1、Gemini 3.1 Flash Image、Gemini 3.1 Flash-Lite Image、Nano Banana Pro | `GEMINI_API_KEY`；若同时设置，`GOOGLE_API_KEY` 优先 | 0.5K/1K/2K/4K（0.5K 仅部分模型）；可选比例，含极端长宽比；默认 1:1 | Gemini 3.1 Flash Image 约 $0.0336/$0.0504/$0.113 对应 1K/2K/4K 每张，另有输入 token 与搜索查询费用 | 429 自动重试需指数退避与抖动；安全过滤可能直接拒绝 | 所有生成图像带 SynthID；Gemini API 附加条款 | 备选，适合需要编辑器式多图引用与 SynthID 的流程 |
| Comfy API | ComfyUI 工作流与 Comfy Router 托管模型 | `COMFY_API_KEY`；本地 ComfyUI 不需要 key | 由工作流或模型决定 | Comfy Router 按调用计费；Stability 原定价不变但不继承旧 credits | 异步提交与轮询；由工作流或上游决定 | 受 Comfy、模型与 Stability 条款约束 | 仅建议在已有 Comfy 工作流或从 Stability 迁移时采用 |
| fal API | FLUX 等 | `FAL_KEY` | 由模型决定 | 按模型计费 | 队列 API，任务持久化，503/504 或连接错误最多重排重试 10 次；状态为 IN_QUEUE/IN_PROGRESS/COMPLETED | fal ToS 允许商用但未明确转让 Output 所有权，且 Usage Data 可基于 Customer Input 生成；禁止用输出训练竞争模型 | 可作为 inference.sh 之外的直连备选 |
| Replicate | FLUX 等 | `REPLICATE_API_TOKEN`（`r8_` 开头） | 由模型决定 | 按模型计费 | 创建预测 600/min，其他 3000/min；响应 429 给出重置秒数 | 受 Replicate 条款与模型条款约束 | 探索阶段可用，不作为 deckkit 首期依赖 |
| 本地开源模型 | FLUX.1-schnell（Apache-2.0）、FLUX.1-dev（非商业许可）、其他 | 无云端 key，需本地 GPU 与权重 | 由推理栈决定 | 主要是硬件与运维成本 | 超时与 OOM 需自己处理 | FLUX.1-schnell 可用于商业；FLUX.1-dev 默认非商业，需商业许可；输出商用还取决于模型许可 | 适合有 GPU 与合规审查能力的团队，不适合作为默认路径 |

## 3. 详细事实

### 3.1 inference.sh CLI

**安装与认证**

- [事实] CLI 二进制名包括 `belt`、`maku`、`infsh`、`inferencesh`；安装方式包括 `curl -fsSL https://cli.inference.sh | sh`、`brew install inference-sh/tap/belt`、`npx @inferencesh/belt`。来源: https://inference.sh/docs/extend-cli-setup ，页面更新 2026-12-18。
- [事实] 认证优先读取 `INFERENCE_API_KEY`，旧的 `INFSH_API_KEY` 仍可用但会告警，且 `INFERENCE_API_KEY` 优先；key 前缀为 `inf_`。CLI 登录后凭据保存在 `~/.inferencesh/config.json`，权限 0600。非交互登录可用 `belt login --key-stdin`；`--key <key>` 会因 shell 历史和进程列表泄漏风险而告警。非 TTY 或 `BELT_NON_INTERACTIVE=1` 时进入无头模式。来源: https://inference.sh/docs/api/authentication ，更新 2026-12-08。
- [事实] 常用环境变量: `INFERENCE_API_KEY`、`INFERENCE_API_URL`、`INFSH_API_KEY`、`BELT_NON_INTERACTIVE`、`BELT_HELP=agent`、`INFSH_NO_AUTOUPDATE`、`INFSH_NO_TIPS`、`BELT_NO_SKILL_SYNC`、`BELT_CONFIG_DIR`、`BELT_HTTP_TIMEOUT`（Go duration，默认 60s；流式与下载不设截止时间）、`BELT_HTTP_RETRIES`（GET 在传输错误或 5xx 时默认重试 2 次；写请求从不重试）、`HTTPS_PROXY`/`HTTP_PROXY`/`NO_PROXY`、`SSL_CERT_FILE`/`SSL_CERT_DIR`。来源: https://inference.sh/docs/extend-cli-setup 。

**自动化契约**

- [事实] 退出码: 0 成功；1 通用错误；2 用法错误；4 需要认证；5 未找到；6 权限拒绝；7 触发限流；8 可重试错误；9 支付问题；10 配置错误；130 取消。stdout 放数据，进度与错误放 stderr。`--json` 在失败时仍向 stdout 写 JSON 错误对象；`belt schema` 可导出命令树与退出码。来源: https://inference.sh/docs/extend-cli-setup 。
- [事实] 运行 app 的典型命令为 `belt app run namespace/my-app --input '{"prompt":"a sunset"}'`。`--input` 支持内联 JSON、`@文件` 与 JSON 路径；也支持管道输入。默认等待任务完成；`--no-wait` 立即返回任务 ID；`belt task get <id> -f` 与 `belt task logs <id> -f` 用于跟踪；`--download` 或 `--download=DIR` 将输出保存为 `<task>-<field>-<n>.<ext>`；`--urls` 打印 URL；`--json` 包含 `files`（path、url）与任务字段 id、status、status_text、output、error。最终为失败、取消或拒绝时退出 1。来源: https://inference.sh/docs/apps/running ，更新 2026-12-17。
- [事实] 可用 `belt app estimate <ref> --input input.json --json --select microcents,confidence` 预估费用；`belt file download <url>` 下载文件。来源同上。
- [事实] 任务失败可能返回可重试错误，例如 `task interrupted, please retry`、`task could not be dispatched, please retry`、`task could not be processed after multiple attempts, please retry`、`task expired while waiting for available capacity, please retry`。任务在等待容量时可能排队约 24 小时后过期；成本以 microcents 记账（1 microcent = $0.00000001）。来源: https://inference.sh/docs/concepts/tasks ，更新 2026-11-29；https://inference.sh/docs/extend/troubleshooting ，更新 2026-12-18。

**模型与成本**

- [事实] 图像 app 示例与参数:
  - `openai/gpt-image-2-5-sunburst`: 输入含 prompt、images、mask、width/height（16 的倍数）、quality（low/high/xhigh/max）、n（1 至 10）、output_format、output_compression、moderation（auto/low）、background；输出 images。来源: https://inference.sh/apps/openai/gpt-image-2-5-sunburst.md ，更新 2026-11-11。
  - `bfl/flux-3-1-image`: 输入 prompt、images（最多 10 张，带 mask 时 9 张）、mask、mode（fast/quality）、aspect_ratio、resolution、width/height（0.25 至 16.8MP，比例在 8:1 内）、grounding、bounding_boxes（最多 32）、output_format、safety_tolerance（0 至 4）；输出 image 字符串。来源: https://inference.sh/apps/bfl/flux-3-1-image.md ，更新 2026-12-04。
  - `google/gemini-3-1-flash-image`: 输入 prompt、images（最多 14 张 JPEG/PNG/WebP）、num_images、aspect_ratio（含 1:4、4:1、1:8、8:1 等极端比例与 auto）、resolution（1K/2K/4K，默认 1K）、output_format、enable_google_search、safety_tolerance、retry_count（对 429 自动指数退避重试，0 表示关闭）；输出描述与 images。来源: https://inference.sh/apps/google/gemini-3-1-flash-image.md ，更新 2026-11-06。
- [事实] inference.sh 价格页示例: FLUX 3.1 Image Fast 约 $0.015（1MP）至 $0.11（16MP）/张，Quality 约 $0.03 至 $0.28/张；GPT Image 2.5 Sunburst/Flare 在 1024x1024 约 $0.0059 至 $0.2107/张，随 quality 上升；Gemini 3.1 Flash Image 约 $0.045 至 $0.151/张（0.5K 至 4K），另加 $0.50/1M 输入 token 与 $0.014/次 Google 搜索查询；Nano Banana 3 约 $0.0336 至 $0.3402/张（1K 至 8K）；Seedream 5.5 约 $0.02 或 $0.035/张；Qwen-Image-2.0 约 $0.035/张；P-Image 约 $0.005/张。来源: https://inference.sh/pricing ，访问 2026-12-22。
- [事实] 套餐: Starter $0（1 并发任务、20 req/min、7 天数据保留、BYOK）；Pro $20/月（年付 $17/月，含 $20 credits、5 并发、100 req/min、30 天保留）；Team $200/月（含 $200 credits、20 并发、500 req/min、90 天保留）；Enterprise 定制。预付费 credits，按调用计费。来源同上。

**条款**

- [事实] 条款（https://inference.sh/terms ，最后更新 2026-11-03）规定: credits 预付费，常规 12 个月过期，促销 credits 90 天过期；客户保留输入与输出所有权；inference.sh 将 Output Content 上的权利、所有权与利益授予用户，包括为商业目的使用（例如销售或发布），但受适用 Model Terms 约束；不将客户数据用于训练；可接受使用条款禁止在披露具有实质意义的场景中把 AI 生成内容表示为人类创作；不保证输出唯一性或知识产权不侵权；用户自行负责合规；存在第三方 provider 数据处理。
- [事实] provider 页列出图像相关第三方: FAL AI、Pruna、Bria、Reve、Microsoft Designer、Alibaba Wanx、Phota，以及 OpenAI、Google（归在文本类）；基础设施包括 Hetzner、Leaseweb、GCP、Cloudflare、Stripe、SES。来源: https://inference.sh/docs/policy/providers ，更新 2026-11-20。

### 3.2 OpenAI Images API

- [事实] 直接 HTTP 调用需要 `OPENAI_API_KEY`；OpenAI 官方 SDK 与 CLI 会读取该环境变量。来源: https://developers.openai.com/api/docs/guides/image-generation （直连 403，参数来自 Context7 索引的该页与搜索摘要）。
- [事实] 当前图像模型: `gpt-image-2.6-sunburst`、`gpt-image-2.6-flare`、`gpt-image-2.5-sunburst`、`gpt-image-2.5-flare`、`gpt-image-2`、`gpt-image-1.5`、`gpt-image-1-mini`；`gpt-image-1` 已于 2026-10-23 关停。来源: 同上，访问 2026-12-22。
- [事实] 尺寸与格式: 支持 1024x1024、1536x1024、1024x1536；`gpt-image-2` 与 `gpt-image-2.5` 支持自定义 `WIDTHxHEIGHT`（需为 16 的倍数，宽高比 1:3 至 3:1，最大 3840x2160，超过 2560x1440 属实验性）；`quality` 支持 low/medium/high，2.5 增加 xhigh/max；`output_format` 支持 png（默认）、webp、jpeg 及部分模型的 gif/svg；jpeg/webp 支持 `output_compression` 0 至 100；`moderation` 支持 auto（默认）或 low。响应中 GPT image 模型默认返回 `b64_json`，`url` 有效期 60 分钟。来源同上。
- [事实] 计费: `gpt-image-2.6` 图像输入 $8/1M token（缓存 $2/1M），图像输出 $30/1M token；文本输入 $5/1M（缓存 $1.25/1M）。`gpt-image-2.5` 相同费率。不同模型、质量与尺寸的 token 消耗不同。来源同上（Context7）。
- [事实] 2025-04-23 的官方公告介绍 `gpt-image-1` 时确认: 生成图像包含 C2PA 元数据；`moderation` 可选 auto 或 low；API 数据默认不用于训练；当时 gpt-image-1 价格约 $0.02/$0.07/$0.19 每张（low/medium/high 方图）。该模型现已关停，公告用于说明 C2PA、moderation 与数据训练口径。来源: https://openai.com/index/image-generation-api/ 。
- [事实] 限流与 429: 429 可能表示限流、预付费余额耗尽（`credit_balance_exhausted`）、组织或项目或 key 的 usage/spend limit（`organization_usage_limit_exceeded`、`organization_spend_limit_exceeded`、`project_spend_limit_exceeded`、`api_key_spend_limit_exceeded`）；对计费或额度错误重试无效；对临时限流应优先遵循 `Retry-After`，否则使用带抖动的指数退避，并限制重试次数与总时长；官方 SDK 会对符合条件的 429 自动重试并遵循 `Retry-After`；图像模型的限额随模型与 usage tier 变化。来源: https://help.openai.com/en/articles/5955604-troubleshooting-api-rate-limits-and-429-errors 。
- [事实] 数据: 自 2023-03-01 起，API 数据默认不用于训练或改进模型，除非明确选择分享。来源: https://developers.openai.com/api/docs/guides/your-data （直连 403，来自搜索摘要）。
- [事实] Usage Policies（生效 2026-12-17）禁止有害内容、隐私与肖像滥用（未经同意以可能误导真实性的方式生成写实人物或声音）、儿童安全、欺骗与冒充、政治竞选，并禁止用输出训练竞争模型。来源: https://openai.com/policies/usage-policies/ 。
- [事实] 服务条款包含对 API 客户的赔偿承诺，覆盖第三方主张客户使用或分发 Output 侵犯其知识产权的情形。来源: https://openai.com/policies/service-terms?language=en-US 。

### 3.3 Google Gemini API（Nano Banana）

- [事实] Imagen 模型已关停（2026-08-17），官方建议迁移到 Nano Banana。来源: https://ai.google.dev/gemini-api/docs/imagen （直连超时，来自搜索摘要）。
- [事实] 当前图像模型: `gemini-nano-banana-2.1`（高性价比，1K/2K/4K）、`gemini-3.1-flash-lite-image`（最快最便宜，1K）、`gemini-3.1-flash-image`（Nano Banana 2，0.5K/1K/2K/4K）、`gemini-3-pro-image`（Nano Banana Pro，高端）、`gemini-2.5-flash-image`（旧版）；inference.sh 定价页另列 Nano Banana 3。来源: https://ai.google.dev/gemini-api/docs/image-generation 、https://ai.google.dev/gemini-api/docs/pricing 、https://inference.sh/pricing ，访问 2026-12-22。
- [事实] 默认输出 1K，可用 `image_size` 设置 2K/4K/512（0.5K 仅 3.1 Flash Image）；可设置 `aspect_ratio`，默认 1:1（除非提供输入图像）；支持极端比例（如 1:4、4:1、1:8、8:1，来自 inference.sh app schema）。来源: 同上。
- [事实] 所有生成图像都带 SynthID 水印。来源: https://ai.google.dev/responsible/docs/safeguards/synthid 。
- [事实] API key 从 `GEMINI_API_KEY` 或 `GOOGLE_API_KEY` 读取；若两者都设置，`GOOGLE_API_KEY` 优先。来源: https://ai.google.dev/gemini-api/docs/api-key （直连超时，来自搜索摘要）。
- [事实] 价格约为: Gemini 3.1 Flash Image 付费输入 $0.50/1M（文本与图像），输出文本与思考 $3/1M，图像按 $60/1M 换算约 $0.0336（1K）、$0.0504（2K）、$0.113（4K）每张；图像模型无免费层（来自 AI Studio 定价摘要）。Nano Banana 3 在 inference.sh 定价页为 $0.0336 至 $0.3402/张（1K 至 8K），8K 单价需在 Google 官方页面复核。来源: https://ai.google.dev/gemini-api/docs/pricing 、https://inference.sh/pricing 。
- [事实] 安全过滤类别包括骚扰、仇恨言论、性露骨内容、危险内容与越狱；严重危害始终阻止；Gemini 2.5 及以上默认阈值 Off（来自官方文档摘要）。生成请求可能被安全过滤直接拒绝。
- [事实] Gemini API 附加条款地址: https://ai.google.dev/gemini-api/terms 。条款细节本次未能直连读取，商用归属与赔偿条款需在落地前复核。

### 3.4 Comfy API 与 Stability 迁移

- [事实] Stability 知识库公告: 2026-12-10 起所有 Image Services 与 3D API 端点迁移到 Comfy；旧的 Stability image/3D 端点不再可用；需创建 Comfy 账号与 Comfy API key，替换 base URL 与 key；定价不变；Stability 剩余 credits 不会转入 Comfy；Stable Audio 仍留在 Stability API。来源: https://kb.stability.ai/knowledge-base/transitioning-stability-ai-image-3d-api-endpoints-to-comfyui 。
- [事实] Comfy API v2 用于从外部应用运行 ComfyUI 工作流，包括上传输入、提交任务与轮询结果。来源: https://docs.comfy.org/api-reference/v2/overview 。
- [事实] Comfy Router 是按次计费的托管模型 API，文档示例使用 `COMFY_API_KEY` 与 `comfy-sdk`；API key 通过 `X-API-Key` 或 Bearer 传递，`X-API-Key` 优先。来源: https://docs.comfy.org/development/comfy-router/quickstart 、https://docs.comfy.org/development/comfy-router/models/google/nano-banana-2/code 、https://docs.comfy.org/development/comfy-router/headers.md 。
- [事实] Comfy API key 在 platform.comfy.org 的 Profile -> API Keys 创建；Comfy Cloud 默认 base URL 为 `https://cloud.comfy.org`，本地自建 ComfyUI 不需要 key。来源: https://docs.comfy.org/development/api-development/getting-an-api-key 、https://docs.comfy.org/development/api-development/sdks 。
- [事实] Stability ToS（生效 2026-09-30）第 3 节: 不得把 Output 表示为人类生成（若并非如此）；不得移除或遮蔽水印、内容凭据或溯源信息；不得用 Output 训练竞争模型。第 4a 节: 在 Stability 与用户之间，Stability 将 Outputs 上的全部权利转让给用户（在法律允许范围内）；输出不保证唯一；Stability 可在用户可退出的情况下使用内容改进服务；API 与服务 credits 一年过期。来源: https://stability.ai/terms-of-service 。AUP: https://stability.ai/use-policy 。
- [事实] Stability 原 API FAQ: 150 请求/10 秒，超出返回 429 并封禁 60 秒；400/401/402/429/5xx 各有重试指引；1 credit = $0.01，免费 25 credits。来源: https://docs.stability.ai/faq 。旧文档现已仅保留 Stable Audio。

### 3.5 fal 与 Replicate

**fal**

- [事实] SDK 与 CLI 读取 `FAL_KEY`，请求头为 `Authorization: Key $FAL_KEY`；API key 可设权限，API 预设覆盖模型调用。来源: https://fal.ai/docs/documentation/setting-up/authentication 。
- [事实] 队列 API: 任务提交到 `queue.fal.run`，持久队列，不会因客户端断开丢失；状态为 IN_QUEUE、IN_PROGRESS、COMPLETED；遇到 503/504 或连接错误会自动重排与重试，最多 10 次；支持轮询、SSE、取消与同步 `fal_client.subscribe`。来源: https://fal.ai/docs/documentation/model-apis/inference/queue 。
- [事实] fal ToS（最后更新 2026-09-08）: credits 预付费，365 天过期，免费促销 90 天，不可退款；AI 输出可能不唯一；不保证原创性或非侵权；Customer 拥有 Customer Input，但所读章节未明确转让 Output 所有权；Usage Data 归 fal 且可能派生自 Customer Input；禁止用输出训练竞争模型；含 DPA、API 补充条款与 AUP 链接。来源: https://fal.ai/legal/terms-of-service 。

**Replicate**

- [事实] API token 为 40 字符且以 `r8_` 开头，使用 `Authorization: Bearer $REPLICATE_API_TOKEN`；token 会被扫描，泄漏后可被自动禁用。来源: https://replicate.com/docs/topics/security/api-tokens 。
- [事实] 限流: 创建 prediction 600/min，其他端点 3000/min；存在短时突发；429 响应体包含 `Request was throttled. Your rate limit resets in ~30s.`；低余额时限制更严格；已授予额度但未绑定支付方式的账号约 1 rps 或 6 rpm。来源: https://replicate.com/docs/topics/predictions/rate-limits 。
- [事实] 数据保留: API 输入、输出、文件与日志默认 1 小时后自动删除（搜索摘要，官方页面 https://replicate.com/docs/topics/predictions/data-retention ，落地前复核）。

### 3.6 本地开源模型

- [事实] FLUX.1-schnell 采用 Apache-2.0，可用于个人、科研与商业用途（来自 Hugging Face 模型页搜索摘要）。FLUX.1-dev 使用 FLUX [dev] Non-Commercial License（2025-11-25 修订），默认非商业；商业使用需 Self-Hosted Commercial License。来源: https://huggingface.co/black-forest-labs/FLUX.1-schnell 、https://bfl.ai/legal/non-commercial-license-terms 、https://bfl.ai/legal/self-hosted-commercial-license-terms 。
- [事实] BFL 开源权重许可分层（Builder、Platform、Professional、Enterprise）允许在商业许可下商用输出；BFL 不主张对输出的所有权，但不提供担保；标准许可不允许以模型托管面向外部的 API 端点；自托管需要自行解决硬件与推理。来源: https://bfl.ai/open-weights 。
- [解读] 本地生成的优点是数据不出本机、无按次费用；代价是 GPU、模型下载、依赖与超时管理。若 deckkit 面向普通用户，不应把本地推理作为默认路径。

### 3.7 内容限制、可商用与标注要求汇总

- [事实] 内容限制: OpenAI Usage Policies 禁止有害、隐私与肖像滥用、儿童安全、欺骗冒充与政治竞选；Stability ToS 禁止把 AI 输出冒充人类创作、移除水印或溯源、用输出训练竞争模型；fal ToS 禁止用输出训练竞争模型；inference.sh 可接受使用条款禁止在披露有实质意义的场景中把 AI 内容表示为人类创作。
- [事实] 可商用: inference.sh 明确授予 Output 商业使用权利但受 Model Terms 约束；Stability 在双方面前把 Outputs 权利转让给用户；OpenAI 条款含 Output 知识产权赔偿，但各模型与使用政策仍有约束；fal 未在所读章节明确转让 Output 所有权，并保留 Usage Data 权利；BFL FLUX.1-dev 默认非商业，商业需许可；FLUX.1-schnell 为 Apache-2.0。
- [事实] 标注与溯源: Google 生成图像均带 SynthID；OpenAI 生成图像含 C2PA 元数据；inference.sh 与 Stability 要求在披露具有实质意义时不得冒充人类创作；Stability 禁止移除或遮蔽水印与内容凭据。
- [解读] deckkit 应保存 provider、模型、prompt、生成日期、输出文件哈希与可得的溯源或水印元数据，作为后续合规披露与审计依据；不要承诺输出一定可商用或一定不侵权，具体取决于模型条款与使用场景。

## 4. 建议的 provider 抽象与接入风险

### 4.1 推荐抽象

建议在 deckkit 中引入单一 image generation 服务边界，CLI 只负责参数解析与展示，不直接拼 provider HTTP。

```python
@dataclass(frozen=True)
class ImageRequest:
    prompt: str
    aspect_ratio: str | None = None
    size: str | None = None
    format: str = "png"
    count: int = 1
    reference_images: list[str] = field(default_factory=list)
    model: str | None = None
    timeout_seconds: int = 120

@dataclass(frozen=True)
class ImageResult:
    provider: str
    model: str
    files: list[str]           # workspace 内相对路径
    width: int | None
    height: int | None
    estimated_cost: str | None
    provenance: dict            # prompt、日期、hash、水印或内容凭据信息
```

- 接口建议: `generate(request) -> ImageResult` 与 `probe_credentials() -> CredentialStatus`。
- 输出落盘: 统一保存到 deck 工作区内的相对目录（例如 `assets/generated/`），文件名包含模型与短哈希，避免覆盖用户素材；slide 中仍使用工作区相对路径，符合 deckkit 现有图片引用方式。
- 能力声明: 每个 provider 声明支持的模型、尺寸或比例、格式、最大参考图数量、是否支持透明背景与预估费用方法；调用前验证，避免把请求发到不支持的模型浪费费用。
- 凭据: 仅从环境变量读取 `INFERENCE_API_KEY`、`OPENAI_API_KEY`、`GEMINI_API_KEY`、`GOOGLE_API_KEY`、`FAL_KEY`、`REPLICATE_API_TOKEN`、`COMFY_API_KEY`；不写入 deck 文件与日志；`probe_credentials` 在生成前给出缺失或无效提示，不弹出交互式登录。
- 非交互: 任何情况下不得等待 stdin 或打开浏览器；非 TTY 与 CI 自动走无头路径。
- 超时: `BELT_HTTP_TIMEOUT` 默认 60 秒对高质量图像可能偏短；可用 `--no-wait` 加轮询，或为图像任务设置更长超时与有界总等待；总超时后返回明确错误与任务 ID，便于人工查询。
- 重试: 写请求与生成请求默认不自动重试，避免重复计费；仅在 provider 明确保证幂等或 CLI 层已返回可重试任务错误时重试；对 429 与 5xx 使用退避加抖动，并尊重 `Retry-After`。
- 错误分类: 将底层的退出码与 HTTP 状态映射为稳定错误类型：缺少凭据、凭据无效、参数不支持、内容被拒绝或安全过滤、限流、额度不足、可重试的临时失败、超时、用户取消、provider 变更导致模型不可用。
- 成本: 生成前展示预估费用或要求显式 `--allow-cost`；记录请求参数与实际输出信息；限制 `count`、尺寸与图片数量；避免把 `xhigh`、4K 或高并发作为默认。
- 溯源与披露: 结果中保留 C2PA、SynthID 或水印说明与 provider 条款链接；为演示文稿提供可选的 AI 生成标注字段；不篡改或移除水印与元数据。
- 模型固定: 在默认配置中固定具体 app 与模型 ID，并允许用户显式覆盖；不要依赖上游默认模型，避免供应商切换导致输出或价格变化。

### 4.2 接入风险

| 风险 | 事实依据 | 建议 |
| --- | --- | --- |
| 文档与模型快速变化 | `gpt-image-1` 已于 2026-10-23 关停；Imagen 已于 2026-08-17 关停；Stability 图像 API 于 2026-12-10 迁至 Comfy 且 credits 不转移 | 抽象 provider，固定模型，错误信息提示迁移，定期核对官方页面 |
| 队列等待不可控 | inference.sh 任务可能排队约 24 小时后过期；等待超时与失败任务需区分 | 设置总超时与取消；保存任务 ID；把排队状态返回给用户 |
| 重复计费 | inference.sh 写请求不重试；direct API 重试可能重复生成 | 默认不自动重试生成请求；重试前检查任务状态与幂等性 |
| 计费与额度错误 | OpenAI 429 可能包含余额耗尽或 spend limit；inference.sh credits 有过期规则 | 把额度问题与限流分开处理；生成前做预估与额度提示 |
| 凭据泄漏 | CLI 明文 `--key` 会出现在历史与进程列表；fal/Replicate token 有权限与扫描机制 | 仅用环境变量或 `--key-stdin`；日志脱敏；最小权限 key |
| 内容与合规 | 各 provider 政策不同；Google SynthID、OpenAI C2PA；Stability 禁止移除溯源；inference.sh 要求在实质场景披露 AI 生成 | 默认安全设置；明确错误提示；保存溯源元数据；在模板与文档中提示合规责任 |
| 商用条款差异 | inference.sh 明确授予商业使用权但受 Model Terms 约束；fal 未明确转让 Output 所有权；FLUX.1-dev 非商业 | 法务复核；默认推荐有明确商业授权说明的路径；记录模型许可 |
| 文档无法直连 | 本次对 developers.openai.com 返回 403，对 ai.google.dev 超时 | 通过官方 SDK、CLI schema 或控制台复核参数与价格后再实现 |
| 环境缺少 CLI | 当前环境没有 `infsh` 或 `belt` | deckkit 预检二进制与版本；给出安装命令或回退到 direct HTTP |

## 5. 未验证与待确认

- [未知] Gemini API 附加条款中关于生成内容所有权、赔偿与商业使用的具体措辞，本次未能直连确认。
- [未知] Gemini 付费层图像 8K 单价与免费层限制需在 Google 官方定价页复核；本文 8K 价格来自 inference.sh 定价页，非 Google 官方页。
- [未知] `gpt-image-2.6` 各尺寸与质量的实际单张价格未逐项确认；token 单价来自 Context7 索引的官方文档。
- [未知] fal ToS 是否在 API 补充条款中另行约定 Output 所有权；本次仅阅读主 ToS。
- [未知] Stability 原 credits 迁移细节以 Comfy 公告为准，迁移后的计费与条款需另行审查。
- [未知] deckkit 是否应优先使用 `belt app run` 还是直接 HTTP，需结合安装约束、预算、延迟与输出可追溯性做产品决策。
- [未知] 若面向欧盟或需要合成内容透明度的其他辖区，还应评估当地适用法规（例如欧盟 AI Act 的透明度要求），本次未将其作为一手事实调研。

## 6. 来源

- inference.sh CLI 安装与自动化契约: https://inference.sh/docs/extend-cli-setup
- inference.sh 认证: https://inference.sh/docs/api/authentication
- inference.sh 运行 app: https://inference.sh/docs/apps/running
- inference.sh 任务概念: https://inference.sh/docs/concepts/tasks
- inference.sh 故障排查: https://inference.sh/docs/extend/troubleshooting
- inference.sh 定价: https://inference.sh/pricing
- inference.sh 条款: https://inference.sh/terms
- inference.sh provider 列表: https://inference.sh/docs/policy/providers
- inference.sh 图像示例: https://inference.sh/docs/examples/image-generation
- inference.sh GPT Image 2.5 Sunburst: https://inference.sh/apps/openai/gpt-image-2-5-sunburst.md
- inference.sh FLUX 3.1 Image: https://inference.sh/apps/bfl/flux-3-1-image.md
- inference.sh Gemini 3.1 Flash Image: https://inference.sh/apps/google/gemini-3-1-flash-image.md
- OpenAI 图像生成指南: https://developers.openai.com/api/docs/guides/image-generation （直连 403）
- OpenAI 数据控制: https://developers.openai.com/api/docs/guides/your-data （直连 403）
- OpenAI API 图像公告（2025-04-23）: https://openai.com/index/image-generation-api/
- OpenAI 费率与 429 帮助: https://help.openai.com/en/articles/5955604-troubleshooting-api-rate-limits-and-429-errors
- OpenAI Usage Policies: https://openai.com/policies/usage-policies/
- OpenAI 服务条款: https://openai.com/policies/service-terms?language=en-US
- Google Gemini 图像生成: https://ai.google.dev/gemini-api/docs/image-generation （直连超时）
- Google Gemini 定价: https://ai.google.dev/gemini-api/docs/pricing （直连超时）
- Google Gemini API key: https://ai.google.dev/gemini-api/docs/api-key （直连超时）
- Google Gemini API 附加条款: https://ai.google.dev/gemini-api/terms （直连超时）
- Google SynthID: https://ai.google.dev/responsible/docs/safeguards/synthid
- Google Imagen 关停说明: https://ai.google.dev/gemini-api/docs/imagen （直连超时）
- Stability 到 Comfy 的迁移公告: https://kb.stability.ai/knowledge-base/transitioning-stability-ai-image-3d-api-endpoints-to-comfyui
- Stability 服务条款: https://stability.ai/terms-of-service
- Stability 使用政策: https://stability.ai/use-policy
- Stability 旧 FAQ: https://docs.stability.ai/faq
- Comfy API v2: https://docs.comfy.org/api-reference/v2/overview
- Comfy Router quickstart: https://docs.comfy.org/development/comfy-router/quickstart
- Comfy Router 认证头: https://docs.comfy.org/development/comfy-router/headers.md
- Comfy SDK 与 base URL: https://docs.comfy.org/development/api-development/sdks
- Comfy API key: https://docs.comfy.org/development/api-development/getting-an-api-key
- Comfy Nano Banana 2 示例: https://docs.comfy.org/development/comfy-router/models/google/nano-banana-2/code
- fal 认证: https://fal.ai/docs/documentation/setting-up/authentication
- fal 队列 API: https://fal.ai/docs/documentation/model-apis/inference/queue
- fal 服务条款: https://fal.ai/legal/terms-of-service
- Replicate API token: https://replicate.com/docs/topics/security/api-tokens
- Replicate 限流: https://replicate.com/docs/topics/predictions/rate-limits
- Replicate 数据保留: https://replicate.com/docs/topics/predictions/data-retention
- FLUX.1-schnell 模型页: https://huggingface.co/black-forest-labs/FLUX.1-schnell
- FLUX [dev] 非商业许可: https://bfl.ai/legal/non-commercial-license-terms
- FLUX [dev] 自托管商业许可: https://bfl.ai/legal/self-hosted-commercial-license-terms
- BFL 开源权重许可: https://bfl.ai/open-weights

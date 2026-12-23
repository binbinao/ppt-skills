# deckkit 图片搜索来源与授权接入调研

- 对应 Issue：#15
- 调研日期：2026-12-22
- 归档：原分支 `research/image-search-sources`（commit `fb6f6c7`），2026-12-23 迁入 `docs/research/`
- 访问日期：本文所有来源 URL 的访问日期均为 2026-12-22
- 适用范围：deckkit 非交互式图片搜索、许可元数据与署名信息采集
- 引用方式：正文用 `[S1]` 等编号指向文末“来源清单”；来源清单给出原始 URL、页面标注的发布或更新日期、访问日期

## 0. 调研边界与证据说明

**事实**

- 本报告只把能在一手来源中核对的内容标为“事实”。Openverse 的 API 文档站、Pexels 的 API 文档页在本次网络环境下不能直接读取，相关事实通过 Openverse 官方 GitHub 源码、Pexels 官方页面的检索摘要和 Pexels 官方帮助中心核对 [S1][S4][S5][S7][S8][S28][S29]。
- Unsplash API Terms 和 Unsplash License 页面在本次环境被访问拦截，条款细节改用 Unsplash 官方帮助中心页面和官方 API 文档核对；涉及未直接通读的页面时，下文明确标注 [S19][S20][S26][S27]。
- 本次没有对任何图片来源发起真实 API 调用，中文关键词效果均为“未实测”，不得当作已完成的检索质量结论。

**解读**

- 评估目标不是“找到最漂亮的图片”，而是为 deckkit 选择一个能稳定调用、返回可记录许可与署名信息、且条款允许嵌入演示文稿的来源。
- “免费下载”不等于“可以任意嵌入、再分发或用于生成产品”；每个来源的 API 条款、内容许可和署名要求要分开核对。

## 1. 结论摘要

### 1.1 推荐排序

**推荐排序（按 deckkit 初期接入优先级）**

| 优先级 | 来源 | 建议定位 | 核心优势 | 主要顾虑 |
| --- | --- | --- | --- | --- |
| 1 | Wikimedia Commons | 默认合规图源，优先接入 | 无需 API key；逐文件自由许可；许可与署名元数据可查；Wikimedia 官方 API 长期稳定 | 必须设置合规 User-Agent；速率低；每个文件的许可可能不同；偏百科与文化内容，不是商业图库风格 |
| 2 | Openverse | 开放许可聚合源，第二接入 | 聚合多来源 CC/PD 图片；许可、作者、来源与 attribution 字段完整；开源项目 | 匿名搜索仅 10 次/天；正式使用要注册并验证邮箱；条款禁止抓取且商业化/重度使用可能收费；中文检索可能偏弱且未实测 |
| 3 | Pixabay | 中文与商业免费素材补充 | Content License 可免费商用、无需署名作者；请求参数 `lang` 明确支持 `zh`；100 请求/60 秒 | API 要求注明来源；禁止永久 hotlink，需先下载到服务器；要求真人请求，禁止批量自动查询与系统性批量下载；逐图许可字段缺失；当前 key 发放情况未核实 |
| 4 | Unsplash | 条件接入，先完成合规确认 | 图片质量高；demo 50 次/小时，审批后 1000 次/小时；支持申请中文搜索 beta | API 强制 hotlink 并要求下载事件上报，与 PPTX 内嵌图片可能冲突；禁止数据挖掘与训练 AI；生产额度需审批；中文搜索需邮件申请 |
| 5 | Pexels | 暂不接入，观察恢复 | API 简单；免费额度 200 次/小时、20,000 次/月；支持 `locale` | 官方帮助中心显示新 API key 发放已暂停，提额也已暂停；API 条款禁止数据集与 ML/AI；接入将被 key 发放阻塞 |
| 补充 | Met Museum | 艺术与文博主题补充 | 无需 key；开放获取公共领域图片；80 请求/秒 | 仅适合艺术品、馆藏与文博主题，不是通用图片搜索 |
| 不推荐 | 搜索引擎图片结果抓取 | 禁止采用 | 可搜到任意图片，看似零成本 | 违反 Google 服务条款与反垃圾政策；图片版权未解决；无许可元数据，无法正确署名 |

### 1.2 一句话建议

**解读**

- 首期以 **Wikimedia Commons + Openverse** 建立“开放许可搜索”链路，插件层统一保存 `license`、`license_url`、`creator`、`creator_url`、`landing_url`、`attribution` 等字段；Met Museum 作为艺术主题补充；Pixabay 作为可选商业免费源，仅在确认 key 可申请且调用为真人触发、低频查询时接入；Unsplash 与 Pexels 暂不作为默认依赖。
- 不要将 Google Images 或其他搜索引擎图片结果抓取作为搜索源。

## 2. 对比总表

| 来源 | API 与鉴权 | 许可与署名元数据 | 作者署名/来源展示 | 下载与速率限制 | 中文检索 | 稳定性与条款风险 |
| --- | --- | --- | --- | --- | --- | --- |
| Wikimedia Commons | `commons.wikimedia.org/w/api.php`；读取无需 API key；必须带合规 User-Agent [S13][S16][S18] | 逐文件许可；`extmetadata` 可返回 `LicenseShortName`、`AttributionRequired`、`Artist`、`Credit` 等字段 [S13][S15] | CC BY/BY-SA 等需署名作者并附许可链接；公共领域/CC0 通常不强制署名但建议保留来源 [S14][S15] | 官方 2026 速率表：仅 IP 未识别 10 次/分钟；合规 User-Agent 的未登录机器人 200 次/分钟；建议并发不超过 3，尊重 `Retry-After` [S17] | 官方未给中文检索质量指标；本次未实测，标记为未知 | 长期运营的维基媒体 API，条款与访问政策公开；需遵守速率与 UA 政策，否则可能 429 或封禁 [S16][S17] |
| Openverse | `api.openverse.org/v1/images/`；匿名可调用但限额极低；注册应用后用 OAuth2 client credentials 获取 Bearer token [S4][S5][S7][S8] | 返回 `license`、`license_version`、`license_url`、`creator`、`creator_url`、`foreign_landing_url`、`provider`、`source`、`attribution` 等 [S2][S3] | 必须遵守内容许可并给出正确 attribution；官方声明不核验许可与 attribution 准确性，使用前需自行核实 [S9][S10] | 代码默认匿名搜索 10 次/天、总结果最多 240 条；已认证每页最多 50、总结果仍 240 条；公开部署可用环境变量覆盖 [S4][S5][S6] | Elasticsearch 映射对标题/描述/标签使用英文词干 analyzer，未见中文专用 analyzer；预期偏弱，未实测 [S11] | 条款禁止抓取目录、禁止多机绕过限额、可能对商业/重度使用收费；聚合源许可准确性需复核 [S9][S10] |
| Pixabay | `pixabay.com/api/`；`key` 为必填参数 [S31] | 响应含 `user`、`pageURL`、`tags`、图片尺寸与预览 URL；未返回逐图 license 字段，统一按 Pixabay Content License [S31][S32] | 展示搜索结果时须让用户知道内容来自 Pixabay；许可不强制署名作者 [S31][S32] | 默认每 key 100 请求/60 秒；请求需缓存 24 小时；禁止系统性批量下载；禁止永久 hotlink，应先下载到服务器 [S31] | `lang` 参数支持 `zh` [S31]；实际中文相关性未实测 | 商业图库，条款可变更；API 定位为真人请求，自动化批量调用有条款风险 [S31][S33] |
| Unsplash | `api.unsplash.com/search/photos`；`Authorization: Client-ID <access_key>`；demo 50 次/小时，获批生产应用 1000 次/小时 [S19][S25] | 响应示例含 `user`、`links.download_location`、`urls`；文档未提供逐图 license 字段，平台统一适用 Unsplash License [S19][S20] | API 使用必须署名 Unsplash 与摄影师并链接到摄影师主页；链接需带 UTM 参数；必须使用返回的 hotlink URL 并触发 download_location [S20][S21][S22] | API 请求受限；对 `images.unsplash.com` 的图片文件请求不计入 API 限额 [S19]；高额度需申请生产状态 [S25] | 搜索 `lang` 为 beta，官方支持语言表含 `zh-Hans`、`zh-Hant`、`yue`，需用应用 ID 发邮件申请开通 [S19] | 条款风险最高之一：强制 hotlink、下载事件追踪、禁止数据挖掘与 AI 训练、禁止复制核心体验；生产额度需审核 [S20][S21][S22][S23][S24][S25] |
| Pexels | `api.pexels.com/v1/search`；需要 `Authorization` 头与 API key [S28]；官方帮助中心显示新 key 发放暂停 [S29] | 响应含 `id`、`url`、`photographer`、`photographer_url`、`src`、`alt` 等；文档未提供逐图 license 字段 [S28] | API 文档要求显著链接到 Pexels，并尽可能署名摄影师（如“Photo by ... on Pexels”） [S28] | 每 key 默认 200 请求/小时、20,000 请求/月；提额与 key 发放均已暂停 [S29] | 支持 `locale` 参数改变搜索语言 [S29]；支持语言列表与中文质量未核实 | 商业图库；API 条款禁止构建数据集、训练 ML/AI、抓取与数据挖掘 [S29][S30]；当前接入被 key 发放阻塞 |
| Met Museum | `collectionapi.metmuseum.org` 相关 Collection API；无需 key [S34] | 开放获取数据与公共领域高清 JPEG [S34] | 官方页面未给统一署名模板；具体对象元数据可查，使用前需核对 [S34] | 80 请求/秒；新版分页搜索 `v1.1` 默认 limit 100、最大 500 [S34] | 未核实 | 仅艺术/文博内容；API 稳定，但适用面窄 [S34] |
| Google Images 抓取 | 非官方 API；抓取搜索结果页面或图片 | 无可靠许可与署名元数据 | 无法保证 | 不适用 | 不适用 | Google 服务条款与搜索反垃圾政策禁止自动抓取或机器生成查询；版权风险高 [S35][S36] |

## 3. 各来源详细记录

### 3.1 Wikimedia Commons

**事实**

- API 入口为 `https://commons.wikimedia.org/w/api.php`。官方 MediaWiki API 文档给出通过 `action=query`、搜索生成器（`generator=search` / `gsrsearch`）、命名空间 6（文件）以及 `prop=imageinfo` 获取文件信息的做法；`iiprop` 可请求 `url`、`size`、`mime`、`extmetadata`、`user`、`timestamp` 等，`iiurlwidth` 可获取指定宽度的缩略图 URL [S13]。
- Commons API 读取不需要 API key，但维基媒体 API 政策要求所有请求发送描述性 HTTP User-Agent，并在其中提供客户端名称、版本与联系方式；没有合规 User-Agent 的请求可能被直接封禁 [S16][S18]。
- 非交互式批量任务应使用 `maxlag` 参数、串行或低并发请求、`gzip`，并优先通过生成器或管道批量获取；建议并发不超过 3 个，遇到 `Retry-After` 需遵守 [S16][S17]。
- 维基媒体 2026 年 global API rate limits 页面（最后编辑 2026-11-08）给出按请求方识别程度划分的每分钟限制：仅 IP 地址且无法识别的请求 10 次/分钟；合规 User-Agent 的未认证机器人 200 次/分钟；合规 User-Agent 的未登录浏览器请求 200 次/分钟；已认证但编辑很少的用户 200 次/分钟；资深编辑者 2000 次/分钟；另有第三方 MediaWiki、Wikimedia Cloud Services、已知客户端与机器人账号的例外 [S17]。
- 该页面同时注明 2026 年新限流仍可能实验性调整，且 API 限制是跨所有维基站点的全局限制；超限返回 429，可能带 `Retry-After`，503 也可能出现 [S17]。
- Commons 的许可政策只接受自由内容：文件必须在美国与来源国均属于公共领域，或采用允许再发布、演绎、商业使用、永久且不可撤销的许可；不接受仅限非商业（NC）或仅限禁止演绎（ND）的许可，不接受 fair use [S14]。
- 署名义务因文件而异。Commons 的 Credit line 指引说明 CC BY / CC BY-SA 等许可要求署名原作者、作品标题、来源 URI 与许可链接；公共领域与 CC0 文件通常不要求署名，但鼓励保留来源信息 [S15]。
- 官方 API 示例显示，Commons 的 `imageinfo` 在 `iiprop=extmetadata` 下可返回 `LicenseShortName`、`AttributionRequired`、`Artist`、`Credit` 等字段；`Credit line` 页面也推荐使用 `extmetadata` 中的 `Credit` 与 `AttributionRequired` 字段 [S13][S15]。
- Commons API 的图片信息由社区与上传者维护许可模板并转成 `extmetadata`，因此单个文件仍可能出现元数据缺失或模板不规范；官方要求复用者自行核查并遵守具体文件许可 [S14]。

**解读**

- Commons 最适合作为 deckkit 的首选“开放许可”图源：不需要 API key，许可字段直接可得，站点与 API 长期稳定，适合地理、历史、人物、机构、科学、文化等演示配图。
- 它是百科与自由媒体库，不是商业 stock 图库；生活方式、商务办公、抽象背景类图片的丰富度与风格化程度不能与 Unsplash、Pexels、Pixabay 相比。
- 由于速率上限只有每分钟 10 至 200 次，deckkit 应做本地元数据缓存与合并查询，避免一页多图并发抓取；每次请求必须配置联系邮箱或项目 URL 的 User-Agent。
- `extmetadata` 的结构与字段值会随模板变化，适配层需要做容错，并在 UI 或导出文件中保存许可链接、作者与来源页，方便用户复核。

**未知**

- 中文关键词检索质量：Commons 支持多语言项目与中文描述，但官方没有给出中文搜索准确率、召回率或排序质量指标，本次也未调用 API 实测。
- 原始图片文件下载（`upload.wikimedia.org`）的独立限速或防盗链阈值：未在本次读取的官方文档中找到明确数值。
- `extmetadata` 除上述四个字段外还有哪些稳定字段：本次未逐一核对完整字段表。

### 3.2 Openverse

**事实**

- 图片搜索端点为 `GET https://api.openverse.org/v1/images/`，搜索参数包括 `q`、`license`、`license_type`、`source`、`excluded_source`、`creator`、`tags`、`title`、`extension`、`page`、`page_size`、`category`、`aspect_ratio`、`size`、`mature` 等 [S1]。
- `license` 可接受 `cc0`、`by`、`by-sa`、`by-nd`、`by-nc`、`by-nc-sa`、`by-nc-nd`、`pdm` 等许可代码；`license_type` 提供 `all`、`all-cc`、`commercial`、`modification` 等过滤组 [S1]。
- 图片返回字段包括 `id`、`title`、`foreign_landing_url`、`url`、`creator`、`creator_url`、`license`、`license_version`、`license_url`、`provider`、`source`、`tags`、`attribution`、`thumbnail`、`detail_url`、`width`、`height` 等 [S2]。
- `attribution` 字段的模型说明为“为媒体条目生成的、在法律上有效的英文纯文本署名” [S3]。
- 未认证访问可调用 API，但默认限流很严：代码默认匿名 burst 为 5 次/小时，匿名搜索为 10 次/天；PR #5947 于 2026-12-17 创建，用于降低匿名 API 限额 [S4][S6]。
- 注册应用使用 `POST /v1/auth_tokens/register/`，提交应用名称、描述与邮箱；名称必须在所有 Openverse API 应用中唯一，注册后返回 `client_id` 与 `client_secret`。必须点击邮件验证链接，否则应用仍受匿名限额限制 [S7][S8]。
- 获取访问令牌使用 `POST /v1/auth_tokens/token/`，请求体必须是 `application/x-www-form-urlencoded`，其他编码不工作；token 过期后可重新请求，并在 `Authorization` 头中作为 Bearer token 使用 [S7][S8]。
- 代码默认分页上限：匿名每页最多 20 条、已认证 50 条、特权 240 条；总结果数上限：匿名 240 条、已认证 240 条、特权 4800 条 [S5]。
- 这些值来自 API 的默认设置与常量文件，属于可被部署环境覆盖的配置；Openverse 公共部署的实际限流可能与仓库默认值不同 [S4][S5]。
- Openverse 服务条款（生效日期 2022-05-05）要求遵守速率限制与注册要求，禁止抓取目录、禁止用多台机器绕过限制；使用 CC 内容时必须遵守许可并给出正确署名；条款还声明 Openverse 不核验内容许可状态，并保留对商业或重度使用收费、暂停或终止访问的权利 [S9]。
- Openverse 的 About 页面同样声明：它不核验许可信息，也不保证自动生成的 attribution 准确或完整，复用前应独立核实 [S10]。
- 搜索排序文档与索引映射显示，标题、描述与标签字段使用 `custom_english` analyzer，包含英文 possessive stemmer 与 english stemmer；该映射中未见中文专用分词器或 analyzer [S11][S12]。

**解读**

- Openverse 的授权元数据是本次调研中最适合直接展示给用户的：许可代码、许可链接、作者链接、来源页面与英文 attribution 一应俱全，覆盖 CC0、CC BY、CC BY-SA、CC BY-NC 等广泛开放许可。
- 匿名模式对 deckkit 基本不可用（搜索 10 次/天，总结果 240 条）；要做产品级接入，必须引导部署者注册 Openverse 应用、完成邮箱验证并保存 client credentials。
- 即使完成注册，也应在产品界面保留许可筛选、来源链接与 attribution 展示，并在条款层面确认商业使用与请求量是否触发收费或额外审批。
- 由于搜索分析器面向英文，中文关键词的召回与相关性可能明显弱于中文内容占优的图库；但这只是源码推断，未实测。
- 使用 `license_type=commercial` 且排除 `by-nc` 系列，适合 deckkit 生成商业演示；对 `by-sa` 与 `by-nd` 仍要提示用户遵守相同方式共享或禁止演绎条款。

**未知**

- 已注册应用的实际 sustained 速率限制：`rest_framework.py` 中部分客户端凭据限制由环境变量控制，本次未取得公共 API 当前生效值 [S4]。
- 中文查询的真实相关性、召回率与排序质量：未调用 API 实测；索引映射中没有中文 analyzer 只能说明可能偏弱。
- 图片原始文件（第三方站点或 Openverse 缩略图服务）的下载限速与可用性：未取得统一官方数值。

### 3.3 Pixabay

**事实**

- API 端点为 `https://pixabay.com/api/`，搜索参数包括必填的 `key`，以及 `q`、`lang`、`id`、`image_type`、`orientation`、`category`、`colors`、`editors_choice`、`safesearch`、`order`、`page`、`per_page` 等 [S31]。
- `lang` 可接受的语言列表包含 `zh`；`q` 最长 100 字符；`per_page` 默认 20，可设 3 至 200 [S31]。
- 图片搜索响应包含 `total`、`totalHits`、`hits` 数组；`totalHits` 说明 API 单次查询最多返回 500 条。每条图片包含 `id`、`pageURL`、`type`、`tags`、`previewURL`、`webformatURL`、`largeImageURL`、`fullHDURL`、`imageURL`、`imageWidth`、`imageHeight`、`views`、`downloads`、`likes`、`user_id`、`user`、`userImageURL` 等字段 [S31]。
- 响应中没有逐图 license 字段；Pixabay 说明 API 检索的是适用 Pixabay Content License 的免费图片与视频 [S31][S32]。
- 展示 API 搜索结果时，必须让用户知道图片或视频来自 Pixabay；官方建议使用 Pixabay 链接或 Logo [S31]。
- Pixabay Content License 允许免费使用、修改与改编内容，不要求署名作者（但欢迎署名）；禁止将内容以单独、未添加足够创造性改动的方式出售或分发，禁止在含可识别商标、Logo、品牌的商品上使用，禁止不道德或违法用途，禁止误导或欺骗性使用，禁止将内容注册为商标、设计标志、商号或企业名称；页面同时提示可能涉及额外的知识产权或隐私权，使用者需自行负责 [S32]。
- 默认速率限制为每个 API key 每 60 秒 100 次请求，响应头为 `X-RateLimit-Limit`、`X-RateLimit-Remaining`、`X-RateLimit-Reset`；超过限制返回 429，错误信息为 “API rate limit exceeded” [S31]。
- API 要求请求结果缓存 24 小时；官方明确写明 API 面向真人请求，不要发送大量自动化查询，禁止系统性批量下载 [S31]。
- 关于 hotlink，官方规定：返回的图片 URL 只能临时用于显示搜索结果，禁止永久 hotlink；如果要使用图片，必须先把图片下载到自己的服务器；视频可以嵌入，但官方也建议存储到自己的服务器 [S31]。
- Pixabay Terms 页面标注最后更新日期为 2026-10-20 [S33]。

**解读**

- Pixabay 是本次调研中唯一明确在 API 参数中声明支持 `lang=zh` 且许可不要求署名的通用图库，若 key 可正常申请，对中文主题演示的配图补充价值较高。
- 但其 API 条款明确面向真人请求，deckkit 若自动对每页幻灯片批量发起查询，可能被认定为自动化批量调用；应设计为按用户检索动作触发、限制并发与频率、缓存结果 24 小时。
- 许可不要求署名不等于可以隐藏来源：API 条款单独要求在展示搜索结果时标注 Pixabay。
- 永久 hotlink 被禁止，意味着 deckkit 生成图片链接或内嵌图片时应走“下载到服务端再使用”的路径，而不是让 PPTX 长期引用 Pixabay URL。
- 没有逐图 license 字段，只能依赖平台统一的 Content License；如果未来需要更精细的许可审计，Pixabay 不如 Commons 与 Openverse。

**未知**

- Pixabay 当前新 API key 的申请流程是否正常、是否需审核：本次未核实。
- 中文关键词在 `lang=zh` 下的实际检索质量：未实测。
- 原始图片文件的下载速度限制或 CDN 防盗链规则：官方 API 文档未给出独立数值。

### 3.4 Unsplash

**事实**

- 图片搜索端点为 `GET https://api.unsplash.com/search/photos`，参数包括 `query`、`page`、`per_page`（默认每页 10 条，最多 30 条）、`order_by`、`collections`、`content_filter`、`color`、`orientation` 等 [S19]。
- 鉴权方式为在请求头中发送 `Authorization: Client-ID <access_key>`，也可以使用 `client_id` 查询参数；官方文档示例以请求头为主 [S19]。
- API 默认 demo 模式为 50 次/小时；申请生产状态后为 1000 次/小时。只有对 `api.unsplash.com` 的 JSON API 请求计入限额，对 `images.unsplash.com` 的图片文件请求不计入 [S19][S25]。
- 生产状态面向公开应用或大型公司，申请者必须证明其使用符合 API 指南，包括 hotlink 图片浏览与下载追踪、遵守条款并提交使用截图 [S25]。
- 搜索响应示例包含 `user`、`links.download_location`、`urls` 等字段；API 文档没有“license”字段，说明没有逐图许可代码 [S19]。
- 搜索语言参数 `lang` 目前为 beta；官方支持语言表包含简体中文 `zh-Hans`、繁体中文 `zh-Hant` 与粤语 `yue`；启用方式是用应用 ID 发邮件到 `api@unsplash.com` 申请开通 [S19]。
- Unsplash 官方帮助中心说明：虽然 Unsplash License 本身不强制署名，但通过 API 使用图片时必须署名 Unsplash 与摄影师，并链接到摄影师主页；链接需要带 `?utm_source=your_app_name&utm_medium=referral` 形式的 UTM 参数 [S20]。
- Hotlinking 指南要求所有 API 使用场景都使用 API 返回的 `photo.urls` 中提供的热链图片 URL；如果应用把图片复制或分发到自己的服务器，需要联系 Unsplash API 团队；对 remixed / derivative 图片，官方说明不强制热链 [S21]。
- 下载触发指南规定：当应用执行“下载类”动作（例如用户选择图片用于博客头图或类似用途）时，必须请求 `photo.links.download_location` 来记录下载；该接口不是用来嵌入图片的，没有有效 Bearer token 调用可能返回 401；官方给出的示例包括 Google Slides，当用户选择图片插入演示文稿时触发该下载端点 [S22]。
- 其他官方 API 指南要求应用提供非自动化的高质量真实体验，不能复制 Unsplash 的核心使用体验（例如非官方客户端、壁纸应用），并明确要求远离数据挖掘、训练 AI 模型等行为 [S23][S24]。
- Unsplash API Terms 页面本次直接访问被拦截；通过官方 URL 的检索摘要可确认其第 9 节 Attribution 要求每次展示图片时署名 Unsplash、摄影师并提供链接 [S26]。
- Unsplash License 页面本次直接访问被拦截；“Unsplash License 不强制署名，但 API 使用必须署名”的陈述来自官方帮助中心 [S20][S27]。

**解读**

- Unsplash 是图片质量与中文覆盖潜力最好的商业图库之一，但它的 API 合规要求与“把图片嵌入 PPTX”这一使用方式存在明显冲突：API 指南要求使用热链 URL 浏览图片，并要求对下载类动作调用 `download_location`；而 PPTX 导出会把图片文件打包进演示文稿，通常不是热链展示。
- 即使产品只展示缩略图、导出时下载图片，也需要在下载动作发生时调用 `download_location`，并保留摄影师姓名与链接；这是可实现的，但必须让用户在导出的文件或界面中看到署名。
- 1000 次/小时的生产额度需要申请并通过审核，不能假设开源工具开箱即用就能拿到；demo 50 次/小时对多用户工具也不够。
- 中文搜索虽在官方支持语言列表中，但 `lang` 是 beta 且要邮件开通，不能作为无条件下线即可用的卖点。
- 在缺少 Unsplash 书面确认前，不建议 deckkit 将 Unsplash 作为默认图片源，尤其不要把“下载后嵌入 PPTX”当作普通图库使用。

**未知**

- 将图片嵌入 PPTX、PDF 或导出文件是否被 Unsplash 认定为 hotlinking 的例外或下载类动作的合规实现：官方帮助中心没有给出针对办公文档导出的明确条款，需要向 Unsplash API 团队确认。
- API Terms 完整条文（除第 9 节 attribution 外）本次未直接通读。
- `lang=zh-Hans` 的实际中文检索质量：未实测。
- 生产状态审批周期、拒绝率与对开源/本地工具的适用性：未核实。

### 3.5 Pexels

**事实**

- Pexels API 搜索端点为 `GET https://api.pexels.com/v1/search`，需要 API key，并通过 `Authorization` 请求头传递 [S28]。
- 搜索参数包括 `query`、`orientation`、`size`、`color`、`locale`、`page`、`per_page`；API 文档显示 `per_page` 默认 15、最大 80 [S28]。
- 搜索响应包含 `total_results`、`page`、`per_page` 与 `photos` 数组；图片对象字段包括 `id`、`width`、`height`、`url`、`photographer`、`photographer_url`、`photographer_id`、`avg_color`、`src`（含 original、large2x、large、medium、small、portrait、landscape、tiny）、`liked`、`alt` [S28]。
- API 文档声明“任何拥有 Pexels 账号的人都可以申请 API key，且会立即收到”，但 Pexels 帮助中心“How do I get an API key?”页面（更新时间 2026-12-19 19:50）显示“New API key issuance is currently paused.”，即新 key 发放当前暂停 [S28][S29]。
- 帮助中心“Is the Pexels API free to use?”页面（更新时间 2026-12-20 22:59）说明 API 免费，每个 key 默认限制为 200 请求/小时、20,000 请求/月；请求上限响应头为 `X-Ratelimit-Limit`、`X-Ratelimit-Remaining`、`X-Ratelimit-Reset` [S29]。
- 帮助中心“How do I get unlimited requests?”页面（检索时页面显示 1 天前更新，约 2026-12-21）说明 API 提额当前也已暂停；申请更高额度需要提供 Pexels 与摄影师署名方式的演示或截图等材料 [S29]。
- 帮助中心“Can I change the search language when using the Pexels API?”页面（更新时间 2026-11-03 06:12）确认可以通过 `locale` 参数改变搜索语言 [S29]；支持的语言列表本次未取得。
- API 文档要求每次 API 请求都显著链接到 Pexels（文本链接如“Photos provided by Pexels”或带 Logo 的链接），并尽可能署名摄影师（如“Photo by ... on Pexels”） [S28]。
- 帮助中心“What's the appropriate way to give credit to the photographer?”页面（更新时间 2026-12-16 15:59）建议署摄影师姓名并链接到照片页 [S29]。
- 帮助中心“How should I give credit? Can I use your logo?”页面（更新时间 2026-12-12 06:13）允许使用 Pexels Logo，但不得用作应用图标 [S29]。
- 帮助中心“Are the photos and videos on Pexels really free?”页面（更新时间 2026-12-21 02:14）说明 Pexels 图片与视频在 Pexels License 下可免费用于商业项目 [S29]。
- 帮助中心关于 API 使用条款的文章（检索日期 2026-12-22）与 Pexels 服务条款禁止使用 API 构建数据集、训练 ML/AI 模型、数据挖掘、抓取或自动化采集 [S29][S30]。
- API 文档的图片对象字段中没有逐图 license 代码；许可与署名要求来自平台条款和 API 文档 [S28][S29]。

**解读**

- Pexels API 的搜索参数与返回字段对 deckkit 很友好，图片风格也更接近演示文稿常用的商业图库；但截至 2026-12-22，新 key 发放暂停，提额也暂停，无法作为首期可落地依赖。
- 即使未来 key 恢复，API 仍然要求显著标注 Pexels 并尽量署名摄影师；禁止构建数据集与训练模型，deckkit 应避免缓存全量图片或把图片用于模型训练。
- 支持 `locale` 是有利条件，但官方未公开语言列表，且本次未实测中文质量。
- 建议保留为“第二梯队商业图库”，等待官方恢复 key 申请后再重新评估，不要在当前版本承诺接入。

**未知**

- 新 API key 发放暂停的结束时间，以及现有 key 是否受影响：官方文章未给出时间表。
- `locale` 支持的完整语言列表与中文检索质量：未核实。
- 图片文件下载 CDN 的独立限速或防盗链规则：API 文档未给出。

### 3.6 Met Museum（补充图源）

**事实**

- Met Museum 的 Collection API 提供开放获取数据与公共领域高清 JPEG 图片；使用无需 API key 或注册 [S34]。
- API 最大请求速率为每秒 80 次请求 [S34]。
- 新版分页搜索接口为 `/public/collection/v1.1/search`，`offset` 默认 0，`limit` 默认 100、最大 500；旧版 `/public/collection/v1/search` 已弃用，页面标注计划于 2026-10-01 停用 [S34]。
- 该页面标注最近更新日期为 2026-09-04 [S34]。

**解读**

- Met Museum 适合艺术、历史、文博、设计史主题的演示配图，且无需 key、速率上限高；但它不是通用图库，不应作为 deckkit 的主搜索源。
- 可作为第三阶段的可选扩展适配器，在主题查询中与 Commons 互补。

**未知**

- 中文字段与中文关键词检索支持情况：未核实。
- 不同馆藏对象的统一署名模板与许可元数据字段：本次仅确认开放获取/公共领域定位，未逐项核对。

### 3.7 不建议采用：搜索引擎图片结果抓取

**事实**

- Google 服务条款（生效日期 2026-07-30）禁止通过自动化方式访问其服务内容，若此类访问违反机器可读指令（例如 robots.txt）即属违规 [S35]。
- Google Search Central 反垃圾政策把机器生成的自动流量（包括自动查询与抓取搜索结果）列为违规行为 [S36]。
- 搜索引擎图片结果本身不提供可靠的许可代码、作者署名或再使用授权，图片版权仍归原作者或权利人 [S35]。
- 本次未调研其他搜索引擎的具体条款；上述结论以 Google 官方条款与政策为准 [S35][S36]。

**解读**

- 抓取 Google 图片结果既违反平台条款，也无法解决版权与署名问题，不适合作为 deckkit 的合法图源；即使技术上可行也不应实现。
- 搜索引擎索引适合作为“找到原始图源”的线索，但 deckkit 最终应采用返回明确许可的图库或 Commons / Openverse 等开放许可来源。

**未知**

- 其他搜索引擎（Bing、Yandex、百度等）的图片搜索条款与反抓取政策：本次未覆盖。

## 4. 接入建议（面向后续实现）

**解读**

1. 先做 Commons 与 Openverse 两个适配器，统一输出结构化字段：`source`、`source_id`、`title`、`creator`、`creator_url`、`landing_url`、`download_url`、`thumbnail_url`、`license_code`、`license_url`、`attribution_text`、`width`、`height`、`raw_metadata`。
2. Wikimedia Commons 适配器必须配置带项目名与联系邮箱的 User-Agent，串行或最多 3 并发请求，遇 429 读取 `Retry-After` 并退避；本地缓存 `extmetadata`，避免重复请求。
3. Openverse 适配器在首次使用时引导用户注册 Openverse 应用并填写 `client_id` 与 `client_secret`，用 OAuth2 client credentials 获取 token；默认筛选 `license_type=commercial`，并把 `attribution`、`license_url`、`foreign_landing_url` 原样保存。
4. Pixabay 适配器标记为“可选、真人触发”，对搜索结果至少缓存 24 小时；不能在后台无上限地批量查询或批量下载，导出时按“先下载到服务端”的方式取图并展示 Pixabay 来源。
5. Unsplash 与 Pexels 暂不进入默认适配器；若后续要支持，需要分别确认 Unsplash 对 PPTX 内嵌图片与下载事件上报的合规路径、Pexels API key 发放恢复情况。
6. 所有来源都应在演示文稿的图片来源页或代码/元数据中记录署名与许可链接；对 `by-sa`、`by-nd`、`by-nc` 等许可在 UI 中提示对应义务，避免用户误用。

**未知**

- deckkit 的导出形态是否被视为 Unsplash 的下载类动作：需要 Unsplash 官方书面确认，不能仅凭帮助中心示例推断。
- 各来源在真实中文查询集上的表现：需要后续用统一中文关键词集做小规模实测，记录命中率、相关性与中文描述覆盖率。

## 5. 来源清单

| 编号 | 来源 | URL | 页面标注的发布日期/更新日期 | 访问日期 | 备注 |
| --- | --- | --- | --- | --- | --- |
| S1 | Openverse API 媒体序列化器源码（搜索参数与许可过滤） | https://github.com/WordPress/openverse/blob/main/api/api/serializers/media_serializers.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S2 | Openverse 图片序列化器源码（响应字段） | https://github.com/WordPress/openverse/blob/main/api/api/serializers/image_serializers.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S3 | Openverse 媒体模型源码（attribution 字段说明） | https://github.com/WordPress/openverse/blob/main/api/api/models/media.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S4 | Openverse REST framework 限流默认配置 | https://github.com/WordPress/openverse/blob/main/api/conf/settings/rest_framework.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码；可被环境变量覆盖 |
| S5 | Openverse 受限功能与分页常量 | https://github.com/WordPress/openverse/blob/main/api/api/constants/restricted_features.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S6 | Openverse PR #5947（降低匿名 API 限额） | https://github.com/WordPress/openverse/pull/5947 | PR 创建于 2026-12-17 | 2026-12-22 | 官方 GitHub PR |
| S7 | Openverse OAuth2 视图源码（注册、邮箱验证、token、速率检查） | https://github.com/WordPress/openverse/blob/main/api/api/views/oauth2_views.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S8 | Openverse auth_tokens 路由配置 | https://github.com/WordPress/openverse/blob/main/api/conf/urls/auth_tokens.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S9 | Openverse Terms of Service | https://docs.openverse.org/terms_of_service.html | 生效日期 2022-05-05 | 2026-12-22 | 官方条款 |
| S10 | Openverse About | https://openverse.org/about | 未标注日期 | 2026-12-22 | 官方页面 |
| S11 | Openverse 索引映射源码（英文 analyzer） | https://github.com/WordPress/openverse/blob/main/ingestion_server/ingestion_server/es_mapping.py | 仓库 main 分支文件，无单一发布日期 | 2026-12-22 | 官方 GitHub 源码 |
| S12 | Openverse 搜索算法文档 | https://docs.openverse.org/api/reference/search_algorithm.html | 未标注日期 | 2026-12-22 | 官方文档 |
| S13 | Wikimedia Commons API/MediaWiki 指南 | https://commons.wikimedia.org/wiki/Commons:API/MediaWiki | 最后编辑 2025-10-09 | 2026-12-22 | MediaWiki 官方页面 |
| S14 | Wikimedia Commons Licensing 政策 | https://commons.wikimedia.org/wiki/Commons:Licensing | 持续更新的政策页，无单一发布日期 | 2026-12-22 | 官方政策 |
| S15 | Wikimedia Commons Credit line 指引 | https://commons.wikimedia.org/wiki/Commons:Credit_line | 最后编辑 2023-12-24 | 2026-12-22 | 官方指引 |
| S16 | MediaWiki API:Etiquette | https://www.mediawiki.org/wiki/API:Etiquette | 最后编辑 2026-05-13 | 2026-12-22 | 官方页面 |
| S17 | Wikimedia APIs/Rate limits | https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits | 最后编辑 2026-11-08 | 2026-12-22 | 官方页面；2026 年限流仍可能调整 |
| S18 | Wikimedia APIs/Access policy | https://www.mediawiki.org/wiki/Wikimedia_APIs/Access_policy | 最后编辑 2026-04-24 | 2026-12-22 | 官方政策 |
| S19 | Unsplash API Documentation | https://unsplash.com/documentation | 未标注发布日期 | 2026-12-22 | 官方文档 |
| S20 | Unsplash API Guidelines: Attribution | https://help.unsplash.com/api-guidelines/guideline-attribution | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S21 | Unsplash API Guidelines: Hotlinking Images | https://help.unsplash.com/en/articles/2511271-guideline-hotlinking-images | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S22 | Unsplash API Guidelines: Triggering a Download | https://help.unsplash.com/api-guidelines/guideline-triggering-a-download | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S23 | Unsplash API Guidelines: Replicating Unsplash | https://help.unsplash.com/api-guidelines/guideline-replicating-unsplash | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S24 | Unsplash API Guidelines: High Quality Authentic Experiences | https://help.unsplash.com/api-guidelines/guideline-high-quality-authentic-experiences | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S25 | Unsplash Help: When should I apply for a higher rate limit? | https://help.unsplash.com/en/articles/3887917-when-should-i-apply-for-a-higher-rate-limit | 2026-07-27 | 2026-12-22 | 官方帮助页 |
| S26 | Unsplash API Terms | https://unsplash.com/api-terms | 未标注日期 | 2026-12-22 | 本次直接访问被拦截；第 9 节 Attribution 通过官方 URL 的检索摘要核对 |
| S27 | Unsplash License | https://unsplash.com/license | 未标注日期 | 2026-12-22 | 本次直接访问被拦截；许可说明通过 S20 官方帮助页核对 |
| S28 | Pexels API Documentation | https://www.pexels.com/api/documentation | 未标注发布日期 | 2026-12-22 | 本次直接读取被拦截；参数、响应字段与署名要求通过官方页面检索摘要核对 |
| S29 | Pexels Help Center（含 API 与 License 文章） | https://help.pexels.com/hc/en-us | 各文章更新时间见正文：2026-12-19、2026-12-20、2026-12-21、2026-12-16、2026-12-12、2026-11-03 等 | 2026-12-22 | 官方帮助中心；具体文章路径在本次环境不可稳定记录，正文按文章标题引用 |
| S30 | Pexels Terms of Service | https://www.pexels.com/terms-of-service | 未标注日期 | 2026-12-22 | 官方条款；API 数据集与训练限制同时见 S29 帮助中心 |
| S31 | Pixabay API Documentation | https://pixabay.com/api/docs/ | 未标注发布日期 | 2026-12-22 | 官方文档 |
| S32 | Pixabay Content License Summary | https://pixabay.com/service/license-summary/ | 未标注日期 | 2026-12-22 | 官方许可摘要 |
| S33 | Pixabay Terms of Service | https://pixabay.com/service/terms/ | 最后更新 2026-10-20 | 2026-12-22 | 官方条款 |
| S34 | The Met Collection API | https://metmuseum.github.io/ | 最后更新 2026-09-04 | 2026-12-22 | 官方文档 |
| S35 | Google Terms of Service | https://policies.google.com/terms | 生效日期 2026-07-30 | 2026-12-22 | 官方条款 |
| S36 | Google Search Central: Spam Policies | https://developers.google.com/search/docs/essentials/spam-policies | 未标注单一日期 | 2026-12-22 | 官方政策文档 |

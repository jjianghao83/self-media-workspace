# 从这里开始

这是「取景镜头·黑金」视频模板，交付版本 1.0.0，画幅 1080 × 1440。执行后的签名核验结果决定当前身份。你可以直接把文稿和已有素材交给助手；助手负责选择适合的制作路线和安排素材，不要求你填写技术参数表。



## 获取运行依赖 / Prepare runtime dependencies

随包工具会核验模板与账号权限，准备本次制作需要的运行内容；已验证缓存可复用，遇到问题会显示具体原因。
The verified helper checks the template and account access, then prepares the required runtime content. Reuse verified caches when available and report actual connection, permission or expiry errors.

更多动效库（可选）：模板与随包工具支持相应素材输入、下载和渲染时，可按本期内容需要获取并使用。
Additional motion assets (optional): choose and prepare them for the current production when the template and bundled helper support the required input, download and rendering.

## 为本期 .motion 模板准备素材

1. **先理解本期目标与已有文件。** 说明模板适合怎样的视频，识别文稿、旁白、人物、图片、视频、配乐及参考文件的实际用途。用户已说清的内容不重复询问。只有文稿不等于不要配音；已有“口播/配音讲解”目标时，按需要准备旁白。明确纯文字、不要配音、不要真人、不要配乐与完全静音分别处理。意图不清时只合并问影响成片的选择，不问技术路线。
2. **核验入口，读取本模板真实能力。** 保留原始 `.motion`。只把本文件、README.md 和 assistant/ 下列出的 motion.mjs、guide.json、BUILD.json、THIRD-PARTY-NOTICES.txt 取到新私有工具目录。不要展开 personal/、content/、release.bin 或 core.enc。先用系统工具对照固定官网 `https://motiongit.cn/assets/motion-runtimes/1.0.0-rc.59.json` 校验 motion.mjs 的 SHA-256 和大小，拒绝跳转或不匹配，再运行 `node assistant/motion.mjs start "原始.motion绝对路径" --summary`。使用已有 Node.js 22+；不要求另装全局 MotionGit、粘贴 Key 或重新登录。只问用途时先只读解释，不先安装、联网更新或开始制作。
3. **在现有方案步骤里安排素材。** 从 start 返回的公开指南、选中工作流的 contract/schema 确认真实输入路径。对本期需要的素材分别记录“复用已有／准备免费素材／付费报价待授权／模板不支持／当前无法核实／本期不需要”。已有素材优先使用，不为凑调用量要求所有类别。新文稿的配乐按默认规则匹配；用户指定音乐、无配乐/静音或修改已审核视频时，遵从用户与已有审核结果。
4. **准备并实际绑定。** 原个人包中的 Key 由核验后的随包工具读取。必要时运行一次 `api "原始.motion" status`，按当前可用服务、Key 权限和免费剩余次数选择动作。免费图片/视频查找、贴纸和音乐库为 0 积分，每账号默认每日 30 次请求，所有 Key/模板共享，上海时区零点重置；次数不足不提示充值。usage 无权时标为未知，不把已授权免费能力说成不可用。命令、请求示例与恢复规则读取 `assistant/guide.json.templateApi`；按真实文件及公开输入槽绑定，保存本期素材来源、规格和本地结果。
5. **配音与生成按明确预算执行。** TTS 2.0 先按本期语言/风格查音色，再报价；有图片或视频生成需求、真实可用服务和接入槽时，可使用生图或 Seedance。报价不等于扣费授权，积分余额和 Key 限额也不等于用户愿意消费。现有授权已覆盖本次及剩余总额时继续，不重复问；否则展示本次报价和待补授权。提交沿用同一操作文件，保留任务编号，查询任务、取交付结果并核对实际音频/视频时长。网络中断不另建操作重复生成。
6. **预览后交付。** 保留原包、原素材和已审核设计；改动另存方案、预览及成片。保留文稿限定词与数字单位，按真实旁白调整合法时序，保留原动作音效并检查混音。依次确认素材已取得、绑定、在预览中出现、在最终成片中正确呈现；下载成功不是完成成片。环境缺口或素材失败只暂停受影响步骤，继续独立工作，说明实际错误，不能冒充已完成。

## 各类素材什么时候用

| 素材 | 使用方式 |
| --- | --- |
| 配乐 | 新文稿按内容、模板风格和时长，用 `music-prepare` 完成推荐与准备；再绑定真实音乐输入。 |
| 图片/视频素材 | 镜头确有缺口且存在输入槽时，用 `search → select → download`；复用本期已取得的合适文件。 |
| 动效贴纸 | 只有当前工作流明确接入 Lottie JSON 并有渲染支持时，用 `sticker-match → sticker-download`。文字/内置图标的 sticker 控件不代表接通 Lottie。 |
| TTS 2.0 | 需要讲解而缺少可用录音时，查询当前语言音色，报价后沿用明确授权合成；不强迫无旁白作品配音。 |
| 生图/Seedance | 现成素材不合适、用户需要生成且模板可接入时，先查实时能力与报价，按授权提交。关闭的服务不调用，不自动换供应商。 |

更新只使用随包 `upgrade`，保留原标识、旧包、旧工程和操作记录。明确要求更新已经是本次免费更新的授权；只查询不下载。不要修改已发布工具地址的内容或手工覆盖受保护包。失败反馈按现有单独授权流程处理，不把提交反馈变成制作前提。详细故障规则在 guide 中按需读取。
# Start here

This is the 取景镜头·黑金 video template, delivered version 1.0.0, 1080 × 1440. Verified execution determines its current identity. Give the assistant your copy and available files; the assistant chooses the declared workflow and prepares suitable material without asking you to fill in technical parameter forms.

## Production steps

1. **Understand the output and supplied material.** Identify each readable file’s actual role: narration, presenter, photo, clip, music or reference. Reuse supplied answers. Copy without a recording does not mean “no narration”. An explicit voiceover/explainer goal should lead to narration preparation when needed. Keep no narration, no presenter, no music and complete silence distinct. Ask one combined question only for unresolved choices that affect the result.
2. **Verify the bundled entry and read real capabilities.** Preserve the original .motion. Extract only this file, README.md and the listed assistant/motion.mjs, guide.json, BUILD.json and THIRD-PARTY-NOTICES.txt into a new private tools directory. Keep personal/, content/, release.bin and core.enc inside the original package. Before execution, use system tools to compare the helper SHA-256 and size against the fixed official HTTPS metadata at https://motiongit.cn/assets/motion-runtimes/1.0.0-rc.59.json; reject redirects or mismatches. With existing Node.js 22+, run `node assistant/motion.mjs start "<absolute original.motion>" --summary`. No global MotionGit install, pasted Key or website login is required. A usage-only question starts with a read-only explanation, not installation, network updates or production.
3. **Plan material within the existing production step.** Read the public guide and selected workflow contract/schema for actual input paths. For each needed material, record: reuse supplied, prepare free material, quote pending authorization, unsupported, unverified, or not needed. Do not require every media category. Match background music for new copy by default, while respecting user-selected music, no-music/silence choices and approved music in an existing video.
4. **Prepare and bind real files.** The verified bundled helper uses the original package Key. When needed, run `api "<original.motion>" status` once and use live availability, actual Key permission and remaining requests. Free photo/video search, stickers and music-library operations cost 0 credits and share a default 30 requests per account/day across Keys/templates, resetting at Asia/Shanghai midnight. An exhausted free allowance is not a request to buy credits. If usage cannot be read, label it unknown and do not mislabel otherwise authorized free operations as unavailable. Read commands, examples and recovery under assistant/guide.json.templateApi. Bind verified files to declared inputs and retain local results and actual specifications.
5. **Quote chargeable work and respect existing authorization.** For TTS 2.0, query voices by the production language/style, then quote. Image generation or Seedance is available only when needed, currently usable and supported by the selected input contract. A quote, positive balance or Key ceiling is not spending consent. Continue without another question when existing explicit authorization covers both this call and the remaining total; otherwise show the quote and unresolved budget. Submit using the same persistent operation state; retain the task ID, poll, obtain the receipt/result and check actual duration. Never create a fresh operation merely because a response was lost.
6. **Preview and deliver.** Preserve original inputs, reviewed design and prior results; save revisions separately. Retain qualifiers, numbers and units, fit timing to complete intended narration, preserve motion SFX and inspect the mix. Distinguish downloaded, bound, visible in preview and correct in encoded output. A successful download is not a finished video. Pause only affected work on a real failure, continue independent steps and state the actual unresolved result.

## Choose material by need

- Music: use music-prepare for copy/style/duration, then bind the actual music input.
- Photos/clips: use search → select → download only for a real gap and declared input; reuse suitable verified local files.
- Animated stickers: use sticker-match → sticker-download only with explicit Lottie JSON input and renderer support in this workflow. A text/icon sticker control does not establish that support.
- TTS 2.0: prepare needed narration when no suitable recording exists, using live voices and a quote covered by explicit authorization. Respect no-narration output.
- Image generation/Seedance: use a live service and declared input when generated material is needed; quote and obtain or reuse authorization. Do not dispatch disabled services or silently switch providers.

Use the bundled upgrade path for updates, preserving the original identity, old package/project and operation record. An explicit update request already authorizes that free update; a check-only request does not authorize download. Never overwrite protected package files or published immutable helper addresses. Existing optional, separately authorized failure feedback remains separate from production. Read detailed recovery rules from the guide when needed.


首次获取运行依赖遇到主站直连网络暂时不可用时，随包工具可自动尝试备用线路，无需手动切换或重新登录；备用线路仍需连通主站授权服务，不能保证首次离线使用。


## 按需读取 / Read when needed

助手需有真实文件与命令访问能力；不要把环境名称当作工具可用的证明。失败时说明实际缺口，不建议关闭权限保护。
更新用 upgrade，历史入口不支持时读 https://motiongit.com/update.md 。同版本 refreshed 是新封套，current 表示未下载；只对验签成功的新文件报告已更新。保留 .motion-update.json，同一命令和目标可续传；允许 15 分钟，进度前进就继续等，不删锁或状态来重试。个人文件用 personalArchiveSha256/personalBytes 核对，不能用内层 release 的 SHA/大小代替。
Use the fixed verified update entry for historical helpers. Preserve operation records, original packages, Keys and projects; no login, renderer setup or credential copy is needed for updates. Verify the actual personal envelope and current identity, not an inner-source version.
错误恢复、音乐许可、按镜头选贴纸和反馈规则分别见 guide.templateApi.errors、productionContract、templateApi.stickers 和 failureFeedback。Stickers are optional; optional feedback is separately authorized. Show the sanitized feedback draft and obtain or reuse explicit consent for its exact content; preserve the receipt. Never upload a Key, private original media, unrelated conversations or protected source.


## 国内优先线路 / China-first connection

获取运行依赖和调用 API 优先连接 motiongit.cn，连接异常时依次尝试 motiongit.com 和 adudir.com。获取运行依赖还可以尝试国内 IP 和东京线路。账号、权限和任务记录一致，提交结果不明确时保留原任务记录。

Runtime preparation and API requests prefer motiongit.cn, then motiongit.com and adudir.com on connection failure. Runtime preparation has two additional routes. Keep the original operation record if a submission response is lost.

公开工具身份元数据备用地址 / Alternate public helper metadata

https://motiongit.com/assets/motion-runtimes/1.0.0-rc.59.json

https://adudir.com/motiongit/assets/motion-runtimes/1.0.0-rc.59.json

仍须核对同一版本的 SHA256 和字节数，拒绝跳转或不匹配。

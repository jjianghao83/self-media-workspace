# 自媒体工作区（Self-Media Workspace）

本仓库用于集中管理个人自媒体账号的内容规划、脚本定稿、盲预测日志、复盘报告与视频动效脚本，并支持与 **Gemini** 直接通过 GitHub 仓库协作。

## 目录结构

```text
.
├── fitness-duchuan/          # 抖音健身账号「渡川～」（瘦子干净增肌 / 薄肌视觉）
│   ├── README.md             # 账号定位与历史基线数据
│   ├── STATUS.md             # 当前运营看板与待办
│   ├── content-system-v1.md  # 14 个月瘦子干净增肌内容体系与 EP01–EP10 选题地图
│   ├── script_patterns.md    # 实测沉淀的写作/镜头规律 & 对标借鉴（写稿必读）
│   ├── audience.md           # 受众画像与真实评论语言（写稿必读；盲打分禁读）
│   ├── benchmark.md          # 对标账号「阿虎_Y」拆解与边界约定
│   ├── rubric_notes.md       # 评分公式（v0，盲打分白名单）
│   ├── rubric-memo.md        # 评分公式升级档案（盲打分禁读）
│   ├── scripts/              # 拍前定稿（内容工坊产出）
│   ├── predictions/          # 发布前盲预测日志（不可变，仅追加复盘段）
│   ├── videos/               # 已发布作品的真实数据与评论复盘 report.md
│   ├── samples/              # 对标账号样本元数据
│   ├── PROMPT_1_内容工坊.md   # 内容工坊角色提示词
│   └── PROMPT_2_运营总控.md   # 运营总控角色提示词
├── ai-learning-log/          # AI 学习日志新账号工作区（与健身号完全隔离）
├── make_opener.py            # 开头爆炸转场脚本
└── 开头_爆炸转场/             # 开场特效素材与脚本
```

## 给 Gemini 的快速协作指南

导入本仓库后，请先根据本次任务角色读取对应上下文：

- **写稿 / 选题策划（内容工坊）**：先读 `fitness-duchuan/PROMPT_1_内容工坊.md`、`content-system-v1.md`、`script_patterns.md`、`audience.md`、`STATUS.md`。
- **审稿打分 / 预测 / 复盘（运营总控）**：先读 `fitness-duchuan/PROMPT_2_运营总控.md`、`WORKFLOW.md`、`rubric_notes.md`、`STATUS.md`、`videos/*/report.md`。

## 抖音数据通道（双通道互补）

- **日常轻量查询与对标拆解**：官方 `douyin-open-cli`（已登录授权，可极速拉取作品列表、提取视频文本/逐字稿、读取收藏夹对标素材）
- **T+3 天深度复盘**：`douyin-session`（保留用于抓取完播率、2 秒跳出率、吸粉量与评论区文本）

## 刻意排除在 Git 之外的目录

- `.auth/`、`.cheat-secrets.json` 等平台登录态与密钥（安全红线）
- `.venv/`、`.cheat-cache/` 等本地运行环境
- `cheat-on-content/`（上游技能框架，来源：`https://github.com/XBuilderLAB/cheat-on-content`）
- `video-replace-tools/`（含 >100MB 开源模型权重）及 `.mp4` 等大体积渲染成片

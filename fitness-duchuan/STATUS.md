# 状态

> 本文件由 `/cheat-status` 维护——每次跑 status 都会更新。手改无意义。

---

**最近更新**: 2026-12-17
**内容形态**: mixed（主力已实测锁定为 **4 张实况首图 + 极简干货图文**，极限 5 张，严禁 6–7 张；⚠️ `rubric_form_mismatch: true`）
**当前 rubric**: v0（等权占位 + 已写入对标「阿虎_Y」定性参考信号）
**历史基线 (`baseline_plays`)**: 2,723（历史健身 5 条中位数；近期实测：EP02 4 图 `3,543` 播 / EP03 7 图 `346` 播）
**校准样本**: 0 / 5（EP02 忘预测、EP03 赶窗未落盘锁文件，按原则 #1 均不计入）
**Confidence**: 🔴 极低（占星级别，纯纪律训练）
**发布频率**: 灵活 / 不固定（运营硬纪律：每条间隔 ≥ 24–48 小时，黄金发布窗 `17:30–21:30`）
**对标账号**: 阿虎_Y（`imported`，5 条高/中/低样本已入库 `samples/阿虎_Y/`）

---

## 进度条

```
[░░░░░░░░░░░░░░░░░░░░] 0 / 30 → SQLite 升级建议门槛
[░░░░░░░░░░░░░░░░░░░░] 0 / 5  → 首次 rubric bump 门槛
```

## 🎬 待办

1. **EP04 发布前先回 `ok` 落盘锁定 `predictions/`**，真正破冰 `0 / 5 → 1 / 5`
2. 严守 EP03 反证修正后的 3 条红线：**图文严控 4–5 张**（绝不做 7 张）、**首图禁用「回复评论区」与泛鸡汤**、**高度警惕 Channel B 盲分低分警告**

## 🔥 候选池

无（`pool_status: none`）。

## 📈 健康度

- `rubric_notes.md`: ~248 行（健康，<600 警戒线；blind 白名单纯净）
- `hooks_installed`: ✅ 脚本已安装（Windows 无 bash，由运营总控在协议层严格执行预测不可变）
- `enabled_perf_adapters`: `["douyin-open-cli", "douyin-session"]`（官方 `douyin-open-cli` 秒查作品/文本/收藏；`douyin-session` 直连 `--no-proxy-server` 拉留存与评论）
- `benchmark_status`: ✅ `imported`（阿虎_Y，5 条样本）

完整工作流见 `WORKFLOW.md`。

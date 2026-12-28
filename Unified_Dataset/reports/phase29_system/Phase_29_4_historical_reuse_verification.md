# Phase 29.4 · P1 历史复用核验

**SMOKE_SYSTEM_VALIDATION_ONLY**

本地系统验收记录。每层仅两份清单，结果不得用于模型排名、论文推断或正式实验。

## 来源及资格

下文运行目录均相对 `Unified_Dataset/outputs/scheduling/phase29_system/`。 先核验 Phase 24 baseline 的全部 400 条 P1 记录及 400 条求解诊断、3,200 条病例和 1,200 条房间明细，逐记录比对 Phase 25 归档旁证。历史原始 Manifest 指纹为 `468f3cb501e73d764b605d68f1316f5cfa165cb07c3d836d9136f6f315c58754`。完整逐键审计保留在 `smoke_preflight_01/historical_reuse_record_audit.csv`，SHA-256 为 `bffe3c89a20161ea6f27df95d68e6624fd499d577c5dbe46e62471764fdaac29`。

400/400 条原始顺序、P50/P90、缓冲和计划时长输入精确匹配，原配置、房间、顺序、最优性证据和计划及回放算术均通过。最大目标重建误差 0，最大算术误差 2.27373675443e-13 分钟，最大历史 MIP gap 5.74603694953e-12。不以容差内预测相似替代原始输入一致性。

## 分阶段门禁

1. 原资格 ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE。
2. 完整技术核查、回归和合成系统测试通过后，历史子门禁记录 ELIGIBLE_FOR_SMOKE_REUSE。仅开放八份入选清单各两种策略。限定键见 `smoke_preflight_01/historical_reuse_gate.json`。
3. 实际映射 16 条，保留 archived_baseline 与旧求解凭证，本次状态 not_run，新求解间距、时间和下界留空。独立重算使用原有房间序列和算术，未额外调用 Replay。其余 384 条没有执行。正式复用 0。

完整技术资格可在系统验收后提交 Peter 审查。后续是否复用已计算的 Smoke 调度仍须明确批准，统计估计不得外推或复用。

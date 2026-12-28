# Phase 29.4 · 真实 Smoke 测试协议

**SMOKE_SYSTEM_VALIDATION_ONLY**

本地系统验收记录。每层仅两份清单，结果不得用于模型排名、论文推断或正式实验。

## 冻结范围

下文运行目录均相对 `Unified_Dataset/outputs/scheduling/phase29_system/`。 本文转录执行前锁定的 `smoke_preflight_01` 及 `final_audit_01/smoke_execution_approval.json`，不追加追认。Peter 授权附件第 0 节的原文、原文件 SHA-256、代码、版本、来源、执行限制与位置均已绑定。单独核验权限返回 0 后才执行。独立审批记录 SHA-256 为 `b030ebb036e8827f58b8c963e38b84c8ea8f25092583e2ec39dad234f4efe65e`。

D29-10 在 Reference 与 Independent 各自的 Ordinary、Overloaded 层内按原始 list_id 字符串升序取前两份。具体键保留在受控 `smoke_case_list_selection.csv`。不以预测损失、观察时长、迁移或求解难度换样。全部 64 例、64 人属于验证分区。三模型投影 192 条，来自 26,145 条完整面板。48 个实验键，每模型 16 条、每策略 24 条、每层 12 条。P1 保留冻结清单的历史浮点解析流程，其他模型用自身精确预测。

| 文件或目录下的 manifest | SHA-256 |
| --- | --- |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/smoke_case_list_selection.csv | 0b4122e54b7f159349ee05646361a7b32788cd4906e1ecb00550807d4017781d |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/smoke_experiment_matrix.csv | 5bd4b0efe4f2e8c57c70549db8cf1cdf99eae423932566461d5cc1f56dfaa984 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/smoke_prediction_projection.csv | b77fe1727d6ad2990e7094ec0360bf3a2b3ad227d7bb693ba168308e9abe45d0 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/historical_reuse_gate.json | 8519d533e18aecf50b0dba12e3e31f41a8205c42a727e1000ed777f66f942a91 |

## 调度及统计

3 间房，每间 480 分钟，周转 20 分钟。按分房后的原始顺序执行。λ=0.4，平衡权重 0.1。固定缓冲为 0.4 乘清单总宽度再除 8，个案缓冲为各例宽度乘 0.4。24 对在模型内共用病例、分位数、总预算、总计划时长及总工作量。跨模型允许预算不同，未执行共同预算实验。

沿用 SciPy milp 与 HiGHS，60 秒、请求相对间距 0、可行性 1e−9、整数检查 1e−6、接受间距上限 1e−8。任一失败保留原始记录并阻止不完整统计。首例按原规则，后续开台取计划开始与前例模拟结束加周转的较大值。

统计用原始队列、原始场景和清单号配对。四层各 2 份，汇总各占四分之一。对 12 项对比、4 项指标分别计算逐项 95% 百分位区间，同层共用抽样索引，PCG64、seed 42、10,000 次、线性插值。仅用于系统验收。

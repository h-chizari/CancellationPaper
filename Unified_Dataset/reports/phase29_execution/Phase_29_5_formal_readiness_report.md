# Phase 29.5.A 正式 Validation 实验准备审查

2026-12-28 · **READY_FOR_FORMAL_EXECUTION_APPROVAL** · 仅供 Peter 审批。未启动 29.5.B、C、D。

## 1. Executive Summary

预检确认 1,200 个实验键完整。A 组 400 条历史 P1 和 B 组 32 条 Smoke P0/P2 均通过候选技术核查。排除 16 个重复 P1 映射后，计划复用 432 条，待新计算 768 条。实际正式导入、求解、Replay 和正式统计全部为 0。当前批准范围仅覆盖准备、后代版本登记、只读复核和输入锁定。

60 项清单中 20 项通过，2 项待正式授权，38 项尚未执行。没有把正式验收计作已完成。本报告中的相对运行目录均位于 `Unified_Dataset/outputs/scheduling/phase29_execution/`。

## 2. Phase Closure

Peter 批准 Phase 29.4 为 **CLOSED_ACCEPTED**。见[独立结项记录](Phase_29_4_closure_record.md)。原历史验收 50/50，历史测试 424 项，48 个 Smoke 单元中有 32 次原求解、16 个历史映射。独立复算归档确认 2,400,000 个 Smoke Bootstrap 估计及 480 个端点无超限。这些是历史证据。没有在本次准备中复跑真实 Smoke 或引用其统计结果作为正式估计。

## 3. Git Repository State

初次核验本地、缓存和 GitHub main 均为 `24de94761451b121697d823b500bb8d83e98d84a`。工作期间发现直接后代 [5ba26f2](https://github.com/h-chizari/CancellationPaper/commit/5ba26f21385ef0b3b4e0ef65c8f0a4674fa9eec3)。Peter 直接确认此提交获授权并批准 29.5.A 版本登记、只读预检及重新锁定。最新本地 HEAD、origin/main 和 GitHub main 均为 `5ba26f21385ef0b3b4e0ef65c8f0a4674fa9eec3`，实际远端核验时间为 2026-12-28 07:51:10 UTC。未发现暂存或已跟踪内容修改。两份旧的未跟踪特征文件保持原样，仅作文件保护核对。

沿用原始配置 P29.2-CONFIG-001 和基准 `7f7e382f23be76a0ad7a3f521ba826013976cb3d`。三条父边及最终文件树均经原版本工具检查。旧回执准确拒绝新版本。新回执作用域仅为 reviewed-version/preflight-only，状态 PASS_VERIFIED_DESCENDANT。本任务未暂存、提交或推送。

## 4. Source Audit

预备来源清单记录 581 个文件，另核验历史资产全集。原联合模块、最终 Manifest、交付索引分别通过固定的三项指纹。Phase 29.1 正式输出 31/31，交付索引 65/65。Phase 29.2 的输入解析、授权变更和历史调度证明，29.3 的统计契约与独立验证，以及 29.4 的来源、日志、运行和验收证据均已核查。

| 决策 | 本次约束 |
| --- | --- |
| D29-01 | P0 复用 Phase 26 Master 历史分位数，P1 为原调度值，P2 仅使用已验的本地匹配重建。P2 限回顾性探索。 |
| D29-02 | 沿用同环境对照及 P1 全验证逐例核验，8,715 例 P50/P90 精确一致，既有训练不重做。 |
| D29-03 | 冻结 200 份复合键清单及原四层，每层 50，1,600 名互斥患者。未换样或更换分层。 |
| D29-04 | 统一探索性 λ=0.4，不按模型调节。每模型每清单内部比较等预算。 |
| D29-05 | 24 为原始 P1，25 仅作核对。400 条按组审查。29.4 见证的 16 条从新增计数中排除。 |
| D29-06 | 模拟实际总加班为主要，开台总延迟、平均模拟实际开台、实际 makespan 为次要，均以分钟报告。 |
| D29-07 | 总体实际加班的 M21_FIXED、M21_SPECIFIC、DELTA_P2、I21 预先优先，其余 236 项同样保留。 |
| D29-08 | 逐项双侧 95% 百分位区间，探索性、未校正，四层同次等权。未运行正式统计。 |
| D29-09 | 保留模型间总量差异，仅描述负荷和预算。无共同预算或共同计划时长实验。 |
| D29-10 | 29.4 已按原清单号字符串序每层前两份锁定。复用只读核对键及顺序，不重新抽样。 |
| D29-11 | 原时间限制 60 秒，要求 optimal 和相对 gap ≤1e−8。保留失败并阻断后续。无新增计划缓存。 |
| D29-12 | 复用既有七个研究模块及版本工具。新增只读准备辅助工具。独立正式执行接口仅给出提案。 |

原始 R29-01 至 R29-05 的逐号文本仍未定位。`readiness_01/numbering_limit.json` 仅登记实质要求与来源，不补写原话。原验收约束见 `prior_requirements.csv`，新 60 项清单与其并用。

## 5. Frozen Experimental Design

仅使用 Master Validation 的 8,715 例、5,711 名患者。每模型 8,715 条，共 26,145 条。训练归档为 40,442 例、26,654 名患者。P0 沿用历史经验分位数，P1 沿用原调度值，P2 为术式、年龄和性别的回顾性探索模型。没有重新拟合或更换预测来源。

每份 8 例，3 间手术室，每间 480 分钟，周转 20 分钟，λ=0.4、β=0.1。原输入序、房间约束及回放规则保持不变。原 MILP 按计划加班、0.25 倍闲置、0.5 倍最大完工及 0.1 倍负载不平衡计价。60 秒上限，请求 gap 0，可行性容差 1e−9，历史 gap 上限 1e−8。预算容差为绝对 1e−8 加相对 1e−12。全部原始容差随锁保存。

同模型同清单的 600 对策略核对了顺序、预测向量、λ、总缓冲及计划时长。Fixed 平分 0.4 倍总宽度，Case-specific 逐例使用 0.4 倍宽度。跨模型保留预算差异。按 (ΣP50 + 100) / 1,440 的未舍入值，以 0.8、1、1.2 原边界描述迁移。沿用历史标签 below_ordinary 和 above_overloaded 对应两端类别。原 P1 四层始终保留。

| 模型 | 负荷类别上移 | 不变 | 下移 | 分母 |
|---|---:|---:|---:|---:|
| P0 | 85 | 98 | 17 | 200 |
| P1 | 0 | 200 | 0 | 200 |
| P2 | 1 | 197 | 2 | 200 |

## 6. Historical P1 Reuse Verification

A 组 400/400 条原始输入指纹精确一致，原始状态均为 optimal。最大 MIP gap 为 5.746037e−12，目标值重建误差为 0。保留原清单与原调度器两次解析路径。见[复用核验报告](Phase_29_5_reuse_verification_report.md)。

## 7. Smoke P0/P2 Reuse Verification

B 组 32/32 条通过，四个模型策略组合各 8 条。逐键比对原授权、封存预检、原日志、源码、实际时长、调度输入和独立算术。无重试迹象，原最大 gap 为 0。重复的 Smoke P1 仅作反向关联核查。

## 8. Final Reuse Decision

当前锁定候选 A=400、B=32。按组全取或全弃，未使用运营指标方向选择。资格失败触发相应整组重算提案，来源或资产完整性失败阻断全批。正式复用需后续单独授权。

## 9. Formal Execution Matrix

200 个三元清单键绑定 1,600 个唯一病例和 1,600 名互不重复患者。投影 4,800 行。Reference 与 Independent 各含 Ordinary 和 Overloaded 50 份。每个原始分层 300 条，每个模型 400 条，每种策略 600 条，24 格各 50 条。按原始 CSV 次序锁定并逐键比对。计划文件维持 executed=false。

## 10. Required New Execution Counts

| 模型 | 计划复用 | 待新计算 Fixed | 待新计算 Case-specific |
|---|---:|---:|---:|
| P0 | 16 | 192 | 192 |
| P1 | 400 | 0 | 0 |
| P2 | 16 | 192 | 192 |

768 是计划记录数。实际求解器调用、成功、失败、回放、复用及缓存须分项登记。沿用 plan_reuse=false。本次所有真实研究执行计数为 0。

## 11. Execution Interface Review

29.4 联合模块只授权 Smoke。29.5.A 入口只允许合成检查或只读预检。原模块没有覆盖 1,200 条完整面板的正式执行权限、整组导入和全量统计发布接口。按第 10 节仅提出独立编排层方案。后续需验证最终版本和真实审批、逐键导入批准的两组来源、调用既有科学实现、先独立验证完整面板再启动统计。失败须保留记录并立即停止，不得自动重试或发布部分统计。

正式统计预案以清单为单位，在四个固定分层内按字符串清单号排序，用 PCG64、seed 42、10,000 次共享配对抽样。四层同次等权合并。6 个模型差、3 个 Fixed 减 Case-specific、3 个策略差之差，覆盖 4 个指标和 5 个范围。交互直接抽样。拟独立复核 9,600 个逐清单差值、120 个汇总、240 个点估计及标准误、480 个端点、2,000,000 个索引、2,400,000 个估计，统计容差 1e−8 分钟。优先报告总体总加班的 M21_FIXED、M21_SPECIFIC、DELTA_P2 和 I21，保留其余 236 项。逐项 95% 线性百分位区间仅供探索。未进行正式计算。

## 12. Regression and Negative Tests

| 阶段 | 实际通过 | 退出码 |
| --- | --- | --- |
| 24 | 8 | 0 |
| 25 | 7 | 0 |
| 26 | 13 | 0 |
| 29.1 | 58 | 0 |
| 29.2 | 162 | 0 |
| 29.3 | 124 | 0 |
| 29.4 | 52 | 0 |

原 424/424 项通过，7 个 CLI 累计 43.392 秒。仅人工数据累计 6 次拟合、76 次求解、76 次回放。新增 PREP 专项 35/35，含 30 项拒绝测试，前一版 33 项未重复累计。另有 7 项版本检查和 6 项历史绑定检查，全部通过。最终合计 472 项。详见 `synthetic_execution_01`、`readiness_tests_02` 和 `version_review_01`。

## 13. Formal Read-only Preflight

| 编号 | 退出码 | 结果 |
|---|---:|---|
| 01 | 1 | 工作区授权缺少显式禁止拟合字段。新建记录补齐全部九个 false。 |
| 02 | 1 | 8 个选择序号为整数与 CSV 文本类型差异。遵循原文本序列化核验并拒绝补零变体。 |
| 03 | 0 | 24de947 的只读预检通过，后续已被新版本取代。 |
| 04 | 1 | 旧 Smoke 校验按现行 HEAD 构造历史期望值。仅 current_head 不同。 |
| 05 | 0 | 历史源以原回执和原发布指纹固定，当前环境以新回执二次核验。计划及 13 份审计载荷与 03 逐字节一致。 |

没有修改旧授权、原联合模块或调度及统计核心。所有失败记录保留。受控适配器对归档和现行版本分别执行严格核验，原 `certify_smoke` 函数体未变。该适配器及两份差异文件见 `version_review_01`。

最终预检实测 18.690 秒，含输入与版本检查 8.375 秒、历史来源及复用检查 2.528 秒、Smoke 核查 0.556 秒。余时包括启动、写入和终检。Python 3.10.0，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3，LightGBM 4.6.0，HiGHS 1.8.0，Windows build 26300，24 个逻辑处理器，Git 2.53.0.windows.2。原始子进程输出及警告随日志保留。峰值内存 NOT_MEASURED。正式实验各工序没有计时。

以下为实际执行过的只读命令。输出目录已经封存，拒绝覆盖。

```text
python -B Unified_Dataset/outputs/scheduling/phase29_execution/version_review_01/reviewed_archive_readiness.py --preflight-only --receipt-sha256 67607e875d411bb63b455c70a9a1c76abd4bfc058880cefa39603a40a156ef79 --adapter-sha256 377beb3baf1c1642fda6f3dca205185de8f58eed7a47030db6e827f3bb60d3c2 --output Unified_Dataset/outputs/scheduling/phase29_execution/formal_preflight_05 --reuse-output Unified_Dataset/outputs/scheduling/phase29_execution/reuse_audit_05
```

## 14. Protected Asset Verification

原 1,342 项与原外层 266 项指纹重叠 61 项，加上原 Manifest 本身，去重后为 1,548 项。逐一比较路径、长度及 SHA-256，1,548/1,548 字节不变，未授权变化 0。原登记的 11 项预测资产及其索引内容保持一致。原 9 项本地交付首次提交只改变跟踪状态。新提交还包括两份本阶段文件，已独立复核。配置授权限原路径、提交及散列。

## 15. GitHub Submission Review

`readiness_01/github_submission_inventory.csv` 为原 9 项审查，其中 7 项列为候选，两份含短引语的报告先列为待确认。提交状态改变后，已复核该 9 项和新增结项报告、只读脚本共 11 个 Git blob。内容、工作区和索引与原指纹一致，未发现逐例或清单明细。Peter 确认既有提交。见 `version_review_01/github_submission_inventory.csv`。无需重复暂存。两份本阶段新报告仅保留于本地，版本适配器、审批材料、明细和日志保存在忽略目录。协作者须在获准的受控环境另行加载冻结文件、授权及原始回执。

## 16. Approval Package

唯一当前审批草案位于 `formal_approval_02`，状态 PENDING_APPROVAL，approved=false。前版 `formal_approval_01` 已标记 SUPERSEDED。以下均为 SHA-256。

| 锁定对象 | 指纹 |
| --- | --- |
| 当前版本回执 | `67607e875d411bb63b455c70a9a1c76abd4bfc058880cefa39603a40a156ef79` |
| 冻结实验矩阵 | `aa2921727ac46310802ddba1129053e3e7b49ff6804552e41dab7fc48317d2e9` |
| 逐键计划 | `05750c5a2d83395e27b04aaa87457227b665750c5b85b34a7c0999e7a896a6a2` |
| 复用决策 | `16909fdf5aaacbae9a0614ae12224a941e74827f703341e157fc14ea6710f918` |
| 当前只读预检 Manifest | `1c66f7172bc4ee7b147e775df1fe2995bb36878f5cd46fa5f3d90340aa3ae182` |
| 输入锁，153 项绑定 | `c6b66fbc1f3cb113765fc3ead40a172971b5bb2b1b485404410d0afacae7b378` |
| 23 份准备源码映射 | `46a6ab4439131f1182824fdbc6c1d302270d9bb70fe3ac8f4d7cc55a8ffb006b` |
| 只读适配器 | `377beb3baf1c1642fda6f3dca205185de8f58eed7a47030db6e827f3bb60d3c2` |
| 待批草案 | `c1b33eaa1dac12445d4c911f26ec90bd60ff0220b298a41a7b18bc00b900f876` |
| 审批包 Manifest | `db796c624dd8452d2f958d45c064f4e1823d6cf095b50296c9404f767b839367` |

以下只表示未来接口提案。该执行器尚不存在，正式审批文件未签发。后续新增源码后必须重新测试和锁定，替换示例中的锁定版本并取得对应执行批准。此命令现在不可运行。

```text
python -B Unified_Dataset/scripts/29_run_formal_validation.py --mode FORMAL_VALIDATION --input-lock Unified_Dataset/outputs/scheduling/phase29_execution/formal_approval_02/formal_input_lock.json --input-lock-sha256 c6b66fbc1f3cb113765fc3ead40a172971b5bb2b1b485404410d0afacae7b378 --approval-record Unified_Dataset/outputs/scheduling/phase29_execution/formal_approval_02/formal_execution_approval.json --approval-sha256 <APPROVED_RECORD_SHA256> --schedule-output Unified_Dataset/outputs/scheduling/phase29_execution/formal_run_01 --statistics-output Unified_Dataset/outputs/scheduling/phase29_execution/formal_statistics_01 --independent-output Unified_Dataset/outputs/scheduling/phase29_execution/independent_validation_01
```

## 17. Remaining Issues

- 版本绑定限 5ba26f2 和所列只读文件。任何输入、版本、审批范围、复用范围、协议或执行代码变动均须停止并重新核验。
- 已核验的 23 份源码包含准备适配器。正式编排器的 SHA-256 仍为空，不能将准备源码指纹用作正式执行器指纹。
- 历史 R29 编号可追溯性限制仍保留。未发现阻断只读准备的资产或复用问题。
- `readiness_audit_01/acceptance_checklist.csv` 逐项记录预期、实测、证据路径和指纹。02、03 等待批准。20–56 和 59 不提前判定。历史审核不得替代未来对正式输出的独立验证。

## 18. Peter Approval Required

请 Peter 审查分组决定、版本回执、逐键计划和独立编排提案。后续执行必须以最终绑定版本的独立明确授权为依据。准备阶段在此停止。未将候选导入正式目录，没有真实预测拟合、Validation 求解、回放、正式 Bootstrap、Test 访问或新 Git 操作。未选择模型或冻结最终协议。未启动 29.6 或后续阶段。

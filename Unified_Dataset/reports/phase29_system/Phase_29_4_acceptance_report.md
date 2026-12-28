# Phase 29.4 · 系统最终验收与准入建议

**SMOKE_SYSTEM_VALIDATION_ONLY**

本地系统验收记录。每层仅两份清单，结果不得用于模型排名、论文推断或正式实验。

## 1. Executive Summary

**PASS_READY_FOR_REVIEW**。Phase 29.4 系统验收 50/50，0 失败、0 条件、0 未执行。只完成 8 份 Validation 清单 Smoke，未执行 200 份清单正式实验。

## 2. Phase Closure and Authorisation

[29.3 结项](Phase_29_3_closure_record.md) 已按 Peter 批准登记 CLOSED_ACCEPTED。本阶段权限限定为提交原 8 份文件、开发本地模块、预检和受控 Smoke。29.4 尚未结项。

## 3. Repository and Source Audit

核查 35 项直接来源及原 384 项交付载荷、含索引 385 项指纹、895 项历史资产、40 项条件和 372 项原有测试证据。主分支 main，历史基准和 P29.2-CONFIG-001 记录不变。两份无关特征 CSV 排除。下文运行目录均相对 `Unified_Dataset/outputs/scheduling/phase29_system/`。

## 4. R29 Requirement Traceability

[设计审计](Phase_29_4_system_design_audit.md) 按实质要求复核 P1 逐例容差、匹配重建、完整归档条件、交互优先项和独立文件契约。原始设计未找到 R29-01 至 R29-05 的逐号文字。对应顺序来自本次授权附件，原编号未补造。未见研究设计缺口。

## 5. GitHub Submission Review

两份脚本、六份报告均为已批准原件，原始字节等于暂存及远程 blob。模式 100644，未提交本地回执、运行结果或本阶段新增文件。逐文件内容审查见 github_sync_01/github_submission_inventory.csv。

## 6. Actual Commit and Remote Verification

创建一次提交 [24de94761451b121697d823b500bb8d83e98d84a](https://github.com/h-chizari/CancellationPaper/commit/24de94761451b121697d823b500bb8d83e98d84a)，父节点 `a1118d0e0b9f060129b127469436b85fedc647e4`。提交信息为 “Complete Phase 29 statistical evaluation and independent validation”。普通 Push 一次。于 2026-12-28T10:38:26.613239+08:00 直接核实 GitHub main 为 `24de94761451b121697d823b500bb8d83e98d84a`。537 个原有 blob 保持原样，新增 8 个，共 545 个，ahead/behind 为 0/0。部分只读 Git 查询曾遇连接重置及连接失败，已采用 GitHub 实际查询和原始 blob 核验，推送未重试。

## 7. Version Continuity

PASS_VERIFIED_DESCENDANT。原回执 `9a5ce265eb7f89bb162bc6380b18c6358c428d3cccf86d20876e4cffcb281319`，新回执 `cfd41ee95d3a9d109160ce20d696ca51971252d8c6618abf580f2a24cc0d6cc8`。独立验证提交范围、父边、工作树、索引和 11 份登记资产。新增源码及报告按本地开发范围单独登记，不授予后续提交权限。

## 8. Post-commit Preflight

Peter 针对兼容性问题批准本地适配。调度和统计只读预检都通过，退出码 0。调用历史来源及统计配置检查，核对 26,145 行、8,715 例、5,711 人，200 份清单、1,600 例和 1,600 人、4,800 条投影、1,200 计划行、600 对、400 条候选和 240 项计划估计。推送前未启动 Smoke。

## 9. System Validator Development

[联合开发与测试](Phase_29_4_development_report.md) 说明新模块的模式、跨版本接口、人工夹具、真实审批、一次性执行及分步封存。保留原正式面板完整性约束。

## 10. Code Change Inventory

本地新增 `29_validate_model_scheduling_system.py`，SHA-256 为 `8340a350ecc0bedab56bcdefe0d2ea09dd8c7f6dee56e5f062b15c737eae17c8`。既有模块修改 0。版本快照、源码差异和 AST 记录在 final_audit_01。

## 11. Smoke Execution Gate

先完成回归和系统测试，再封存输入。独立记录绑定 Peter 附件第 0 节、代码及回执、来源 manifest、选择和矩阵、固定配置与允许目录。审批指纹 `b030ebb036e8827f58b8c963e38b84c8ea8f25092583e2ec39dad234f4efe65e`，验证命令退出码 0。详见 [Smoke 协议](Phase_29_4_smoke_test_protocol.md)。

## 12. Synthetic System Tests

synthetic_system_01 已完成 48 次人工 MILP 和 Replay 后因新模块保存报告时键名不匹配而失败。保留现场并仅修正误差键映射。synthetic_system_02 新目录复验 52/52。每轮以 16 条人工归档映射和 32 条新人工计划构成完整面板。

## 13. Negative Tests

44/44 项按预期拒绝，包含于 52 项。覆盖来源、工作区、授权、超范围、病例与患者、分区、排程和回放、历史、统计配置与产物、覆盖与部分发布。

## 14. Regression Tests

原测试重跑 372/372，分组为 8、7、13、58、162、124。最终联合和回归合计 424/424，不重复加计负向子集。

## 15. Smoke Case-list Selection

四层按原清单号字符串升序各取第 1、2 份，清单号可跨队列重用。64 例和 64 名患者均来自 Validation。详细复合键仅存本地受控选择表。

## 16. Smoke Experiment Matrix

固定 8 × 3 × 2 为 48 条，清单内 6 单元，每模型 16 条，每策略 24 条，每层 12 条。清单与矩阵哈希在锁定后至执行结束一致。

## 17. Prediction and Buffer Integrity

逐键核验 192 条投影、24 对同模型预算和总工作量。沿用原 P1 输入适配。模型负荷诊断分别为 20 次同层、3 次下移、1 次上移。未更换主要分层或施加跨模型等预算。

## 18. Historical Reuse Verification

[历史核验](Phase_29_4_historical_reuse_verification.md) 记录 400/400 技术资格通过，16 条获准用于 Smoke，384 条仅审计。未借用 Phase 25 代替 Phase 24 原件。

## 19. Real Smoke Scheduling Execution

[真实 Smoke 运行](Phase_29_4_smoke_execution_report.md) 记录首次真实命令通过，32 次 MILP 均 optimal，无失败、重试或计划缓存。16 条归档标记 not_run。合计 48 条实验、384 条病例、144 条房间、48 条诊断。

## 20. Independent MILP Validation

完整分配与时序、周转、计划指标和目标逐条复算。最大计划约束算术误差 0 分钟，最大目标重建误差 0。最大新 MIP Gap 0，最大对偶界差 1.13686837722e-10。32 条 SciPy 选项转交提示保留在诊断文件。

## 21. Replay Execution and Verification

32 次新回放，无额外验证性回放。对全部 48 条记录独立重建模拟开台与延迟，未提前开台。回放指标最大绝对误差 5.68434188608e-14 分钟。

## 22. Smoke Statistical Evaluation

按六格复合键配对，384 条清单差值，120 条描述性汇总，240 项估计和 480 个区间端点。PCG64、seed 42、每层 10,000 次、80,000 个索引元素。四层等权，逐项 95% 百分位区间。

## 23. Independent Statistical Verification

[独立验证](Phase_29_4_independent_validation_report.md) 覆盖六格重建、线性插值、区间分类、标准误、恒等式和四项优先结果。绝对容差 1e−8 分钟。

| 独立核验 | 比较数量 | 最大绝对差（分钟） | 超限 |
| --- | --- | --- | --- |
| 逐清单差值 | 384 | 0 | 0 |
| 点估计 | 240 | 1.70530256582e-13 | 0 |
| Bootstrap 估计 | 2400000 | 1.70530256582e-13 | 0 |
| Bootstrap 标准误 | 240 | 7.07700564817e-12 | 0 |
| 置信区间端点 | 480 | 2.84217094304e-14 | 0 |
| 交互与传递恒等式 | 1200312 | 5.68434188608e-14 | 0 |

## 24. Runtime and Execution Counters

实际 Smoke 命令用时 18.234 秒，含门禁与复验。求解累计 1.100 秒。17 项已计时命令合计 136.351 秒，不含交互、额外远程查询和报告编制。两次联合人工运行连同回归累计 124 次人工 MILP、124 次人工 Replay，6 次人工拟合。真实运行仅 1 组 Smoke Bootstrap，2,400,000 项估计及独立核验。真实拟合、正式调度、正式复用、正式统计和 Bootstrap、Test 预测、评价及调度均为 0。

## 25. Historical Asset Protection

按路径去重，1,281 项初始保护资产和 61 项补充封存证据合计 1,342/1,342。未授权变化 0。核验含 895 项既有保护资产、385 项统计输出、提交、回执、双预检及 11 份登记预测资产。两份无关本地 CSV 单独核验，未加入提交。

## 26. Full 50-item Acceptance Checklist

| 编号 | 条件 | 核验结果 | 状态 |
| --- | --- | --- | --- |
| AC29.4-01 | Phase 29.3 正式结项记录完整 | Peter 附件第 0 节，CLOSED_ACCEPTED | PASS |
| AC29.4-02 | Phase 29.3 原始交付指纹完整 | 384 载荷及索引 385/385，895/895 资产，40/40 条件 | PASS |
| AC29.4-03 | 8份提交文件内容审查通过 | 两模块与六份报告字节、模式、内容和授权逐一审核 | PASS |
| AC29.4-04 | 精确 Git 暂存及 Commit 范围正确 | 8 项 A，100644，无额外差异，原始字节一致 | PASS |
| AC29.4-05 | 新真实版本继承核验通过 | PASS_VERIFIED_DESCENDANT，保留原父回执 | PASS |
| AC29.4-06 | 提交后调度及统计只读预检通过 | 两个原框架经批准的只读适配核验，退出码均为 0 | PASS |
| AC29.4-07 | GitHub 远程同步及文件核验通过 | 普通推送 1 次，远端 545 个 blob，原有 537 不变，差距 0/0 | PASS |
| AC29.4-08 | D29 已批准研究决策保持不变 | D29-01 至 D29-12 保持，未执行共同预算实验 | PASS |
| AC29.4-09 | R29 原始要求及实质性落实情况已核验 | 5 项实质要求有据，原件缺逐号文字，编号追溯受限 | PASS |
| AC29.4-10 | 联合系统验收模块完成 | 仅增加本地联合模块，原六模块与辅助模块未改 | PASS |
| AC29.4-11 | 受控 Smoke 执行接口正确 | 单次受控 CLI、三阶段落盘核验，固定范围 | PASS |
| AC29.4-12 | Smoke 独立审批及指纹绑定正确 | 原文、代码、父回执、输入、矩阵及前置证据在运行前锁定 | PASS |
| AC29.4-13 | 正式 Validation 及 Test 权限保持关闭 | 仅 Smoke 授权，正式调度、统计和 Test 均关闭 | PASS |
| AC29.4-14 | 全部强制合成系统测试通过 | 最终 52/52，首轮输出键错误保留 | PASS |
| AC29.4-15 | 全部强制系统负向测试通过 | 44/44 拒绝路径，包含于 52 项 | PASS |
| AC29.4-16 | 相关既有模块回归测试通过 | 6 组实际重跑 372/372 | PASS |
| AC29.4-17 | 8份 Smoke 清单选择规则正确 | D29-10 原始字符串排序前两份，锁定后无替换 | PASS |
| AC29.4-18 | 四个分层各2份清单 | 原四个队列与场景组合，每层两份 | PASS |
| AC29.4-19 | 64个唯一病例及患者完整 | 64 例，64 人，均为 Validation，患者及实际时长逐键核对 | PASS |
| AC29.4-20 | 192条预测投影完整 | 每例 3 模型，共 192，分位数及来源一致 | PASS |
| AC29.4-21 | 48条实验矩阵完整 | 从 1200 精确筛选 48，每模型 16，每策略 24 | PASS |
| AC29.4-22 | 24个同模型预算配对正确 | 24 对 P50、P90、总缓冲、总计划时长和工作量匹配 | PASS |
| AC29.4-23 | 400条历史候选完整技术核验 | 400/400 原始输入精确复现，最优凭证、明细及 Phase 25 旁证一致 | PASS |
| AC29.4-24 | 16条 Smoke 历史复用资格及范围正确 | 16 键限定，ELIGIBLE_FOR_SMOKE_REUSE | PASS |
| AC29.4-25 | 非 Smoke 历史候选未被正式执行 | 384 条仅算术审计，未正式复用，未调用求解或 Replay | PASS |
| AC29.4-26 | 全部 Smoke 调度记录合法完成 | 48/48，32 新记录，16 历史 | PASS |
| AC29.4-27 | Solver provenance 及状态正确 | 32 optimal，16 not_run，最大新 gap 0，0 失败 | PASS |
| AC29.4-28 | MILP 约束独立验证通过 | 48 条均满足分配、顺序、周转及资源约束 | PASS |
| AC29.4-29 | 目标函数独立重建通过 | 独立目标最大绝对误差 0 | PASS |
| AC29.4-30 | 同模型总计划时间及预算一致 | 逐对核验 24 对，跨模型未强制预算相等 | PASS |
| AC29.4-31 | Replay 规则独立验证通过 | 32 新回放，全部 48 条按原序列独立递推 | PASS |
| AC29.4-32 | No-early-start 及周转约束正确 | 首例规则、未提前、周转及房间实际时序完整 | PASS |
| AC29.4-33 | 四项运营指标独立重建正确 | 四指标均重建，最大回放误差 5.684342e-14 分钟 | PASS |
| AC29.4-34 | 384条病例级输出完整 | 384 条明细，键唯一 | PASS |
| AC29.4-35 | 144条房间级输出完整 | 144 条明细，键唯一 | PASS |
| AC29.4-36 | 调度来源及执行计数完整 | 32 次新求解与新回放，16 归档，0 缓存，0 验证性回放 | PASS |
| AC29.4-37 | 六单元完整配对面板正确 | 8 份清单各 6 单元，复合键完整 | PASS |
| AC29.4-38 | 384条清单级对比正确 | 384 项，最大绝对误差 0 | PASS |
| AC29.4-39 | 240项统计估计完整 | 12 × 4 × 5，完整 240 项 | PASS |
| AC29.4-40 | 480个 CI 端点完整 | 480 个端点，线性插值，超限 0 | PASS |
| AC29.4-41 | 2,400,000项 Bootstrap 独立复算通过 | 独立 2,400,000 项，四层共享索引 80,000 个元素 | PASS |
| AC29.4-42 | 独立数值误差满足既定容差 | 全部绝对误差 ≤1e−8 分钟，含标准误 | PASS |
| AC29.4-43 | 交互恒等式及四项优先结果正确 | 1,200,312 次恒等比较，四项优先结果逐键核对 | PASS |
| AC29.4-44 | Smoke 统计结果与正式结果严格隔离 | 独立输出、带用途标记和指纹，无正式样本发布 | PASS |
| AC29.4-45 | 历史资产及已登记预测资产完整 | 1,342/1,342，含 11 份登记资产，未授权变化 0 | PASS |
| AC29.4-46 | Git 版本及本地开发范围可追溯 | 保留原授权、父子回执，9 项本地交付另行登记 | PASS |
| AC29.4-47 | 全部输出 Manifest 及指纹完整 | 阶段目录清单、哈希及上游输入绑定复核，最终封装见同目录 manifest | PASS |
| AC29.4-48 | 失败记录及执行计数完整 | 首轮合成失败、真实零重试、各 CLI 退出码与警告保留 | PASS |
| AC29.4-49 | 无越权真实研究执行 | 无新增真实拟合、正式执行、选型、冻结或 Test 使用 | PASS |
| AC29.4-50 | Phase 29.5 准入条件及剩余事项明确 | 技术条件具备，正式授权未授予，Smoke 是否纳入须另定 | PASS |

## 27. Deliverables and SHA-256

全部路径、字节数及 SHA-256 见 final_audit_01/deliverables.csv。顶层 manifest.json 包含交付索引的哈希，避免递归自引用。主要封存件如下。

| 文件或目录下的 manifest | SHA-256 |
| --- | --- |
| Unified_Dataset/scripts/29_validate_model_scheduling_system.py | 8340a350ecc0bedab56bcdefe0d2ea09dd8c7f6dee56e5f062b15c737eae17c8 |
| Unified_Dataset/outputs/scheduling/phase29_system/github_sync_01/manifest.json | a9220e79f6f70ea938c49439896c237fb86ab8b2d2dabe8486f7ce6bc5b8be17 |
| Unified_Dataset/outputs/scheduling/phase29_system/regression_01/manifest.json | 01524bc44cc32500e89837a4816db8bca1f2db078c8c792d884d8afdeb8e5fee |
| Unified_Dataset/outputs/scheduling/phase29_system/synthetic_system_02/manifest.json | 223967c5612ee4e56269b320ce5e1a0f56c2ea043a42d9a9af3df30706ab5892 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/manifest.json | 338d30cee5b8313f0c935ef23acba2354356b3a340d89464d676bb5d78724ef6 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_execution_01/manifest.json | 115ad94a6c40fe751c47829f7e2d9db9c882778f6ed7dfdce93b811eb4c98151 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_statistics_01/manifest.json | d62dfa705762049c34b5d50997885820068c6b261216c2c36979fe9b61d73e9b |
| Unified_Dataset/outputs/scheduling/phase29_system/independent_validation_01/manifest.json | cf862333c536f8f1b1153ea48fc89e1d9d3e66beebf92f77190b37241ee74efa |

## 28. Remaining Issues

无未满足的强制条件。R29 逐号追溯仍受原件限制。每层两份清单，Bootstrap 仅验证流程，不能解释模型优劣、运营效益或显著性。报告加入本地后工作区已变化，后续执行应核验最新登记的九个本地文件与原回执，严禁重复消费 Smoke 审批。

## 29. Phase 29.5 Readiness Assessment

**ELIGIBLE_PENDING_FORMAL_EXECUTION_APPROVAL**。预期 200 份、三模型、两策略，1,200 条记录、9,600 条病例和 3,600 条房间明细、600 对。若批准全批历史复用，400 条 P1 候选、预计 800 条新记录。正式统计须使用完整 200 份重新计算 9,600 条清单对比、240 项估计和 480 个端点。未授权执行。

## 30. Final Recommendation

请 Peter 审查 29.4 并独立决定是否结项。不得自动纳入 48 条 Smoke 调度。若拟复用，须逐一确认预测、原始清单、配置、代码与算法完全相同，核对独立验证、Manifest 和来源标记，并取得 Peter 明确批准。Smoke 统计不得沿用。正式和 Test 权限均为 false，未选模型、未冻结协议、未启动 29.5。

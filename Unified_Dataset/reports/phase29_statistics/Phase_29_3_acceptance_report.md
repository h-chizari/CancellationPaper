# Phase 29.3 · Statistical Evaluation 执行与验收报告

## 1. Executive Summary

**PASS_READY_FOR_REVIEW**。本轮验收对象是统计框架、人工测试和真实输入只读准备度。40/40 项满足，最终新增 124/124 项和既有 248/248 项通过。两类人工实验均在独立进程中重新读取与核验。正式排程、正式统计估计、正式区间端点均为 0。本轮没有真实运营效果可作论文结论。

## 2. Phase Closure and Authorisation

Peter 在本次附件第 0 节批准 29.2、29.2.R、29.2.G 为 CLOSED_ACCEPTED。独立登记见 [结项记录](Phase_29_2_closure_record.md)。历史 40/40、162/162、16/16 和 12/12 已复核。29.3 仅限开发、合成验证、既有回归及只读核验，等待 Peter 审查。

## 3. Current Repository State

分支 main，HEAD `a1118d0e0b9f060129b127469436b85fedc647e4`，父提交 `7f7e382f23be76a0ad7a3f521ba826013976cb3d`。本次只读取已验收的远程证明，前次 GitHub 537 个文件核验属于当时记录。无新的远程同步。本地暂存及已跟踪修改均为 0。本轮预期新增两份代码和六份报告，原两份未跟踪文件未改动。未暂存、提交或推送。

## 4. Existing Source and Code Audit

[设计审查](Phase_29_3_statistical_design_audit.md) 给出 D29-01 至 12、来源边界及各模块复用途径。47 项来源清单含 29 份源码和 18 份报告。另核验 29.0 readiness manifest、29.1 正式归档、29.2.G 实际执行清单、真实回执和提交后八份诊断。保留原授权、原始失败证据和研究归档。

## 5. Statistical Input Contract

按 cohort、reference_scenario 和字符串 list_id 定位清单，模型、策略、λ、配置共同确定实验。每清单六格，缺项、重复、混合分区、未核验的历史来源、预算或状态异常均停止。明细核验继承 29.2 输出契约。模型负荷迁移和跨模型预算差只用于诊断。详见 [输出契约](Phase_29_3_statistical_output_contract.md)。

## 6. Contrast Definitions

| 对比 | 类型 | 方向 | 总体加班优先展示 |
| --- | --- | --- | --- |
| M10_FIXED | model | P1 - P0 under fixed | False |
| M10_SPECIFIC | model | P1 - P0 under case_specific | False |
| M20_FIXED | model | P2 - P0 under fixed | False |
| M20_SPECIFIC | model | P2 - P0 under case_specific | False |
| M21_FIXED | model | P2 - P1 under fixed | True |
| M21_SPECIFIC | model | P2 - P1 under case_specific | True |
| DELTA_P0 | policy | P0 fixed - case_specific | False |
| DELTA_P1 | policy | P1 fixed - case_specific | False |
| DELTA_P2 | policy | P2 fixed - case_specific | True |
| I10 | interaction | DELTA_P1 - DELTA_P0 | False |
| I20 | interaction | DELTA_P2 - DELTA_P0 | False |
| I21 | interaction | DELTA_P2 - DELTA_P1 | True |

同策略模型差为前者减后者，负值意味着前者成本较低。策略差为 Fixed 减 Case-specific，正值对应 Case-specific 成本较低。交互衡量策略差变化。跨模型差同时包含预测、预算与排程变化。正交互不能用于断言 P2 绝对表现最佳或年龄和性别具有独立因果作用。

## 7. Outcome Metrics

| 字段 | 定义 | 层级 | 单位 |
| --- | --- | --- | --- |
| total_actual_overtime | sum(max(actual_finish-480,0)) | primary | minutes |
| total_start_delay | sum(actual_start-planned_start) | secondary | minutes |
| mean_actual_start | mean(actual_start) | secondary | minutes |
| actual_makespan | max(actual_finish) | secondary | minutes |

主要终点为模拟实现的总加班。延迟依赖计划开台。开始时间为相对日程起点的分钟数。真实研究中的 Actual 将使用实现时长回放，不能代表医院实际部署后的开台观测。本轮所有排程数据均为人工夹具。

## 8. Stratification and Pooled Estimand

固定 P1 原始四层。每层按清单等权。总体定义为四个层均值的等权平均，反映预定平衡总体，不估算医院自然发生比例。2/3/4/5 清单夹具的指定对比等权值为 −3，与直接按 14 组平均不同。未因负荷迁移重分层。

## 9. Bootstrap Implementation

PCG64，seed 42，原四层顺序，层内按原字符串排序。每层生成 10,000 × n 个清单索引元素，同层六格、所有指标和对比共享。总体按同一 iteration 的四层均值生成分布。逐项 95% 双侧 percentile，linear 插值，标准误采用 ddof=1。区间触零为 INCLUDES_ZERO。未进行多重校正，区间包含零不能证明等效，排除零也不足以确证效应。

## 10. Statistical Framework Development

[开发记录](Phase_29_3_development_report.md) 含实际命令、输入保护和失败复验。新增 29_evaluate_model_scheduling.py 使用 22 号均值函数及 24 号配置，分块 256，保留 29.0 原统计文件接口。SYNTHETIC 与 PREFLIGHT 两个入口分离，禁止绕过门禁执行正式统计。

## 11. Independent Statistical Validator

29_validate_model_scheduling_statistics.py 独立按复合键构造六格，以重复次数乘原始值，再计算对比、总体和排序插值端点。入口 --verify 重新打开输入和输出，不调用生产统计计算函数。保护源文件、输出清单、方向、SE、端点、四项优先行和全部抽样分布。见 [独立复算报告](Phase_29_3_independent_validation_report.md)。

## 12. Synthetic Unit Tests

| 组 | 检查 | 含负向 | 失败 |
| --- | --- | --- | --- |
| A | 48 | 45 | 0 |
| B | 8 | 0 | 0 |
| C | 6 | 0 | 0 |
| D | 24 | 6 | 0 |
| E | 6 | 0 | 0 |
| F | 17 | 11 | 0 |
| G | 15 | 13 | 0 |

最终 synthetic_unit_04 共 124 项。H 组与小型端到端另行执行，不并入 124。原始证据和每条用时见 unit_test_results.csv。

## 13. Negative Tests

75 项预期拒绝全部符合预期，属于 124 项的子集。涵盖不完整面板、非法数值、错误来源、无效执行范围、审批及摘要异常、覆写、伪造优先行、区间、点估计和诊断。失败尝试和修复如下。

1. 回归 29.1 首次在隔离目录执行。58 条断言通过，随后封装过程缺少 Phase 26 正式 manifest，进程退出 1。保留 regression_01 的部分结果和日志。第二次仅补齐两个原始父 manifest，五份源码逐字节一致，无病例数据副本，regression_02 退出 0。临时镜像路径只描述当时执行位置，重建所需输入详见 29_1_context.json。
2. synthetic_unit_02 的 G-01 在新增误差定位时缺少清单维度名称，无法解包三个坐标。该轮 123/124。验证器加入清单位置、对比及指标轴，03 与 04 两次均为 124/124。
3. preflight_01 的八份诊断已一致。新模块将 29.2 的资格状态字符串误作计数字典，报 TypeError 并中止。修复后从独立的 historical_reuse_eligibility.json 读取计数并交叉核对原状态。04 版统计测试与两组面板全部重跑，preflight_02 退出 0。保留两次预检。

## 14. Full-size Synthetic Panel Results

synthetic_full_panel_04 为纯人工摘要。四层各 50，共 200 组、1,200 条摘要、600 策略对、120 条原始统计汇总、9,600 条清单差值。240 个估计含 120 个模型差、60 个策略差、60 个交互，480 个端点、4 条优先原行。保留其余 236 项。每层 10,000 组抽样合计 2,000,000 个索引元素，形成 2,400,000 个共享设计的统计估计。无全规模人工求解或虚构正式明细。

## 15. Synthetic End-to-end Integration

stats_regression_01/integration → synthetic_integration_04。四个人工清单各覆盖三模型两策略，经缓冲、24 次人工 MILP、24 次人工 Replay 形成 24 条排程、192 条病例、72 条房间和 24 条求解证据，重建四项运营指标误差最大 5.684342×10⁻¹⁴ 分钟。统计层独立核验 192 个清单差、240 个点、480 个端点和 2,400,000 个抽样值。每层一组导致区间退化，仅用于技术验收。24 次上游执行已计入回归。

## 16. Independent Numerical Verification

| 比较项 | 全规模核验数 | 全规模最大误差 | 集成核验数 | 集成最大误差 | 总超限 |
| --- | --- | --- | --- | --- | --- |
| lists | 9600 | 0 | 192 | 0 | 0 |
| points | 240 | 5.46229728e-14 | 240 | 1.13686838e-13 | 0 |
| bootstrap | 2400000 | 2.1360691e-13 | 2400000 | 0 | 0 |
| standard_errors | 240 | 9.99200722e-14 | 240 | 4.64718186e-11 | 0 |
| endpoints | 480 | 1.24344979e-13 | 480 | 0 | 0 |

绝对容差 1×10⁻⁸ 分钟。两板各自独立复核，另核对反向区间。不重复累计发布前和发布后对同一估计的验证。各项最大误差位置和平均值见独立复算报告。

## 17. Mathematical Identity Verification

每清单、每层、总体以及每次共享抽样均验证六式。全规模 1,204,920 项关系，最大残差 3.55271368e-15 分钟。小型集成 1,200,216 项关系，最大残差 2.84217094e-14 分钟。交互区间由交互分布直接生成。另有错用端点相减的反例。

## 18. Regression Test Results

| 回归 | 目录 | 断言通过 | 断言失败 | 进程退出码 | 秒 | 人工拟合 | 合成求解/回放 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | regression_01 | 8 | 0 | 0 | 3.083 | 0 | 0/0 |
| 25 | regression_01 | 7 | 0 | 0 | 1.716 | 0 | 0/0 |
| 26 | regression_01 | 13 | 0 | 0 | 3.269 | 2 | 0/0 |
| 29_1 | regression_01 | 58 | 0 | 1 | 3.025 | 4 | 0/0 |
| 29_2 | regression_01 | 162 | 0 | 0 | 24.053 | 0 | 28/28 |
| 29_1 | regression_02 | 58 | 0 | 0 | 3.014 | 4 | 0/0 |

按成功版本去重为 248 项，最终断言失败 0。连同 124 个新增测试共 372 项。额外的失败封装进程、历史目录和上下游重复核验不计入通过数量。准确命令和退出码见 regression_test_results.csv。

## 19. Formal Read-only Preflight

preflight_02，退出码 0，**READY_PENDING_FORMAL_SCHEDULING_OUTPUT**。历史独立预测核验及两个来源层通过。26,145 条预测，8,715 例、5,711 名验证患者，200 个冻结清单，涉及 1,600 例、1,600 名互异患者，4,800 条投影，600 对预算一致。8 份实质诊断与原提交后记录字节一致。历史候选 400 条，状态 ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE。

| 项目 | 计划 | 本轮正式观测 |
|---|---:|---:|
| 调度记录 | 1,200 | 0 |
| 病例 / 房间 | 9,600 / 3,600 | 0 / 0 |
| 历史复用 | 400 候选 | 0 |
| 清单对比 | 9,600 | 0 |
| 统计点 / 端点 | 240 / 480 | 0 / 0 |

## 20. Runtime and Reproducibility

| 测量 | 来源 | 秒 | 退出码 |
| --- | --- | --- | --- |
| unit_04 | final_audit_01 | 2.5904 | 0 |
| full_panel_04 | final_audit_01 | 1.9081 | 0 |
| full_panel_verify_04 | final_audit_01 | 1.3004 | 0 |
| integration_04 | final_audit_01 | 1.3564 | 0 |
| integration_verify_04 | final_audit_01 | 1.0551 | 0 |
| preflight_02 | final_audit_01 | 9.9297 | 0 |
| estimation_seconds | synthetic_full_panel_04 | 0.3077 | 0 |
| independent_seconds | synthetic_full_panel_04 | 0.3622 | 0 |
| estimation_seconds | synthetic_integration_04 | 0.0719 | 0 |
| independent_seconds | synthetic_integration_04 | 0.177 | 0 |

秒数含进程启动，估计和独立复算为内嵌计时。记录的全部 CLI 含失败及重复共 83.076 秒，不代表整段开发耗时。Python 3.10.0，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3，24 逻辑处理器。进程树峰值内存 NOT_MEASURED。01、03、04 三版成功配对表、优先表、完整抽样分布和索引文件分别逐字节一致。

## 21. Git Version Continuity

运行前核验了 29.2.G 真实回执。运行期间对新增源码和报告按文件登记原始字节 SHA-256，保持 29_repository_continuity.verify_version 的祖先、每条提交边、登记内容、分支、索引及工作树要求。开发登记只覆盖本轮本地文件。两份历史未跟踪文件仍按原登记核验字节，未载入为研究数据。受控输出由现有忽略规则保护。未增设分享、暂存或提交授权。

旧 manifest 与工作树的原始逐字节检查仍如实保留 .gitignore 这项已知差异。verified_inputs.protection_passed 为旧严格路径的 False。P29.2-CONFIG-001 对已批准字节及 11 个登记预测文件核对索引和本地指纹，最终路径为 PASS_AUTHORISED_CHANGE。未授权变化为 0。

真实回执 SHA-256 `9a5ce265eb7f89bb162bc6380b18c6358c428d3cccf86d20876e4cffcb281319`。开发工作区及最终八项登记分别保留。核验结果 PASS_VERIFIED_DESCENDANT。

## 22. Historical Asset Protection

去重保护 895 项。其中包含原 628 项及其历史备份、29.2.G 提交后证据、预测和调度归档、冻结资产、Qian 已提交源码和报告。逐文件前后 SHA-256 一致，未授权变化为 0。另两项原登记本地文件仅按字节核验。原报告、Manifest、研究进度均保持原样。

## 23. Full Acceptance Checklist

| 条目 | 要求 | 复核结果 | 状态 |
| --- | --- | --- | --- |
| AC29.3-01 | Phase 29.2 系列正式结项记录完整 | 29.2 / R / G = CLOSED_ACCEPTED。40、16、12 项验收与回执相符 | PASS |
| AC29.3-02 | 已批准 D29 决策及研究范围保持不变 | D29-01…12 决策链核对，未改变方案 | PASS |
| AC29.3-03 | Phase 29.2 实际输出契约已核验 | 24 个实验、192 条病例、72 个房间及 24 个求解记录 | PASS |
| AC29.3-04 | 复合清单键及实验键正确 | 跨批同名、前导零、乱序、λ 与配置检查 | PASS |
| AC29.3-05 | 六单元完整配对面板验证通过 | 200 个清单 × 6，600 对策略配平 | PASS |
| AC29.3-06 | 重复、缺失及非法输入被拒绝 | 45 项来源与面板负向条件按预期拒绝 | PASS |
| AC29.3-07 | 调度来源及历史复用资格验证正确 | 全新和混合结构通过，未登记和部分复用拒绝，400 候选、正式 0 | PASS |
| AC29.3-08 | 四项指标及单位定义正确 | 从病例与房间核算四种实际分钟指标，最大差 5.684342e-14 | PASS |
| AC29.3-09 | 六类 Model Effects 正确 | 6 × 4 × 5 = 120 | PASS |
| AC29.3-10 | 三类 Policy Effects 正确 | 3 × 4 × 5 = 60，Fixed 减 Specific | PASS |
| AC29.3-11 | 三类 Interaction Effects 正确 | 3 × 4 × 5 = 60，模型策略差之差 | PASS |
| AC29.3-12 | 全部对比方向正确 | 12 方向及正负零匹配，反向端点互换 | PASS |
| AC29.3-13 | 清单级数学恒等式通过 | 200 × 6 × 4 = 4,800 个清单关系 | PASS |
| AC29.3-14 | 分层及 pooled 点估计恒等式通过 | 5 × 6 × 4 = 120 个点关系 | PASS |
| AC29.3-15 | 原始四层定义保持不变 | Reference/Independent 两批各 Ordinary、Overloaded；原层各 50 | PASS |
| AC29.3-16 | Pooled 四层等权实现正确 | 2/3/4/5 清单分层，等权均值 -3 与直接加权不同 | PASS |
| AC29.3-17 | 四项优先结果预先登记 | M21_FIXED、M21_SPECIFIC、DELTA_P2、I21，总体实际加班 4 项 | PASS |
| AC29.3-18 | PCG64 及 seed 42 正确 | NumPy 2.2.6，PCG64(42)，独立复现指纹 | PASS |
| AC29.3-19 | 每层10,000次重采样正确 | 每层 10,000 次有效，0 次无效 | PASS |
| AC29.3-20 | 同层全部统计对比共享抽样索引 | 4 个共享索引块、240 项来源可追溯 | PASS |
| AC29.3-21 | Stratified Paired Bootstrap 正确 | 清单配对、次数权重与枚举一致 | PASS |
| AC29.3-22 | Pooled Bootstrap 等权汇总正确 | 同编号逐次等权汇总，独立复算通过 | PASS |
| AC29.3-23 | 95% percentile CI 及 linear interpolation 正确 | 双侧 0.025 / 0.975 线性插值及反向端点核验 | PASS |
| AC29.3-24 | Bootstrap iteration 数学恒等式通过 | 每组面板 1,200,000 项逐次恒等关系 | PASS |
| AC29.3-25 | CI 分类及探索性定位正确 | 触零包含零、极小非零保留原符号，点态探索性 | PASS |
| AC29.3-26 | 输入顺序及重复执行可复现 | 乱序、批大小及三次成功产物一致 | PASS |
| AC29.3-27 | 独立统计验证模块完成 | 独立六格与次数矩阵，排序插值，分离进程再读取 | PASS |
| AC29.3-28 | 独立清单级对比复算通过 | 9,600 条清单差，0 超限 | PASS |
| AC29.3-29 | 独立点估计复算通过 | 240 点，0 超限 | PASS |
| AC29.3-30 | 独立 Bootstrap 分布复算通过 | 2,400,000 个值，0 超限 | PASS |
| AC29.3-31 | 独立 CI 端点复算通过 | 480 端点，0 超限 | PASS |
| AC29.3-32 | 数值误差满足1e-8分钟容差 | 两面板最大绝对误差含 SE 4.647182e-11 分钟，低于 1e-8 | PASS |
| AC29.3-33 | 全规模人工面板240项估计通过 | 1,200 行人工摘要，120 层格汇总，240 估计 | PASS |
| AC29.3-34 | 合成端到端调度统计集成通过 | 上游 24 次人工 MILP、24 次人工回放，统计复读通过 | PASS |
| AC29.3-35 | 合成及负向测试全部通过 | 124/124，其中 75 项负向，H 和集成单列 | PASS |
| AC29.3-36 | 既有相关模块回归测试通过 | 8 + 7 + 13 + 58 + 162 = 248 项唯一回归全部通过 | PASS |
| AC29.3-37 | 正式真实数据只读预检通过 | 退出 0，READY_PENDING_FORMAL_SCHEDULING_OUTPUT，正式结果 0 | PASS |
| AC29.3-38 | Git 版本继承及历史资产保护通过 | PASS_VERIFIED_DESCENDANT，895 项保护，未授权变化 0 | PASS |
| AC29.3-39 | 统计输出契约及 Manifest 完整 | 合成输入、输出、独立复算及指标表关联复核通过 | PASS |
| AC29.3-40 | 研究执行边界及正式权限门禁保持有效 | 四项权限均为 false，真实执行计数均为 0，无 Git 写操作 | PASS |

40 PASS，0 CONDITIONAL，0 FAIL，0 NOT_EXECUTED。评价对象限定于本阶段。后续正式研究运行仍未执行。

## 24. Deliverables and SHA-256

| 已验收版本 | SHA-256 |
| --- | --- |
| Unified_Dataset/scripts/29_evaluate_model_scheduling.py | 274864c816aa6427b8605087e5e6da7f69aaef337d8648ae54b7cd9823461ab8 |
| Unified_Dataset/scripts/29_validate_model_scheduling_statistics.py | bd3cd3c98c45750d885c39a99e2613da696ab91831a23b04b465e4eeb9a59a35 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_unit_04/manifest.json | 07cebebab9edd339eb34c6ec2511df174a2597a619f74396b7fcb3385b004eb3 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_full_panel_04/manifest.json | 6e0efc0f11b23f1bab6d97bd9353e969f53f7784f3fa97a02b76d8db7c497947 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_integration_04/manifest.json | f7ad0ae005366a9950f98b9fcb35341b714bd6ae2d9e5aad906add1fe2f2c1b6 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/preflight_02/manifest.json | 3094b8469cc62c0463c55ca41d509e88e378a62215e7273b6974dbacde946d38 |
| Unified_Dataset/outputs/scheduling/phase29_framework/stats_regression_01/manifest.json | 296b3ecbe5d70aa4cce0bf9d69f9197decae9d9dde19c4afb95616a6218be6b5 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/final_audit_01/source_inventory.csv | e5bb7bf0b2086de4aab51d3de48aba3e91da5442797cfaed6f8f88cf853df067 |
| Unified_Dataset/outputs/scheduling/phase29_statistics/final_audit_01/evidence_crosscheck.json | ed4f2023c20660b0785fece829d5608d8299c1d421fa380abc4f0ec9603bf6f6 |

六份报告见本目录。受控证据以 Unified_Dataset/outputs/scheduling/phase29_statistics/final_audit_01 为入口。deliverables.csv 含全部新增载荷，索引本身由 manifest.json 封存。两者不循环计算自身摘要。人工排程上游留在 phase29_framework/stats_regression_01，纳入统一索引。

## 25. Research Execution Counters

| 真实研究或版本操作 | 次数 |
| --- | --- |
| real_model_fits | 0 |
| real_milp | 0 |
| real_replay | 0 |
| formal_reuse | 0 |
| formal_statistics | 0 |
| real_bootstrap | 0 |
| test_predictions | 0 |
| test_evaluations | 0 |
| test_schedules | 0 |
| git_commits | 0 |
| git_pushes | 0 |

合成拟合 10 次（含失败封装前的 4 次），合成 MILP 28 次、成功 28 次，合成 Replay 28 次。29.3 含所有单测、尝试与重复复核累计生成 42 个生产抽样面板及 20 个独立重建面板，分别产生 18,120,000 和 20,800,000 个索引元素。计数按调用划分，人工回归内部抽样另列。四项正式权限 formal_clearance、real_execution_authorised、formal_statistics_authorised 和 test_execution_authorised 均为 false。

## 26. Remaining Issues

验收范围内无未处理的计算或完整性失败。原始 R29 编号逐条映射资料不完整，设计审查保留该文档限制。小型合成区间退化。尚无正式调度输入，真实系统验收、历史复用与研究效应均不得从本轮人工结果推断。未选择最终模型或冻结协议。

## 27. Final Recommendation

请 Peter 独立审查本轮结果后再决定是否结项。当前阶段保持 PASS_READY_FOR_REVIEW。未启动 Phase 29.4。

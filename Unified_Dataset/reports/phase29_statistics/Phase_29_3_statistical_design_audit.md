# Phase 29.3 · 统计设计与来源复核

## 决策链

Peter 本次附件第 0、2、15 和 16 节设定当前权限。原始 Phase_29_decision_register.md 保留设计时点的 PENDING。后续决策见 phase29_integration/Phase_29_0_closure_record.md、29.1 Route C 及最终补充报告、29.2.R 专项报告和 29.2.G 实际执行回执。逐文件行数、接口或章节及摘要见 final_audit_01/source_inventory.csv，共 47 份。九份原始设计交付物沿用原 readiness manifest。未改历史记录。

| 决策 | 执行依据及边界 |
|---|---|
| D29-01、02 | P0 复用。29.1 完成匹配 P1/P2，P1 与原排程输入逐例核对。P2 为 Peter 本地重建，仅供探索性回顾。Qian 公布汇总精度吻合不能证明逐例相同。 |
| D29-03、04 | 冻结 200 个清单及原始 P1 分层。λ 固定 0.4，未择优。 |
| D29-05 | 400 个候选保留待系统验收资格。无正式复用。 |
| D29-06 至 08 | 加班为主要指标，四个总体加班优先展示项在计算前登记，保留全部 240 项探索性点态区间。 |
| D29-09、10 | 无预算标准化。每层前两组的真实 Smoke 留待单独审批。 |
| D29-11、12 | 原求解参数、60 秒时限和验收容差保持不变。只新增两份统计模块。 |

既有设计正文和闭环记录没有完整的 R29-01 至 R29-05 逐号对照表。保留原有要求的来源链和本次明确指令，不倒填历史条文。输入文件指纹、预测数值等价及实际调度输入的精确匹配分别留证。P1 原始参考分层和模型评价来源分开。P2 保持探索性。历史复用与正式统计继续分开审批。

## 复用审查

| 实际模块 | 本轮使用方式 |
|---|---|
| 17、18、19 | 通过 29.2 既有合成测试执行求解、模拟实现和策略，统计模块不执行这些算法。 |
| 20、21、23 | 核对清单来源、运行键、既有搜索范围。无清单生成，无参数搜索。 |
| 22、24 | 复用 bootstrap_means、指标次序、分层常量、抽样次数和 seed。历史全网格、敏感性加载器继续保留各自约束。 |
| 25 | 借鉴原始分层与完整面板审计。未把调整后负荷用作主分析层。 |
| 26 | 参考独立复算和输入来源验证。本阶段统计单位是清单，患者级预测 Bootstrap 只出现在旧合成回归。 |
| 29.1 | 预测归档及独立核对，保留既有审批和来源。 |
| 29.2 | 直接使用 inspect_inputs、protection_status、verify_changed_release、inventory_inputs、audit_synthetic_manifest、verify_artifacts。 |
| 29.2.G | 使用真实后代回执及 verify_version，与本次本地精确路径登记合并核验。 |

## 对比与指标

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

| 字段 | 定义 | 层级 | 单位 |
| --- | --- | --- | --- |
| total_actual_overtime | sum(max(actual_finish-480,0)) | primary | minutes |
| total_start_delay | sum(actual_start-planned_start) | secondary | minutes |
| mean_actual_start | mean(actual_start) | secondary | minutes |
| actual_makespan | max(actual_finish) | secondary | minutes |

六个模型差值反映整个预测到调度流程。同一策略下负值表示前一个模型耗时更低。三项策略差为 Fixed 减 Case-specific，正值表示同模型下 Case-specific 的该项成本更低。交互为上述差值之差，正 I21 只表示 P2 的策略差比 P1 更大，无法据此确认绝对排名或年龄、性别的因果作用。模型间 P50、宽度、缓冲和总计划量均可不同。同模型必须先通过预算与总计划量配对。

## 推断范围

原始四层按 Reference Ordinary、Reference Overloaded、Independent Ordinary、Independent Overloaded 排列。每层均值按清单等权，总体按四层各 1/4。目标总体由平衡设计定义，不能外推为医院自然比例。实际开台与加班均基于 Replay 模拟，时间从日程起点计，未声称已观测医院部署结果。实际延迟同时受计划开台影响。

全部 240 项区间均为未校正的双侧逐项 95% 探索性区间。未做额外检验。包含零不能证明等效，排除零不足以提供控制多重比较的确认性证据。四项优先展示也受相同限制。本次只有人工结果。

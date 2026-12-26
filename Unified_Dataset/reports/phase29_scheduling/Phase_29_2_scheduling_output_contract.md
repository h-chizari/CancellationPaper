# Phase 29.2 · 调度数据契约

本契约用于下一步独立审查。正式执行未开放。当前唯一排程输出为人工合成测试，其 split 为 synthetic，不能用于真实研究、统计或论文。

## 键、类型与来源

清单键 L 为 (cohort, reference_scenario, list_id)，运行键 K 为 (model, L, risk_lambda, policy)，策略配对键为 K 去掉 policy。病例明细再加 case_id，房间明细再加 room_id。所有标识按区分大小写的非空字符串处理，保留前导零。顺序、房间、病例数为整数，布尔字段以 True/False 序列化，分钟、比率与目标按有限浮点数记录，缺失证书字段留空。时间均为相对当天起点的分钟。配置固定 baseline。原场景与模型负荷带分列，不得用调整后场景分层。每组 8 例原序。正式矩阵预期 1,200 条运行、9,600 条病例、3,600 条房间、600 对。仅为计划规模。

Layer A 按原 P1 预测、两份冻结清单、摘要、来源及排除链固定原病例、分层、负荷和顺序。Layer B 对 29.1 各模型全验证面板、预测来源、原始交叉证据及投影按完整键对齐。实际时长单独按冻结验证数据关联，不进入计划。病例表 reference_p50/reference_p90 精确保留清单文本对应值，p50/p90 是调度所用预测值。正式 P1 模型原值保留在 29.1 面板，调度适配器复现历史双次解析，详见[归档审计](Phase_29_2_historical_reuse_audit.md)。

## 实测合成输出 Schema

字段直接摘自 synthetic_02/integration/scheduling_schema.json。字符串路径仅供本地复验。

| 文件 | 字段 |
| --- | --- |
| experiment_summary.csv | model, cohort, reference_scenario, list_id, risk_lambda, policy, schedule_source, execution_provenance, run_status, solver_status, solver_status_code, mip_gap, dual_bound, solve_seconds, archived_solver_status, archived_mip_gap, source_run_key, failure_stage, failure_reason, milp_called, replay_called, warnings, reference_load_ratio, model_load_ratio, model_adjusted_scenario, scenario_migration, total_p50, mean_p50, total_width, total_uncertainty_width, mean_width, mean_uncertainty_width, total_buffer, total_planned_duration, total_planned_workload, planned_load_ratio, n_rooms, capacity, turnover, balance_weight, sequencing, allocation_mode, configuration, split, experiment_id, n_cases, pair_complete, planned_overtime, planned_unused_capacity, planned_makespan, planned_load_gap, objective, mean_planned_start, mean_start_delay, total_actual_overtime, total_start_delay, mean_actual_start, actual_makespan, total_actual_unused_capacity |
| case_results_PRIVATE.csv | model, cohort, reference_scenario, list_id, risk_lambda, policy, case_id, room_id, sequence, planned_start, planned_duration, planned_end, actual_start, actual_duration, actual_end, start_delay, case_order, reference_p50, reference_p90, p50, p90, buffer |
| room_results.csv | model, cohort, reference_scenario, list_id, risk_lambda, policy, room_id, n_cases, planned_finish, actual_finish, actual_overtime, actual_unused_capacity, planned_overtime, planned_unused_capacity |
| solver_diagnostics.csv | model, cohort, reference_scenario, list_id, risk_lambda, policy, schedule_source, execution_provenance, run_status, solver_status, solver_status_code, mip_gap, dual_bound, solve_seconds, archived_solver_status, archived_mip_gap, source_run_key, failure_stage, failure_reason, milp_called, replay_called, warnings |
| configuration_summary.csv | model, cohort, reference_scenario, policy, risk_lambda, n_rooms, capacity, turnover, balance_weight, sequencing, allocation_mode, n_attempted, n_succeeded, n_failed, n_complete_pairs, avg_total_actual_overtime, avg_total_start_delay, avg_mean_actual_start, avg_actual_makespan |
| model_budget_summary.csv | model, cohort, reference_scenario, list_id, risk_lambda, reference_load_ratio, model_load_ratio, model_adjusted_scenario, scenario_migration, planned_load_ratio, mean_p50, total_p50, total_uncertainty_width, mean_uncertainty_width, total_buffer, total_planned_duration, total_planned_workload |
| workload_migration_summary.csv | model, cohort, reference_scenario, model_adjusted_scenario, n_lists, denominator, share, scenario_migration |

合成输出额外包含 synthetic_execution_manifest.json。外层 manifest 记录代码、输入、输出、行数、CLI、运行范围、时间及尝试数。后续正式 manifest 应按原输入契约绑定来源、授权及上游哈希。当前无正式排程 manifest。

## 诊断与计数

- synthetic_test 仅对应人工输入，milp_called 与 replay_called 按实际调用分别记录。实验级记录数、求解尝试、成功、失败、回放、相同计划复用和历史复用分开。
- milp_solve 预留新求解，必须有 optimal、code 0、有限目标与对偶界、有效 gap 及秒数。非最优或回放失败保留失败阶段和原因，停止完整发布。
- archived_baseline 仅预留，当前求解状态须为 not_run，当前数值证书为空，历史证书与源键独立引用。Phase 25 的历史秒数为 0 的旧映射按原口径核对。
- reused_identical_plan 仅留枚举，D29-05 未授权缓存。即使未来批准也必须独立记录来源和调用次数，不能记为本次最优求解。

## 数值协议

同模型两策略匹配。令 w 为 P90 减 P50，个体缓冲 0.4w，固定缓冲取个体缓冲 fsum 总和除以 8，计划分钟为 P50 加缓冲，计划工作量再加 100 分钟。跨模型预算差以当前模型减 P1 记录。模型负荷为按原序 float64 求和的 P50 总量加 100 后除以 1,440，严格按 <0.8、[0.8,1]、(1,1.2]、>1.2 分类。保留全部 48 个迁移单元，含零频。λ 只供共同探索性比较。

| 核查 | 规则 |
|---|---|
|P1 预测等价|绝对 1e−10 加参照绝对值乘 1e−12|
|21 原清单与预测|atol 1e−8，rtol 1e−12。历史实际缓冲和时长另要求解析后逐值精确一致|
|19 配对预算|math.isclose，abs_tol 1e−8，rel_tol 1e−12|
|17 求解|60 s，mip_rel_gap 0，mip_feasibility_tolerance 1e−9，整数绝对 1e−6，外部验收 gap 在 [0,1e−8]|
|17 目标及完工重建|atol 1e−5，rtol 1e−8，保留原总工作量与最小完工检查|
|18 计划连续性|绝对 1e−6|
|25 归档共享分钟量及独立算术|绝对 1e−7。另按 17 的目标口径检查与有限对偶界的一致性|

目标为计划总加班 + 0.25 × 计划总未使用容量 + 0.5 × 最大完工 + 0.1 × 房间完工极差。容量 480 为软阈值，3 间手术室，每室相邻两例之间周转 20 分钟。首例计划起点为 0，后续按房内输入顺序进行。模拟开台为计划开台与前例模拟结束加周转之较大者。实测时长参与离线回放，模拟开台时间不能视为医院实际观测值。总加班、总延迟、平均模拟开台和最大模拟完工四项留作后续分析，未开展统计推断。

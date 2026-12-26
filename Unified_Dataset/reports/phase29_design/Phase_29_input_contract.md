# Phase 29.0｜拟议输入、输出及来源契约

适用于获批后的独立运行。单位统一为分钟，负荷、概率、权重及 gap 为无量纲比例。键、类别与指纹为 UTF-8 字符串，计数与位置 int64，标志 bool，数值 float64。默认非空且有限。唯一例外列在下文。明细与含路径、哈希、清单键的文件留在受保护本地；聚合表须复核后方可共享。实际运行使用全新独立目录，smoke 与 full 的 manifest 类型不同且互拒。

## 输入及失败规则

1. 冻结数据按 26 L63–190 核 raw、LF、归档及索引。只接受已证明的 CRLF 变化。仅验证分区允许进入排程。直接读取 14.load_data 会校验全表时长，后续应使用 26 的结构与开发分区读取方式。患者关联限本地，禁止在公开日志记录错误键值。
2. A 层 frozen source。逐批读取 manifest、case_lists_PRIVATE、case_list_summary 和调度 P1。使用 20.load_pool、21.load_inputs 和 24/25 历史来源检查，确认完整验证键、模型 P1、前批排除源、清单及预测哈希、资源和采样参数。旧 expanded 缺独立 cohort_sha256 时验证 24 与 fine grid 的数据指纹，不能补写。原清单粒度为 L+case_order，列 list_id,scenario,case_order,LOG_ID,P50,P90；L=(cohort,reference_scenario,list_id)，scenario 原值映射 reference_scenario，cohort 来自目录 P1_expanded/P1_independent。按 L 独立核 1..8 顺序、原负荷范围、P1 分位数、标识与实际时长关联，检查全局患者无重复。原始字段只读。
3. B 层 evaluation source。每模型独立 model manifest，含 model、feature_order、transformer_order、training_panel、validation_panel、数据指纹、脚本与包版本、模型参数、线程/种子、预处理、变换、quantiles、crossing_rule、预测生成方式与哈希、指标来源与误差、raw_availability、审批范围。P0 另有 threshold、插值、全局回退；P1 另有同批零交叉证据；P2 另有探索授权及同协议对照证据。
4. 完整私有预测一行一个 (MODEL,LOG_ID)，每模型 8,715 行。LOG_ID 按文本无损读取，关闭自动 NA/数字转型，保留前导零及大小写，拒绝空、首尾空白和标准化碰撞。字段 LOG_ID,MODEL,P50,P90,P90_RAW?,CROSSING?,crossing_source,PREDICTION_SOURCE。要求 0<P50≤P90，无人为上限；原始值若存在必须正且有限，CROSSING=(RAW<P50)，正式值=max(P50,RAW)，矛盾即拒绝。P0 同源经验分位数，P1 RAW 空，只可将同批全验证零交叉推导为 False 并注明 derived_full_zero，无法证明时标 unknown 且不得通过该项。P2 新生成须保留 RAW 和原标志。
5. 每模型先校验完整键集合精确相等、每键一次、冻结患者及真实时长相同。额外键、缺失键、重复、跨分区立即失败。在验证成功的面板中按 L、case_order 左连接目标 1,600 键，一对一校验，全匹配并回查集合。其余 7,115 验证病例只留在完整面板。每模型投影为 1,600 行，加入 L、case_order，P1 原始值按 reference_p50/reference_p90 留存，模型值分列存储。分别固定全板和投影哈希、上游指纹、行序及规模，禁止 inner join 丢失。三模型合计 26,145 / 4,800 行。清单预测对照沿用 21 容差，评估 P1 采用原调度精确量值。
6. 调度运行输入包绑定 frozen_list_source、reference_prediction_source、evaluation_prediction_source、actual_duration_source、model_config、experiment_config、solver_config、replay_config、input_hashes，与获批设计及 manifest 对照。实际时长只传给回放及审计。L 的同一有序病例集合喂给各模型。19 仅接收当前模型的 Prediction，17 只接收 Case 计划分钟，18 只接收排程、验证实际时长及相同资源。
7. 读取归档先验 25.load_archive/verify_baseline 与原始四表，固定 24 原始 manifest、生成代码与本地版本差异，验证 25 归档映射。加载器的完整历史检查不能删减。历史归档不重复计算。来源不一致、存在未知版本、计数错、非最优或写入目录已存在即停止；保留失败诊断和输入指纹，禁覆盖或悄悄换源。

## 调度输出

K=(model,L,risk_lambda,policy)，policy∈{fixed,case_specific}。A=(model,L,risk_lambda)。G=(cohort,reference_scenario)。Y 为设计文档的四个同名指标列。B 为 total_p50,mean_p50,total_uncertainty_width,mean_uncertainty_width,total_buffer,total_planned_duration,total_planned_workload,planned_load_ratio。均值分母为 8。负荷字段 F=reference_load_ratio,model_load_ratio,model_adjusted_scenario,scenario_migration,planned_load_ratio。T=capacity,turnover,n_rooms,balance_weight,sequencing,allocation_mode。表中键均随行保存，重名列只写一次。计数按正式成功全板。

|文件|键、粒度及行数|其他必要字段及来源|分类|
|---|---|---|---|
|experiment_summary.csv|K，运行 1200|experiment_id,split,configuration,T,F,B,Y,n_cases,planned_overtime,planned_unused_capacity,planned_makespan,planned_load_gap,objective,mean_planned_start,total_actual_unused_capacity,pair_complete,run_status,schedule_source；19/17/18 或历史四表|本地|
|case_results_PRIVATE.csv|K+case_id，病例 9600|case_order,room_id,sequence,p50,p90,buffer,planned_duration,planned_start,planned_end,actual_start,actual_duration,actual_end,start_delay；case_id=LOG_ID，来源于投影和排程|本地|
|room_results.csv|K+room_id，房间 3600|n_cases,planned_finish,actual_finish,planned_overtime,actual_overtime,planned_unused_capacity,actual_unused_capacity，病例归并|本地|
|configuration_summary.csv|model+G+risk_lambda+policy，24|T,n_attempted,n_succeeded,n_failed,n_complete_pairs,avg_各Y，按运行汇总|聚合|
|model_budget_summary.csv|A，去策略重 600|F,B，两策略一致后取一份；计划工作量含 100 分钟周转，手术总时长不含|本地|
|workload_migration_summary.csv|model+G+model_adjusted_scenario，48|n_lists,denominator,share,scenario_migration，由前表生成，分母50，保留零格|聚合|
|solver_diagnostics.csv|K，尝试 1200|schedule_source,run_status,solver_status,solver_status_code?,mip_gap?,dual_bound?,solve_seconds?,archived_solver_status?,archived_mip_gap?,source_run_key?,failure_stage?,failure_reason?,milp_called,replay_called；调用日志及原证据|本地|
|manifest.json|run_id，1 个对象|下述批次契约|本地|

milp_solve 必须记录实际求解代码、gap、界与时间；未获解时仅允许缺失不可得字段并附失败原因。archived_baseline 本轮 not_run，当前数值求解字段空，归档状态与 gap 及 source_run_key 必填。其他复用类型需审批。成功时失败列空。失败时未生成的结果量置空、保留尝试，统计入口硬拒绝，禁止用零补齐。

## 统计输出

层 S=(cohort,reference_scenario) 取四个原层及显式 pooled/pooled；metric 为四指标之一。contrast_id 唯一编码效应类型、模型或有序模型对及适用策略，方向按设计文档。E=contrast_type,model_a,model_b?,policy?,difference_direction,n_lists,mean_difference,ci95_low,ci95_high,unit,bootstrap_draws,seed,ci_method,analysis_role。仅单模型缓冲的 model_b 及非模型主效应的 policy 可空。正式差值和区间单位 minutes。

|文件|键及行数|内容和来源|分类|
|---|---|---|---|
|model_policy_summary.csv|S+model+policy+metric，120|n_lists,mean,median,unit；六格原始结果，总体中位数用完整200组分布|聚合|
|buffer_strategy_effects.csv|S+contrast_id+metric，60|E，三模型各自 Fixed 减 Case-specific|聚合|
|prediction_model_effects.csv|同上，120|E，三有序对分两种策略|聚合|
|model_buffer_interactions.csv|同上，60|E，Δ_a 减 Δ_b|聚合|
|paired_list_differences.csv|L+contrast_id+metric，9600|contrast_type,lhs,rhs,difference,unit，原始六格表计算，交互左右项为策略差|本地|
|bootstrap_diagnostics.csv|G，4|n_lists,n_draws,n_valid,n_invalid,rng,seed,draw_order,index_sha256,quantile_method，按层记录|本地|
|statistics_integrity.json|run_id，1|panel_checks,identity_checks,max_abs_error,endpoint_count,tolerances,failures，由独立验证生成|本地|
|manifest.json|run_id，1|输入排程批次、正式表哈希和统计协议|本地|

各 manifest 采用 UTF-8 JSON。必含 schema_version,run_id,phase,mode,status,created_at,git_head,code_sha256,packages,parent_manifests,input_sha256,output_sha256,rows,configuration,approval_ref,checks,observed_counts,failures；映射键用相对路径，哈希为原始字节 SHA-256 十六进制，另记 LF 证据。记录 CLI、历史版本差异、模型与原始病例来源、归档/求解/复用/回放实际计数。统计附抽样顺序、权重、区间算法和对比版本。manifest 不循环自哈希，下一环节外部固定。无身份值、错误原文或患者抽样信息进入公开汇总。

同阶段索引见本目录 Phase_29_acceptance_criteria.md。详细来源、矩阵及校验值仅在本地 outputs/phase29_design/Phase_29_readiness_manifest.json 和关联清单中查阅。

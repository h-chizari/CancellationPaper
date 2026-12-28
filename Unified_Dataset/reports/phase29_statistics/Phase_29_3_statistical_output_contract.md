# Phase 29.3 · 统计输入与输出契约

## 接收条件

实验键按 29.2 字段 model、cohort、reference_scenario、list_id、risk_lambda、policy 及 configuration 联合匹配。统计 configuration_id 对应 baseline。病例和房间明细继承原实验键并分别追加 case_id 或 room_id，配置由父行继承。清单键为 cohort、reference_scenario、list_id，ID 作为原始字符串稳定排序。禁止自动去重、交集替代、零填补或按行号配对。

每清单必须具备 P0、P1、P2 分别与 fixed、case_specific 的六格。λ 0.4、3 室、480 分钟、周转 20 分钟、平衡权重 0.1、输入顺序、原 MILP。各格 8 例。四个原始层各 50 组。校验配置、来源、状态、有限非负分钟量、预算和计划量。历史合同条目必须同时有原归档最优证据、独立记录逐行匹配、当前 not_run、零新调用及完整 400 个唯一来源键。新求解检查状态、gap、目标界与 Replay。合同夹具仅测试结构。正式发布路径尚未开放。

## 运行模式与信任边界

只接受 SYNTHETIC 和 PREFLIGHT。前者仅加载确定性全人工摘要或带独立明细核验的 29.2 人工排程。全人工摘要没有求解证书。后者从已冻结输入核对准备度，无正式调度结果。SMOKE、FORMAL_VALIDATION、Test 与直接执行均关闭。未来还须有 29.4 系统验收、29.5 授权、正式预测和排程来源、逐文件哈希、清单及配置证据、合法版本与历史复用授权。当前不可仅用参数或结构夹具解锁。

## 输出与主键

| 文件 | 全规模行数 | 键或作用 |
| --- | --- | --- |
| experiment_panel_summary.csv | 120 | 层 × 模型 × 策略 × 指标。均值、样本标准差、中位数和范围。单列表层 SD 留空。 |
| paired_list_contrasts.csv | 9600 | 清单键 × 对比 × 指标。左右值、方向、差值、来源批次。仅限本地。 |
| paired_statistics.csv | 240 | 层 × 对比 × 指标。点估计、标准误、端点、角色、分类和来源摘要。 |
| priority_results.csv | 4 | 完整估计表中 priority_result 为真的原行。 |
| prediction_model_effects.csv / buffer_strategy_effects.csv / model_buffer_interactions.csv | 120 / 60 / 60 | 按类型精确切片。 |
| model_budget_diagnostics.csv | 600 | 模型 × 清单。预算相等检查、模型负荷与相对 P1 的资源差。 |
| workload_migration_summary.csv | 48 | 模型 × 原层 × 模型负荷带。 |
| bootstrap_diagnostics.csv | 4 | 每层清单数、索引摘要、生成器及有效次数。 |
| bootstrap_estimate_diagnostics.csv | 240 | 逐估计绑定索引和分布摘要、最小值、最大值、标准误。 |
| mathematical_identity_checks.csv | 336 | 四个清单层块与五层点、五层分布，各含六式和四指标。 |

层为 cohort、reference_scenario，总体取 pooled/pooled。model_policy_summary.csv 和 paired_list_differences.csv 是设计原文件名的等字节副本。分钟字段不提前舍入。CI lower 大于 0 才归 POSITIVE_INTERVAL，upper 小于 0 才归 NEGATIVE_INTERVAL，触零归 INCLUDES_ZERO。分布标准误取 10,000 个估计的样本标准差。排序用原始 list_id 字符串，统计配对不按 CSV 位置。

## 清单与复现

统计目录包含 contrast_registry.csv、metric_registry.csv、statistical_configuration.json 和 statistical_schema.json。bootstrap_index_manifest.json 绑定层顺序和索引，bootstrap_distribution_manifest.json 绑定本地 float64 数组，轴为 5 层 × 10,000 次 × 12 对比 × 4 指标。索引为小端 int64，分布为小端 float64，均按 C 序计算 SHA-256。两类指纹与 .npy 文件自身的字节哈希分开保存。

independent_validation.json 与 statistics_integrity.json 记录独立重算、容差和计数。manifest.json 登记来源、原始与 LF 源码指纹、执行权限、版本、模式、行数和输出摘要，排除自身。目录拒绝覆盖。仅 PASS 载荷可用于对应的合成验证。失败记录保留。全部统计输出本地保存，不将人工效应纳入真实研究结论。

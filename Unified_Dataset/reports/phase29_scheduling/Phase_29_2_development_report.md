# Phase 29.2 · 跨模型调度框架开发

2026-12-26 · **BLOCKED** · 代码与合成测试完成，正式预检受上一阶段后 Git 保护变化阻塞。

## 范围与版本

按照 Peter 的续阶段授权和 D29-12，采用设计验收文件指定的 `29_prediction_to_scheduling.py` 与 `29_validate_prediction_to_scheduling.py`。历史代码只读。两模块 SHA-256 分别为 `84a6be50789a97f13ddce1195b3320f194672bbde8db3fe2618307c9f3e87a02`、`41d7522cf3ab4ff36ea25bf02189079f7e6d00261306ebb6d57287089bbf575c`。仓库分支 main，HEAD `7f7e382f23be76a0ad7a3f521ba826013976cb3d`。开始时暂存区为空，工作区原有两份未跟踪的外部 CSV，未打开。Python 3.10.0，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3，求解器沿用 SciPy milp/HiGHS。

设计九件逐份核对。29.0 的待批快照保留，以 29.1 已记录决定和 Peter 当前授权为执行依据。D29-01 与 02 采用已验证的匹配控制，D29-03 冻结原清单，04 统一探索性 λ，05 只审计原件，06–08 预留四项运营指标及方向，本阶段不做推断。09 关闭共同预算实验，10 不执行真实抽样验收，11 固定历史求解门槛，12 分开生产与独立验证。

## 逐模块源码审查

逐函数路径、签名、起止行与 SHA-256 见受控目录 final_audit/reviewed_interfaces.csv，共 109 个公开函数。下表总结实际采用方式，回归列为已审查的历史验证入口或证据，未另行启动历史实验。

| 实际源码 | 分类 | 接口、类型、检查与输出 | 回归及依赖 |
|---|---|---|---|
|17_scheduling_optimizer.py|DIRECT_REUSE|optimize_schedule 接收有序 Case(str,float)，房间、容量、周转、限时、平衡权重。返回计划、房间、目标与证书字典。非最优抛 ScheduleSolveError，重建失败抛 RuntimeError，无落盘。|16_validate_room_finish 穷举及 24 归档指纹|
|18_realised_replay.py|DIRECT_REUSE|replay_schedule 接收计划、同键正分钟映射与相同资源，拒绝非法时间或漏键。返回病例、房间及汇总。|18_validate_realised_replay，24 指纹|
|19_buffer_policies.py|DIRECT_REUSE|build_buffer_policies 接收 Prediction(str,float,float) 与有限 λ，检查顺序、预算和时长，返回两套逐例字典。|19_validate_buffer_policies，24 指纹|
|20_generate_case_lists.py|REUSE_WITH_ADAPTER|仅通过 load_pool 读 P1 全验证预测和患者划分，文本键一一对应。生成入口会写清单和 manifest，禁用生成。|20_validate_case_lists，双清单 manifest|
|21_scheduling_experiments.py|REUSE_WITH_ADAPTER|load_inputs 绑定 P1 原件和清单哈希，校验顺序、场景、患者、实测分钟。其 run 有按时长元组缓存，临时目录重命名发布，不用于跨模型。|23_validate_lambda_stability 与 25 来源加载|
|22_evaluate_schedules.py|REUSE_WITH_ADAPTER|政策与指标常量经 24 间接采用。load 按 manifest 校验含零完整 λ 网格、成对和 gap，拒绝单 λ 替代，统计 CLI 会写结果。|原网格规则保留，未调用统计入口|
|23_lambda_optimization.py|FROZEN_HISTORICAL|rank 读 22 校验的汇总和权重，排序与敏感性表写到新目录。此次不搜索 λ。|23_validate_lambda_stability 及历史选择证据|
|24_sensitivity_analysis.py|NEW_ORCHESTRATION_REQUIRED|run 绑定 P1 和 OFAT，run_policy 返回求解诊断、指标、病例、房间，失败保留原因，临时目录发布。新编排接入同一 17–19。|24_validate_sensitivity，24 正式四表及预检|
|25_extended_sensitivity.py|REUSE_WITH_ADAPTER|load_archive 调 verified_manifest 和 verify_baseline 读取原四表，完整网格、依赖、患者及最优性检查保留，异常终止。未调用 run 或发布。|25_validate_extended_sensitivity，25 仅作映射佐证|
|29_prepare_model_predictions.py|REUSE_WITH_ADAPTER|继承精确文本键、全板、投影、来源、RAW 规则与批准绑定。snapshot 校验 400 项，原拟合门禁及临时目录发布均未改。|29.1 原 58 项记录及 65 项索引|
|29_validate_model_predictions.py|REUSE_WITH_ADAPTER|verify_real 先核 snapshot 再核病例、来源与独立数值。正式路径保留调用，当前在其前置保护检查即停止。只读分项审计不能代替 verify_real。|29.1 既有 prediction_integrity 及独立回读|

## 框架及真实数据边界

生产模块依次实现 manifest 和索引校验、资料层 A/B、矩阵、策略及负荷、合成求解、回放、装配、验证、发布。新验证模块独立构造人工夹具，读取输出并按源输入重算，额外检查历史来源及单元级故障。真实入口仅有只读预检和归档证据审计。execute_single_schedule 只接受内置人工夹具名、模型和策略，拒绝文件或临床数据输入。无启用真实求解、缓存或进入后续阶段的选项。合成命令只生成标记为 synthetic 的记录，发布末步写 manifest，缺失或失败不得接入统计。

预检先验用户指定四个指纹、全部正式输出、交付索引、母清单、代码和 400 项保护输入。发现 Git 规则偏移后立即停止正式验证。独立只读证据审计只对已锁定数值源及历史表作核查，保留保护差异并禁止给出正式许可。其他输入改变时停止依赖项。目录限本地 outputs/scheduling/phase29_framework 下全新直接子目录，校验忽略规则及 Git 跟踪状态。

## 实际命令

下列各命令已经执行，输出路径已占用。原日志在 final_audit 下同名 *_cli.json。

```powershell
python -B Unified_Dataset/scripts/29_validate_prediction_to_scheduling.py --run-unit-tests --output Unified_Dataset/outputs/scheduling/phase29_framework/synthetic_02
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --preflight-only --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --output Unified_Dataset/outputs/scheduling/phase29_framework/preflight_02
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --audit-historical-reuse --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --output Unified_Dataset/outputs/scheduling/phase29_framework/historical_reuse_audit_03
```

下列为受相同限制的可执行示例，使用尚未占用的目录。保护问题未解决时，正式预检仍应退出 2。

```powershell
python -B Unified_Dataset/scripts/29_validate_prediction_to_scheduling.py --run-unit-tests --output Unified_Dataset/outputs/scheduling/phase29_framework/synthetic_03
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --preflight-only --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --output Unified_Dataset/outputs/scheduling/phase29_framework/preflight_03
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --audit-historical-reuse --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --output Unified_Dataset/outputs/scheduling/phase29_framework/historical_reuse_audit_04
```

## 版本、失败记录与运行计数

第一版 synthetic_01 通过 109 项。preflight_01 与 historical_reuse_audit_01 都在将相对路径转换为仓库路径时收到 ValueError。修正为先 resolve 再 relative_to，补全安全栈信息与路径测试。保留两次退出码 2 和诊断，未写入或覆盖任何旧证据。第二版 historical_reuse_audit_02 通过只读技术核查。再补强三模型全量档案直连、忽略与跟踪双检查、计划时长解析差异、对偶界及适配器负测。最终版 synthetic_02 通过 115 项，preflight_02 因保护条件退出 2，historical_reuse_audit_03 退出 0，仅 AUDIT_ONLY。前两版源码快照保存在 final_audit。

两轮合成共执行 56 次人工数据求解与 56 次人工回放，无真实求解、真实回放或模型拟合。每轮另注入一次模拟超时，不计入求解器调用。已留存 SciPy 关于传递 mip_feasibility_tolerance 给 HiGHS 的警告，未屏蔽或改变求解参数。详见[验收报告](Phase_29_2_acceptance_report.md)。

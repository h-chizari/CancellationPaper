# Phase 29.3 · 统计框架开发记录

## 实现边界

29_evaluate_model_scheduling.py 处理来源、完整键、成对资源、清单差值、共享分层抽样、诊断、发布及只读预检。29_validate_model_scheduling_statistics.py 处理独立算术、文件复读和负向测试。未修改历史模块。两份脚本的 SHA-256 分别为 274864c816aa6427b8605087e5e6da7f69aaef337d8648ae54b7cd9823461ab8 与 bd3cd3c98c45750d885c39a99e2613da696ab91831a23b04b465e4eeb9a59a35。

固定顺序下，先按清单重建六格，再构造 12 × 4 差值矩阵。每层在同一 PCG64(42) 流中生成一块索引。利用既有 22 号配对均值计算，按 256 个 iteration 分块，最后一块按余量计算。先完成每层估计再按相同 iteration 汇总。每个交互均拥有直接配对分布。任何缺格、求解失败、非法来源、非有限数或无效抽样都阻止成功发布。共享索引在每层对所有格及指标保持一致。

## 实际运行命令

以下是仓库根目录下已经执行的指令，输出目录已占用。未来复核 --verify 可直接只读使用。若需新运行，须选择空目录，按当时批准状态重新绑定工作区指纹，保留全部旧记录。原始父授权文件、数据及测试证据由受控本地目录提供。

```powershell
python -B Unified_Dataset/scripts/29_validate_model_scheduling_statistics.py --run-unit-tests --output Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_unit_04
python -B Unified_Dataset/scripts/29_evaluate_model_scheduling.py --run-synthetic --output Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_full_panel_04
python -B Unified_Dataset/scripts/29_validate_model_scheduling_statistics.py --verify --input Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_full_panel_04
python -B Unified_Dataset/scripts/29_evaluate_model_scheduling.py --run-synthetic --output Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_integration_04 --input Unified_Dataset/outputs/scheduling/phase29_framework/stats_regression_01/integration/synthetic_execution_manifest.json --input-manifest-sha256 d5ec32316242d923a299b18247b66b593e13a29c1ceb3ac52116155fa6fb83c4
python -B Unified_Dataset/scripts/29_validate_model_scheduling_statistics.py --verify --input Unified_Dataset/outputs/scheduling/phase29_statistics/synthetic_integration_04
python -B Unified_Dataset/scripts/29_evaluate_model_scheduling.py --preflight-only --workspace Unified_Dataset/outputs/scheduling/phase29_statistics/final_audit_01/development_workspace_02.json --workspace-sha256 59779cd060b22cbd5fe3293d22ad0a8708c3a332000614d89f86a4b7389dd471 --output Unified_Dataset/outputs/scheduling/phase29_statistics/preflight_02
```

完整进程记录保存在 outputs/scheduling/phase29_statistics/final_audit_01/runtime_diagnostics.csv 及对应日志。集成测试直接读取本轮 29.2 回归目录 stats_regression_01/integration 的已核验产物，避免重复调用求解器。真实预检不接收统计表或抽样输入。

## 验证范围

| 组 | 检查 | 含负向 | 失败 |
| --- | --- | --- | --- |
| A | 48 | 45 | 0 |
| B | 8 | 0 | 0 |
| C | 6 | 0 | 0 |
| D | 24 | 6 | 0 |
| E | 6 | 0 | 0 |
| F | 17 | 11 | 0 |
| G | 15 | 13 | 0 |

A 为输入、执行范围与来源，B 为已知正负值、零值及交互，C 为分层、前导零与排序，D 为重采样、枚举和复现，E 为恒等式及端点反例，F 为发布和来源保护，G 为独立复算与人为篡改。H 全规模和小型端到端单列。124 项中 75 项预期拒绝，所有拒绝均符合预期。负向测试另存 negative_test_results.csv。全规模、集成及发布后复读各有独立命令与退出码。

## 历史回归

| 回归 | 目录 | 断言通过 | 断言失败 | 进程退出码 | 秒 | 人工拟合 | 合成求解/回放 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | regression_01 | 8 | 0 | 0 | 3.083 | 0 | 0/0 |
| 25 | regression_01 | 7 | 0 | 0 | 1.716 | 0 | 0/0 |
| 26 | regression_01 | 13 | 0 | 0 | 3.269 | 2 | 0/0 |
| 29_1 | regression_01 | 58 | 0 | 1 | 3.025 | 4 | 0/0 |
| 29_2 | regression_01 | 162 | 0 | 0 | 24.053 | 0 | 28/28 |
| 29_1 | regression_02 | 58 | 0 | 0 | 3.014 | 4 | 0/0 |

总计 **248/248** 个唯一回归检查。首次 29.1 封装失败的断言未重复计数。24、25、26 仅调用原有合成统计套件。26 的特征名称探针包含 2 次人工分位拟合。29.1 两次各 4 次人工拟合，合计 10 次人工拟合。29.2 执行 28 次人工 MILP，全部成功，28 次人工回放。含集成 24 次及小型穷举检查 4 次。一次人为故障注入单列，未当成额外真实求解。原回归内部的人工抽样与 29.3 的清单重采样分列。准确命令、隔离位置及退出码见 regression_test_results.csv。

## 失败保留和修复

1. 回归 29.1 首次在隔离目录执行。58 条断言通过，随后封装过程缺少 Phase 26 正式 manifest，进程退出 1。保留 regression_01 的部分结果和日志。第二次仅补齐两个原始父 manifest，五份源码逐字节一致，无病例数据副本，regression_02 退出 0。临时镜像路径只描述当时执行位置，重建所需输入详见 29_1_context.json。
2. synthetic_unit_02 的 G-01 在新增误差定位时缺少清单维度名称，无法解包三个坐标。该轮 123/124。验证器加入清单位置、对比及指标轴，03 与 04 两次均为 124/124。
3. preflight_01 的八份诊断已一致。新模块将 29.2 的资格状态字符串误作计数字典，报 TypeError 并中止。修复后从独立的 historical_reuse_eligibility.json 读取计数并交叉核对原状态。04 版统计测试与两组面板全部重跑，preflight_02 退出 0。保留两次预检。

统计中间版本的源码快照见 final_audit_01/*.before。成功的 01、03、04 版中两个面板的配对表、优先行、分布及索引指纹逐字节相同。错误修复未改变估计量、抽样参数或容差。

## 运行环境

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

Python 3.10.0，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3。NumPy 与原始批准版本一致。CPU 为 Intel64 Family 6 Model 198 Stepping 2, GenuineIntel，24 个逻辑处理器。耗时单位为秒，嵌套计时不重复累加。进程树峰值内存未可靠采集，标记 NOT_MEASURED。完整统计运行不包含合成调度计算耗时，调度计入 29.2 回归。

## Git 版本与输出保护

运行前核验了 29.2.G 真实回执。运行期间对新增源码和报告按文件登记原始字节 SHA-256，保持 29_repository_continuity.verify_version 的祖先、每条提交边、登记内容、分支、索引及工作树要求。开发登记只覆盖本轮本地文件。两份历史未跟踪文件仍按原登记核验字节，未载入为研究数据。受控输出由现有忽略规则保护。未增设分享、暂存或提交授权。

旧 manifest 与工作树的原始逐字节检查仍如实保留 .gitignore 这项已知差异。verified_inputs.protection_passed 为旧严格路径的 False。P29.2-CONFIG-001 对已批准字节及 11 个登记预测文件核对索引和本地指纹，最终路径为 PASS_AUTHORISED_CHANGE。未授权变化为 0。

开发时的 workspace 仅登记当时已有的两份代码和上一阶段结项记录。完整报告落盘后再登记全部八份文件并复核版本，不修改开发时的证据。每个运行目录拒绝重用。人工结果与正式输入预检分开。无 Git 写入，无部署或真实研究执行授权。

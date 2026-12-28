# Phase 29.4 · Smoke 执行报告

**SMOKE_SYSTEM_VALIDATION_ONLY**

本地系统验收记录。每层仅两份清单，结果不得用于模型排名、论文推断或正式实验。

## 执行范围与来源

下文运行目录均相对 `Unified_Dataset/outputs/scheduling/phase29_system/`。 经独立审批核验，命令 real_smoke_01 退出码 0。48 个完整单元，未重试、未换样。完整键在受控选择文件中。执行前的批准证据见 [测试协议](Phase_29_4_smoke_test_protocol.md)。

| 模型 | 记录 | 新求解 | 新回放 | 归档映射 |
| --- | --- | --- | --- | --- |
| P0 | 16 | 16 | 16 | 0 |
| P1 | 16 | 0 | 0 | 16 |
| P2 | 16 | 16 | 16 | 0 |

32 次新求解全部 optimal，失败 0，最大新 MIP Gap 为 0。同计划复用 0，历史验证性 Replay 0。384 条病例、144 条房间、48 条求解或来源诊断，24 对预算核验完整。模型负荷分层相对原 P1 的 24 个模型清单组合中，20 个同层、3 个下移、1 个上移。全部保留原始分析层。

## 诊断与封存

SciPy 在 32 次调用中均提示 `mip_feasibility_tolerance` 不在包装器识别选项内，原样转交 HiGHS。没有关闭提示或修改参数。实际原文逐条保存在 `smoke_execution_01/solver_diagnostics.csv`。独立算术和最优性证据均达标。目标函数最大重建误差为 0，最大目标与对偶界绝对差为 1.13686837722e-10。独立验证与求解状态分列。

Python 3.10.0，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3，HiGHS 1.8.0。Intel64 Family 6 Model 198 Stepping 2, GenuineIntel，24 个逻辑 CPU。未可靠测量峰值内存。

- 锁定及重新预检 23.702 秒，单独审批核对 11.669 秒。
- 实际 Smoke 命令含版本、输入与最终保护复核共 18.234 秒。32 次求解计时累计 1.100 秒。以下分段嵌在该命令内，不能再累加到总时间。

| 内部阶段 | 秒 |
| --- | --- |
| scheduling | 1.3279 |
| statistics | 0.1798 |
| verification | 0.2271 |

| 文件或目录下的 manifest | SHA-256 |
| --- | --- |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_preflight_01/manifest.json | 338d30cee5b8313f0c935ef23acba2354356b3a340d89464d676bb5d78724ef6 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_execution_01/manifest.json | 115ad94a6c40fe751c47829f7e2d9db9c882778f6ed7dfdce93b811eb4c98151 |
| Unified_Dataset/outputs/scheduling/phase29_system/smoke_statistics_01/manifest.json | d62dfa705762049c34b5d50997885820068c6b261216c2c36979fe9b61d73e9b |
| Unified_Dataset/outputs/scheduling/phase29_system/independent_validation_01/manifest.json | cf862333c536f8f1b1153ea48fc89e1d9d3e66beebf92f77190b37241ee74efa |

所有真实病例、房间、清单、诊断和抽样数组均只保存在受控输出位置。本报告不展示运营效果。

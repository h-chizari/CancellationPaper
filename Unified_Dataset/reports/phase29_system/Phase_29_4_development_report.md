# Phase 29.4 · 联合系统开发与回归

**SMOKE_SYSTEM_VALIDATION_ONLY**

本地系统验收记录。每层仅两份清单，结果不得用于模型排名、论文推断或正式实验。

## 变更范围

下文运行目录均相对 `Unified_Dataset/outputs/scheduling/phase29_system/`。 新增 `Unified_Dataset/scripts/29_validate_model_scheduling_system.py`，仅限本地。其 SHA-256 为 `8340a350ecc0bedab56bcdefe0d2ea09dd8c7f6dee56e5f062b15c737eae17c8`。六个原始研究模块和版本辅助模块均未编辑。29.3 八份文件只改变跟踪状态。

Peter 对兼容性问题的回复为“批准本地适配，保持原 8 份文件不变，验证通过后继续”。原始预检不识别提交后的工作区，因此由联合入口验证完整父子回执、登记的局部源码和结项记录，并复用旧模块的来源、诊断、统计配置和历史核验。原入口仍保持原限制。

## 版本与接口

- `--preflight-only` 分别执行版本、调度、统计只读核验。提交前后已操作的版本保存在 `final_audit_01/29_validate_model_scheduling_system.py.adapter.before`。其至最终版本新增 46 个函数，原预检函数 AST 未改。
- `--run-system-tests` 仅使用人工清单。先生成 16 条模拟归档，再求解 32 条人工 P0/P2，核验归档映射、回放、统计和落盘重读。原框架无相同计划缓存执行接口，未新增缓存。
- `--lock-smoke` 校验前置条件、原始资产和历史候选，封存固定选择。`--verify-approval-only` 校验外部批准记录与锁定输入，不执行求解。`--run-smoke` 使用独占输出位置，只有一次实际授权。没有正式 Validation 或 Test 入口。报告形成后工作区扩大，后续核验使用独立登记，不得重放已消费的运行。
- 原始命令、退出码及耗时在 `final_audit_01/runtime_diagnostics.csv`。逐行差异、源码快照、AST 变化和来源清单见同目录的 `adapter_to_final.diff`、`synthetic_fix.diff`、`module_versions.json`、`code_change_inventory.csv`。门禁用哈希绑定真实授权，不把哈希视为授权主体证明。

## 回归及失败记录

| 组别 | 通过 | 失败 | 秒 |
| --- | --- | --- | --- |
| 24 | 8 | 0 | 3.386 |
| 25 | 7 | 0 | 1.697 |
| 26 | 13 | 0 | 3.251 |
| 29_1 | 58 | 0 | 2.998 |
| 29_2 | 162 | 0 | 24.485 |
| 29_3 | 124 | 0 | 2.836 |

回归 372/372，29.1 使用隔离副本中的五份字节一致源码和两份父 Manifest，不含研究病例。回归含人工拟合 6 次、人工 MILP 与 Replay 各 28 次。独立回归结果见 `regression_01/regression_test_results.csv`。

首轮 synthetic_system_01 在保存验证摘要时，文件标签 scheduling 与内部误差键 schedule 不同，触发 KeyError，退出码 1。该轮已执行 48 次人工求解、48 次回放和一组 240 万项估计及复算，保留原始文件。只修改新模块 integrated 的键映射，数值、容差和门禁均未变。在 synthetic_system_02 重跑，退出码 0，8 项正向、44 项拒绝测试全部通过。两轮共 96 次人工求解和 96 次人工回放，加回归累计各 124 次。联合测试覆盖重复清单号、版本、权限、篡改、预算、历史、求解、回放、统计和发布失败。详见最终目录中的 synthetic_system_test_results.csv 与 negative_test_results.csv。Git 负例在联合层使用模拟状态，真实版本链由版本模块独立验证，29.2 回归另含临时仓库测试。

# 研究进度与剩余任务

更新日期 · 2026-12-14

| 阶段 | 状态 | 验收证据或后续动作 |
|---|---|---|
| Phase 24 核心敏感性分析 | **Completed** | 脚本验收 24/24 项通过。完整实验覆盖 200 组、1,600 对、3,200 条运行，全部 MILP 达到最优性标准，配对与来源校验通过。四项指标的总体、分场景和分批次结果已进入论文记录。 |
| Phase 25 扩展敏感性分析 | **Completed** | Capacity 与 Sequencing 的系统验收 18/18 通过。完整运行、统计核验、事后开台分解及综合论文记录均已完成。 |
| Patient Feature Approval（患者特征审批） | Pending | 确认可用特征、适用人群及数据可用时点，并完成审批。 |
| P2 Patient-enriched Prediction | Pending | 经患者特征审批后开展模型开发。 |
| Prediction Robustness Analysis | **Completed** | Phase 26.0–26.5 已完成设计审查、预测与配对统计模块、系统 Smoke 验收、正式验证集实验及论文结果归档。正式实验覆盖 10 个评价单元、79,370 条累计预测评价记录、15 项对比和 75 项逐项区间。 |
| Prediction Model Scheduling Sensitivity | Pending | 评估预测模型选择对排程表现的敏感性。 |
| Final Prediction Model Selection | Pending | 依照后续预先约定的验证标准完成。 |
| Final Validation Scheduling | Pending | 用最终选定模型完成验证集排程，供实验协议冻结前复核。 |
| Experimental Protocol Freeze | Pending | 明确主要终点、比较规则、多重比较方案和测试流程后冻结。 |
| Held-out Test Evaluation | Pending（未启动） | 在最终实验协议冻结后执行。 |
| Final Manuscript Integration | Pending | 将最终模型、验证排程及 held-out 结果与现有研究记录整合。 |

**进度合计。** 本表共 11 项，已完成 3 项，待完成 8 项。

**阶段判断。** P1 阶段预定的五类调度结构敏感性分析已结束。Phase 26.0 完成设计审查，26.1 实现预测模块，26.2 实现患者级配对统计，26.3 完成系统验收，26.4 完成正式预测稳健性实验，26.5 完成论文结论、四组图件和可追溯结果归档。预测模型调度敏感性及 Final Validation Scheduling 均待开展，最终模型与实验协议待确认，最终测试评价尚未启动。

[Phase 24 论文结论](Phase_24_sensitivity_manuscript_conclusions.md) · [Phase 25 论文结论](Phase_25_extended_sensitivity_manuscript_conclusions.md) · [综合研究结论](Scheduling_sensitivity_integrated_conclusions.md) · [Phase 25 验收](../outputs/scheduling/phase25_acceptance/validation_report.md) · [Phase 25 实验摘要](../outputs/scheduling/phase25_execution/summary.md)

[Phase 26 论文结论](Phase_26_prediction_robustness_manuscript_conclusions.md) · [Phase 26 完整区间索引](Phase_26_prediction_robustness_interval_inventory.md) · [Phase 26 归档清单](Phase_26_deliverable_archive_manifest.json)

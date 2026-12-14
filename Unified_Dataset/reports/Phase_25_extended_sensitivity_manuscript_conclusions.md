# Phase 25 Extended Scheduling Sensitivity — Manuscript Conclusions

研究记录 · 2026-12-14 · P1 验证集 · 探索性分析

## 中文研究总结

**容量变化明显改变了绝对加班的计量结果，排序变化则改变了实际运营指标之间的权衡。** 以统一 480 分钟阈值重算后，420 和 540 分钟配置下两种策略自身的加班变化均缩小，区间均包含 0。固定两种策略各自的最优分房后，LPT 的总开台延迟策略差为 **+39.50 分钟 [14.67, 65.37]**，相对 Input Order 扩大 **+39.31 [15.58, 62.82]**。事后分解表明，这一差值扩大在数值上主要对应计划开台时间之差的变化。SPT 下 Case-specific Buffer 的平均实际开台时间较早，但该策略差相对基准的扩大区间包含 0。

本轮验证了两个阶段的实验与统计 manifest 及其 CSV 哈希。Phase 24 包含 3,200 条运行、25,600 条病例明细和 9,600 条房间明细；Phase 25 包含 2,000 条分析记录、16,000 条病例明细和 6,000 条房间明细。Phase 25 的 400 条归档基准与 Phase 24 基准逐键匹配，核对字段最大差为 2.27 × 10⁻¹³ 分钟。两阶段的病例与房间汇总及延迟恒等式最大核对差为 4.55 × 10⁻¹³ 分钟，逐清单效应最大核对差为 1.14 × 10⁻¹³ 分钟。Phase 25 的新增运行由 800 次成功且认证最优的 MILP 调用和 800 次使用归档分房的排序回放组成，最大新增 MIP gap 为 6.30 × 10⁻¹¹。本轮仅使用其保存结果。

### Capacity Sensitivity

基于已存明细独立复算了 **1,560 条**归档总体、分层和补充估计及其区间，最大差为 5.68 × 10⁻¹⁴ 分钟。

策略差定义为 **Fixed Buffer − Case-specific Buffer**，正值对应 Case-specific Buffer 指标更低。相对基准变化为当前策略差减去基准策略差。策略自身变化为当前指标减去同策略基准指标，负值表示该策略指标降低。所有总体表格每格含 200 组清单，按批次和原始场景等权。方括号为 10,000 次清单配对、分层 Bootstrap 的逐项 95% 百分位区间，seed 42，单位分钟。

- **主要指标实际总加班。** 在 420、480、540 分钟容量下，策略差分别为 **+2.07 [−8.86, 13.00]、+3.69 [−7.35, 14.93]、−2.40 [−12.71, 8.05]**。两档非基准容量的策略差变化也均包含 0。因此，观察到容量档位间加班策略差的方向变化，数据对差异大小仍有较大不确定性。
- **其它运营指标。** 420 与 540 分钟下，总开台延迟策略差相对基准分别增大 **+22.06 [3.15, 42.26]** 和 **+18.68 [2.02, 36.56]**。540 分钟下，平均实际开台时间策略差相对基准增大 **+2.73 [0.29, 5.29]**。两档容量下实际 makespan 的策略差及其基准变化区间均包含 0。
- **加班阈值与日程变化。** 对同一套实际房间完工时间，采用配置容量时，420 分钟档两策略自身加班较基准分别增加 **173.83 和 175.45** 分钟；540 分钟档分别减少 **155.83 和 149.74** 分钟。统一到 480 分钟阈值后，对应变化为 **+2.71、+5.76、−2.53、+2.88** 分钟，四个区间均包含 0。420、540 分钟的加班策略差在两口径下分别保持正、负方向，区间均包含 0。配置容量口径的绝对变化可按算术拆为同一完工时间上的阈值差与同一 480 分钟阈值上的完工时间差。后者保留容量调整引起的重新分房、开台重算和回放变化。本设计无法将这些环节识别为独立因果效应。
- **负载迁移。** 420 分钟下，80 组原 Ordinary 转为 Overloaded，55 组原 Overloaded 高于原区间。540 分钟下，31 组原 Ordinary 低于原区间，85 组原 Overloaded 转为 Ordinary。以原始场景分组后，容量档位下四个指标的总体 Workload Interaction 区间均包含 0。迁移小组的描述性结果不单调。例如 420 分钟的原 Overloaded 中，45 组仍落在 Overloaded 时加班策略差为 −2.39，55 组跨至区间上方时为 +5.27。迁移由同一 P50 负载及容量阈值定义，组间病例构成不同，这些描述性均值没有作因果或确认性解释。

![Capacity sensitivity](Phase_25_capacity_sensitivity.png)

![Configured versus common 480-minute overtime threshold](Phase_25_overtime_threshold_comparison.png)

**统一阈值对照。** 单位分钟，均值 [逐项 95% CI]，每格 200 组。策略差、相对基准变化及策略自身变化使用各自的方向定义。

| Capacity | Contrast | Configured threshold | 480-min threshold |
| --- | ---: | ---: | ---: |
| Baseline | Policy Effect | +3.69 [-7.35, +14.93] | +3.69 [-7.35, +14.93] |
| Baseline | Sensitivity Effect | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Baseline | Fixed Buffer absolute change | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Baseline | Case-specific Buffer absolute change | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Capacity 420 | Policy Effect | +2.07 [-8.86, +13.00] | +0.64 [-10.23, +11.38] |
| Capacity 420 | Sensitivity Effect | -1.62 [-14.27, +10.87] | -3.05 [-15.43, +9.24] |
| Capacity 420 | Fixed Buffer absolute change | +173.83 [+165.11, +182.78] | +2.71 [-6.07, +11.74] |
| Capacity 420 | Case-specific Buffer absolute change | +175.45 [+168.17, +182.69] | +5.76 [-0.90, +12.48] |
| Capacity 540 | Policy Effect | -2.40 [-12.71, +8.05] | -1.72 [-11.79, +8.57] |
| Capacity 540 | Sensitivity Effect | -6.09 [-16.69, +4.41] | -5.41 [-15.46, +4.28] |
| Capacity 540 | Fixed Buffer absolute change | -155.83 [-165.24, -146.43] | -2.53 [-10.84, +5.79] |
| Capacity 540 | Case-specific Buffer absolute change | -149.74 [-157.57, -141.87] | +2.88 [-3.73, +9.36] |

### Sequencing Sensitivity

- **LPT。** 总开台延迟 Policy Effect 为 **+39.50 [14.67, 65.37]**，Sensitivity Effect 为 **+39.31 [15.58, 62.82]**。两种策略自身的总延迟分别较 Input Order 增加 **+55.05 [29.23, 81.82]** 和 **+15.74 [−4.75, 34.93]**。较大的策略差反映两种策略的变化幅度不同。LPT 下实际 makespan 策略差为 −5.80 [−17.43, 5.69]，相对基准的变化为 **−8.57 [−16.92, −0.15]**。加班和平均实际开台时间的策略差及其相对基准变化区间均包含 0。
- **SPT。** 平均实际开台时间 Policy Effect 为 **+2.57 [0.26, 4.89]**，相对基准变化为 **+1.98 [−1.32, 5.20]**。两策略自身较 Input Order 分别提前 **24.46** 和 **26.43** 分钟。两策略总延迟分别减少 **53.97** 和 **38.23** 分钟，实际总加班分别增加 **33.70** 和 **17.37** 分钟，实际 makespan 分别增加 **13.88** 和 **8.66** 分钟。各项自身变化的逐项区间均排除 0。SPT 的加班策略差为 **+20.02 [9.39, 30.92]**，相对基准变化为 **+16.33 [3.76, 28.50]**。因此，两策略均可出现更早开台和更少延迟，同时承受更高加班和更长 makespan。SPT 的总延迟与 makespan 策略差及其基准变化的区间均包含 0。

![Sequencing sensitivity](Phase_25_sequencing_sensitivity.png)

### Phase 25 完整总体对比

**Policy Effect，Fixed Buffer − Case-specific Buffer。**

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
| --- | ---: | ---: | ---: | ---: |
| Baseline | +3.69 [-7.35, +14.93] | +0.19 [-16.47, +16.92] | +0.59 [-1.86, +3.12] | +2.78 [-9.52, +14.80] |
| Capacity 420 | +2.07 [-8.86, +13.00] | +22.25 [+4.07, +41.43] | +2.70 [-0.10, +5.54] | +3.10 [-8.25, +14.36] |
| Capacity 540 | -2.40 [-12.71, +8.05] | +18.87 [+0.22, +38.48] | +3.32 [+0.59, +6.24] | +3.34 [-8.90, +15.30] |
| SPT | +20.02 [+9.39, +30.92] | -15.55 [-32.37, +0.96] | +2.57 [+0.26, +4.89] | +7.99 [-5.10, +21.00] |
| LPT | -7.16 [-16.88, +2.55] | +39.50 [+14.67, +65.37] | +1.48 [-1.74, +4.86] | -5.80 [-17.43, +5.69] |

**Sensitivity Effect，当前策略差 − Input Order / 480 分钟共享基准的策略差。**

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Capacity 420 | -1.62 [-14.27, +10.87] | +22.06 [+3.15, +42.26] | +2.11 [-0.94, +5.25] | +0.32 [-12.13, +13.05] |
| Capacity 540 | -6.09 [-16.69, +4.41] | +18.68 [+2.02, +36.56] | +2.73 [+0.29, +5.29] | +0.56 [-9.60, +10.83] |
| SPT | +16.33 [+3.76, +28.50] | -15.73 [-37.79, +6.16] | +1.98 [-1.32, +5.20] | +5.21 [-3.16, +13.57] |
| LPT | -10.85 [-23.61, +1.42] | +39.31 [+15.58, +62.82] | +0.89 [-2.54, +4.26] | -8.57 [-16.92, -0.15] |

**Absolute Operational Change，同一策略当前结果 − 基准结果。**

| Configuration | Policy | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | Fixed Buffer | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Baseline | Case-specific Buffer | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Capacity 420 | Fixed Buffer | +173.83 [+165.11, +182.78] | +9.48 [-5.59, +25.25] | +0.91 [-1.23, +3.13] | +3.80 [-4.51, +12.24] |
| Capacity 420 | Case-specific Buffer | +175.45 [+168.17, +182.69] | -12.57 [-23.99, -2.32] | -1.20 [-3.12, +0.66] | +3.48 [-5.21, +12.17] |
| Capacity 540 | Fixed Buffer | -155.83 [-165.24, -146.43] | +15.16 [+0.42, +30.96] | +1.87 [-0.07, +3.96] | +3.88 [-4.55, +12.50] |
| Capacity 540 | Case-specific Buffer | -149.74 [-157.57, -141.87] | -3.51 [-12.21, +5.12] | -0.87 [-2.41, +0.72] | +3.32 [-1.58, +8.30] |
| SPT | Fixed Buffer | +33.70 [+22.05, +45.65] | -53.97 [-77.93, -32.31] | -24.46 [-28.22, -20.95] | +13.88 [+7.19, +20.71] |
| SPT | Case-specific Buffer | +17.37 [+5.27, +29.06] | -38.23 [-62.45, -14.74] | -26.43 [-30.90, -22.15] | +8.66 [+2.03, +15.23] |
| LPT | Fixed Buffer | -18.92 [-31.93, -5.93] | +55.05 [+29.23, +81.82] | +24.23 [+20.10, +28.47] | -12.22 [-19.74, -4.55] |
| LPT | Case-specific Buffer | -8.07 [-20.73, +4.51] | +15.74 [-4.75, +34.93] | +23.34 [+19.45, +27.32] | -3.65 [-10.54, +3.67] |

### 事后探索性机制分析：计划开台与实际开台

按每个病例列表、配置及策略，从已存病例逐例汇总计划开台（P）、实际开台（A）与总延迟（D）。所有组均验证 **D = A − P**。表中 Δ 为 Fixed Buffer − Case-specific Buffer，δ(Δ) 为该差值相对 Input Order 的变化。每组 8 例，因此开台总和差除以 8 即平均开台时间差。分解中的总和单位为每组病例累计分钟。分量用同一组重采样索引联合重采样；置信区间端点应从差值的重采样分布取得。

| Order | Contrast | Planned starts sum | Actual starts sum | Total start delay |
| --- | ---: | ---: | ---: | ---: |
| Baseline | Policy Effect | +4.54 [-7.29, +16.65] | +4.73 [-14.89, +24.98] | +0.19 [-16.47, +16.92] |
| SPT | Policy Effect | +36.10 [+28.68, +43.63] | +20.55 [+2.08, +39.13] | -15.55 [-32.37, +0.96] |
| SPT | Sensitivity Effect | +31.55 [+17.48, +45.75] | +15.82 [-10.55, +41.57] | -15.73 [-37.79, +6.16] |
| SPT | Fixed Buffer absolute change | -141.69 [-158.02, -126.19] | -195.66 [-225.75, -167.57] | -53.97 [-77.93, -32.31] |
| SPT | Case-specific Buffer absolute change | -173.25 [-194.37, -152.42] | -211.48 [-247.22, -177.23] | -38.23 [-62.45, -14.74] |
| LPT | Policy Effect | -27.68 [-35.04, -20.43] | +11.82 [-13.96, +38.86] | +39.50 [+14.67, +65.37] |
| LPT | Sensitivity Effect | -32.22 [-45.95, -18.92] | +7.09 [-20.33, +34.05] | +39.31 [+15.58, +62.82] |
| LPT | Fixed Buffer absolute change | +138.77 [+122.51, +156.10] | +193.82 [+160.83, +227.79] | +55.05 [+29.23, +81.82] |
| LPT | Case-specific Buffer absolute change | +170.99 [+149.66, +193.36] | +186.73 [+155.60, +218.58] | +15.74 [-4.75, +34.93] |

LPT 下，ΔP = −27.68、ΔA = +11.82，对应 ΔD = +39.50。相对基准，δ(ΔP) = −32.22 [−45.95, −18.92]，δ(ΔA) = +7.09 [−20.33, 34.05]，因此 **δ(ΔD) = +7.09 − (−32.22) = +39.31**。平均计划开台差的变化为 −4.03 分钟，平均实际开台差的变化为 +0.89 分钟。**在这一事后数值分解中，计划时间项贡献较大**。同时，两种策略自身的实际开台都比 Input Order 晚。SPT 的 δ(ΔP) = +31.55 [17.48, 45.75]，δ(ΔA) = +15.82 [−10.55, 41.57]，抵消后 δ(ΔD) = −15.73 [−37.79, 6.16]。计划和实际开台时间在回放规则下相互耦合，这些结果是恒等式分解，机制上的独立作用仍未识别。

![Post hoc start-delay accounting decomposition](Phase_25_start_delay_decomposition.png)

### 跨批次及原始负载稳定性

按原始场景等权汇总，Reference 与 Independent 的 Policy Effect 点估计在 **14/20** 项同向，非基准 Sensitivity Effect 在 **11/16** 项同向。LPT 的延迟策略差在 Reference 为 **+42.01 [10.51, 75.57]**，在 Independent 为 **+36.99 [−0.23, 78.65]**；两批相对基准变化分别为 **+43.54 [10.68, 77.55]** 和 **+35.08 [3.59, 70.04]**。容量结果更依赖批次。例如 540 分钟的总延迟策略差在 Independent 与 Reference 的直接差为 **−43.21 [−82.08, −6.41]**。SPT 加班策略差两批点估计均为正，但直接差为 **−21.26 [−43.00, −0.18]**。批次直接比较采用两批原始场景内独立重采样，定义为 Independent − Reference。

把 Ordinary、Overloaded 和等场景汇总的批次直接对比全部计入，Phase 25 主要指标中，Policy Effect 有 **8/60**、非基准 Sensitivity Effect 有 **9/48**、Fixed 与 Case-specific 各自的绝对变化分别有 **4/48** 和 **6/48** 项逐项区间排除 0。原始 Workload Interaction 的总体对比中仅 **1/20** 项排除 0，即共享基准下平均开台时间 **−5.17 [−10.09, −0.27]**，其余 16 个非基准负载对比均包含 0。两批的 20 个负载对比仅 **9/20** 同向。原始 Overloaded 与 Ordinary 的策略差在归档表和综合结果总表中按四个层完整列出，调整后标签仅作迁移描述。

总体合并的 Phase 25 逐项区间排除 0 的数量为：Policy Effect **6/20**；Sensitivity Effect **6/16**；Fixed 自身变化 **11/16**；Case-specific 自身变化 **8/16**。分母排除基准自身差这一结构零值。完整结果表和区间清单包含各批次、场景、总体、直接批次差、统一阈值及机制分解的所有逐项区间与相应分母。方向相同或区间包含零均不足以确立等效。 [完整综合结果表](Scheduling_sensitivity_integrated_results.csv) · [区间清单及完整分母](Scheduling_sensitivity_interval_inventory.md) · [迁移分组描述](Phase_25_capacity_migration_descriptive.csv)

**Workload Interaction 总体结果，原始 Overloaded 策略差 − 原始 Ordinary 策略差。**

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
| --- | ---: | ---: | ---: | ---: |
| Baseline | -1.41 [-24.33, +21.33] | -27.58 [-61.28, +5.47] | -5.17 [-10.09, -0.27] | +3.24 [-21.43, +26.82] |
| Capacity 420 | -0.50 [-22.24, +21.33] | -12.58 [-49.55, +25.40] | -4.34 [-9.82, +1.31] | +16.71 [-5.47, +39.19] |
| Capacity 540 | -8.25 [-29.07, +12.46] | -5.48 [-42.43, +32.28] | -4.37 [-9.85, +1.20] | -2.38 [-26.75, +21.28] |
| SPT | +11.54 [-10.18, +33.30] | -24.83 [-59.02, +8.54] | -4.54 [-9.27, +0.16] | +4.00 [-22.21, +29.85] |
| LPT | +10.41 [-9.13, +30.12] | +4.62 [-45.76, +57.37] | +1.49 [-5.02, +8.29] | +3.95 [-19.23, +27.06] |

## Methodology

We extended the P1 validation-only scheduling analysis using two patient-disjoint cohorts of 100 frozen lists each, with 50 originally ordinary and 50 originally overloaded lists per cohort and eight cases per list. The shared archived baseline used three operating rooms, 480 minutes per room, a 20-minute turnover time, a balance weight of 0.1, input order within each room, and λ = 0.4. The capacity analysis changed the planning and replay capacity to 420 or 540 minutes and reoptimised room assignments. The sequencing analysis retained each buffer policy's own archived optimal room assignment and rebuilt contiguous plans using ascending (SPT) or descending (LPT) P50, with original case order breaking ties. Accordingly, sequencing generated new schedules and replays during Phase 25.4 without new MILP solves. Both policies allocated the same total uncertainty buffer. Realised replay used observed case durations and disallowed starts earlier than planned. A supplementary overtime calculation applied a common 480-minute threshold to the same realised room finish times.

We evaluated list-paired Fixed Buffer minus Case-specific Buffer differences for actual overtime, total start delay, mean actual start and actual makespan. Changes in policy differences and within-policy absolute changes were paired against the archived baseline. Workload interaction was defined as the difference between the policy effect in the original overloaded and ordinary strata. Independent-minus-Reference contrasts used separate cohort-by-scenario resamples. Intervals were pointwise 95% percentile intervals from 10,000 bootstrap replicates using seed 42, with common complete lists, shared indices across configurations, and equal weighting of cohorts and original scenarios for pooled estimates. For the post hoc accounting analysis we computed the sum and mean of planned and actual starts from saved case-level records. The difference in summed actual starts minus summed planned starts reproduced total start delay. All further analyses in Phase 25.5 used archived outputs.

## Results

Phase 25 contributed 1,600 new records and reused 400 archived baseline records, yielding 1,000 complete policy pairs. Actual overtime policy contrasts at 420, 480 and 540 minutes were 2.07, 3.69 and −2.40 minutes, respectively. All three pointwise intervals included zero, as did the changes in overtime policy contrasts relative to baseline. The capacity changes increased the total start delay policy contrast by 22.06 minutes (95% CI, 3.15 to 42.26) at 420 minutes and by 18.68 minutes (2.02 to 36.56) at 540 minutes. The large within-policy overtime changes observed under configured thresholds were much smaller under a common 480-minute threshold. Capacity adjustments moved 135 lists to a different predicted workload category at 420 minutes and 116 at 540.

For LPT, the total start delay policy difference was 39.50 minutes (14.67 to 65.37), and its change from baseline was 39.31 minutes (15.58 to 62.82). In the post hoc decomposition, the actual-start-sum contrast changed by 7.09 minutes (−20.33 to 34.05), while the planned-start-sum contrast changed by −32.22 minutes (−45.95 to −18.92). SPT yielded a mean actual start policy difference of 2.57 minutes (0.26 to 4.89) and a change from baseline of 1.98 minutes (−1.32 to 5.20). Both policies had lower mean actual starts and total start delay under SPT than under input order, alongside higher overtime and longer makespan. Cohort directions agreed for 14 of 20 pooled-by-scenario policy contrasts and 11 of 16 non-baseline sensitivity contrasts. Only the shared baseline mean-start workload interaction had a pooled interval excluding zero among the 20 Phase 25 workload contrasts.

## Discussion

The main capacity finding was the dependence of absolute overtime on the reporting threshold. Capacity also changed the overtime and idle-time terms in the MILP objective and could lead to new room assignments and start times. The common-threshold analysis held the measurement threshold constant while retaining those realised schedule differences. It provides a descriptive separation, with causal effects of the individual steps remaining unresolved. Capacity-related delay contrasts also varied in magnitude across cohorts, including several direct differences with pointwise intervals excluding zero.

Sequencing effects were visible even when each policy's room assignment remained fixed. LPT showed a larger buffer-policy gap in measured delay relative to input order. The gap increase was accounted for primarily by a change in the contrast in planned start times. Both policies started later in absolute terms under LPT, so the relative delay difference does not establish an overall acceleration of the schedule. Under SPT, earlier starts coexisted with greater overtime and longer makespan for both policies. These examples make it important to report both absolute outcomes and paired policy differences. Workload patterns merit caution because they changed with the outcome, configuration and cohort, and reclassification by nominal capacity additionally changes the composition of the adjusted workload groups.

## Limitations

- OFAT effects are conditional on the shared settings and leave combined capacity, sequence, turnover, balance and allocation interactions unresolved. Matching within-policy assignments across sequencing rules controls changes in room membership, while policy-specific baseline assignments can still differ from one another.
- The post hoc decomposition is an accounting identity. Realised starts are mechanically coupled to planned starts under replay, and the decomposition does not identify mediated or causal effects. The common overtime threshold is descriptive and was applied to saved room finish times.
- The 95% intervals are pointwise, without multiplicity adjustment, and the outcomes and contrasts are correlated. Intervals including zero leave uncertainty about practical differences, and agreement in point-estimate direction leaves uncertainty about between-cohort heterogeneity.
- The Reference cohort previously contributed to λ selection. Both cohorts come from the same validation data source, and the shared baseline is one reused result. The case lists are synthetic operating sessions assembled from observed cases. Replay uses fixed turnover and observed durations, with no early starts. These constraints limit external validation and operational generalisation.

## 完整来源

[600 条清单级开台分解](Phase_25_start_delay_list_level.csv)

[Phase 25 执行汇总](../outputs/scheduling/phase25_execution/summary.md) · [实验 manifest](../outputs/scheduling/extended_sensitivity/manifest.json) · [统计 manifest](../outputs/scheduling/extended_sensitivity_statistics/manifest.json) · [Phase 25 验收](../outputs/scheduling/phase25_acceptance/validation_report.md) · [开台分解明细](Phase_25_start_delay_decomposition.csv) · [Phase 24 论文结论](Phase_24_sensitivity_manuscript_conclusions.md) · [综合研究结论](Scheduling_sensitivity_integrated_conclusions.md)

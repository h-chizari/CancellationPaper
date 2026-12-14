# Phase 24 Scheduling Sensitivity — Manuscript Conclusions

研究记录 · 2026-12-14 · P1 验证集 · 探索性分析

## 中文实验结果总结

**Turnover 和 Balance Weight 的敏感性主要出现在开台时点指标。** 与共享基准相比，10 分钟 turnover 和 0.25、0.5 两档平衡权重均扩大了 Case-specific Buffer 在总开台延迟和平均实际开台时间上的相对有利差值，逐项 95% CI 均高于 0。实际总加班和实际 makespan 的 7 个非基准对比中，置信区间均包含 0。固定分配下观察到三项有利的策略内对比，但四项相对基准的变化均有较大不确定性。负载与策略表现的关系因指标、配置和批次而异，较适合保留为待检验假设。

实验覆盖 200 组原有验证病例列表、8 个去重配置、1,600 对策略比较和 3,200 条排程运行。2,800 次 MILP 均达到最优性检查，另有 400 次固定分配回放，无失败。两批各 800 名患者，重叠为 0。全部配对通过等缓冲预算、总计划工作量和来源完整性检查。以下差值均以分钟计，正值的含义随比较类型标明。总体结果按批次和原始场景等权。区间为 10,000 次分层配对 Bootstrap 的逐项 95% 百分位区间，随机种子为 42。

### Turnover 与 Balance Weight 对策略差值的影响

- **Turnover。** 从 20 分钟改为 10 分钟时，策略差的变化在总开台延迟为 **+20.91 [2.86, 40.14]**，在平均实际开台时间为 **+3.38 [0.57, 6.30]**。0 和 30 分钟的四项基准对比均包含 0，各档点估计也未形成单调曲线。因此，当前证据集中在 10 分钟配置及两项开台时点指标。
- **Balance Weight。** 从 0.1 提高到 0.25 或 0.5 时，总开台延迟差分别扩大 **+28.68 [13.09, 45.70]** 和 **+24.03 [9.03, 40.74]**，平均实际开台时间差分别扩大 **+3.79 [1.52, 6.19]** 和 **+3.36 [0.90, 5.93]**。权重为 0 时，总延迟变化为 +17.39 [−4.24, 39.67]。0.5 下加班的策略差点估计为 −0.66 [−11.30, 10.37]，同时延迟差为 +24.22 [4.90, 43.79]，体现不同指标的权衡。数据中没有直接估计 0.25 与 0.5 的对比。
- **相对基准的证据范围。** 7 个非基准配置 × 4 项指标共 28 项总体对比。其中只有上述 6 项的逐项区间排除 0，全部集中在两个相关的开台时点指标。这里的“证据”指逐项区间，未做多重比较调整。

**表 1. 各配置的策略差。** Fixed Buffer − Case-specific Buffer。正值对应 Case-specific Buffer 指标更低。每格为均值差 [95% CI]，每格 200 组。

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
|---|---:|---:|---:|---:|
| Baseline | +3.69 [-7.35, +14.93] | +0.19 [-16.47, +16.92] | +0.59 [-1.86, +3.12] | +2.78 [-9.52, +14.80] |
| Turnover 0 min | +6.56 [-2.96, +16.11] | +6.85 [-8.61, +22.45] | +1.18 [-1.36, +3.73] | +5.17 [-5.37, +16.02] |
| Turnover 10 min | -1.24 [-12.01, +9.46] | +21.10 [+1.13, +41.47] | +3.97 [+0.98, +7.01] | +4.42 [-6.39, +15.23] |
| Turnover 30 min | +5.09 [-5.23, +15.47] | +14.25 [-5.93, +34.61] | +1.58 [-1.23, +4.54] | +6.71 [-3.70, +17.42] |
| Balance 0 | +6.90 [-3.12, +17.22] | +17.58 [-4.82, +39.76] | +3.02 [-0.20, +6.19] | +11.25 [-1.55, +23.95] |
| Balance 0.25 | +4.69 [-5.97, +15.63] | +28.87 [+8.88, +49.99] | +4.38 [+1.44, +7.45] | +5.79 [-4.91, +16.44] |
| Balance 0.5 | -0.66 [-11.30, +10.37] | +24.22 [+4.90, +43.79] | +3.95 [+1.11, +6.87] | +3.72 [-6.56, +14.07] |
| Fixed allocation | +8.84 [+4.68, +13.06] | +11.46 [+6.26, +17.06] | +1.83 [+1.00, +2.69] | +1.19 [-1.23, +3.67] |

**表 2. 相对共享基准的策略差变化。** 当前配置策略差 − 基准策略差。正值表示差值向有利于 Case-specific Buffer 的方向移动。零基准行由定义得到。

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
|---|---:|---:|---:|---:|
| Baseline | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Turnover 0 min | +2.87 [-8.58, +14.21] | +6.66 [-9.55, +23.53] | +0.59 [-1.95, +3.16] | +2.40 [-9.48, +14.99] |
| Turnover 10 min | -4.93 [-16.88, +6.92] | +20.91 [+2.86, +40.14] | +3.38 [+0.57, +6.30] | +1.64 [-10.15, +13.23] |
| Turnover 30 min | +1.40 [-8.24, +10.73] | +14.06 [-1.89, +31.11] | +0.98 [-1.56, +3.58] | +3.93 [-7.10, +15.78] |
| Balance 0 | +3.21 [-9.71, +15.88] | +17.39 [-4.24, +39.67] | +2.43 [-0.73, +5.67] | +8.47 [-4.99, +22.28] |
| Balance 0.25 | +1.00 [-9.48, +11.18] | +28.68 [+13.09, +45.70] | +3.79 [+1.52, +6.19] | +3.02 [-8.11, +14.37] |
| Balance 0.5 | -4.35 [-14.23, +5.62] | +24.03 [+9.03, +40.74] | +3.36 [+0.90, +5.93] | +0.95 [-9.77, +11.85] |
| Fixed allocation | +5.15 [-5.68, +15.86] | +11.27 [-4.04, +26.89] | +1.24 [-1.28, +3.75] | -1.58 [-13.42, +10.48] |

![Turnover and balance sensitivity curves for all four outcomes](Phase_24_sensitivity_curves.png)

*图 1. 横轴为 turnover 或 balance weight，纵轴为表 2 的相对基准变化。竖虚线标出共享基准。连线用于辨认已测试档位。*

![Paired policy differences and changes from baseline with 95% confidence intervals](Phase_24_paired_difference_intervals.png)

*图 2. 上排为各配置内策略差，下排为相对基准变化。两排回答不同的比较问题。*

### 固定分房及顺序后的表现

在 Fixed Allocation 内，Case-specific Buffer 的实际总加班、总开台延迟和平均实际开台时间较低，策略差依次为 **+8.84 [4.68, 13.06]、+11.46 [6.26, 17.06]、+1.83 [1.00, 2.69]**。这三项的区间在两批分别汇总后也均高于 0。实际 makespan 的策略差为 +1.19 [−1.23, 3.67]。对比 Optimised 基准时，四项策略差变化的区间均包含 0。例如加班差变化为 +5.15 [−5.68, 15.86]，所以仍无法确定固定分配会增大策略收益。

**表 3. 固定分配前后的绝对运营水平。** 同一 200 组清单的均值，单位为分钟。这里的水平变化为描述性对比，表 2 的区间对应策略差的变化。

| 分配 | 缓冲策略 | 实际总加班 | 总开台延迟 | 平均实际开台时间 | 实际 makespan |
|---|---|---:|---:|---:|---:|
| Optimised | Fixed Buffer | 548.21 | 165.26 | 233.84 | 783.22 |
| Optimised | Case-specific Buffer | 544.52 | 165.08 | 233.25 | 780.44 |
| Fixed Allocation | Fixed Buffer | 552.60 | 172.12 | 235.41 | 790.34 |
| Fixed Allocation | Case-specific Buffer | 543.76 | 160.66 | 233.57 | 789.15 |

Case-specific Buffer 固定分配后的总延迟描述性均值减少约 4.42 分钟，同时 makespan 增加约 8.70 分钟。两种策略在固定分配下的 makespan 均较长。在同一分房和顺序内仍可观察到策略差，说明重新分房并非出现这些差值的必要条件。固定分配仍允许两套计划时长产生不同的计划开台时间。

### Ordinary 与 Overloaded，以及此前的负载依赖假设

表 4 比较 Overloaded 与 Ordinary 的策略差之差。**32 项总体负载对比中，3 项逐项区间排除 0**。基准和 0 分钟 turnover 下，Overloaded 的平均实际开台时间策略差分别低 **5.17 [−10.09, −0.27]** 和 **5.86 [−11.00, −0.88]** 分钟。30 分钟 turnover 下，Overloaded 的实际总加班策略差低 **22.11 [−42.80, −1.47]** 分钟。

基准的平均开台时间策略差从 Ordinary 的 +3.18 [−0.49, 7.04] 转为 Overloaded 的 −1.99 [−5.26, 1.36]。对应负载对比在 Reference 为 −2.67 [−9.34, 3.92]，在 Independent 为 −7.67 [−15.20, −0.42]，点估计同向。0 分钟 turnover 下同一负载对比的批次点估计分化为 +0.58 和 −12.29 分钟。基准加班的负载对比方向也相反，Reference 为 +17.26，Independent 为 −20.08 分钟，两组区间均包含 0。全配置四项指标的负载对比中，两个批次的点估计仅 12/32 同向。

这为 Phase 23 提出的 **Workload-dependent Effect** 提供了指标和配置特定的线索，尤其是基准下的平均开台时间。Phase 24 的共享基准沿用了此前的分析清单，因此基准上的一致方向延伸了对同一批证据的估计。它尚不足以支持跨指标、跨配置或跨批次稳定的负载效应，也无法判定负载是原因。改变 turnover 后，0、10、30 分钟分别有 72、37、28 组跨越原预测负载区间，而所有分析仍按原始 20 分钟标签分层。

**表 4. 负载场景对比。** Overloaded 策略差 − Ordinary 策略差。每个场景 100 组，合计 200 组。负值表示 Overloaded 下的策略差更小。

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
|---|---:|---:|---:|---:|
| Baseline | -1.41 [-24.33, +21.33] | -27.58 [-61.28, +5.47] | -5.17 [-10.09, -0.27] | +3.24 [-21.43, +26.82] |
| Turnover 0 min | +5.68 [-13.37, +25.04] | -15.95 [-46.72, +14.94] | -5.86 [-11.00, -0.88] | +9.60 [-12.04, +30.93] |
| Turnover 10 min | +8.07 [-12.47, +29.34] | -12.40 [-52.56, +28.22] | -4.51 [-10.55, +1.42] | +11.26 [-10.07, +33.23] |
| Turnover 30 min | -22.11 [-42.80, -1.47] | +22.55 [-16.87, +63.59] | +0.28 [-5.39, +6.20] | +8.33 [-12.77, +28.77] |
| Balance 0 | -10.57 [-31.01, +9.79] | -16.27 [-60.26, +26.62] | -3.98 [-10.43, +2.30] | +8.93 [-15.78, +34.57] |
| Balance 0.25 | -6.13 [-27.60, +15.09] | -3.58 [-44.77, +38.26] | -3.16 [-9.08, +2.96] | -4.86 [-25.92, +16.06] |
| Balance 0.5 | +2.94 [-18.48, +24.37] | -20.86 [-59.08, +17.86] | -5.73 [-11.33, +0.05] | +3.25 [-16.66, +22.93] |
| Fixed allocation | -0.19 [-8.52, +8.43] | +9.58 [-0.96, +20.47] | -0.51 [-2.18, +1.22] | -2.31 [-7.08, +2.61] |

![Workload interaction confidence intervals by cohort and configuration](Phase_24_workload_interaction_intervals.png)

*图 3. 各批次及其等权平均的负载对比。各批次每个场景 50 组。*

### Reference 与 Independent 的一致性

总体配置内策略差点估计有 **25/32** 同向，非基准变化点估计有 **23/28** 同向。固定分配是跨批次最一致的结果，三个指标的策略差均有利于 Case-specific Buffer，两个批次各自的逐项区间均排除 0。常见的分歧主要来自效应大小。例如 10 分钟 turnover 的总延迟策略差相对基准，在 Reference 为 **+38.67 [14.58, 66.01]**，在 Independent 为 **+3.15 [−21.95, 29.99]**。所有非基准变化中，单批次的逐项区间排除 0 的结果均来自 Reference。附录以批次内分层重采样直接估计 Independent − Reference，32 个配置内差值对比和 28 个非基准变化对比的逐项区间均包含 0。单批次的区间表现与批次间直接比较应分别解读。当前数据既显示若干方向复现，也保留较大的批次差异不确定性。

### 后续敏感性分析的优先级

| 后续问题 | 优先级与理由 | 建议预先确定的设计 |
|---|---|---|
| Capacity Sensitivity | 建议优先开展。加班受时间上限定义影响，且负载线索没有跨批次稳定复现。固定 480 分钟的 Phase 24 无法量化容量改变后策略差是否保留。 | 使用冻结清单和同一配对框架，固定 P1、λ、房间数、turnover、balance 与顺序规则。事先规定容量档位及其在排程和回放中的口径，保留原始场景，并补记每档预测负载率。预先指定实际总加班为主指标及延迟、makespan 为辅助指标。 |
| Sequencing Sensitivity | 建议作为第二优先级。主要信号出现在开台时点指标，而现有 MILP 的决策是分房，房内顺序来自原始清单。 | 固定房间分配与其它配置，比较原清单顺序和预先指定的、仅依赖预测或排程前信息的顺序。两种缓冲策略共享每档顺序，分别重算计划时点。预先规定顺序、平局规则和主指标。 |

Capacity 与 Sequencing 是补充稳健性分析，Phase 24 核心验收已完成。本次仅更新研究记录。

## Methodology

We performed a one-factor-at-a-time sensitivity analysis of two equal-budget duration-buffer policies using P1 predictions and a fixed risk parameter of λ = 0.4. The analysis used two patient-disjoint cohorts of frozen validation lists, P1_expanded (Reference) and P1_independent (Independent). Each cohort contained 50 ordinary and 50 overloaded lists, with eight cases per list. The shared baseline used three operating rooms with 480 minutes of capacity per room, a 20-minute turnover, a load-balance weight of 0.1, and optimised room assignment. The turnover grid was 0, 10, 20, and 30 minutes, and the balance-weight grid was 0, 0.1, 0.25, and 0.5. The allocation comparison added a fixed-assignment condition at the baseline turnover and balance settings. Deduplicating the shared baseline yielded eight configurations. The fixed buffer distributed the list-level budget equally across cases, while the case-specific buffer assigned each case 0.4 times the difference between its P90 and P50 duration predictions. The MILP optimised room assignment and retained input order within each room. Under fixed allocation, both policies inherited the same archived λ = 0 room assignment and within-room order, with planned start and finish times recomputed separately from the λ = 0.4 planned durations. Realised replay applied observed duration to each scheduled case using the same turnover assumption as the planning model and started cases at or after their planned start.

We defined the list-level policy contrast as the Fixed Buffer outcome minus the Case-specific Buffer outcome for total actual overtime, total start delay, mean actual start time, and actual makespan. Sensitivity contrasts subtracted the shared baseline policy contrast from the current configuration's contrast on the same list. Workload contrasts subtracted the mean policy contrast for original ordinary lists from that for original overloaded lists. Scenario labels were fixed at construction using the 20-minute turnover and P50-based workload. Resampling preserved list-level pairing across policies and configurations and sampled lists independently within the four cohort-by-scenario strata. Overall estimates used equal weights for both cohorts and both scenarios. Pointwise 95% percentile intervals used 10,000 bootstrap draws with seed 42. For the supplementary cohort contrasts, we subtracted the Reference estimate from the Independent estimate using independently resampled strata. The analysis used the frozen validation lists throughout.

## Results

The analysis yielded 1,600 policy pairs and 3,200 scheduling runs. All 2,800 MILP solves met the optimality criterion, and 400 runs were fixed-allocation replays. The archived λ = 0.4 baseline was reproduced. At the shared baseline, the pooled policy contrasts were 3.69 minutes for actual overtime, 0.19 for total start delay, 0.59 for mean actual start time, and 2.78 for makespan. Their pointwise intervals all included zero.

Relative to baseline, the 10-minute turnover increased the total-start-delay and mean-start policy contrasts by 20.91 minutes (95% CI, 2.86 to 40.14) and 3.38 minutes (0.57 to 6.30). The corresponding changes were 28.68 minutes (13.09 to 45.70) and 3.79 minutes (1.52 to 6.19) at a balance weight of 0.25, and 24.03 minutes (9.03 to 40.74) and 3.36 minutes (0.90 to 5.93) at 0.5. These six comparisons accounted for all nonzero-excluding pooled intervals among the 28 non-baseline configuration–outcome contrasts. Under fixed allocation, within-configuration contrasts favoured Case-specific Buffer for overtime (8.84 minutes, 4.68 to 13.06), total start delay (11.46, 6.26 to 17.06), and mean start (1.83, 1.00 to 2.69). All four changes from optimised allocation had intervals that included zero.

Three of the 32 pooled workload contrasts had pointwise intervals excluding zero. The mean-start contrast was smaller in overloaded lists at baseline (−5.17 minutes, −10.09 to −0.27) and at 0-minute turnover (−5.86, −11.00 to −0.88). The overtime contrast was smaller in overloaded lists at 30-minute turnover (−22.11, −42.80 to −1.47). Cohort-specific workload contrasts agreed in sign for 12 of 32 configuration–outcome combinations. Across the 28 non-baseline sensitivity contrasts, cohort-specific point estimates agreed in sign for 23. The 60 direct cohort comparisons of within-configuration effects and non-baseline changes had intervals that included zero.

## Discussion

Within the tested scheduling model, the comparative effect of buffer allocation was most sensitive on timing outcomes. The turnover and balance results showed no monotonic pattern across the tested settings, and the overtime and makespan contrasts remained imprecise. Case-specific buffering showed lower overtime and earlier starts in the fixed-allocation condition in both cohorts. This indicates that some policy differences can arise with shared room assignments and case order. Different planned durations and the resulting start-time schedules provide a plausible route, but the change from optimised to fixed allocation was imprecisely estimated. Absolute averages also shifted in different directions across outcomes, illustrating an operational trade-off.

The workload results retain a plausible workload-dependent hypothesis. At baseline the estimated mean-start gap was smaller for originally overloaded lists in both cohorts, with stronger evidence in the Independent cohort. Across other settings, signs and intervals varied, including opposite cohort estimates for some contrasts. The frozen strata represent different list compositions and loads. These exploratory associations support a focused capacity analysis that measures how the policy comparison changes under different available room minutes while tracking both original strata and current predicted load. A separate sequencing analysis would test how much of the timing sensitivity persists under prespecified, forecast-based within-room orders with assignment held fixed. The current findings support these follow-up analyses as robustness checks.

## Limitations

- Phase 24 uses P1 at one previously chosen λ, in two patient-disjoint batches from the same validation source. The Reference cohort contributed to earlier λ selection. Agreement across these batches is internal validation. The held-out test set remains unopened for this analysis.
- OFAT comparisons are conditional on the shared settings. Joint interactions among turnover, balance, allocation, capacity, and sequence remain unestimated. The fixed-allocation contrast uses one archived λ = 0 assignment per list, and the optimised arm retains input order within rooms. Equivalent MILP assignments and alternative orderings may change replay outcomes.
- Replay is a simulation using observed case durations, a constant turnover setting applied to both planning and execution, and a restriction against early starts. These estimates describe the resulting schedules under those rules. Deployment, team adaptation, and time-varying turnover have yet to be evaluated.
- Workload strata are based on frozen P50 workload at 20-minute turnover. Stratum membership tracks case composition as well as load, and the adjusted workload band can differ at other turnover values. The subgroup analysis estimates an association in this experimental sample.
- The intervals are pointwise and the four outcomes are related. Multiple configurations, metrics and subgroup comparisons increase the chance of isolated intervals that exclude zero. Intervals including zero leave both clinically relevant differences and small differences possible, and equivalence would require prespecified margins and a suitable design.

## Appendix. Direct cohort comparisons

The contrasts below are **Independent − Reference**, using 100 lists per cohort and equal weights for the two original workload strata. The intervals use separate list resamples within the four cohort-by-scenario strata. A positive value indicates a larger corresponding strategy difference or baseline change in the Independent cohort.

**Table A1. Between-cohort differences in within-configuration policy contrasts.**

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
|---|---:|---:|---:|---:|
| Baseline | -5.58 [-27.66, +17.03] | +3.44 [-29.90, +36.29] | +0.38 [-4.56, +5.41] | +13.48 [-10.30, +37.56] |
| Turnover 0 min | -3.01 [-22.42, +16.39] | +1.06 [-29.98, +31.91] | +0.54 [-4.51, +5.50] | +12.28 [-9.87, +33.74] |
| Turnover 10 min | +2.61 [-18.92, +23.84] | -32.08 [-72.58, +7.95] | -1.61 [-7.65, +4.18] | +9.82 [-11.70, +31.01] |
| Turnover 30 min | -7.25 [-27.82, +13.75] | -2.98 [-43.69, +37.43] | +1.37 [-4.46, +7.18] | +6.27 [-15.31, +27.16] |
| Balance 0 | +3.63 [-16.80, +24.29] | -37.52 [-83.22, +5.26] | -4.34 [-10.77, +1.89] | +16.39 [-9.03, +41.46] |
| Balance 0.25 | -6.37 [-27.73, +15.13] | -25.85 [-67.62, +14.58] | -3.86 [-9.89, +2.11] | +11.22 [-9.56, +32.14] |
| Balance 0.5 | -5.74 [-27.09, +15.78] | -11.36 [-50.29, +26.15] | -2.96 [-8.79, +2.68] | +2.16 [-17.85, +22.35] |
| Fixed allocation | +3.80 [-4.92, +12.36] | -6.29 [-17.41, +4.13] | +0.94 [-0.79, +2.63] | +0.80 [-4.01, +5.79] |

**Table A2. Between-cohort differences in changes from baseline.** The baseline row is zero by definition.

| Configuration | Total actual overtime | Total start delay | Mean actual start | Actual makespan |
|---|---:|---:|---:|---:|
| Baseline | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Turnover 0 min | +2.58 [-21.09, +25.00] | -2.38 [-34.25, +31.42] | +0.15 [-4.76, +5.24] | -1.20 [-25.87, +23.16] |
| Turnover 10 min | +8.19 [-15.54, +32.09] | -35.51 [-72.34, +0.30] | -1.99 [-7.86, +3.68] | -3.66 [-27.98, +19.82] |
| Turnover 30 min | -1.66 [-21.15, +17.56] | -6.42 [-38.61, +26.08] | +0.99 [-4.06, +6.15] | -7.21 [-30.89, +14.79] |
| Balance 0 | +9.21 [-16.30, +33.97] | -40.95 [-86.32, +1.19] | -4.73 [-11.26, +1.56] | +2.91 [-24.23, +29.27] |
| Balance 0.25 | -0.79 [-21.48, +19.77] | -29.28 [-61.55, +2.07] | -4.24 [-8.91, +0.30] | -2.26 [-24.60, +19.83] |
| Balance 0.5 | -0.16 [-20.47, +19.71] | -14.80 [-47.91, +15.92] | -3.35 [-8.53, +1.64] | -11.32 [-33.29, +10.28] |
| Fixed allocation | +9.39 [-12.41, +30.51] | -9.73 [-40.58, +21.10] | +0.56 [-4.58, +5.54] | -12.68 [-36.09, +11.26] |

## 数据来源与验收记录

- [运行汇总](../outputs/scheduling/sensitivity/experiment/experiment_summary.csv)、[策略水平](../outputs/scheduling/sensitivity/statistics/policy_summary.csv)、[策略差](../outputs/scheduling/sensitivity/statistics/paired_statistics.csv)、[逐清单策略差](../outputs/scheduling/sensitivity/statistics/paired_list_differences.csv)。
- [敏感性对比](../outputs/scheduling/sensitivity/statistics/sensitivity_effects.csv)、[场景对比](../outputs/scheduling/sensitivity/statistics/workload_interaction.csv)、[批次与等权总体汇总](../outputs/scheduling/sensitivity/statistics/cohort_comparison.csv)、[Phase 23 候选参数分层结果](../outputs/scheduling/stability/P1_lambda_stability/candidate_paired_statistics.csv)。
- [实验完整性](../outputs/scheduling/sensitivity/integrity.json)、[统计完整性](../outputs/scheduling/sensitivity/statistics_integrity.json)、[求解计数](../outputs/scheduling/sensitivity/solver_execution_counts.csv)、[研究进度](Research_progress.md)。

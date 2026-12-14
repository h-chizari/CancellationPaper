# Phase 25.5 最终交付审计

审计日期 · 2026-12-14 · 工作目录 E:/Github-assessment/CancellationPaper/Unified_Dataset

**最终判定：PASS WITH MINOR ISSUES。** 24 项检查中，19 项通过、5 项有轻微问题、0 项关键失败。P0 0 项，P1 0 项，P2 3 项，P3 2 项。统计正确性和历史完整性满足进入 Phase 26.0 的技术条件。按本轮指令继续暂缓 Phase 26.0，等待人工确认和放行。

## 实际文件清单及 SHA-256

按文件名清单逐项核查 **13 项**，均存在、非空、可读。审计开始时 reports 共有 17 个文件。清单外四项为既有 Phase 24 论文结论和三张 Phase 24 图，未发现其他 Phase 25.5 正式交付。

| File | Readability / format | SHA-256 |
|---|---|---|
| [Phase_25_extended_sensitivity_manuscript_conclusions.md](Phase_25_extended_sensitivity_manuscript_conclusions.md) | UTF-8 Markdown, 154 lines | 86b0d8ad7846050473d2fa82ec75b916107c2236d09867296b6ffbc85f060ead |
| [Scheduling_sensitivity_integrated_conclusions.md](Scheduling_sensitivity_integrated_conclusions.md) | UTF-8 Markdown, 73 lines | c812c5c0da17d0f7fbf4707c4906f3ac24a0a9a1baad31ac93cacbd61e089ceb |
| [Research_progress.md](Research_progress.md) | UTF-8 Markdown, 19 lines | caaed049cc582ece19dc57a80bdfc5e081100d240944f0e27c1f8b270b3e7427 |
| [Scheduling_sensitivity_integrated_results.csv](Scheduling_sensitivity_integrated_results.csv) | CSV, 2,080 rows | f53b863f45751dd5e6d46a64c26b7c94843e1d8ba7da995fc131700e565677d1 |
| [Scheduling_sensitivity_interval_inventory.md](Scheduling_sensitivity_interval_inventory.md) | UTF-8 Markdown, 659 lines | 1c0779575bd4ee6057814b7c61fcea35b1dd4cd953275600141e47672e9f44d9 |
| [Phase_25_capacity_migration_descriptive.csv](Phase_25_capacity_migration_descriptive.csv) | CSV, 8 rows | 2d837ff9edaec796bba472192f7c463a87283c2ad10938066b6e9f4e6de33ef7 |
| [Phase_25_start_delay_decomposition.csv](Phase_25_start_delay_decomposition.csv) | CSV, 540 rows | 2eefe6ad3a2510601b7e5aaca65e2037bb62fe704c5b0276d93ad8aa7e9edec2 |
| [Phase_25_start_delay_list_level.csv](Phase_25_start_delay_list_level.csv) | CSV, 600 rows | b3cbaffa058eaee7cec68b6ad093431025c027a919824450254222c82d6bb785 |
| [Phase_25_capacity_sensitivity.png](Phase_25_capacity_sensitivity.png) | PNG, 1952 x 1378 | 932ef1aa1b76f830327a644fe8f67f5d22e303f6ed0fdd0ca6f82e624a0f5c3d |
| [Phase_25_sequencing_sensitivity.png](Phase_25_sequencing_sensitivity.png) | PNG, 1952 x 1378 | 06662871eaed6bde62a07d52d265d72055183ee9589dbe1b5f30a6e3f15b3b15 |
| [Scheduling_sensitivity_policy_and_change_intervals.png](Scheduling_sensitivity_policy_and_change_intervals.png) | PNG, 2921 x 1610 | b1afff123de08f33b581cfa9bea8181d6d4f4dc169af0e203399bc1917e02df1 |
| [Phase_25_overtime_threshold_comparison.png](Phase_25_overtime_threshold_comparison.png) | PNG, 1952 x 1378 | 7b144c76ac631b173c37a0eb6fe57d95f71984224d7e9c3f5426c559af4b191d |
| [Phase_25_start_delay_decomposition.png](Phase_25_start_delay_decomposition.png) | PNG, 2142 x 922 | 1eec1cd3ee3ff6092469cb948770282acf9596639ea6dd94fa36be77975e1a46 |

清单外文件及其哈希见[独立审计日志](Phase_25_final_deliverable_audit.log)。两份稿件、区间清单及进度文件的本地引用均可定位。

## 逐项验收

| # | 检查项 | 结果与证据 |
|---:|---|---|
| 1 | 文件清单与额外文件 | 通过。13 项齐全，另有四项既有 Phase 24 资料。 |
| 2 | 非空、格式、可读性及本地引用 | 通过。Markdown 可解码，CSV 可解析，PNG 可解码，本地引用均可定位。 |
| 3 | 表格跨 Git 交付 | 轻微问题 P2。四个 CSV 匹配仓库忽略规则，本地副本完整。 |
| 4 | 原始产物及来源链 | 通过。实际输出表逐个匹配 manifest 哈希，统计 manifest 指向对应实验 manifest 和运行汇总。 |
| 5 | 去重与实验规模 | 通过。400 条共享基准逐键匹配。去重后 12 个配置、4,800 条运行、2,400 对策略。 |
| 6 | 44 项及排除零的 12 项 | 通过。11 个非基准配置 × 4 项指标。 |
| 7 | Phase 25 批次方向一致性 | 通过。Policy Effect 14/20，非基准 Sensitivity Effect 11/16。按未舍入点估计比较符号。 |
| 8 | 归档估计及综合表 | 通过。归档 1,560 条、综合表 2,080 条，均独立复算均值和 CI。 |
| 9 | 历史文件保护 | 通过。预检中列明的 188 项历史文件与 SHA-256 全部匹配。 |
| 10 | Capacity 指标、两种阈值及绝对变化 | 通过。逐房重算加班，再做策略、基准和同策略比较。 |
| 11 | 容量负载迁移 | 通过。冻结 P50 独立得到 135、0、116，8 个非基准迁移小组与补充 CSV 一致。 |
| 12 | LPT 核心数值及方向 | 通过。延迟策略差 +39.50、增量 +39.31，两策略平均实际开台均晚于 Input Order。 |
| 13 | SPT 核心数值及四项绝对变化 | 通过。平均实际开台策略差 +2.57、增量 +1.98，两策略实际开台和延迟降低，加班及 makespan 增加。 |
| 14 | 延迟分解恒等式及明细 | 通过。逐病例、逐运行及 600 行交付明细核对，540 条分解汇总估计和 CI 复现。 |
| 15 | 稿件中的数值表格 | 通过。Phase 25 稿 151 格、综合稿 96 格均符合两位小数的显示精度。 |
| 16 | 论文中的效应、方向、因果及推断表述 | 通过。相对优势、指标自身变化及会计分解均有明确口径。 |
| 17 | 论文公式呈现 | 轻微问题 P2。指数处有实际制表符，部分数学符号以裸文本呈现。 |
| 18 | 图件与原始统计一致性 | 通过。逐图打开。可辨认的 161 条非退化区间端帽最大残差为 1.62 预览像素。 |
| 19 | 容量图均值标记重合 | 轻微问题 P3。540 分钟总延迟面板中的两个均值点近重合。 |
| 20 | 加班口径图独立解读 | 轻微问题 P3。下排面板可补明“当前减基准”的方向。 |
| 21 | 图件可读性及有效分辨率 | 通过按尺寸核算的检查。无明显文字截断，具体投稿规范仍需按拟投期刊确认。 |
| 22 | 已登记的研究阶段和待办 | 通过。阶段状态与可见记录一致。 |
| 23 | Final Validation Scheduling 状态 | 轻微问题 P2。未见完成证据，进度表缺少独立条目。 |
| 24 | 本轮实验边界 | 通过。仅读取归档、重算统计、检查图件与引用，新增本报告和独立日志。 |

## 核心数值独立复算

直接从两阶段病例开台时间和房间完工时间重建四项主要指标及共同 480 分钟口径的加班。按批次、原始场景、清单、配置及策略对应。同一清单先计算策略差与基准变化，随后在四个队列×原始场景层内按清单排序，以 PCG64、seed 42 分别生成 10,000 组索引，各配置共用层内索引。总体按队列及原始场景等权，CI 取 2.5 和 97.5 百分位。独立复算使用未舍入明细，现有 summary.md 未用作数值输入。

| 比较对象 | 最大绝对误差，分钟 |
|---|---:|
| 病例级延迟恒等式 | 2.274 × 10⁻¹³ |
| 逐运行延迟恒等式 | 4.547 × 10⁻¹³ |
| 运行汇总与病例、房间明细 | 5.684 × 10⁻¹³ |
| Phase 24–25 共享基准同键数值 | 2.274 × 10⁻¹³ |
| 逐清单归档效应 | 1.023 × 10⁻¹² |
| 1,560 条归档估计及区间端点 | 1.208 × 10⁻¹³ |
| 2,080 条综合 CSV 估计及区间端点 | 1.535 × 10⁻¹³ |
| 540 条分解估计及区间端点 | 1.208 × 10⁻¹³ |
| 600 行清单级分解字段 | 9.663 × 10⁻¹³ |
| 600 行交付明细的差值恒等式，**全局最大** | **1.080 × 10⁻¹²** |

以上均低于 1 × 10⁻⁸ 分钟的审计容差。区间清单中的 1,852 项非结构零对比、其中 367 项排除零的结果，以及分解的 405 项非结构零对比、其中 250 项排除零的结果，均匹配其完整分母及各逐项记录。

### 全部 12 个总体 Sensitivity Effect 区间排除零的对比

总分母 44。方向为当前（Fixed Buffer − Case-specific Buffer）减共享基准的同一差值。以下 CI 为未作多重比较校正的逐项 95% 区间。

| 阶段 | 配置 | 指标 | 均值 [95% CI]，分钟 |
|---|---|---|---:|
| 24 | Turnover 10 | 总开台延迟 | +20.91 [2.86, 40.14] |
| 24 | Turnover 10 | 平均实际开台 | +3.38 [0.57, 6.30] |
| 24 | Balance 0.25 | 总开台延迟 | +28.68 [13.09, 45.70] |
| 24 | Balance 0.25 | 平均实际开台 | +3.79 [1.52, 6.19] |
| 24 | Balance 0.5 | 总开台延迟 | +24.03 [9.03, 40.74] |
| 24 | Balance 0.5 | 平均实际开台 | +3.36 [0.90, 5.93] |
| 25 | Capacity 420 | 总开台延迟 | +22.06 [3.15, 42.26] |
| 25 | Capacity 540 | 总开台延迟 | +18.68 [2.02, 36.56] |
| 25 | Capacity 540 | 平均实际开台 | +2.73 [0.29, 5.29] |
| 25 | SPT | 实际总加班 | +16.33 [3.76, 28.50] |
| 25 | LPT | 总开台延迟 | +39.31 [15.58, 62.82] |
| 25 | LPT | Actual makespan | −8.57 [−16.92, −0.15] |

### Capacity 实际总加班

Policy Effect 为 Fixed Buffer 减 Case-specific Buffer。Sensitivity Effect 为当前 Policy Effect 减基准 Policy Effect。同策略自身变化为当前减基准。单位均为分钟。

| 配置 / 阈值 | Policy Effect [95% CI] | Sensitivity Effect [95% CI] | Fixed 自身变化 [95% CI] | Case-specific 自身变化 [95% CI] |
|---|---:|---:|---:|---:|
| 420 / 420 | +2.07080 [−8.86102, 12.99953] | −1.61868 [−14.27275, 10.86545] | +173.83357 [165.11182, 182.78157] | +175.45225 [168.16864, 182.69239] |
| 420 / 480 | +0.64435 [−10.22594, 11.37752] | −3.04514 [−15.43444, 9.23776] | +2.71316 [−6.07094, 11.74388] | +5.75830 [−0.89719, 12.47964] |
| 480 / 480 | +3.68948 [−7.35038, 14.93440] | 0 | 0 | 0 |
| 540 / 540 | −2.39717 [−12.71315, 8.05330] | −6.08665 [−16.69415, 4.40703] | −155.83003 [−165.24435, −146.43113] | −149.74338 [−157.56915, −141.87295] |
| 540 / 480 | −1.72256 [−11.78914, 8.57127] | −5.41204 [−15.46267, 4.27954] | −2.53476 [−10.84409, 5.79174] | +2.87728 [−3.72515, 9.35660] |

420 分钟：Ordinary → Overloaded 80 组，Overloaded → 高于区间 55 组；原类不变 20 组 Ordinary、45 组 Overloaded。480 分钟：0 组迁移。540 分钟：Ordinary → 低于区间 31 组、Overloaded → Ordinary 85 组；原类不变 69 组 Ordinary、15 组 Overloaded。

### LPT、SPT 与延迟分解

| 排序 / 指标 | Policy Effect [95% CI] | Sensitivity Effect [95% CI] |
|---|---:|---:|
| LPT，总开台延迟 | +39.49940 [14.67387, 65.37215] | +39.31060 [15.58333, 62.82037] |
| LPT，实际开台时间总和 | +11.82212 [−13.95872, 38.85767] | +7.09096 [−20.32737, 34.04619] |
| LPT，计划开台时间总和 | −27.67728 [−35.04056, −20.43297] | −32.21964 [−45.95150, −18.91644] |
| SPT，平均实际开台时间 | +2.56866 [0.26021, 4.89137] | +1.97727 [−1.31880, 5.19595] |

LPT 的延迟差变化满足 7.09096 − (−32.21964) = 39.31060 分钟。相对 Input Order，Fixed 和 Case-specific 的平均实际开台分别推迟 **24.22780** 和 **23.34143** 分钟。SPT 同策略变化方向如下。

| SPT 相对 Input Order | Fixed Buffer，分钟 | Case-specific Buffer，分钟 |
|---|---:|---:|
| 平均实际开台 | −24.45764 | −26.43490 |
| 总开台延迟 | −53.96680 | −38.23194 |
| 实际总加班 | +33.70310 | +17.37390 |
| Actual makespan | +13.87931 | +8.66467 |

## 论文与图件核验

| 文档段落 | 审计结论 |
|---|---|
| Phase 25 中文总结、Capacity 及 Sequencing，第 7、17–20、45–46 行 | 配置内差值、相对变化及同策略绝对变化与复算一致。LPT 正策略差保留为相对比较，两种策略的开台均变晚。 |
| Phase 25 事后分解、跨批次与场景，第 87–113 行 | 分解与批次数字正确，原始场景与调整后迁移口径分明。公式字面呈现见 P2-01。 |
| Phase 25 英文 Methodology、Results，第 125–135 行 | 样本、容量、策略各自分房、P50 平局规则、配对和 Bootstrap 与归档一致。 |
| Phase 25 英文 Discussion、Limitations，第 137–148 行 | 明确共同阈值是描述性比较、会计分解为非因果、逐项区间未经校正、Reference 曾用于 λ 选择及共同验证来源。 |
| 综合稿第 7–19、61–71 行及两个全配置表 | 配置、对比数及方法边界与原始统计一致。方向一致或区间包含 0 均未被用作等效证据，全文未将同批数据复用写成独立复现。 |
| 选择性报告与阶段表述 | 完整表保留相反方向和跨零结果，区间清单包含所有逐项排除零的结果与完整分母。最终模型与最终协议仍为待定。 |

实际逐图打开五张 PNG。按原始统计或独立明细分解计算 186 个预期图点，并按坐标轴刻度复核预览像素位置。161 条非退化区间的最大端帽位置残差为 **1.62 预览像素**。另 25 个为定义上的零宽基准区间。185 个均值标记可单独比对，另一个受画线重合遮挡。像素读图误差与数值复算误差分别记录。

| 图件 | 审计结果 |
|---|---|
| Capacity Sensitivity | 四项指标、容量档位、差值方向、单位和 200 组探索性说明正确。540 分钟总延迟面板有一个标记不便单独读出。 |
| Sequencing Sensitivity | 两策略相对 Input Order 的四项变化与明细一致。图内明确负值表示较低结果。 |
| Policy Effect 与 Sensitivity Effect | 12 个配置、四项指标、上下两排区别及零线正确，无文字截断。 |
| 两种加班阈值 | 两套阈值、四种统计量与原始表一致，下排独立读图说明可加强。 |
| 延迟分解 | 正实际开台项、负计划开台项和总延迟方向正确，事后分析及共同重采样说明可见。 |

五图元数据均约为 190 ppi，未见明显文字重叠或截断。按 300 ppi 排版，1,952 px、2,142 px 和 2,921 px 宽的图分别可排到约 6.51、7.14 和 9.74 英寸。未提供期刊及最终栏宽，具体投稿规范尚待确认。

## 问题清单

| 级别 | 文件、行号或面板 | 原文或现状 | 证据与建议 |
|---|---|---|---|
| P2-01 | [Phase 25 稿第 9 行](Phase_25_extended_sensitivity_manuscript_conclusions.md#L9)、[第 89 行](Phase_25_extended_sensitivity_manuscript_conclusions.md#L89)、[第 103 行](Phase_25_extended_sensitivity_manuscript_conclusions.md#L103) | 第 9 行为 “2.27&lt;TAB&gt;imes10^{-13}” 一类写法。第 89、103 行出现 “(Delta)” 和 “(deltaDelta P=...)”。 | 文件中有四个真实制表符及公式裸标记。数值可由独立复算确认。建议改为可移植的 “2.27 × 10⁻¹³”“ΔP”“δΔP” 或投稿所用的数学定界符。 |
| P2-02 | [Research_progress.md 第 13–15 行](Research_progress.md#L13) | 有“最终模型选择”“最终实验协议冻结”和“Held-out Test Evaluation”，缺少 Final Validation Scheduling。 | 所查实验资料未见该任务完成证据。建议人工确认状态后单列“Final Validation Scheduling / 最终验证排程：待完成”，明确其与模型选择、协议冻结、最终测试的顺序。 |
| P2-03 | [忽略规则第 7 行](../.gitignore#L7)、[Phase 25 稿第 113、152 行](Phase_25_extended_sensitivity_manuscript_conclusions.md#L113)、[综合稿第 73 行](Scheduling_sensitivity_integrated_conclusions.md#L73) | 规则“*.csv”匹配四项补充 CSV。论文的本地引用均可打开。 | git check-ignore 证实普通 Git checkout 不会单凭稿件链接获得这些被忽略的附件。建议发布前选择经过批准的附件归档方式，并保留汇总表的校验哈希。 |
| P3-01 | [Capacity 图](Phase_25_capacity_sensitivity.png)，右上总延迟、540 分钟 | 蓝、橙色均值标记近重合。 | 原始均值 +18.867、+18.678 min。端帽位置与原始统计一致，蓝色均值点不便单独辨认。建议轻微错开横向位置或使用空心标记。 |
| P3-02 | [加班阈值图](Phase_25_overtime_threshold_comparison.png)，下排两面板 | 标题 “Within fixed buffer” 和 “Within case-specific buffer”，纵轴 “Overtime contrast (min)”。 | 这两组数据为同策略当前配置减基准。建议改为 “Current minus baseline overtime (min)” 或在图内说明方向。 |

## 进度及实验边界

Phase 24、Phase 25 及 P1 五类调度结构敏感性均有实际结果和核查文件。患者特征确认待完成，且未见单独的审批完成凭据。P2、Prediction Robustness Analysis、Prediction Model Scheduling Sensitivity 待启动。Final Model Selection、Experimental Protocol Freeze 待完成。Held-out Test Evaluation 待启动。Final Validation Scheduling 在所查资料中未见完成证据，进度表待补记。

本轮没有调用 MILP、Replay 或模型训练，也未重选 λ。未读取独立最终测试集文件或其结果。用于核对成员的分割表仅读取标识和 split，患者匹配只用 validation 行。冻结清单、原始实验及统计输出、历史 manifest 与原有 17 项报告和图表均通过哈希保护检查。未启动 Phase 26，未修复发现的问题。

[独立审计日志](Phase_25_final_deliverable_audit.log) · [Phase 24 实验 manifest](../outputs/scheduling/sensitivity/experiment/manifest.json) · [Phase 24 统计 manifest](../outputs/scheduling/sensitivity/statistics/manifest.json) · [Phase 25 实验 manifest](../outputs/scheduling/extended_sensitivity/manifest.json) · [Phase 25 统计 manifest](../outputs/scheduling/extended_sensitivity_statistics/manifest.json) · [历史基准哈希](../outputs/scheduling/phase25_execution/history_before.json)

# Phase 29.3 · 独立统计复算

## 方法

生产实现先形成每个清单的差值矩阵并按共享索引取行。验证器从已封存的人工原始面板按复合键重建，显式列出六模型策略格、12 组左右项。独立 PCG64(42) 为原四层按序生成抽样位置，使用 bincount 累计清单重复权重，对六格原始值加权求均值，随后计算对比。四层相同编号的估计各占四分之一。排序后按 (n−1)q 的相邻两个秩线性插值。没有调用生产对比、重采样均值、总体汇总或分位数函数。生产数组仅作为比较对象。独立对照包含每一项 SE、端点、方向、分类、有效计数、优先子集及分布指纹。

所有误差均为绝对分钟，容差 1×10⁻⁸，未用相对误差或显示舍入。反向端点额外检验取负后上下界交换，不计入 480 个原方向端点。误差全为零时，位置列为第一个比较项。

## H · 200 组全规模人工面板

| 项目 | 个数 | 最大绝对误差（分钟） | 平均绝对误差（分钟） | 超限 | 最大误差位置（首个并列） |
| --- | --- | --- | --- | --- | --- |
| lists | 9600 | 0 | 0 | 0 | P1_expanded/ordinary · M10_FIXED · total_actual_overtime |
| points | 240 | 5.46229728e-14 | 8.96568699e-15 | 0 | P1_expanded/ordinary · I20 · actual_makespan |
| bootstrap | 2400000 | 2.1360691e-13 | 1.05087748e-14 | 0 | P1_expanded/overloaded · I10 · actual_makespan |
| standard_errors | 240 | 9.99200722e-14 | 8.35049622e-15 | 0 | P1_expanded/overloaded · DELTA_P1 · mean_actual_start |
| endpoints | 480 | 1.24344979e-13 | 1.07537243e-14 | 0 | P1_expanded/overloaded · I10 · actual_makespan |
| 反向端点 | 480 | 1.24344979e-13 | 1.09511358e-14 | 0 | P1_expanded/overloaded · I10 · actual_makespan |

原始摘要 1,200 行，独立核对配对差 9,600 条，点估计 240 项、端点 480 个、抽样估计 2,400,000 个。按层生成 2,000,000 个索引元素。恒等式比较 1,204,920 次，最大残差 3.55271368e-15 分钟。合成表只用于统计验证，没有宣称生成全规模病例和房间调度明细。

## 小型端到端集成

| 项目 | 个数 | 最大绝对误差（分钟） | 平均绝对误差（分钟） | 超限 | 最大误差位置（首个并列） |
| --- | --- | --- | --- | --- | --- |
| lists | 192 | 0 | 0 | 0 | P1_expanded/ordinary · M10_FIXED · total_actual_overtime |
| points | 240 | 1.13686838e-13 | 5.26985862e-15 | 0 | pooled/pooled · I10 · actual_makespan |
| bootstrap | 2400000 | 0 | 0 | 0 | P1_expanded/ordinary · M10_FIXED · total_actual_overtime |
| standard_errors | 240 | 4.64718186e-11 | 4.13084593e-12 | 0 | pooled/pooled · M20_FIXED · total_start_delay |
| endpoints | 480 | 0 | 0 | 0 | P1_expanded/ordinary · M10_FIXED · total_actual_overtime |
| 反向端点 | 480 | 0 | 0 | 0 | P1_expanded/ordinary · M10_FIXED · total_actual_overtime |

四层各一份人工清单，24 条排程、192 条病例、72 条房间、12 对策略。既有独立排程验证器复核人工病例、分配、时间、求解状态和成本。从病例、房间文件另外重算加班、延迟、平均开台和完工跨度，最大差异分别为 0、5.684342×10⁻¹⁴、2.842171×10⁻¹⁴、0 分钟。清单配对差 192 条，独立核对 240 个点、480 个端点及 2,400,000 个抽样估计。随机索引元素 40,000 个。每层仅有一组，因此四份索引均为零，分布退化。样本标准差的浮点累加有极小差异，最大 4.64718186e-11 分钟。此项小样本检查只验证接口与算术。恒等式比较 1,200,216 次，最大残差 2.84217094e-14 分钟。

## 交互与传递关系

清单级、四层及总体点估计、每个共享抽样 iteration，均核对以下六式。分别对四个指标检查，区间端点不做加减恒等约束。

- M20_FIXED = M21_FIXED + M10_FIXED
- M20_SPECIFIC = M21_SPECIFIC + M10_SPECIFIC
- I10 = M10_FIXED − M10_SPECIFIC
- I20 = M20_FIXED − M20_SPECIFIC
- I21 = M21_FIXED − M21_SPECIFIC
- I20 = I21 + I10

小型枚举对 2、8 两个数的四种有序有放回抽样得到均值 2、5、5、8，线性插值 2.5% 分位为 2.225。另用 2、3、4、5 组的四层验证等权总体点与分布，识别直接合并的错误权重。测试确认交互区间无法直接拼接两个区间端点。

## 结论

两组面板均在生成时验证，随后由独立进程复读输出，校验 manifest、文件集合、来源和全部数值。两次读取同一项只计一项。所有超限计数为 0。精确位置、均值和索引请查相应目录 independent_validation.json、bootstrap_estimate_diagnostics.csv 及 mathematical_identity_checks.csv。上述均为程序验收，不提供真实模型效应估计。

# Phase 29.0｜只读就绪审查

2026-12-26 · v3 · **CONDITIONAL_READINESS**。历史 P1 支持复用。P2 有可审查的方法和汇总，缺少可对齐的完整预测。设计可以评审，真实数据执行与 29.1 均未获授权。

## 工作基线与证据等级

- 本地 CancellationPaper，main，HEAD af1d220eaad2c735f762aeb7f87b71e78ceda6f1。merge-base 即该提交。相对 Phase 26 运行提交 20219ec 之后的审计提交 daae4ed，至 HEAD 只有 PR #1/#2 新增的 8 个文件，2,786 行。Joint_Experiments 下 5 个 Python 与 3 份 MD 全在，未发现与合并版的 Git 内容差异。索引无暂存，工作区初始有两份 Peter_code 未跟踪 CSV，未纳入研究输入、未打开。未联网同步。
- Windows Python 3.10.0，LightGBM 4.6.0，scikit-learn 1.7.2，NumPy 2.2.6，pandas 2.3.3，SciPy 1.15.3，内置 HiGHS 1.8.0（scipy.optimize._highspy._core 版本接口），XGBoost 3.2.0。未安装或切换环境。早期 split manifest 记录的 NumPy/pandas 2.5.5/3.1.1 与当前不同，只使用冻结划分。
- 以 Unified_Dataset 与 Joint_Experiments 两树现有普通文件为保护集，排除缓存、虚拟环境及本阶段新增目录。391 项纳入前后字节指纹，33 个脚本以 AST 提取签名、行号、参数、模块引用，选择关键路径核读。保护数量不等于全文审读数。无本地 main.tex，Overleaf 更新及导师具体章节安排未独立核实。
- Research_progress.md L7–21 仍按局部 3/11 记录，P2 审批及预测调度待办与后续探索交付分开看。Phase 26 最终审计 L4、33、48 保留原判定和研究结果核验记录。按负责人确认，26.R 已处理，本阶段未重复审查。未改进度。
- 可追溯的正式数据取 outputs 下冻结划分、预测、scheduling。未找到独立 Phase 23 论文报告，以 stability/P1_lambda_stability 的 manifest 与 stability_summary.csv 为依据。equal/ideal 在 Reference 选择 0.40，Independent 选择 0.35，0.40 排第二，后悔值 0.001200，equal/capacity_sum 两批均选 0。统一 λ 仅是待确认控制值。
- Phase 23 稳定性及 Phase 24、25、26 实验与统计共 7 份 manifest 所列 39 个输出逐一通过哈希。24 的 3,200 行与 25 的 2,000 行共享 400 行基准，去重后 12 配置、4,800 行、2,400 对。24 论文 L9 与实验规模一致，统计 cohort_comparison 基准总延迟差 +0.188799 分钟。25 论文 L45、复审 L5/15/22 与统计归档 LPT 对应值 +39.499404 和变化 +39.310605 相符。25 执行的实验与统计 integrity 均 passed。未重算区间。
- Phase 26 实验 manifest 状态 complete，10 单元累计 79,370 行，正式对比文件 75 行。26 论文 L11 的 Complete-case P1 重训 MAE 变化 −0.437 对应 −0.436849。以归档统计和键检查追溯，未重新评分。Phase 27/28 为代码及报告证据。跨模型调度、最终选型与 Test 评价没有本阶段结果。

## 冻结队列

每格为病例数 / 患者数。OR_DURATION_MIN 是验证时长，单位分钟。

| 队列 | Train | Validation | Test 结构 |
|---|---:|---:|---:|
| Master |40442 / 26654|8715 / 5711|8650 / 5712|
| Complete-case |31985 / 21547|6858 / 4602|6942 / 4677|
| Duration ≤720 |40114 / 26541|8627 / 5687|8555 / 5683|

四份 v1 文件含划分前 Master。原始字节与 Phase 26 对应，工作树 CRLF 转 LF 后逐字节等于 Git index 的 LF 数据，与原 dataset、split、sensitivity manifest 对应指纹相符。未重存。键非空、唯一，一个患者仅有一个分区，两个子集的病例→患者及分区映射严格包含于 Master。仅在开发分区重建身高、体重、BMI 均非空及实测时长 ≤720 两组条件并核对全部保留字段。Test 仅校验文件、键、划分与数量，未用其时长复核筛选。

## 预测来源

| 来源 | MAE 分钟 | P90 pinball 分钟 | Exceedance | Coverage | 证据 |
|---|---:|---:|---:|---:|---|
| P0 |61.222662|20.119821|12.346529%|87.653471%|26 evaluation_metrics 与 historical 已报字段一致 |
| P1 |77.599623|24.645622|10.281124%|89.718876%|调度批次 selected_metrics 与 26 一致 |
| P2 |77.615|24.663|10.373%|89.627%|Qian P2 L110、28 综合 L65，仅公布三位 |

1. 13 L20–37 按 PRIMARY_PROCEDURE_NM 对训练 OR_DURATION_MIN 取 pandas 默认 linear 的 .5/.9 分位数。TRAIN_N < 1 时两个分位数用全训练集回退。锁定阈值来自 selected_metrics，禁走 L42 搜索。26 正式长表 P0__master__master 有完整 8,715 键，69 次回退与未见一致。P0 的 RAW 按 26 定义为原经验分位数。首选直接投影。
2. P1 以 lightgbm_P1_scheduling 原始三列为准。配置与指标和 lightgbm_P1 同批证据一致，26 输入指纹及 24 manifest、两清单同时固定该预测。26 长表同一批键，按字符串对齐后两分位数最大绝对差 5.68434×10⁻¹⁴ 分钟，与浮点解析尺度相符，不主张字节相同。原件无 P90_RAW，原始 crossing_n=0 来自同批 selected_metrics。26 表的 False 是全板推导。保留推导标识。未见术式 69 例，无显式回退。
3. 14 L78–126 与 run_p2_validation L27–115。P1 输入仅术式，P2 按术式、AGE_YEARS、SEX 传入。转换器先拼术式与性别分类块，缺失填 __MISSING__，训练拟合独热，未知类别对应块全零。数值块年龄用训练中位数补缺、StandardScaler 标准化。双 LightGBM quantile，α=.5/.9，100 树、步长 .05、31 叶、random_state 42、4 线程、verbosity −1，log1p/expm1，正且有限，P90=max(P50,RAW)，按修正值算 pinball，严格超出计 exceedance。14 L67–75 正式 P2 需要 registry；探索脚本直接用拟合函数。registry_audited 三项均未正式批准，术式是回顾性代理，Age/Sex 的探索许可不证明预约时可得。
4. run_p2_paired_bootstrap L79–170、441–548 以同一 train/validation 分别拟合两组并核对历史指标，按患者聚类、病例等权，10,000 次、seed 42。run_p2_complete_case L121–240、314–481 区分 Master 评价限制与子集重训。主脚本只向仓外写 selected_metrics 与 model_config；配对和完整病例脚本写汇总及配置，无逐例导出。未发现获准范围内的 P2 逐例归档、原运行模型配置及可验证病例级 manifest，脚本指定的本机默认旧归档目录不存在。
5. 28 两脚本通过 train/validation 掩码排除 Test，不能据此声称独立复现或从未解析整文件。XGB Master 共用特征，dense float32、reg:quantileerror、100 树、深度6、步长 .05、行列采样各 .8、hist CPU、seed 42、4 线程。时长脚本在 Master、Master→≤720、≤720→≤720 上调用同源 LightGBM。配对按患者 PCG64 子流，重叠评价共享 Master 抽样，固定子集重训另用子集患者，逐项百分位区间。28 综合 L64–86 五个 LightGBM P1 面板的五列指标均与26正式表三位精度一致。Master P2−P1 MAE +0.015 [−0.028,0.058] 分钟，未显示明确下降。XGB pinball +0.175 [0.100,0.262]；≤720 重训组内 P2−P1 +0.016 [−0.036,0.069]。均为报告摘录，不推断排程优劣。
6. 28 aggregate audit L7、36–78 只复核汇总、算术和指纹，未拿到预测或重跑。其列出的汇总指纹未在本地保护集找到相同文件。两脚本锁定 SciPy 1.18.1、sklearn 1.10.0，XGB 要求 3.3.0；本机版本有差异。14 原始哈希命中，Master、时长子集及所引 P2 辅助脚本需 LF 规范化才命中，原脚本严格原始哈希预检不能直接视作通过。未改脚本。28 的环境锁不证明 27 原运行环境。未将稳健性模型纳入主矩阵。
7. 后续先向 Qian 核实同批有来源的 P1/P2 双预测及版本。无可用 P2 时，经单独批准做两次 P2 拟合，P1 缺同环境逐例等价证据则另批两次控制拟合。固定数据、行序、编码、软件、线程，逐例对照调度 P1，并以未舍入指标核对 Qian 原件，只有论文时仅能检验报告精度。若对照不符，停止特征归因，另批采用匹配 P1/P2、P1 重排 400 条，仍留原 P1 清单。此时 1,200 条均需新运行。

## 清单与复用

- 两批目录 P1_expanded / P1_independent 各 ordinary、overloaded 50 组。seed 42/43，交替场景拒绝采样，最多 100,000 次，每组 8，原始池 8,715。第二批声明排除首批 800 人，候选 6,854 例。清单只存病例键、顺序、预测和场景，患者与时长来自冻结验证连接。1,600 例及 1,600 名患者，跨批重叠 0。原始清单号仅 100 个不同值。清单、来源预测、两份 manifest、历史 fine grid 及其三表指纹一致。list summary 单独重算负荷、场景和数量，未假定原 manifest 绑定摘要。
- 20 L15–29 要求全验证键相等，L36–50 历史排除源强制同模型及哈希，L70–82 按 P50 选样。21 L32–66 绑定预测和清单哈希、逐例分位数（atol 1e−8、rtol 1e−12）、人数、顺序及严格场景。L84 沿用 manifest 模型名，未另收模型参数比较。24 L93–118、222–225 固定 P1 并查前批排除血缘。22 L30–42 需要含零完整网格。不可直接切换预测文件或借用旧标签。
- 以 24 正式 baseline 为唯一原件。前检和两份完整性记录 passed，预检版本对应生成时入口。17–21、22 及 23 稳定性共七个模块指纹相符。24 编排入口后经 25 扩展，归档 manifest 明列变化，未将其误作相同版本。25 L60–163 提供血缘及基准校验。400 条逐键核对通过，3,200 条病例、1,200 条房间、400 条诊断一一对应。核验原序子序列、量值、缓冲、归档行的起止恒等式、完工和四项汇总、房间目标函数、模型内预算。未调用回放。400 条均 optimal、code 0、有限对偶界，最大 gap 5.74604×10⁻¹²，目标与界最大绝对差 7.05×10⁻⁹。25 基准标为 archived_baseline，本次求解字段 not_run，归档 gap 对应。两阶段共享业务列容差 1e−7 分钟。
- 在设计文档的相同输入及规则下，400 条均 ELIGIBLE_FOR_REUSE。批准前不导入，不以重复求解证明一致。若输入、配置或版本未能解释，逐条停用并重新审查，禁止择优复用。当前关键限制是 P2 来源与成对等价证据，影响涉及 P2 的 A/B/C 及 29.1 真实预测至 29.5；缺少本地 28 运行包不阻止本阶段代码与报告审查。

同阶段索引见本目录 Phase_29_acceptance_criteria.md。详细来源、矩阵及校验值仅在本地 outputs/phase29_design/Phase_29_readiness_manifest.json 和关联清单中查阅。

# Phase 26 Final Deliverable Audit

审计日期 · 2026-12-14  
**最终判定：FAIL。** 15 项检查中，12 项通过，2 项有非阻塞问题，1 项未通过且阻塞关闭。正式预测统计、论文数值及图件均通过独立核对。阻塞项是 Git 索引已跟踪历史原始数据、处理后数据及历史 `PRIVATE` 产物，现有忽略规则对它们不生效。该缺口在本次交付前已存在。此次未评估远程传播范围，证据不足以判断是否曾外传。

## 1. 范围与实际查阅文件

- Phase 26.0 对话中批准的评价子集与训练队列设计，Phase 26.1–26.2 的预测及统计实现与对应验证程序，以及 Phase 26.3 系统验收脚本、manifest、既有测试日志、发布后补充核验和首轮 Smoke 记录。Phase 26.0 的设计依据是对话中可见的设计与确认记录。未找到单独的仓库设计文件。 [预测实现](../scripts/26_prediction_robustness.py) · [预测验证](../scripts/26_validate_prediction_robustness.py) · [统计实现](../scripts/26_evaluate_prediction_robustness.py) · [统计验证](../scripts/26_validate_prediction_robustness_statistics.py) · [系统验收](../outputs/predictions/phase26_system_acceptance/summary.md)
- Phase 26.4 的执行摘要、预测与统计命令日志、拟合事件日志、完整性报告、预检 SHA-256 清单和三个正式 manifest。直接读取病例群组及术式支持汇总、模型指标、配对统计和 Bootstrap 诊断。为核对病例数和预测来源，仅在本地连接冻结验证病例与正式私有预测。训练记录只用于术式字典核对，未评价最终测试记录。 [正式执行 manifest](../outputs/predictions/phase26_execution/manifest.json) · [预测 manifest](../outputs/predictions/robustness/phase26_run/manifest.json) · [统计 manifest](../outputs/predictions/robustness_statistics/phase26_run/manifest.json)
- Phase 26.5 下列九项交付、当前进度表及 Git `HEAD` 中的此前版本、`Unified_Dataset/.gitignore` 与同范围 Git 索引。历史材料只核验其哈希或元数据；报告不输出患者或病例键。

### 九项交付文件

| 文件 | SHA-256 |
| --- | --- |
| [论文结论](Phase_26_prediction_robustness_manuscript_conclusions.md) | `fe0334b50bb157507ac0da4832f9f6e1750a8de53fb7cc3dcc68b1d379b13071` |
| [聚合结果 CSV](Phase_26_prediction_robustness_results.csv) | `8cf83837d9ae338441e2d0bb93e36b7050029d474f907a9ddcaf4c6bf36952a6` |
| [区间索引](Phase_26_prediction_robustness_interval_inventory.md) | `75877151c5c03a0d9db612fdfea6605f61690f755c337b7a31d3619221e82a03` |
| [预测表现图](Phase_26_prediction_performance.png) | `d6699f025b37fa295d3759c381cc3e8fe7631ee20983d687525afbb74fefe6dd` |
| [评价子集效应图](Phase_26_evaluation_subset_effects.png) | `6aaf42ff914a45da490b5f202cc31690d18a27093c69044d650dcbd74bd210ef` |
| [训练队列效应图](Phase_26_training_cohort_effects.png) | `1d473b12e89b6c407c2140fa4ed41ab1a7fb6010b410215c95b313c7037e4173` |
| [校准与术式支持图](Phase_26_calibration_and_procedure_support.png) | `706077289bfde1a989b8abfa2640ace4c203ecf5eda82c2dca2c8a5b3ccaebfe` |
| [交付 manifest](Phase_26_deliverable_archive_manifest.json) | `61badb89459dd928fc5882831c437f6111b1728f20eb6b0e4cf1ba498937c369` |
| [研究进度](Research_progress.md) | `5b5ab6496a44637c5be63a7018fab0ff075c081d73aa5d3f9f7c6d8d2b8002be` |

## 2. 检查清单

| # | 检查 | 结果 |
| --- | --- | --- |
| 1 | 已确认设计与实现、既有测试及运行记录可追溯 | 通过 |
| 2 | 正式 manifest、输出校验和与预测 manifest 固定值 | 通过 |
| 3 | 九项交付、255 个历史路径和 32 个 Smoke 路径 | 通过，含一项经授权的进度修改 |
| 4 | 10 单元、79,370 条评价记录、8,715 例 Master 病例、5,711 名患者 | 通过 |
| 5 | 3 张 P0 表、4 次子集 LightGBM 拟合、Master P1 归档复用及正式/Smoke 隔离 | 通过 |
| 6 | 15 项预定对比、75 个区间、150 个端点 | 通过 |
| 7 | 正文主要数字、效应方向、来源与单位 | 通过 |
| 8 | 四张主表、一张诊断表、聚合 CSV 和完整区间索引 | 通过 |
| 9 | 四张 PNG 的数据位置、区间、参考线、布局和 300 dpi | 通过 |
| 10 | 科学表述与研究设计边界 | 通过 |
| 11 | 本工作包 3/11、8 项待办及 Final Validation Scheduling | 通过 |
| 12 | 14/23 整体分母的任务清单可追溯性与标签 | 非阻塞 · P2-01 |
| 13 | 聚合 CSV 的 Git 交付 | 非阻塞 · P2-02 |
| 14 | Phase 26 新增私有预测和字典未被 Git 跟踪，聚合文件不含身份或逐病例信息 | 通过 |
| 15 | 既有原始数据与历史私有产物受 Git 忽略规则保护 | 未通过 · P1-01，阻塞关闭 |

## 3. 正式实验与独立数值核对

独立按评价单元检查了私有预测与冻结验证病例的一一对应，累计 79,370 条，Master 验证面板为 8,715 例、5,711 名患者。拟合事件日志记录 3 张正式 P0 分位数表，训练规模 40,442、31,985、40,114，调用阈值全为 1。正式 LightGBM 拟合恰为 Complete-case 与 Duration ≤ 720 各自的 P50/P90，共 4 次。Master P1 与冻结归档逐病例对齐，原始 P90 保持空值，零原始交叉来自同批全验证集的零计数。正式归档未纳入 Smoke 单元。

| 核验对象 | 最大绝对误差 |
| --- | ---: |
| 从冻结验证病例及私有预测重算 10 个单元指标 | 2.842 × 10⁻¹⁴（按各指标原单位） |
| Master P1 两列正式预测与历史归档逐例比对 | 5.684 × 10⁻¹⁴ 分钟 |
| 从单元汇总重算 75 个对比点估计 | 1.592 × 10⁻¹¹（分钟或百分点） |
| 聚合 CSV 对照正式档案，75 个点及 150 个端点的原始数值字符串 | 0 |
| 论文四张主表、诊断表及区间索引 | 0.000499458（分钟或百分点），符合保留三位小数 |

15 项均与正式 manifest 的预注册对比定义一致，覆盖 5 项 Model Effect、6 项 Evaluation-subset Effect、4 项 Training-cohort Effect，每项有 5 个指标区间。两份森林图使用前述区间的子集。校准超出率和覆盖率的符号与倒置区间一致。Bootstrap 诊断中每个抽样总体均有 10,000 个有效重复、0 个无效重复。以正式 CSV 的保存端点做对照，本审计未重采样。 [正式评价指标](../outputs/predictions/robustness/phase26_run/evaluation_metrics.csv) · [正式术式支持](../outputs/predictions/robustness/phase26_run/procedure_support.csv) · [正式对比](../outputs/predictions/robustness_statistics/phase26_run/paired_contrasts.csv) · [Bootstrap 诊断](../outputs/predictions/robustness_statistics/phase26_run/bootstrap_diagnostics.csv)

| 正文重点 | 正式证据 |
| --- | --- |
| Master P1−P0 MAE | +16.377 分钟 [15.117, 17.673] |
| Master P1−P0 P90 pinball loss | +4.526 分钟 [3.893, 5.185] |
| Master P1 / P0 超出率 | 10.281% / 12.347% |
| Master P1−P0 平均宽度 | +45.651 分钟 [44.165, 47.133] |
| Duration ≤ 720 的 P1−P0 差距变化 | MAE −1.692 [−2.186, −1.241]，pinball −1.142 [−1.530, −0.797]，单位分钟 |
| Complete-case 的 P1−P0 差距变化 | MAE +0.332 [−0.316, 0.961]，pinball −0.021 [−0.352, 0.289]，单位分钟 |
| Complete-case 重训 | P1 MAE −0.437 分钟 [−0.635, −0.244]。未知术式和 P0 fallback 均由 52 增至 67 |
| Duration ≤ 720 重训的 pinball 变化 | P0 −0.202 [−0.347, −0.034]，P1 +0.150 [0.014, 0.309]，单位分钟 |

正文亦与档案支持的 88 例验证长时手术、328 例训练长时手术、Complete-case 训练规模减少约 21%、P1 MAE 改善约 0.56%、单例术式由 270 增至 293 等量级一致。诊断表按规定把比例转换为百分比，差值表保留百分点，P1 显式 fallback 以 N/A 表示。聚合 CSV 为 6 条人群汇总、10 条评价单元与 75 条指标级对比，共 91 条。检查了其中所有对应源字段。

## 4. 科学表述

- 方法段落第 16–20 行区分固定 Master 训练、变更验证病例组成的主要分析，以及固定验证病例、变更训练来源的补充分析。病例等权，患者作为聚类抽样单位，重叠面板共用 Master 抽样。79,370 是累计评价次数，唯一 Master 验证病例数见 Table 1。
- 结果与讨论第 24–28、118–120 行区分损失、边际超出率及效应量级。区间跨零时维持方向和幅度的不确定性。结论限定在所比较的历史经验分位数与 procedure-only LightGBM。
- 局限段落第 124–130 行说明预约术式尚未正式验证、P2 待审批、真实时长截断的回顾性质、Complete-case 的组分变化、训练规模与组分等无法单独归因，以及逐项区间未校正多重比较。边际校准的范围与条件保证明确区分，P90−P50 标为分位数间距。最终测试仍未评价。
- 第 134 行把排程效用留给预先定义的配对实验。论文未把预测损失或边际校准直接转化为运营获益结论。 [论文结论](Phase_26_prediction_robustness_manuscript_conclusions.md)

## 5. 图件

逐张打开四张 PNG，核对模型标记、样本量、方向、轴单位、区间和参考线。另按图上刻度将正式 CSV 数值映射到宽 1,340 像素的预览图，独立检查 88 个点和森林图的 80 个区间端点。点和端点的最大可视位置差分别为 2.17、2.42 像素，包含像素取整与线宽影响。两个超出率面板的 10% 参考线位置差最大 1 像素。绝对表现纵轴从零起，两张森林图含零参考线，单位分面，图面无患者或病例标识。标签可辨，未发现影响解读的遮挡或截断。

| 图 | 尺寸 | 审计 |
| --- | --- | --- |
| 预测表现 | 3357 × 1324 | Master-trained 三面板点值和 10% 线一致 |
| 评价子集效应 | 4034 × 1439 | 子集 − Master，及其 P1−P0 差距变化，方向与端点一致 |
| 训练队列效应 | 4034 × 1263 | 同面板 subset-trained − Master-trained，方向与端点一致 |
| 校准与术式支持 | 3452 × 2178 | 实心、空心与模型标记正确，未知术式与 fallback 口径正确 |

四张 PNG 文件的嵌入分辨率均等同于 300 dpi。

## 6. 进度口径

当前第 7–17 行是 **Phase 24 起的调度敏感性、预测稳健性及后续工作包**。11 项中 3 项 Completed，8 项 Pending。此前 Git `HEAD` 中的同一张表是 2/11，Phase 24 和 Phase 25 两项已完成工作在两版中各出现一次。此次修改把 Prediction Robustness Analysis 从 Pending 置为 Completed，同时调整了 P2 和最终预测模型选择的标签。第 14 行仍单列 Final Validation Scheduling。其他待办为患者特征审批、P2、预测模型调度敏感性、最终预测模型选择、协议冻结、最终测试评价和论文整合。

**P2-01 · 非阻塞。** 第 19 行的原文是“本表共 11 项，已完成 3 项，待完成 8 项”，该统计本身正确。与用户所述此前 14/23 相比，报告缺少可验证的完整 23 项清单和去重映射。查阅当前文件、此前 Git 版本、仓库 Markdown 与相关 Git 历史，未找到这一清单。因此已确认本工作包历史任务无遗漏或重复，尚不能确认整体任务全集或核准 15/23。建议将 3/11 明标为“当前工作包进度”，找到清单后以“整体研究任务进度（23 项冻结清单）”另列，并交叉核对同一项在两套清单中的归属。 [当前进度](Research_progress.md)

## 7. Git 交付、隐私及关闭条件

**P1-01 · 高严重度，阻塞。** `git ls-files` 在 `Unified_Dataset/data/` 下列出 **12 份已跟踪文件**（5 份原始 CSV、7 份处理后 CSV），并列出 **8 份历史 `outputs/**/*PRIVATE*` 文件**。例如 `data/raw/epic_patient_information.csv` 与 `outputs/predictions/lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv` 均在索引。对这两个路径执行普通 `git check-ignore -v` 无匹配，使用 `--no-index` 才分别显示第 4 行 `data/` 和第 5 行 `outputs/`。这证明存在忽略模式，但文件已被跟踪，未满足用户要求的保护条件。Phase 26 正式预测与训练字典均未被跟踪，普通 `git check-ignore -v` 命中 `outputs/`，正式私有目录的继承 ACL 已禁用。建议由数据治理负责人按数据使用协议复查授权、仓库可见性及既有历史，并在另行批准后确定受控归档、索引和历史的处置。复验时应同时检查 Git 索引与忽略规则。本审计不更改既有数据或仓库历史。

**P2-02 · 非阻塞。** 聚合 CSV 仍命中 `Unified_Dataset/.gitignore:7:*.csv`。本地交付及 SHA-256 完整，其 91 行均为汇总，无患者标识、病例标识、单病例预测、逐术式受控字典或患者抽样索引。若人工批准纳入版本控制，建议把下列精确例外放在 `Unified_Dataset/.gitignore` 中的现有 CSV 例外组。为本地交付保留聚合文件不受此问题阻塞。

```gitignore
!/reports/Phase_26_prediction_robustness_results.csv
```

## 8. 历史完整性与执行边界

预检清单中的 255 个历史路径覆盖本次核验。254 项现有文件 SHA-256 与预检一致。唯一授权差异为进度表，修改前从 Git blob 独立取得 `c2fcf75fed24cdb449ac470c99bca98d7ee1847bc797d96392c9d7dfe32a4e74`，修改后为 `5b5ab6496a44637c5be63a7018fab0ff075c081d73aa5d3f9f7c6d8d2b8002be`，均与交付 manifest 一致。32 个 Smoke 及首轮尝试归档文件的哈希完全匹配。三个正式 manifest 的输出哈希全部通过，正式预测 manifest 固定值为 `51c003f0a66bb97fb87521a1898333ea6cb46ec0c690744b59a3df06424c6d4a`。

本轮仅新增此审计报告。未修复其他文件，未修改 Git 忽略规则或执行 add、commit、push。未重新训练、重采样或生成 Bootstrap 区间，未运行排程，未选择最终模型、改变 P2 审批或使用最终测试表现。**等待人工处置 P1-01 后复审关闭条件。**


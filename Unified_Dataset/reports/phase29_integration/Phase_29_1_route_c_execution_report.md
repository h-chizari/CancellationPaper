# Phase 29.1 · Route C 执行报告

2026-12-26 · Peter 本地 Master Validation · 匹配重建与预测整合

## 1. Executive Summary

**PASS_READY_FOR_REVIEW**。Route C 获批的四次真实尝试全部成功。匹配 P1 与 Scheduling 归档两列各 8,715 个数值逐一精确相等。正式 P1 取自历史 Scheduling 文件。P2 由 Peter 本地重建。三模型完整面板 26,145 行，清单投影 4,800 行。35 项验收见[最终补充报告](Phase_29_1_final_acceptance_addendum.md)。本轮完成预测输入验证，调度复用仍为 0。

## 2. Approval Evidence

Peter 以本次续执行指令批准 `matched-rebuild`，限 4 次真实尝试，失败也占用次数。执行标识为 `route_c_master_01`。授权时间为 2026-12-26T13:14:49.776998+08:00。沿用原设计决策的历史快照，当前批准单独写入 `route_c_acceptance_01/route_c_approval.json`。

Hassan 学术范围为 `CONFIRMED_BY_EXISTING_EMAIL_INSTRUCTIONS`。证据为 Peter 本次提供的邮件原文引述，未访问邮箱。

> P2 = procedure + age + sex, labelled exploratory. Keep LightGBM fixed, with XGBoost as a robustness check.

> Finish P0/P1/P2 and the sensitivity runs, then freeze the protocol (model, λ, metrics) before a single test-set run.

该证据限定研究范围、探索性标签与执行顺序。没有据此推断 Hassan 批准了本地实现、容差或历史调度复用。Qian 完整病例预测为 `NOT_AVAILABLE_LOCALLY`，原始来源确认为 `NOT_OBTAINED`。本次 `PETER_LOCAL_MATCHED_REBUILD` 未复用 Qian 预测。Test 评价、调度及下一阶段均未获授权，最终协议未冻结。

## 3. Previous Development Evidence Verification

原 `synthetic_02` 的 51 项通过记录和 `preflight_02` 的条件性结果完整。原验收 19 项通过、8 项有条件、8 项未执行。复核原授权、阻塞项、来源、历史指标、P1 等价及复用记录后保留其原始状态。原有 Route C 已能区分外部归档路线。本轮补充授权证据绑定、使用次数限制、真实编码与命名预测核验、候选证据保留、三方逐例比对及两份报告的独立核对。原代码副本保存于验收目录的两个 `.before` 文件。

| 模块 | 修改前 SHA-256 | 修改后 SHA-256 |
| --- | --- | --- |
| 29_prepare_model_predictions.py | `5c8414a812d7c087239a6c607a64012f293b7519e91bac2371e2c97a49eb3801` | `6680c5c3e62a3402d3703599f438478dc8c4e505f514f8cf96bfa34656f6ec07` |
| 29_validate_model_predictions.py | `1cc3f0cb0a515ddcacdb11c1ec79d4c9a54b6c1992242e254b06df2debbd4355` | `f231f43fbe3a8ee278980f33535fb473ebcc7a3ec3c1701758cd342488387855` |

变更后使用独立目录。原 51 项与 7 项新测试合计 58/58 通过。UT52–58 核查 A/B 外部证据和 C 的次数、Qian 归档、Test、容差及学术范围限制。`preflight_03` 的只读检查通过。其独立命令未带授权，按设计保留 `PREFLIGHT_CONDITIONAL`。随后 `authorised_gate.json` 校验哈希、审批、患者隔离、历史文件和输出目录后通过，正式目录 `preflight.json` 为 `PREFLIGHT_PASS`。真实执行只使用新证据。

## 4. R29.1-01 至 R29.1-05

| 项目 | 核查结论 | 证据 |
|---|---|---|
| 01 审批 | Peter 批准本地四次尝试，使用既有学术范围，排除外部预测复用 | 授权原件及当次批准快照 |
| 02 环境 | 本机版本固定，分别注明 Phase 27、28 证据范围 | 第 5 节，preflight.json |
| 03 编码 | 四个分位模型编码与命名推理通过，保留四条警告 | 第 8 节，P1/P2 编码与预测日志 |
| 04 等价 | 全量逐例零超限，正式值取自 Scheduling 原件 | 第 9 节，p1_casewise_equivalence.json |
| 05 报告 | P1/P2 共十个汇总值符合公布精度 | 第 11 节，qian_report_consistency.json |

## 5. Repository and Environment

分支 `main`，HEAD `af1d220eaad2c735f762aeb7f87b71e78ceda6f1`。两个整合脚本为本地未跟踪文件，以 SHA-256 单独固定。Windows AMD64，24 个逻辑处理器，LightGBM 线程数 4。未安装或调整依赖。

| 项目 | Peter 本机 | Qian Phase 28 源码中的约束 |
|---|---|---|
| Python | 3.10.0 | 3.12.16 |
| pandas / NumPy | 2.3.3 / 2.2.6 | 2.3.3 / 2.2.6 |
| SciPy | 1.15.3 | 1.18.1 |
| LightGBM | 4.6.0 | 4.6.0 |
| scikit-learn | 1.7.2 | 1.10.0 |
| XGBoost | 3.2.0，未运行 | XGBoost 脚本限定 3.3.0 |

在 `Joint_Experiments/prediction/` 下，Phase 27 的 `p2_lightgbm/run_p2_validation.py` 第 121–126 行动态记录环境，配套 `run_p2_paired_bootstrap.py` 第 110–124 行做版本核对。现有本地证据不足以确认当时所有实际版本。Phase 28 的 `p2_lightgbm/run_p28_duration_720.py` 第 35–36、188 行及 `p28_xgboost/run_p28_xgboost.py` 第 33–34、68 行限定上表版本。`Phase_28_aggregate_numerical_audit.md` 第 40 行记录 D1 与 E1 水平一致。汇总一致不能证明两个历史环境完全相同。本次仅主张本地匹配重建。

## 6. Route C Execution

冻结 Master Train 40,442 例、26,654 名患者，Master Validation 8,715 例、5,711 名患者，跨分区重叠 0。四个冻结文件原始字节和 LF 指纹均有记录。工作树 CRLF 规范化后与 LF 索引和归档一致。授权绑定训练指纹 `cb52c099df001ed5cf7a57d8a507d5c7ffd16ec62a32134bb883ef7b433efc20`，验证指纹 `cd45eacfb2505c60ef88e411a8c5e5898f3ac0c1335f388b67dc75a77b8f51ac`，并包含 HEAD、代码、两份新 manifest、模型协议和预先指定的数值阈值。

P0 复用 Phase 26 的 Master → Master 历史表对应预测，阈值 1，线性经验分位数，未知术式使用训练全局分位数。P1/P2 统一采用 LightGBM quantile，100 棵树，学习率 0.05，31 叶，随机种子 42，4 线程。训练目标使用 log1p，逆变换使用 expm1，最终 P90 取 P50 与原始 P90 的较大值。完整参数见逐次拟合日志。未搜索超参数。

仓库根目录实际命令与墙钟耗时如下。记录用于审核，真实拟合配额已耗尽，不可重放。各条命令的起始时间和标准输出、错误流位于验收目录 `*_cli.json`。

退出码 0，命令耗时 2.003107 s。

```powershell
python -B Unified_Dataset/scripts/29_validate_model_predictions.py --run-unit-tests --output Unified_Dataset/outputs/predictions/phase29_integration/synthetic_03
```

退出码 0，命令耗时 4.561550 s。

```powershell
python -B Unified_Dataset/scripts/29_prepare_model_predictions.py --preflight-only --tests Unified_Dataset/outputs/predictions/phase29_integration/synthetic_03 --output Unified_Dataset/outputs/predictions/phase29_integration/preflight_03
```

退出码 0，命令耗时 12.261909 s。

```powershell
python -B Unified_Dataset/scripts/29_prepare_model_predictions.py --route matched-rebuild --tests Unified_Dataset/outputs/predictions/phase29_integration/synthetic_03 --approval-record Unified_Dataset/outputs/predictions/phase29_integration/route_c_acceptance_01/route_c_approval.json --approval-sha256 7c39ee7a9e8820c3016bdc865116e3abbbe2551066c940e259a433e02699f40e --output Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01
```

退出码 0，命令耗时 1.879647 s。

```powershell
python -B Unified_Dataset/scripts/29_validate_model_predictions.py --verify-real --input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01
```

## 7. Actual Model Fit Counts

| 次序 | 模型 | α | 输入顺序 | 编码列数 | 拟合秒数 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | P1 | 0.5 | PRIMARY_PROCEDURE_NM | 1596 | 0.183577 | success |
| 2 | P1 | 0.9 | PRIMARY_PROCEDURE_NM | 1596 | 0.148263 | success |
| 3 | P2 | 0.5 | PRIMARY_PROCEDURE_NM, AGE_YEARS, SEX | 1599 | 0.188180 | success |
| 4 | P2 | 0.9 | PRIMARY_PROCEDURE_NM, AGE_YEARS, SEX | 1599 | 0.168506 | success |

真实拟合尝试 4，成功 4，失败 0。P0 重建 0。回归套件中的四次合成拟合单独计数。正式目录中每次均有起止日志，目录外的 `.route_c_master_01.attempted.json` 绑定批准哈希及次数上限。没有重试。

## 8. Feature Encoding and Warning Verification

P1 的输入与转换顺序均为术式。P2 输入顺序为术式、年龄、性别，转换器按术式、性别、年龄输出。两种模型的术式类别编码占 1,596 列，P2 另含性别和标准化年龄，总计 1,599 列。分类缺失使用 `__MISSING__`，未知类别相应编码块全零。数值缺失用训练中位数，按训练参数标准化。本批输入特征缺失均为 0，验证集出现 69 例未知术式，未知性别 0。缺失处理核查基于转换器配置及训练统计量。

四次预测均保留警告 `X does not have valid feature names, but LGBMRegressor was fitted with feature names`。逐一核对特征顺序、类别位置、编码列数、编码名称与 Booster 名称映射。同一模型的 P50/P90 在各自训练和验证矩阵上的指纹分别完全一致。对全部验证病例，采用 `validate_features=True` 的命名 Booster 与原 Pipeline 在逆变换后的 P50 和原始 P90 上最大绝对差 0 分钟。未发现列错配，警告与传递名称元数据有关。详见两份 `*_encoding.json` 和两份 `*_prediction.json`。

## 9. P1 Casewise Equivalence

固定规则为 `abs(candidate − reference) ≤ 1e−10 + 1e−12 × abs(reference)`。以唯一验证键全量对齐。三组比对均缺失 0、额外 0、交叉证据冲突 0。

| 候选 → 参照 | 分位数 | 行数 | 精确相同 | 非精确 | 最大绝对差 (min) | 平均绝对差 (min) | 最大相对差 | 超限 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Matched → Scheduling | P50 | 8715 | 8715 | 0 | 0 | 0 | 0 | 0 |
| Matched → Scheduling | P90 | 8715 | 8715 | 0 | 0 | 0 | 0 | 0 |
| Matched → Phase 26 | P50 | 8715 | 7839 | 876 | 5.68434189e-14 | 2.361138e-15 | 1.77204087e-16 | 0 |
| Matched → Phase 26 | P90 | 8715 | 8060 | 655 | 5.68434189e-14 | 2.46712831e-15 | 2.51309099e-16 | 0 |
| Phase 26 → Scheduling | P50 | 8715 | 7839 | 876 | 5.68434189e-14 | 2.361138e-15 | 1.77204087e-16 | 0 |
| Phase 26 → Scheduling | P90 | 8715 | 8060 | 655 | 5.68434189e-14 | 2.46712831e-15 | 2.51309099e-16 | 0 |

两份历史归档没有可配对的 P90_RAW，逐例原始分位数比较为 `NOT_COMPARABLE`。同批全验证零交叉证据与本次匹配 P1 实测零交叉相符。正式面板历史 P1 保留原始列空值。

## 10. P0/P1/P2 Prediction Metrics

| 模型 | n | P50 MAE (min) | P90 Pinball (min) | 超出 (%) | 覆盖 (%) | 校准绝对差 (百分点) | 平均间距 (min) | 中位间距 (min) | 原始 / 修正交叉 (例) | 未知术式 (例) | 显式回退 (例) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0 | 8715 | 61.222662 | 20.119821 | 12.346529 | 87.653471 | 2.346529 | 114.991038 | 102.700000 | 0 / 0 | 69 | 69 |
| P1 | 8715 | 77.599623 | 24.645622 | 10.281124 | 89.718876 | 0.281124 | 160.642042 | 174.163866 | 0† / 0 | 69 | 不适用 |
| P2 | 8715 | 77.614573 | 24.662664 | 10.372920 | 89.627080 | 0.372920 | 160.355901 | 172.232732 | 0 / 0 | 69 | 不适用 |

† 历史 P1 原始交叉由同批零计数推导，匹配 P1 另有 8,715 条实测原始值。P0、P2 使用实际原始值。超出采用严格大于，等于 P90 计入覆盖，校准差为超出率与 10% 的绝对百分点距离。间距表示 P90 减 P50。P1/P2 无显式回退。P2 保持探索性、回顾性定位。

## 11. Qian Report Consistency

来源为 `Joint_Experiments/reports/P2_prediction_manuscript_conclusions.md` 第 109–110 行和 `Phase_28_prediction_robustness_manuscript_conclusions.md` 第 64–65 行。前者公布四项，后者另给覆盖率。对相同指标只计一次。先独立计算，将超出和覆盖转换为百分数，再按三位小数核对。

| 模型 | 指标 | 本次独立复算 | Qian 三位小数 | 绝对差（对应单位） | 核验 |
| --- | --- | --- | --- | --- | --- |
| P1 | MAE (min) | 77.599622684 | 77.600 | 0.000377316 | PASS |
| P1 | Pinball (min) | 24.645621613 | 24.646 | 0.000378387 | PASS |
| P1 | 超出 (%) | 10.281124498 | 10.281 | 0.000124498 | PASS |
| P1 | 覆盖 (%) | 89.718875502 | 89.719 | 0.000124498 | PASS |
| P1 | 平均间距 (min) | 160.642042237 | 160.642 | 0.000042237 | PASS |
| P2 | MAE (min) | 77.614573125 | 77.615 | 0.000426875 | PASS |
| P2 | Pinball (min) | 24.662664002 | 24.663 | 0.000335998 | PASS |
| P2 | 超出 (%) | 10.372920252 | 10.373 | 0.000079748 | PASS |
| P2 | 覆盖 (%) | 89.627079748 | 89.627 | 0.000079748 | PASS |
| P2 | 平均间距 (min) | 160.355901354 | 160.356 | 0.000098646 | PASS |

匹配候选与正式面板两套核对均通过。最大舍入差为 0.000426875 分钟和 0.000124498 个百分点。该结果仅支持公布精度一致。训练协议一致与 P1 逐例等价有各自独立证据。未获得 Qian 病例级 P2，无法验证两套 P2 逐例等价。

## 12. Complete Prediction Panel

正式面板 `model_predictions_PRIVATE.csv` 共有 26,145 个唯一模型与病例组合，P0、P1、P2 各 8,715 条。验证集唯一病例 8,715，患者 5,711。三套键集合分别与冻结验证集相等。重复、缺失、额外、非验证病例、非法分位数均为 0。历史 P0 取自 `robustness/phase26_run/private/predictions_PRIVATE.csv` 的 Master 单元，P1 取自 `lightgbm_P1_scheduling/validation_predictions_PRIVATE.csv`。保留两份匹配候选用于核验。发布的 P2 与本地匹配候选相同。

## 13. Frozen Scheduling Projection

`P1_expanded` 和 `P1_independent` 各 100 组，每批原始 ordinary、overloaded 各 50 组，每组 8 例。共 1,600 个不同病例及 1,600 名不同患者。每模型 1,600 行，总计 4,800 行。以原队列、原场景、清单及顺序定位病例，再按模型和病例键关联面板。原场景与顺序完全保留。未重抽样或重新分层。

独立复查增加了一个跨历史文件的精确相等探针。直接以往返精度解析两个历史 CSV 时，冻结清单相对 Scheduling 预测文件的 P50 有 171 个值、P90 有 125 个值末位不同，最大差均为 5.684341886080802×10⁻¹⁴ 分钟。用 pandas 默认解析原预测文件可精确复现全部清单值。此差异在本次生成前已存在，低于预设等价阈值。正式核验分别逐值对照两个来源，`reference_p50/reference_p90` 对原清单不一致 0，模型 P50/P90 对正式面板不一致 0。没有改写原值或调整验收容差。

## 14. Historical Reuse Eligibility

`ELIGIBLE_PENDING_SCHEDULING_ACCEPTANCE`。保留 Scheduling 原始精确 P1 输入，匹配 P1 单独作为证据。后续若调度验收通过，预计 400 条 P1 历史候选与 800 条新增记录合计 1,200 条。本次实际复用 0，新增调度 0。后续仍需通过历史复用文件列明的调度验收条件。

## 15. Independent Numerical Verification

独立验证器以 `--verify-real` 重新读取落盘产物并返回 PASS。其独立评分对正式 P0、P1、P2 表的最大绝对差分别为 2.842170943040401×10⁻¹⁴、3.552713678800501×10⁻¹⁵、4.440892098500626×10⁻¹⁶。历史未舍入指标复算最大绝对误差 2.84217094304e-14，绝对阈值 1×10⁻¹²。

发布后又以独立 CSV 解析、冻结验证键关联、逐例误差和精确求和复查正式及候选指标。最大绝对差 2.84217094304e-14。同时核对原始分位数、交叉、历史来源、患者、真实时长、原清单、模型预测双层映射及 31 个正式输出哈希。复查只读取已有预测。聚合审计结果保存于 `post_run_integrity.json`。

## 16. Protected Assets

400/400 项原保护资产通过，其中包括 9 个设计交付。上一轮 33 项整合资产中 31 项字节未改，2 项脚本按授权更新，原件备份与前指纹一致。未授权变化 0。研究进度、设计决策、Qian 源码与报告、冻结数据和清单未改。私有文件均位于本地 Git 忽略目录，未进入索引。逐文件比对见 `protected_assets.csv`。

## 17. AC29.1-01 至 AC29.1-35

35 项逐项复评，35 PASS，0 CONDITIONAL，0 NOT_EXECUTED，0 FAIL。完整证据见补充报告与 `route_c_acceptance_01/acceptance_checklist.csv`。保留原 19/8/8/0 检查表。

## 18. Deliverables and SHA-256

以 `Unified_Dataset/outputs/predictions/phase29_integration/` 为下列路径根。正式目录含 31 个由 manifest 绑定的文件及 manifest 本身。验收目录另存前后保护清单、CLI 记录和授权原件。授权快照与原件解码为相同 JSON 对象，序列化字节不同。CLI 和正式 manifest 的 `approval_ref` 使用原件字节哈希。

| 对象 | SHA-256 |
| --- | --- |
| synthetic_02/manifest.json | `3e639936e5e0d798b32624a14de563c2d54ab08ecf98688c427bfb237250e9f7` |
| preflight_02/manifest.json | `dc317cec4eff8332860855bc93f76ffe9ce27e4d0bbbe61055673e542f7e6728` |
| synthetic_03/manifest.json | `3935531a181e71e9648d69f3cef7c81bc015d6e46f80629f43c9a96f09f175e3` |
| preflight_03/manifest.json | `be1def924692a564ba0b15ff6f1d3aeafd126a96fb42f280b412e935860df9c2` |
| route_c_acceptance_01/route_c_approval.json | `7c39ee7a9e8820c3016bdc865116e3abbbe2551066c940e259a433e02699f40e` |
| route_c_master_01/decision_approval_record.json | `a216bf8f5120d5f9f21f2d82c5ca88850d9fec1767434e1ca6b26146a0839932` |
| route_c_master_01/manifest.json | `a6053ff04f4dd6cf5c10e1dfd38cdd217480cdc8771742a00ac65a1640be46a6` |
| route_c_master_01/model_predictions_PRIVATE.csv | `ccdcb5d59e6f1dee774dc479388f09d1c5ff890ec5b8edbfc2f6aa87ed776ee0` |
| route_c_master_01/case_list_predictions_PRIVATE.csv | `10db44d3102a97c98bf3394bd1e93ce42e687b190474f9f82082b3b6d748edb3` |
| route_c_master_01/matched_p1_PRIVATE.csv | `229f2e12265cdc61d983cd26f2ffcdfefc3731cec5bd127297f3af2511aa45e4` |
| route_c_master_01/matched_p2_PRIVATE.csv | `0ebd1c6e2b2f5d619881141e84b4a4ef06f234cebe3fed8feb564489f5201870` |
| route_c_acceptance_01/post_run_integrity.json | `cee0c09a84596eb8668e87fd76f1dddd397ffe5b3131c7dce8dc5119322b2eb5` |

完整路径、字节数和 SHA-256 见 `route_c_acceptance_01/deliverables.csv`。该索引收录模块、两份报告、四组目录与尝试标记。索引自身哈希在交付消息单列，避免自引用。

## 19. Execution Boundaries

本阶段 4 次真实 LightGBM 尝试，未增加其他真实拟合。P0 重建及阈值搜索、模型选择和调参、XGBoost、其他队列敏感性、Bootstrap、MILP、Replay、调度复用均为 0。Test 仅供冻结分区结构核验，预测、评价、调度均为 0。未修改 λ，未冻结最终协议，未执行 Git 暂存、提交或推送。

## 20. Remaining Issues and Final Recommendation

无未通过的整合验收项。Qian 原始逐例预测与其 Phase 27 完整环境仍无法直接核对。本报告不主张 P2 病例级历史复现、模型优越性或调度效益。建议 Peter 独立复核批准范围、等价证据与双层投影后，另行决定是否授权 Phase 29.2。当前停在 Phase 29.1。

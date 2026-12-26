# Phase 29.1 · 最终验收补充报告

2026-12-26 · `route_c_master_01` · **PASS_READY_FOR_REVIEW**

## 判定与证据范围

35 项均逐项复评。通过 35，有条件 0，未执行 0，失败 0。上轮 19 项已通过项重新核对，8 项有条件与 8 项未执行项通过本次授权、真实匹配和独立验证补齐。既有 [条件性验收](Phase_29_1_acceptance_report.md) 及其原始清单继续保留。

[Route C 执行报告](Phase_29_1_route_c_execution_report.md) 记录命令、模型配置、实际警告、全部指标和环境证据，SHA-256 为 `26ed1afdd321feb119c01c63aa8a1acc50faeccb075ebf5add0e8bf2a929bfbf`。正式目录为 `Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01/`，验收目录为同级 `route_c_acceptance_01/`。下表中的预检、指标及模型文件在正式目录，执行前后审计、命令日志、授权原件与交付索引在验收目录。

## 逐项复评

| 编号 | 原验收标准 | 上轮 | 复评 | 本轮依据 |
| --- | --- | --- | --- | --- |
| AC29.1-01 | Phase 29.0 九份设计资产完整 | PASS | PASS | 冻结设计母清单及八个交付的 SHA-256 全部符合执行前快照，原决策登记未改。见 protected_assets.csv。 |
| AC29.1-02 | Peter 决策及审批边界记录正确 | PASS | PASS | route_c_approval.json 记录 Peter 批准、Hassan 原文范围、Qian 原件缺失及未授权事项。正式快照解码内容一致。 |
| AC29.1-03 | 本地版本及环境确认 | PASS | PASS | HEAD、两模块指纹、Python 3.10.0 及六个依赖版本绑定一致。Phase 27 未确认项与 28 源码约束分列于执行报告第 5 节。 |
| AC29.1-04 | 冻结数据指纹通过 | PASS | PASS | 四个冻结 CSV 的工作树 CRLF 规范为 LF 后均与归档及索引相符，训练与验证指纹同批准记录。见 preflight.json。 |
| AC29.1-05 | Train/Validation 分区及患者关联通过 | PASS | PASS | 独立核对训练 40,442 例、26,654 人，验证 8,715 例、5,711 人，患者重叠 0。见 authorised_gate.json 和 post_run_integrity.json。 |
| AC29.1-06 | P0 来源及协议通过 | PASS | PASS | Phase 26 Master 历史 P0 两列精确复用，阈值 1，69 例未知术式均按历史记录回退。无重建。见 P0_model_manifest.json。 |
| AC29.1-07 | P1 历史来源及协议通过 | PASS | PASS | Scheduling P1 与 Phase 26 同批全量比对，零超限，原始交叉以同批记录为凭。见 archive_integrity.json。 |
| AC29.1-08 | P2 完整来源或获批生成路线确认 | CONDITIONAL | PASS | Route C 执行批准、本地四次配额与独立输出绑定，不依赖 Qian 逐例文件。P2 源于本地匹配。见 P2_model_manifest.json。 |
| AC29.1-09 | P1/P2 训练及预测协议可比 | CONDITIONAL | PASS | 样本、分位数和 LightGBM 参数配对，P2 仅加年龄、性别。四次命名复核最大差 0。见 matched_control_manifest.json 与两份编码日志。 |
| AC29.1-10 | P1 等价容差在真实生成前固定 | PASS | PASS | 早于尝试标记的批准文件固化逐例绝对 1e−10、相对 1e−12 和未舍入历史指标绝对 1e−12。UT57 验证拒绝篡改。 |
| AC29.1-11 | P1 逐病例等价检查完成并正确判定 | NOT_EXECUTED | PASS | 三对各 8,715 行，缺失、额外、超限均为 0。Matched 与 Scheduling 两列精确相等。见 p1_casewise_equivalence.json。 |
| AC29.1-12 | 历史 P1 复用资格正确判定 | PASS | PASS | historical_reuse_eligibility.json 标明 ELIGIBLE_PENDING_SCHEDULING_ACCEPTANCE。400 条候选，实际复用 0。 |
| AC29.1-13 | 两个新增 Python 模块完整 | PASS | PASS | 两份旧代码已备份。新代码 SHA-256 与批准、合成、预检和正式运行证据一致。见执行报告第 3 节。 |
| AC29.1-14 | 合成数据及负向测试全部通过 | PASS | PASS | 原套件 51 项全部回归，7 项授权负测全部通过。synthetic_03/unit_test_results.csv 共 58/58。 |
| AC29.1-15 | 真实数据只读预检通过 | CONDITIONAL | PASS | preflight_03 只读检查 PASS。批准绑定后 authorised_gate.json 通过，正式 preflight.json 状态 PREFLIGHT_PASS。 |
| AC29.1-16 | 实际模型拟合次数符合授权路线 | NOT_EXECUTED | PASS | 独立启动标记及四对起止日志。按序 P1/P2 各两个分位数，真实尝试 4、成功 4、失败 0。无追加尝试。 |
| AC29.1-17 | 三模型各8,715条完整预测 | NOT_EXECUTED | PASS | 从落盘面板按模型重计，P0、P1、P2 各 8,715 行。见 prediction_metrics.csv 及 post_run_integrity.json。 |
| AC29.1-18 | 26,145条预测复合键唯一 | NOT_EXECUTED | PASS | 逐行检查 26,145 个模型与病例复合键，无重复。见 prediction_integrity.json 及发布后核验。 |
| AC29.1-19 | 三模型 Validation 键集合完全一致 | NOT_EXECUTED | PASS | 三套键各与 Master Validation 全集相等，缺失、额外和非验证病例均为 0，未取交集。 |
| AC29.1-20 | 患者及实际时长关联一致 | CONDITIONAL | PASS | 由验证键回连冻结患者和真实时长，5,711 名患者。三模型按同一真实时长复算，未另存患者字段。 |
| AC29.1-21 | 所有正式 P50/P90 合法 | NOT_EXECUTED | PASS | 全部分位数有限且满足 0 < P50 ≤ P90，存在原始值时逐行核对取大规则，非法值 0。 |
| AC29.1-22 | Raw crossing 及推导来源正确 | CONDITIONAL | PASS | P0、P2 和匹配 P1 原始交叉均为 0，正式历史 P1 原始列全空、同批推导 0。修正后交叉全部为 0。 |
| AC29.1-23 | 预测指标独立复算通过 | CONDITIONAL | PASS | verify_real_cli.json 退出码 0。独立评分及归档最大绝对误差 2.842171×10⁻¹⁴，低于 1×10⁻¹²。 |
| AC29.1-24 | Qian 报告指标按来源精度核验 | NOT_EXECUTED | PASS | 两份 Qian 报告按原单位核对 P1/P2 各五项，均吻合三位小数。见 qian_report_consistency.json。 |
| AC29.1-25 | 200组冻结病例清单完整 | PASS | PASS | 两份历史清单各 100 组，每组 8 例，1,600 个不同病例及 1,600 名不同患者。四个原分层各 50 组。 |
| AC29.1-26 | 双层来源验证通过 | CONDITIONAL | PASS | 原队列、场景、清单、顺序和参考值对冻结文件逐行一致。评价模型与病例键对预测面板逐行一致。见 post_run_integrity.json。 |
| AC29.1-27 | 4,800条调度预测投影完整 | NOT_EXECUTED | PASS | 各模型 1,600 行，合计 4,800 个不同的原清单位置与模型组合。投影无缺失或重复。 |
| AC29.1-28 | 原始 P1 数值及原始分层保持不变 | CONDITIONAL | PASS | 参考列精确保留清单，正式 P1 精确保留 Scheduling。两个历史文件末位差异及解析复核见执行报告第 13 节。 |
| AC29.1-29 | 输出 Manifest 与文件指纹一致 | PASS | PASS | 重读 31/31 个正式输出 SHA-256 及 8 个 CSV 行数，3 个模型清单绑定同一面板、投影与批准原件。 |
| AC29.1-30 | 正式与合成运行正确区分 | PASS | PASS | 合成目录 4 次合成拟合、0 次真实拟合。正式目录 4 次真实拟合、0 次合成拟合。授权与目录隔离。 |
| AC29.1-31 | 历史保护资产无未经授权变化 | PASS | PASS | 原 400/400 及上轮 31/31 非代码资产指纹一致。2 项模块变更单列，原件指纹与备份相符。未授权变更 0。 |
| AC29.1-32 | Held-out Test 预测及性能评价次数为0 | PASS | PASS | 仅执行了必要的冻结结构核验。正式产物只含验证病例。Test 预测、评价及调度均为 0。 |
| AC29.1-33 | MILP、Replay、Bootstrap 执行次数均为0 | PASS | PASS | 真实执行清单与日志核对 MILP、Replay、Bootstrap 均为 0，未生成新清单。 |
| AC29.1-34 | 未执行未授权的后续研究任务 | PASS | PASS | 未启动 Phase 29.2，未更改 λ、选择模型、冻结最终协议或运行新敏感性分析。next_phase_authorisation 为 false。 |
| AC29.1-35 | 正式交付报告完整 | PASS | PASS | 执行报告 20 节、本补充报告、逐项复评表及完整交付索引。历史两份报告及预检证据保留。 |

## 独立复算与精度

正式命令与独立验证命令退出码均为 0。验证器从磁盘重读，额外的发布后检查从冻结验证分区关联病例、患者、实测时长和术式支持，独立汇总候选与正式输出。未舍入历史指标固定绝对容差 1×10⁻¹²。逐例等价使用原绝对与相对容差之和。Qian 三位小数仅用于核对公布精度。三种判据分别记录。

匹配 P1 对 Scheduling 的两列各有 8,715 个精确相同值。对 Phase 26 的最大绝对差为 5.684341886080802×10⁻¹⁴ 分钟。原始清单和原始预测的跨文件精确比较曾出现 P50 171 个、P90 125 个末位差异。该额外检查的结果已保留，按历史文件分别对照两层输出均为 0 错配。未更改文件、样本、数值或验收容差。

## 证据定位与边界

| 文件 | SHA-256 |
|---|---|
| 本次授权原件 | `7c39ee7a9e8820c3016bdc865116e3abbbe2551066c940e259a433e02699f40e` |
| 正式 manifest | `a6053ff04f4dd6cf5c10e1dfd38cdd217480cdc8771742a00ac65a1640be46a6` |
| 独立 prediction_integrity.json | `05ab1c82275e046c971b79fc0614559399c703c1ec3bc0c66932ca204f53c42d` |
| 发布后 post_run_integrity.json | `cee0c09a84596eb8668e87fd76f1dddd397ffe5b3131c7dce8dc5119322b2eb5` |
| protected_assets.csv | `b7e4728e0dc80cdda6becf5c3d238a6d8f4acc2213aec5218b2aaeb5c2665037` |

完整索引见验收目录 `deliverables.csv`。病例文件仅保留在受控本地忽略目录。没有 Qian 原始病例级预测的直接证据，P2 仍为探索性。历史调度复用资格尚需后续验收，实际复用 0。四次真实拟合授权已经用尽，本轮到此停止。请 Peter 复核后单独决定 Phase 29.2 的授权。

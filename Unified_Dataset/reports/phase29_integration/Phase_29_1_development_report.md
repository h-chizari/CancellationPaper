# Phase 29.1｜Prediction Integration 开发记录

**CONDITIONAL_READINESS · 仅合成验证与真实数据只读预检。** 目标为统一 Master 验证预测并按冻结清单投影。本次到 WP-F 为止，WP-G/H 未进入，WP-I 仅复算可用归档，WP-J 审查实际交付。真实三模型结果待批，不用于论文。所有运行相对目录为 Unified_Dataset/outputs/predictions/phase29_integration。

## 环境与依赖

main，af1d220eaad2c735f762aeb7f87b71e78ceda6f1，与 29.0 相同。Windows 10.0.26300，24 逻辑 CPU；Python 3.10.0，pandas 2.3.3，NumPy 2.2.6，SciPy 1.15.3，LightGBM 4.6.0，scikit-learn 1.7.2，XGBoost 3.2.0（仅记录）。未更换版本。Phase 28 对 SciPy、scikit-learn 和 XGBoost 的版本约束分别为 1.18.1、1.10.0 和 3.3.0，不能当作 27 原始环境记录。可执行文件、Git 状态、分区人数、指纹见 preflight_02/preflight.json。开始前已有两份无关未跟踪 CSV 与五份设计文档，未纳入新输入。无暂存变更。

## 实现

- 29_prepare_model_predictions.py 的 load_phase29_design / snapshot 校验设计和 400 项保护集。verify_frozen_data 复用 26.load_frozen 并逐字节核 Git 索引。load_development_partitions 从结构过滤后的 Master 行保留训练原序及探索特征，未调用 14.load_data。四文件工作树 CRLF、索引 LF，只有证明过的换行差异可接受。
- verify_protocol 绑定 26 与历史配置、14 的参数及 Qian 脚本实际调用。load_archived_p0 / load_archived_p1 复用 26.align_keys、13.metrics 及 26.archive_zero_check；P0 对应原长表 Master 单元，阈值 1、linear、未见使用全训练分位数，未重建。P1 保留三列源的精确值；原始 P90 不可用，保留缺失，依据同批零交叉标记 derived_full_zero。casewise 对照完整键集合后比较两个分位数，不拿汇总一致替代。
- 21.load_inputs 只接受原 P1 来源。Layer A 单独核验历史 P1 清单及原 manifest、Phase 24 链、第二批排除关系、病例顺序及场景，采用 21 相同分位数容差，通过设计指纹锁定原件。授权文本中 Independent 参考哈希片段不完整，使用独立锁定的完整 manifest 值。Layer B 通过 standardise_prediction_panel / complete_panel 拒绝非法键、错分区、缺值、非有限值、错误 crossing 等。只有完整验证面板通过后才允许 project_predictions_to_case_lists 按有序键投影，并保留原 P1 参考列。投影不写患者键或真实时长。
- fit_matched_quantile_models 在授权及总体指纹检查后调用单模型双分位流程。为了逐次记录拟合，使用 14.build_preprocessor、原 Pipeline、LGBMRegressor 和 14.predict。显式 quantile、α=.5/.9、100树、学习率.05、31叶、seed 42、4线程、verbosity −1，其他默认值通过 get_params 记录。log1p/expm1，P90=max(P50,RAW)。术式与性别常量补缺、独热编码、未知块全零，年龄训练中位数及标准化。共同数据原序。P2 仅探索性回顾研究，未证明预约可用性。
- 29_validate_model_predictions.py 独立采用 csv.DictReader、逐例公式、math.fsum、statistics.median 复算。verify_tables 检查落盘全板、归档值、匹配对照、模型配置、原清单及逐例投影。verify_real 拒绝非正式状态。提交前在本地临时目录验证，成功后目录重命名，拒绝覆盖，失败保留独立诊断。未运行正式发布分支。

## 来源、路线与批准

已审查 Joint_Experiments 五份脚本与三份报告及本地候选目录。Qian 的 Master 报告仅公布三位数，主脚本仅输出汇总与配置。未找到匹配逐例包。Route A 缺双预测和来源，Route B 缺同协议 P1 逐例证据。不以 P1 归档之间的等价支持 Route B。首选待批 Route C，独立以 40,442 例、26,654 人训练 P1 P50/P90 与 P2 P50/P90，共4次，均在同一 8,715 例、5,711 人验证。P0 不训练。训练前核实 Peter 本批正式授权、Hassan 回顾性范围证据。采用 Qian 归档另需 Qian 事实确认。当前仅 Peter 的设计和开发授权有效；没有向其他人员发送消息。

## 实际执行命令

从仓库根目录执行以下 PowerShell 命令。01 和 02 为两个独立修订，保留前一版成功记录。以下 02 目录已存在，重跑必须换新目录。

```powershell
$root = 'Unified_Dataset/outputs/predictions/phase29_integration'
python -B Unified_Dataset/scripts/29_validate_model_predictions.py --run-unit-tests --output "$root/synthetic_02"
python -B Unified_Dataset/scripts/29_prepare_model_predictions.py --preflight-only --tests "$root/synthetic_02" --output "$root/preflight_02"
```

首轮命令对应 synthetic_01 / preflight_01。两脚本的 --help 均已调用。下列仅为独立批准后的接口模板，未执行。$approvedRecord、$approvedHash 与 $newRun 必须由下一次执行授权固定。归档及仅重建 P2 使用同一命令分别选择 archive 或 p2-rebuild。

```powershell
python -B Unified_Dataset/scripts/29_prepare_model_predictions.py --route matched-rebuild --tests "$root/synthetic_02" --approval-record $approvedRecord --approval-sha256 $approvedHash --output "$root/$newRun"
python -B Unified_Dataset/scripts/29_validate_model_predictions.py --verify-real --input "$root/$newRun"
```

门禁输入为独立的受控 JSON。check_route_approval 要求 phase=29.1、route、run_id、max_fits、peter_approval=APPROVED、hassan_academic_approval=CONFIRMED、scope=retrospective_master_validation、design_sha256、code_sha256、packages、reviewed_sources=APPROVED_FOR_THIS_ROUTE。peter_evidence、hassan_evidence 各为 path 与 sha256。另需 preflight_directory、preflight_manifest_sha256、test_manifest_sha256、training_hash、validation_hash。匹配重建的 qian_source_confirmation 为 NOT_USING_QIAN_PREDICTIONS，发现新候选需先审查；归档路线要求 CONFIRMED、qian_evidence、archive_manifest、archive_sha256。归档包须为已核验的 formal/verified，models 按 protocol 字段绑定生成版本、文件、哈希，保留原始交叉证据。不能把 decision_approval_record 当作正式授权。指纹校验不认证签署人，证据真实性需研究负责人核查。若匹配 P1 超限，当前入口停止，保留证据。改用新 P1 需要另批及相应契约变更，不自动切换。

## 真实归档复算

|模型|病例|MAE min|Pinball min|超出 %|覆盖 %|校准差 pp|平均间距 min|中位间距 min|原始/修正交叉数|未见/回退|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
|P0|8715|61.222662|20.119821|12.346529|87.653471|2.346529|114.991038|102.700000|0/0|69/69|
|P1|8715|77.599623|24.645622|10.281124|89.718876|0.281124|160.642042|174.163866|0 推导/0|69/不适用|
|P2|未生成|—|—|—|—|—|—|—|—|—|

两项均为完整验证归档的本阶段复算。间距为 P90−P50，非中央预测区间。超出为严格大于，覆盖含相等，比例相加为1。校准差为相对10%目标的绝对百分点差。每个未舍入指标及绝对/相对误差见 archive_integrity.json，零分母相对误差留空。最大绝对误差 P0 为 2.84217e−14，P1 为 3.55271e−15，均满足 1e−12。P2 未评分。

原 P1 对26归档比较 8,715 行，P50 精确 7,839 行，其余876；P90 精确8,060行，其余655。两列最大绝对差均5.68434e−14分钟，最大相对差分别1.77204e−16与2.51309e−16。容差 1e−10 + 1e−12 × |reference|，超限0、缺失0、额外0、交叉证据冲突0。RAW 不可比较。匹配 P1 未生成。

## 技术运行

首次合成 50/50，进程 2.675 s；预检 4.313 s。增强版 51/51，进程 1.589 s，测试项合计 0.200 s；预检 4.490 s，其中来源预检 2.153 s，独立复算 0.312 s。其余包括进程、包加载、指纹及发布等，未单测目录重命名或峰值内存。合成夹具 160 训练、16 验证，量化模型4次均成功，预测产生4条 sklearn 特征名警告，原文和执行参数保存在 synthetic_fit_log.json。仅测试了合成编码和回读，未据此断言真实特征名称已验证。真实训练0、失败0、生成预测0。

原清单200组，每层50，1,600个验证病例对应1,600人。正式 26,145 行及 4,800 行均未建立，未判定三模型键或投影通过。后续须先解决来源及批准，才能进行真实匹配验证。

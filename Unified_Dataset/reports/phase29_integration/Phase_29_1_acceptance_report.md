# Phase 29.1｜阶段验收报告

**CONDITIONAL_READINESS**。35项中 19 PASS、8 CONDITIONAL、8 NOT_EXECUTED、0 FAIL、0 NOT_APPLICABLE。尚未通过正式预测集成验收。不得启动29.2。

证据目录为 outputs/predictions/phase29_integration，以下以 synthetic_02、preflight_02 为准，保留 01 首轮。源归档、审批和历史清单见 preflight_02 的 manifest、preflight、decision_approval_record、archive_integrity、p1_casewise_equivalence 及 historical_reuse_eligibility。逐项测试见 synthetic_02/unit_test_results.csv 及附录。

|ID|结果|证据与理由|
|---|---|---|
|AC29.1-01|PASS|九项设计文件存在，母清单固定，八个子项字节数和 SHA-256 重读一致，1,200 行与 200 组复合键一致|
|AC29.1-02|PASS|decision_approval_record.json 逐项区分 Peter、Hassan、Qian，10 项批准、2 项条件批准|
|AC29.1-03|PASS|preflight.json 的环境与 HEAD 记录，依赖与本机 29.0 一致|
|AC29.1-04|PASS|四文件 raw、LF、Git index、历史 manifest 及换行证据一致|
|AC29.1-05|PASS|患者分区互斥，Master 57,807 例，验证 8,715 例、5,711 人|
|AC29.1-06|PASS|26 正式 P0 全板、阈值1、训练术式支持表、69 例回退及指标吻合|
|AC29.1-07|PASS|历史 P1 固定哈希、配置、同批零交叉及原清单绑定均通过|
|AC29.1-08|CONDITIONAL|Route C 已选为待批路线，未取得匹配包或正式生成批准|
|AC29.1-09|CONDITIONAL|代码级特征和协议可审查，真实匹配运行证据待补|
|AC29.1-10|PASS|逐例绝对 1e−10、相对 1e−12，归档指标绝对 1e−12 已在执行前写入代码|
|AC29.1-11|NOT_EXECUTED|匹配 P1 尚不存在，已通过的归档间比较不能代替该项|
|AC29.1-12|PASS|按来源未决判 BLOCKED_PENDING_EVIDENCE，实际复用0|
|AC29.1-13|PASS|两模块已通过 CLI、合成和预检路径；真实训练及发布未实测|
|AC29.1-14|PASS|synthetic_02 的 UT29.1-01 至 51 全部通过|
|AC29.1-15|CONDITIONAL|真实只读检查通过，PREFLIGHT_CONDITIONAL，不允许发布正式结果|
|AC29.1-16|NOT_EXECUTED|真实训练门禁未获批，正式拟合次数0，合成拟合4次另计|
|AC29.1-17|NOT_EXECUTED|无正式三模型各8,715行|
|AC29.1-18|NOT_EXECUTED|未发布26,145行，唯一性尚无法核验|
|AC29.1-19|NOT_EXECUTED|P0/P1同键，三模型完整性尚未执行|
|AC29.1-20|CONDITIONAL|P0/P1 逐例通过冻结键关联同一患者及结果，P2 尚缺|
|AC29.1-21|NOT_EXECUTED|仅验证归档 P0/P1 与合成预测，三模型正式值未产生|
|AC29.1-22|CONDITIONAL|P0 经验值及 P1 同批零交叉来源通过，P2 RAW 未产生|
|AC29.1-23|CONDITIONAL|P0/P1 归档独立复算通过，三模型正式表复算待执行|
|AC29.1-24|NOT_EXECUTED|未将报告数值冒充重建 P2，三位精度核对尚未执行|
|AC29.1-25|PASS|200组清单、1,600例独立患者，顺序、场景、分位数和摘要通过|
|AC29.1-26|CONDITIONAL|Layer A 通过，Layer B 尚缺 P2 和匹配证据|
|AC29.1-27|NOT_EXECUTED|4,800 行正式投影被来源门禁阻止|
|AC29.1-28|CONDITIONAL|原始 P1 和原层文件未变，正式投影回查尚未执行|
|AC29.1-29|PASS|已生成的四个开发运行 manifest 的输出指纹与字节复核一致，正式资产标为未生成|
|AC29.1-30|PASS|正式入口拒绝 smoke、synthetic 与失败标记，预检独立存放|
|AC29.1-31|PASS|391+9 个文件前后 SHA-256 相同，工作树无历史修改|
|AC29.1-32|PASS|Test 限文件指纹、分区、键和结构，预测与绩效评价均为0|
|AC29.1-33|PASS|MILP、Replay、Bootstrap 均为0|
|AC29.1-34|PASS|保持原始代码、审批状态及研究进度，未启动29.2|
|AC29.1-35|PASS|三份阶段报告、运行证据和本地交付索引已生成，正式预测未发布|

## 独立验证与门禁

验证器直接以 CSV 逐行读取 Validation，按原始字符串键核对，无交集删样。用独立标量误差、严格超出、覆盖含等号、分位数间距、术式支持及交叉校验，归档与独立复算最大绝对差 2.84217×10⁻¹⁴，生产评分与独立实现的最大绝对差相同。历史指标阈值 1×10⁻¹²。调度 P1 与 26 归档两列 8,715 行逐例核对，最多 5.68434×10⁻¹⁴ 分钟，超限0。两个历史文件未提供可配对 RAW，独立验证依据同批零计数。该证据不能替代 Qian 同环境对照。

Route A 缺匹配模型及病例级指纹。Route B 缺独立 P1 对照。Route C 待 Peter 逐批执行授权、Hassan 回顾性研究范围确认，若另获得 Qian 既有预测，先重审匹配来源。完整三模型和发布分支尚无真实执行证据。历史 P1 排程状态 BLOCKED_PENDING_EVIDENCE，实际复用0。匹配控制通过且保留原 P1 精确输入才可提出复用400、新运行800；若最终改用新 P1，同批400全部撤回，另批1,200新运行，禁止按清单择优。均需29.2、29.4与29.5门禁。

## 历史与交付

本地审计子目录 final_audit 保存资产核对、验收表和交付索引。保护范围391项加29.0九份文件，未改既有源码、研究进度、冻结数据、预测、清单或实验输出。所有新增受控产物位于忽略目录。未使用 Test 结果，未执行 MILP、Replay、Bootstrap 或后续任务。

## 合成测试附录

负向测试逐项要求匹配拒绝原因。时间为单项实际秒数。

|ID|描述|预期|实际|判定|秒|
|---|---|---|---|---|---:|
|UT29.1-01|valid design|accept|predicate verified|PASS|0.0011651999998321116|
|UT29.1-02|bad manifest hash|design fingerprint|design fingerprint|PASS|6.690000009257346e-05|
|UT29.1-03|missing configuration|source configuration missing|source configuration missing|PASS|3.2999996619764715e-06|
|UT29.1-04|wrong training panel|source mismatch train_n|source mismatch train_n|PASS|3.000000106112566e-06|
|UT29.1-05|wrong validation panel|source mismatch validation_n|source mismatch validation_n|PASS|1.5999999050109182e-06|
|UT29.1-06|no real fit authority|missing execution authority|missing execution authority|PASS|3.6999999792897142e-06|
|UT29.1-07|feature order|source mismatch features|source mismatch features|PASS|2.100000074278796e-06|
|UT29.1-08|package mismatch|source mismatch version|source mismatch version|PASS|1.5999999050109182e-06|
|UT29.1-09|complete panel|accept|predicate verified|PASS|0.006695600000057311|
|UT29.1-10|duplicate|duplicate key|duplicate key|PASS|0.00017900000011650263|
|UT29.1-11|missing|Prediction case set differs from validation panel|Prediction case set differs from validation panel|PASS|0.0007881999999881373|
|UT29.1-12|extra|Prediction case set differs from validation panel|Prediction case set differs from validation panel|PASS|0.000886600000285398|
|UT29.1-13|test partition|non-validation|non-validation|PASS|0.00018950000003314926|
|UT29.1-14|empty key|invalid identifier|invalid identifier|PASS|5.2599999889935134e-05|
|UT29.1-15|whitespace collision|invalid identifier|invalid identifier|PASS|9.349999982077861e-05|
|UT29.1-16|leading zeros and NA literal|accept|predicate verified|PASS|0.0014055999999982305|
|UT29.1-17|shuffle|accept|predicate verified|PASS|0.004754699999921286|
|UT29.1-18|patient conflict|Prediction patient key conflict|Prediction patient key conflict|PASS|0.0012934000001223467|
|UT29.1-19|outcome conflict|outcome conflict|outcome conflict|PASS|0.001294799999868701|
|UT29.1-20|valid quantiles|accept|predicate verified|PASS|0.0022340999998959887|
|UT29.1-21|invalid quantile nan|nonpositive or nonfinite|nonpositive or nonfinite|PASS|0.0018899000001511013|
|UT29.1-22|invalid quantile inf|nonpositive or nonfinite|nonpositive or nonfinite|PASS|0.0018751000002339424|
|UT29.1-23|invalid quantile 0|nonpositive or nonfinite|nonpositive or nonfinite|PASS|0.001795399999991787|
|UT29.1-24|inverted quantiles|quantile order|quantile order|PASS|0.0019261000002188666|
|UT29.1-25|raw crossing correction|accept|predicate verified|PASS|0.002299600000242208|
|UT29.1-26|inconsistent crossing|raw correction|raw correction|PASS|0.0020614000000023225|
|UT29.1-27|verified zero|accept|predicate verified|PASS|0.0026229000000057567|
|UT29.1-28|no zero evidence|Archived raw crossing cannot be derived from a nonzero full-validation count|Archived raw crossing cannot be derived from a nonzero full-validation count|PASS|4.3000000005122274e-05|
|UT29.1-29|global fallback|accept|predicate verified|PASS|0.0021717999998145388|
|UT29.1-30|unknown procedure|accept|predicate verified|PASS|0.003640200000063487|
|UT29.1-31|age median, sex missing and block order|accept|predicate verified|PASS|0.007768499999656342|
|UT29.1-32|exact control|accept|predicate verified|PASS|0.0023833999998714717|
|UT29.1-33|within tolerance|accept|predicate verified|PASS|0.0016402999999627355|
|UT29.1-34|outside tolerance|casewise discrepancy|casewise discrepancy|PASS|0.0015121000001272478|
|UT29.1-35|identical aggregate scores, swapped predictions|casewise discrepancy|casewise discrepancy|PASS|0.002543300000070303|
|UT29.1-36|list number reused across cohorts|accept|predicate verified|PASS|0.022304699999949662|
|UT29.1-37|order|case order|case order|PASS|0.00686039999982313|
|UT29.1-38|tampered list source|reference predictions|reference predictions|PASS|0.007489200000236451|
|UT29.1-39|refuse occupied output|output exists or unsafe|output exists or unsafe|PASS|0.0007482999999410822|
|UT29.1-40|reject smoke/PASS|not a released formal run|not a released formal run|PASS|0.00020180000001346343|
|UT29.1-41|invalid quantile -inf|nonpositive or nonfinite|nonpositive or nonfinite|PASS|0.0017847999997684383|
|UT29.1-42|invalid quantile -1|nonpositive or nonfinite|nonpositive or nonfinite|PASS|0.0017554999999447318|
|UT29.1-43|reject synthetic/PASS|not a released formal run|not a released formal run|PASS|0.00012250000008862116|
|UT29.1-44|reject formal/FAILED|not a released formal run|not a released formal run|PASS|0.00012240000023666653|
|UT29.1-45|missing list case|case order|case order|PASS|0.00728079999998954|
|UT29.1-46|raw absent no evidence|raw missing|raw missing|PASS|0.0015524999998888234|
|UT29.1-47|equality counts as coverage|accept|predicate verified|PASS|0.00034810000033758115|
|UT29.1-48|no accidental archive route|accept|predicate verified|PASS|2.7000000955013093e-06|
|UT29.1-49|nonfinite raw|raw missing|raw missing|PASS|0.002102299999933166|
|UT29.1-50|no partial model panel|model set|model set|PASS|2.499999936844688e-06|
|UT29.1-51|four synthetic LightGBM fits and independent round trip|accept|predicate verified|PASS|0.09023200000001452|

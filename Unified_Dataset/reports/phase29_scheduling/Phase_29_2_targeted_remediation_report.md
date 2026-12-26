# Phase 29.2.R · 授权配置变更与专项复验

2026-12-26 · Route A · **PASS_READY_FOR_REVIEW** · 待 Peter 审查

## 1. Executive Summary

正式只读预检通过，退出码 0。原 115 项回归与 19 项授权专项测试全部通过。原 38 项通过的验收标准经复核仍通过，AC29.2-32 与 AC29.2-35 的阻塞已解除。**40/40 PASS**，条件通过、失败、未执行、不适用各 0。历史调度只作技术核验，正式复用 0。未自动结项。

## 2. Peter Approval Evidence

变更编号 `P29.2-CONFIG-001`，类别 `AUTHORISED_REPOSITORY_CONFIGURATION_CHANGE`。批准人 Peter，批准状态 APPROVED，来源 Peter direct confirmation。原文如下。

> 这两次 Git 提交是我主动执行的，并且相关预测文件的存储及共享方式已经获得适用的数据使用授权。

存储和共享授权记为 `CONFIRMED_BY_PETER`。本记录只反映 Peter 的直接确认，不声称独立审阅了全部数据协议、远程访问记录或获得 Hassan 新的学术审批。批准仅适用于指定版本、路径、哈希及 11 份预测类资产，不延伸至其他数据、未来提交或正式调度。

## 3. Authorised Configuration Change

分支 main，前序 HEAD `af1d220eaad2c735f762aeb7f87b71e78ceda6f1`，本轮 HEAD `7f7e382f23be76a0ad7a3f521ba826013976cb3d`。提交 `b4ecb989aa43e5252ef0d8be3b0c900b01d2135c`（update Phase 29）增加 outputs 目录遍历及内部默认忽略规则。提交 `7f7e382f23be76a0ad7a3f521ba826013976cb3d`（update the outputs）在保留默认忽略的基础上增加 predictions 与 phase29_design 子树例外。已核对线性父子关系、提交内 .gitignore 字节、索引及工作树表示。

| Unified_Dataset/.gitignore 工作树版本 | SHA-256 |
|---|---|
|原始预期| `d7ebd90b04fd1758a1c8472a6a15e58903353a28736f1458f3b39bd1dbb1b511` |
|中间提交，CRLF 表示| `ab0350ee4bdca37c6589d07fc50fb4919a2c855cf803f65983f6be5e9bcae12e` |
|获批且实测的当前版本| `ee60ceaf3a73a05560e6704097a55f7c1c2524e347797614e408de7d69578bb4` |

**PASS_AUTHORISED_CHANGE**。文件内容确有变化，授权前后的预期和观测值分别保留。本轮没有改写 .gitignore。原始 Phase 29.1 manifest 原样保留。当前规则影响文件纳管，未改变冻结研究数据、模型、调度方案和历史结果。

## 4. Repository and Historical Asset Verification

本轮开始时已跟踪文件无未提交差异，暂存区为空。两份原有非研究输入的未跟踪文件没有打开。上轮五份报告、84 项交付索引、497 项基线、三组重点运行证据及八个原始输出目录均已直接核验。修改前 84/84 与原指纹一致。修改后 82 项仍在原路径字节一致，两个脚本分别由原件副本重现旧指纹。旧交付索引和 manifest 均未更新。

已跟踪的 11 份 PRIVATE 文件逐一对照已归档来源、文件路径、工作树 SHA-256 和 Git 索引字节。包括 4 份 Phase 29.1 正式文件、1 份先前 P1 验证预测以及 3 组 Phase 26 预测和术式计数表各 2 份。10 份在 7f7e382 新增，另 1 份原已跟踪。9 份工作树与索引字节相同，2 份为索引 LF、工作树 CRLF，按各自固定指纹核验。11 份均为已授权跟踪资产。早期 smoke 文件仅验证指纹，未用于正式研究输入。新增受控输出保持 Git 忽略，未进入索引。

## 5. Original Blocker Resolution

[原始验收报告](Phase_29_2_acceptance_report.md)与 preflight_02 的 BLOCKED 证据完整保留。旧路径要求 400 项全部字节相同且正式 PRIVATE 全部未跟踪。旧 29.1 verify_real 还会在内部调用同样严格的 snapshot。两个条件原本都不表示已批准的单项变更。

现有默认路径继续严格拒绝未授权差异。新的 `--authorised-change` 仅在 `--preflight-only` 可用。代码内固定授权原件摘要，不能通过命令行替换可信摘要。依次验证授权字节、分支、提交链、配置原值及实测值、准确的 11 份跟踪集合与双指纹、上轮保护清单和结果。原始 400 项仅允许一个精确差异，其余 399 项均为 PASS_UNCHANGED。额外跟踪、其他变化、授权损坏或后续 HEAD 一律拒绝。

仅在此受限路径中，由 29.2 适配器对照原设计清单和已批准差异，重新核对原发布条件、训练授权及编码记录，并调用 29.1 原 load_phase29_design 与独立 verify_tables，结果须等于归档 prediction_integrity.json。未修改或替换 29.1 源码、原始快照函数或历史 manifest。退出前再次核对当前 HEAD 和输入。清单保留原始差异、当前跟踪事实及授权状态。

## 6. Code Changes and SHA-256

| 模块 | 原 SHA-256 | 当前 SHA-256 |
| --- | --- | --- |
| 29_prediction_to_scheduling.py | `84a6be50789a97f13ddce1195b3320f194672bbde8db3fe2618307c9f3e87a02` | `c12d3d19144af2cf75b5ba6696875072e19db98370a14b9c7510fdaf708bc56b` |
| 29_validate_prediction_to_scheduling.py | `41d7522cf3ab4ff36ea25bf02189079f7e6d00261306ebb6d57287089bbf575c` | `26bf71870895e172256d701d94a764c936206d8ce5bd7563543cc1f0298e5f40` |

生产模块调整 main 的只读门禁并增加授权记录、仓库绑定、差异分类和归档验证函数。验证模块仅增加授权测试及套件接入。语法树复核显示原有函数中仅 main 和 run_tests 变化。浮点适配、缓冲、调度、回放、历史审计与原独立算术函数均未变。参见 code_change_inventory.csv、两份 .before 与两份 .diff。

## 7. Regression and Authorisation Tests

原 115 项逐项对照测试编号、说明、期望、实际及状态，全部与上一轮一致。19 项 AUTH 测试使用人工数据与独立固定测试向量。AUTH-01、02、12 为正常允许路径，其余 16 项均按期望拒绝。额外覆盖已登记文件内容变化、人工授权文件冒充正式记录、Test 记录误入和后续 HEAD。正向正式证据来自独立正式命令。未用模拟结果替代该命令。

本轮合成集成 24 条，另有 4 个小规模穷举样例。28 次合成 MILP、28 次合成 Replay，求解失败 0，另有一次模拟失败注入。四例穷举最优值误差 0，独立时间算术最大差 5.684342×10⁻¹⁴ 分钟。合成实验表和诊断表仅耗时字段变化，其余合成业务数据和 Schema 保持一致。

## 8. Formal Read-only Preflight

仓库根目录实际命令如下。两个输出目录现已占用，禁止覆盖。

```powershell
python -B Unified_Dataset/scripts/29_validate_prediction_to_scheduling.py --run-unit-tests --output Unified_Dataset/outputs/scheduling/phase29_framework/synthetic_03
```

```powershell
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --preflight-only --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --authorised-change Unified_Dataset/outputs/scheduling/phase29_framework/remediation_01/authorised_configuration_change.json --output Unified_Dataset/outputs/scheduling/phase29_framework/preflight_03
```

正式模式 preflight，状态 PASS，退出码 0，独立预测核验 PASS，双层来源均通过。原 4 个固定指纹、31 个正式输出及 65 项预测交付均一致。全板 26,145 行，8,715 例共同验证病例、5,711 名患者。200 张清单，1,600 例及 1,600 名不同患者，投影 4,800 行。1,200 个计划实验键，600 对同模型策略。原始设计不变，矩阵仍为 PLANNED_ONLY。

保护状态为 true，原始跟踪状态如实记录。formal_clearance 和 real_execution_authorised 均为 false，明确仅获只读预检许可。preflight_03 的预算、负荷、迁移、矩阵、来源、浮点、逐记录复用和复用资格八份证据与 historical_reuse_audit_03 字节一致。正式判定采用实际 preflight_03 运行结果。

## 9. Historical P1 Reuse Eligibility

Phase 24 baseline 为唯一候选原件，Phase 25 用于映射。核对原汇总 400、诊断 400、病例明细 3,200、房间明细 1,200。400 对有序输入指纹精确一致，400 个 optimal，目标重建最大误差为 0。最大 MIP Gap 为 5.74603694953e-12，目标与对偶界最大绝对差为 7.04517333361e-09。资格维持 **ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE**，实际复用 0。没有重求解历史病例或调用真实回放。

## 10. AC29.2-32 Final Assessment

**FAIL → PASS**。正式命令退出 0，全部来源、输入和授权保护条件通过。未授权变化为 0。见 preflight_03/preflight.json、preflight_03/manifest.json、remediation_01/formal_preflight_verification.json 与原始命令日志。

## 11. AC29.2-35 Final Assessment

**CONDITIONAL → PASS**。原配置变化已按 Peter 确认登记，历史研究资产和上轮失败记录均保留。原始 497 项本轮前后全部相同。两个授权脚本旧指纹由独立副本验证，变更范围见源码差异。没有新发现的未授权变化。

## 12. Full AC29.2-01 to AC29.2-40 Acceptance Summary

| 项目 | 验收内容 | 上次 | 本次 | 本次复核依据 |
| --- | --- | --- | --- | --- |
| AC29.2-01 | 独立结项 | PASS | PASS | Phase 29.1 结项记录原始指纹一致，状态 CLOSED_ACCEPTED |
| AC29.2-02 | 正式预测资产指纹 | PASS | PASS | 4 个外部锚点、31 个正式输出及 65 条原索引校验正确 |
| AC29.2-03 | 设计与决策 | PASS | PASS | 设计母清单及 8 个交付、12 项决策不变，正式加载器重验 |
| AC29.2-04 | 历史模块接口 | PASS | PASS | 11 个模块的 109 项原接口证据完整，调度核心未改 |
| AC29.2-05 | MILP 复用 | PASS | PASS | 17 号原函数及参数不变，人工求解 28 次 |
| AC29.2-06 | Replay 复用 | PASS | PASS | 18 号原回放 28 次。192 行集成病例表与原合成表字节相同 |
| AC29.2-07 | 缓冲复用 | PASS | PASS | 19 号原策略函数未变，同模型 600 对预算有效 |
| AC29.2-08 | 冻结清单 | PASS | PASS | 正式预检重验 200 组，1,600 个不同病例及患者，参考层通过 |
| AC29.2-09 | 评价模型来源 | PASS | PASS | 三模型独立复核通过，全板 26,145 行及投影 4,800 行 |
| AC29.2-10 | 浮点专项 | PASS | PASS | 原解析适配器函数语法树未动，专项证据与旧审计逐字节相同 |
| AC29.2-11 | 历史计划输入 | PASS | PASS | 400/400 有序输入与原件 SHA-256 精确相等 |
| AC29.2-12 | 历史候选 | PASS | PASS | 实验、诊断各 400 行，病例 3,200 行，房间 1,200 行，键及最优状态通过 |
| AC29.2-13 | 复用判定 | PASS | PASS | 400 项技术资格保留，仍待系统验收，实际复用 0 |
| AC29.2-14 | 同模型预算 | PASS | PASS | 1,200 条预算诊断全部 matched，600 对，文件与上一版相同 |
| AC29.2-15 | 跨模型预算 | PASS | PASS | 600 行模型负荷及相对 P1 的预算差值字段与原版一致 |
| AC29.2-16 | 原层不变 | PASS | PASS | 200 张清单原层和有序投影重新验证通过 |
| AC29.2-17 | 模型负荷 | PASS | PASS | 严格分箱与原始顺序计算未改，C 组边界测试通过 |
| AC29.2-18 | 场景迁移 | PASS | PASS | 48 格含零格，汇总字节与旧审计一致，三模型迁移分别为 102、0、3 |
| AC29.2-19 | 实验矩阵 | PASS | PASS | 1,200 条 PLANNED_ONLY，无正式排程执行 |
| AC29.2-20 | 实验键 | PASS | PASS | 设计矩阵复合键唯一，每模型 400、每策略 600，策略配对 600 |
| AC29.2-21 | 生产模块 | PASS | PASS | 生产仅调整门禁与正式只读入口，原执行范围不扩大 |
| AC29.2-22 | 独立验证 | PASS | PASS | 独立核验函数未修改，增加 19 项授权控制测试 |
| AC29.2-23 | 实验级契约 | PASS | PASS | 实验级 Schema 59 列，24 行合成汇总除耗时外相同 |
| AC29.2-24 | 病例级契约 | PASS | PASS | 病例级 Schema 22 列，192 行合成输出指纹一致 |
| AC29.2-25 | 房间级契约 | PASS | PASS | 房间级 Schema 14 列，72 行合成输出指纹一致 |
| AC29.2-26 | 计数隔离 | PASS | PASS | 合成调用 28 次，0 失败，0 缓存，1 次模拟故障单独记载 |
| AC29.2-27 | 合成 MILP | PASS | PASS | 原求解器对人工数据 28/28 成功，最优证书通过 |
| AC29.2-28 | 合成 Replay | PASS | PASS | 28 次人工回放，集成独立算术最大绝对差 5.684342e-14 分钟 |
| AC29.2-29 | 小规模穷举 | PASS | PASS | 1、2、3、6 例穷举目标绝对差全部为 0 |
| AC29.2-30 | 端到端合成 | PASS | PASS | 24 个合成单元，192 条病例及 72 条房间记录，独立重读通过 |
| AC29.2-31 | 负向测试 | PASS | PASS | 原 115 项及新增 19 项全部通过，篡改、漏证、额外追踪和后续提交均拒绝 |
| AC29.2-32 | 真实预检 | FAIL | PASS | 正式 preflight 退出 0，400 项含 399 项原值一致及 1 项授权变更，11 份跟踪文件精确匹配 |
| AC29.2-33 | 真实门禁 | PASS | PASS | AUTH-14/15/17/18/19 和 F 组均拒绝越权，正式执行许可仍为 false |
| AC29.2-34 | 原始及失败证据 | PASS | PASS | 既有 8 个目录全保留，旧失败及阻塞证据字节一致，脚本修改前副本可核对 |
| AC29.2-35 | 历史完整性 | CONDITIONAL | PASS | 583 项中 580 项普通未变、1 项已授权配置、2 个新授权代码变更，未授权变化 0 |
| AC29.2-36 | 真实拟合 | PASS | PASS | 真实模型拟合 0，沿用预测原件 |
| AC29.2-37 | 真实 MILP 和 Replay | PASS | PASS | 真实 MILP、Replay 各 0，正式复用 0 |
| AC29.2-38 | Bootstrap | PASS | PASS | Bootstrap 0，未进入推断流程 |
| AC29.2-39 | Test | PASS | PASS | Test 预测、评价、排程各 0 |
| AC29.2-40 | 阶段边界 | PASS | PASS | 本轮仅回归和正式只读预检，未启动 Phase 29.3 或后续阶段 |

完整期望、原判定、证据位置和本次复验事实见 updated_acceptance_checklist.csv。

## 13. Protected Assets

原 497 项、上轮 84 个交付、原交付索引及原最终 manifest 去重后为 **583 项**。跨阶段互斥分类为 580 项普通未变、1 项此前授权的配置变化、2 项本轮获准代码变化、0 项未授权变化。若仅比较本轮开始与结束，则 581 项字节不变，其中包括已经获批的 .gitignore。代码变更 2 项。保护范围包括九份设计文件、冻结数据、病例清单、历史预测与调度、Qian 研究代码及报告、Research_progress.md。两种计数不可叠加。

## 14. Runtime Diagnostics

仓库、授权初审及快照记录耗时约 3.207 秒。合成及授权回归 CLI 2.804336 秒，正式只读预检 CLI 6.741979 秒。28 次合成求解累计约 1.028 秒，已包含在回归耗时内。时间均为实测，未估算正式调度耗时。

## 15. Deliverables and SHA-256

所有受控文件相对于 `Unified_Dataset/outputs/scheduling/phase29_framework/`。新证据位于 remediation_01、synthetic_03 及 preflight_03。完整相对路径、字节数和指纹见 remediation_01/deliverables.csv。索引自身由专项 manifest 绑定，manifest 在交付消息中独立给出摘要。

| 本地文件 | SHA-256 |
| --- | --- |
| final_audit/manifest.json | `fba7ad21cfd07ed36e6a5edcdd404bab4c5095cf8f438383cea49260c6bdda82` |
| final_audit/deliverables.csv | `61137d855dd40a9ae3457d53c53b24ea9d2bd2f51c8fbe177b4b37d423ba1404` |
| remediation_01/authorised_configuration_change.json | `a2541dae587f75eac105f9d16207ca644e477df3b9ca431a58b83b74e88e07c7` |
| synthetic_03/manifest.json | `e250e60dbd2642c6bba477d91e95356e2e43a48dc38bfc0c207323b66caf895d` |
| preflight_03/manifest.json | `45a85aae1ecc9ecb82783cc8467a6224f37d4c255f9b42d1dc26184bd78503b7` |
| preflight_03/preflight.json | `75a1fb5dd2250c5e5876fab2ebf2b4be3853e259904cc943ca48b0ed71a4bd42` |
| remediation_01/protected_assets.csv | `5cde188806e2b30266f1a9da300d295bf2803fa0ec8c4f77a9d7611d956330e7` |
| remediation_01/updated_acceptance_checklist.csv | `bc5b05a6885b8a5e028fde453cf8ef2a769c8cab29eb27417fc008640e6bf067` |

## 16. Execution Boundaries

真实模型拟合、真实 MILP、真实 Replay、正式历史复用、Bootstrap、Test 预测、Test 评价、Test 调度各为 **0**。未重新生成病例清单，未调参、选择模型、改变 λ 或冻结协议。未修改 Git 索引、历史、远程仓库或忽略规则。未启动其他研究阶段。

## 17. Remaining Issues

本轮 40 项强制条件无遗留失败。仅保留既定研究限制。P2 属于探索性回顾模型，汇总一致不证明已取得 Qian 原始预测。400 条历史调度的技术资格仍有待系统验收。此次授权仅绑定上述版本及清单，不自动适用于未来变更。

## 18. Final Recommendation

建议 Peter 审查本报告和独立证据后，正式批准 Phase 29.2 结项，再另行授权 Phase 29.3 Statistical Evaluation。本轮停在 PASS_READY_FOR_REVIEW。

# Phase 29.2.G · Git 版本继承与提交前审查

**READY_FOR_COMMIT_REVIEW** · 2026-12-26 · 仅限工程维护及提交前验收

## 1. Executive Summary

本轮完成只读核验、版本继承开发、回归及提交准备。16 项标准覆盖提交前状态。162 项独立测试通过，另在无数据临时仓库复验同一套测试。正式只读预检退出码 0。建议 Peter 审查 1 个拟议提交的 10 份文件。真实提交、推送、提交后预检及推送后远程核验均未执行。

## 2. Current Repository State

初始分支 `main`，HEAD 与已批准基准均为 `7f7e382f23be76a0ad7a3f521ba826013976cb3d`。初始已跟踪 527 项，修改 0，暂存 0，未跟踪 10，忽略 277。未跟踪项有 6 份 Phase 29 报告、2 份调度源码和 2 份无关特征文件。后者仅核验字节指纹与跟踪边界，未解析任何记录。新增 1 份辅助源码和本报告后，本轮提交候选 10 份，另 2 份继续排除。完整状态含分支、近期提交、差异及忽略列表，保存在本地 `repository_state.json`。

## 3. Existing Git Protection Limitations

旧生产模块第 208 行要求精确 HEAD、main 和干净的跟踪状态，第 752 行退出前再次核验 HEAD。第 177–245 行验证授权字节、配置链、预测跟踪集合及其索引指纹，验收范围未覆盖合法的后续提交。旧 AUTH-19 仍要求未提供版本证据的后续 HEAD 被拒绝。旧分支和精确版本路径保留。未改历史配置、授权和研究清单。

## 4. Version Continuity Design

原审批 `P29.2-CONFIG-001` 只适用于两次既定提交的配置及登记的 11 项预测资产。保留 Peter 原确认，未假定新增数据共享、研究或 Test 授权。基准链为 `af1d220` → `b4ecb98` → `7f7e382`。

1. 原配置记录和 29.2.R 清单的固定 SHA-256、独立工作区快照及旧源码副本将科研资产与本次技术修订分开。冻结输入和已授权配置分别按批准字节校验。工作树与索引中预测资产的不同换行表示各自对照原指纹。
2. 基准下的待审清单逐路径记录首次加入、普通文件模式和内容摘要。原有两份外部 CSV 只允许保持未跟踪且指纹一致，或在本机不存在。不同内容、额外未登记文件、索引或已跟踪工作树变化都会阻断。Git 忽略目录中经登记的科研资产也核对字节。
3. 后代版本需提供独立人工审查凭据及外部确认的摘要。核查对象、完整历史、祖先、所有提交到各父节点的差异及基准到最终树的差异。对照提交、父提交、路径、增改类型、模式及新旧内容 SHA-256，核验最终工作树。合并时即使最终树隐藏了中间更改也须通过每条边。浅历史、对象缺失、替换、额外分支根、删除、更名、链接、模式变化和未审核数据均阻断。
4. 审批范围仅含具体审查过的源码、说明或另行登记的非敏感汇总 CSV。严禁自动放行新受控数据。其他贡献者适用相同规则。当前正式核验分支仍为 main。未提供继承材料时沿用旧路径。新版本通过时记录 `PASS_VERIFIED_DESCENDANT` 及 `PASS_AUTHORISED_CHANGE`，缺失或不符则阻断。本轮真实状态为 `PASS_ORIGINAL_BASELINE`，提交授权仍为 `PENDING_VERSION_APPROVAL`。
5. 继承清单先于拟议提交留在受控目录。真实提交后的独立回执再关联确切新 HEAD、范围和人工批准证据。SHA-256 用于核对字节，审批来源真实性仍依赖独立的人工作业。程序不签发授权。本地受信版本和独立审批记录应在执行新提交中的代码前核对。

## 5. Code Changes

仅新增 Git 辅助模块，修改两个 Phase 29.2 模块。原件、逐行差异和函数级审计保存在受控目录。生产模块变化限 `manifest`、`verify_change_repository`、`main` 和导入，验证器限 `continuity_tests`、`run_tests` 与导入。辅助模块隔离提交图核验和本地证据读取。旧模块另 58 个顶层函数或类的 AST 未变，原全局配置赋值均保留。MILP、Replay、策略、容差、浮点适配及历史算术均未改。

| 文件 | 修订前 SHA-256 | 当前 SHA-256 |
| --- | --- | --- |
| 29_prediction_to_scheduling.py | c12d3d19144af2cf75b5ba6696875072e19db98370a14b9c7510fdaf708bc56b | acce0ffec13380f48b7c426cd5685bbc015c55348931f3096517bc8c2d27c8d4 |
| 29_validate_prediction_to_scheduling.py | 26bf71870895e172256d701d94a764c936206d8ce5bd7563543cc1f0298e5f40 | aed1b4664b1490d2b9cfa2a1647ffb62af8e0b1e2d2c5dbab45ec65c0a375fdc |
| 29_repository_continuity.py | 新增 | 5a4f8bc16fd4bb24df63563f17d02c6d782dfe6a1f363c35b1d15cbe4e26e023 |

## 6. Regression Tests

`synthetic_04` 的 134 项既有测试全部通过，含原 115 项及 19 项 AUTH。新旧测试 ID、名称、预期和结果逐一对照一致。整套 162 项退出 0，实测 23.727 秒，失败 0，无失败后修补。以下为已运行命令，目录已占用。

```powershell
python -B Unified_Dataset/scripts/29_validate_prediction_to_scheduling.py --run-unit-tests --output Unified_Dataset/outputs/scheduling/phase29_framework/synthetic_04
```

为复核协作者环境，另在未复制任何研究数据、受控清单或本地授权的临时 Git 仓库中仅放入 23 份源码和项目忽略文件，复验 162/162，退出 0，22.526 秒。每次为 24 条人工集成加 4 条小规模穷举，共计两次各 28 次合成求解和 28 次合成回放。合成目标穷举最大误差 0，独立算术最大误差 5.68434×10⁻¹⁴ 分钟。两次运行不增加独立测试种类。

## 7. Version Continuity Tests

28/28。7 项接受、21 项如期拒绝。临时 Git 仓库由人工文本构造，未动研究仓库引用。GIT-01–22 覆盖原始基准、批准新增、祖先、冻结数据与预测、调度、清单、配置、受控文件、篡改、缺失审批、合并、工作树和执行隔离。GIT-23–28 补充暂存漂移、错误回执绑定、无 PRIVATE 标记的数据文件、已审源码修订、缺失合并边及额外未跟踪文件。模拟批准仅在独立夹具中有效。

## 8. Formal Read-only Preflight

`preflight_04` 实测 10.557 秒，退出 0，scope=preflight，status=PASS。版本证据在正式预检前后核对。第一次工作区清单绑定当时 9 份文件，本报告在预检后生成。最终清单另加入本报告并单独复核 Git 门禁。提交后的真实版本须再次预检。

```powershell
python -B Unified_Dataset/scripts/29_prediction_to_scheduling.py --preflight-only --prediction-input Unified_Dataset/outputs/predictions/phase29_integration/route_c_master_01 --authorised-change Unified_Dataset/outputs/scheduling/phase29_framework/remediation_01/authorised_configuration_change.json --version-continuity Unified_Dataset/outputs/scheduling/phase29_framework/git_continuity_01/preflight_workspace.json --continuity-sha256 d7dcb47ac43bfc7d8d78933cd74c19065262a73a8a1f89d464fd9137ea6061f8 --output Unified_Dataset/outputs/scheduling/phase29_framework/preflight_04
```

26,145 条正式预测覆盖 8,715 例、5,711 人。200 组冻结清单、1,600 例不同患者、4,800 条投影、1,200 条计划实验及 600 组策略配对完整。双层来源和独立预测核验通过。预检包含 399 项原始不变输入及 1 项既有配置变更。formal_clearance、real_execution_authorised、test_execution_authorised 均为 false。

## 9. Historical Asset Protection

29.2.R 的 583 项输入及 46 项输出存在 2 项同路径修订，另计清单本身，去重 628 项。626 项本轮原位相同，其中包含此前已批准变化的配置文件。另 2 项按本轮权限修改并以副本保留旧字节。628 项均可核验，未授权变更 0。原有失败证据、Qian 资料、预测面板、历史调度数据及研究进度均未重写。

8 份实质性诊断文件与 `preflight_03` 逐字节一致。400/400 条 P1 候选输入精确匹配，目标重建最大误差 0，最大历史 MIP gap 为 5.746037×10⁻¹²。状态保持 `ELIGIBLE_PENDING_SYSTEM_ACCEPTANCE`，正式复用 0。

## 10. GitHub Submission Inventory

`github_submission_inventory.csv` 按文件记录大小、SHA-256、跟踪状态、研究用途、建议及原因。A 类中仅 `SUBMIT_ONLY_AFTER_APPROVAL` 可作为本次提交候选。已存在的源码或证据不重复添加。B 类严格限 11 份登记预测文件。C 类按本轮不新增分发处理，已在旧版本中的日志等仍标示实际跟踪事实。D 类两份无关文件不进入本次提交。索引自身和外层封口文件通过独立摘要核对。

## 11. Files Recommended for Submission

一个提交，以下路径均相对仓库根目录。7 份历史及新增报告按时间保留原结论，阅读时以专项复验解释前期阻塞。

- `Unified_Dataset/reports/phase29_scheduling/Phase_29_1_closure_record.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_acceptance_report.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_development_report.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_git_version_continuity_report.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_historical_reuse_audit.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_scheduling_output_contract.md`
- `Unified_Dataset/reports/phase29_scheduling/Phase_29_2_targeted_remediation_report.md`
- `Unified_Dataset/scripts/29_prediction_to_scheduling.py`
- `Unified_Dataset/scripts/29_repository_continuity.py`
- `Unified_Dataset/scripts/29_validate_prediction_to_scheduling.py`

## 12. Files Excluded from Submission

不提交本地证据目录、原件副本、运行日志、逐病例或逐清单结果、审批凭据、无关特征文件。11 份已授权预测维持原状。未扩大存储和共享许可。未修改 .gitignore。

源码使用仓库相对路径。合成测试需要 Git、既有脚本、项目忽略规则及兼容 Python 环境。实测 Git 2.53.0.windows.2、Python 3.10.0、NumPy 2.2.6、pandas 2.3.3、SciPy 1.15.3。正式预检另需冻结数据及上游源码、清单、历史排程和原运行证据，含 `final_audit`、`remediation_01`、本轮 `repository_state.json`、两份修订前源码及版本记录。初始 628 项中仅 349 项已被跟踪。缺证将阻断，不允许以合成结果替换。协作者需经授权取得受控材料并逐项核验，或由本地授权持有人执行预检，仅提供获准的核验摘要。保留原始工作树字节及换行，拒绝未经登记的自动转换。

## 13. Proposed Commit Plan

建议消息 `Complete Phase 29 scheduling framework and repository version continuity`。`proposed_commit_plan.md` 保存精确文件、暂存前后校验、提交后范围复核、人工回执字段和推送步骤。未执行研究仓库写操作。提交后须重新执行正式预检并复核历史指纹，通过后方可在批准范围内普通推送。任何远程漂移或非快进冲突均停止。

## 14. Remote Branch Status

通过 `git ls-remote` 读取 origin 实际 main，结果与本地 HEAD 及缓存均一致。两个协作分支的远程尖端均已是 main 的祖先。检查时未见新增远程提交或分歧。该结论限查询时点，提交前、推送前及推送后均需重新查询。未执行拉取、合并或历史改写。

## 15. Acceptance Checklist

验收范围限提交前。受控清单 `acceptance_checklist.csv` 记录 16 项和证据，并单列后续审批状态。

| 验收项 | 核验内容 | 证据 |
| --- | --- | --- |
| AC29.G-01 | 仓库状态核验 | repository_state.json, remote_verification.json |
| AC29.G-02 | 原配置授权 | remediation_01/authorised_configuration_change.json, formal_preflight_verification.json |
| AC29.G-03 | 历史基准 | repository_state.json, repository_version_continuity.json |
| AC29.G-04 | 合法继承 | git_continuity_test_results.csv |
| AC29.G-05 | 非法继承 | git_continuity_test_results.csv, regression_test_results.csv |
| AC29.G-06 | 科研资产保护 | protected_assets.csv, code_change_inventory.csv |
| AC29.G-07 | 回归 | regression_test_results.csv |
| AC29.G-08 | 版本专项 | git_continuity_test_results.csv, standalone_verification.json |
| AC29.G-09 | 正式只读预检 | preflight_04_cli.json, formal_preflight_verification.json |
| AC29.G-10 | 历史候选 | preflight_04/historical_reuse_eligibility.json |
| AC29.G-11 | 提交清单 | github_submission_inventory.csv |
| AC29.G-12 | 无自动受控授权 | git_continuity_test_results.csv, github_submission_inventory.csv |
| AC29.G-13 | 精确提交方案 | proposed_commit_plan.md |
| AC29.G-14 | 研究边界 | formal_preflight_verification.json, standalone_verification.json |
| AC29.G-15 | 提交前门禁 | final_workspace_verification.json, repository_version_continuity.json |
| AC29.G-16 | 证据及交付物 | protected_assets.csv, deliverables.csv, manifest.json |

## 16. Deliverables and SHA-256

本地目录为 `Unified_Dataset/outputs/scheduling/phase29_framework/git_continuity_01`。源文件和报告归入提交方案，运行凭据本地保留。`deliverables.csv` 索引本轮非递归交付物，外层 `manifest.json` 另封存索引指纹。报告不嵌入自身哈希或未来提交号。

| 证据 | SHA-256 |
| --- | --- |
| Unified_Dataset/outputs/scheduling/phase29_framework/remediation_01/authorised_configuration_change.json | a2541dae587f75eac105f9d16207ca644e477df3b9ca431a58b83b74e88e07c7 |
| Unified_Dataset/outputs/scheduling/phase29_framework/remediation_01/manifest.json | b557d8e174e502c24c210bd6ff542d5d0c1e1c68c7d012d51d78d7408835cdac |
| Unified_Dataset/outputs/scheduling/phase29_framework/synthetic_04/manifest.json | 642930b9f919110413e10b004c138c2d69e32a9ce3fc79efbb5ecfef017950eb |
| Unified_Dataset/outputs/scheduling/phase29_framework/preflight_04/manifest.json | abb59b18bfe493ad050df2a6a541717fb1327ecadf8de6d3dee67224d4429eae |
| Unified_Dataset/outputs/scheduling/phase29_framework/git_continuity_01/protected_assets.csv | e2586e2fe111ee5e363649f21d7699c5fbf1a16d08a6ccdc361c3d5deebd9339 |
| Unified_Dataset/outputs/scheduling/phase29_framework/git_continuity_01/code_change_inventory.csv | 475cd1b9f5ebd83b0598de7047390d82722a0ac766ca6ec9b51270eaffe27b24 |

## 17. Research Execution Boundaries

真实拟合、真实 MILP、真实 Replay、历史正式复用、Bootstrap、Test 预测、Test 评价和 Test 调度均为 0。未修改研究协议或选择模型，未启动 Phase 29.3。

## 18. Remaining Issues

当前工作区只验证了历史基准与提交前文件。真实后代继承、提交后预检和远程发布仍待执行。审查者须核对独立证据来源。完整克隆不包含本地受控运行材料。P2 仍限探索性回顾研究。

## 19. Peter Approval Required

请 Peter 审查精确清单、提交消息及普通推送范围。批准前不暂存、不提交、不推送。研究阶段结项及后续研究授权独立处理。

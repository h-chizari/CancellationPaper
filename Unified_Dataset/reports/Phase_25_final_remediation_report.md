# Phase 25 最终交付修复报告

日期 · 2026-12-14

原[审计报告](Phase_25_final_deliverable_audit.md)和[审计日志](Phase_25_final_deliverable_audit.log)均按 SHA-256 保留。此次仅修复已批准的五项交付问题。复验判定见[最终复验](Phase_25_final_reaudit.md)，文件和归档哈希见[归档清单](Phase_25_deliverable_archive_manifest.json)。

## 修复内容与核验

| 编号 | 修复 | 修复后核验 |
|---|---|---|
| P2-01 | 将 Phase 25 论文中的科学计数法和开台分解公式统一为可直接显示的 Unicode 数学符号。检查两份稿件的公式。 | 科学计数法的指数及符号正确。保留 D = A − P、Δ = Fixed Buffer − Case-specific Buffer、δ(Δ) = 当前 Δ − 基准 Δ。两份稿件的数值记号和表格行逐项一致。综合稿的公式呈现已通过，文件字节保持一致。 |
| P2-02 | 将 Phase 24 和 Phase 25 均列为 Completed，补充 Final Validation Scheduling 和 Final Manuscript Integration，统一九项剩余任务为 Pending。 | Final Validation Scheduling 单列，位于 Final Model Selection 之后、Experimental Protocol Freeze 之前。Held-out Test Evaluation 显式保留未启动状态。 |
| P2-03 | 对三张已审查的聚合表添加精确 Git 忽略例外。清单级表保留忽略规则，限制工作副本本地权限，并建立受控归档副本。 | 逐文件核对字段、记录粒度、大小、SHA-256 及来源。三张聚合表可进入获准的私有 Git，清单级表及其他未审查 CSV 仍被忽略。归档副本和试恢复结果均与原件哈希一致。 |
| P3-01 | Capacity 图右上总延迟面板的 540 分钟点采用蓝色空心圆和较小的橙色实心方块，保留各自真实坐标。 | 原图蓝点近重合。修复图中两种标记可分辨，均值、区间端点、档位和坐标含义保持一致。已打开前后图实际核对。 |
| P3-02 | 加班阈值图下排轴名改为 Current minus baseline (min)，图内标出 “Absolute Operational Change = Current Configuration − Baseline” 和 “Negative values indicate lower overtime.” | 原图下排基准方向依赖正文。修复图可独立阅读，图注与图例分开，上排仍明确 Fixed minus case-specific。已打开前后图实际核对。 |

### 实际内容修改与哈希

| Relative path | SHA-256 before | SHA-256 after |
|---|---|---|
| .gitignore | dcb23d508fd81975fe3723fddc86f71b6805bdee2c18df2586df9974f82f68ad | d7ebd90b04fd1758a1c8472a6a15e58903353a28736f1458f3b39bd1dbb1b511 |
| reports/Phase_25_capacity_sensitivity.png | 932ef1aa1b76f830327a644fe8f67f5d22e303f6ed0fdd0ca6f82e624a0f5c3d | 1da8dfebd0930971bd6a7daa58df1830ed3e44cebca9aa123a79c57519ddb9e1 |
| reports/Phase_25_extended_sensitivity_manuscript_conclusions.md | 86b0d8ad7846050473d2fa82ec75b916107c2236d09867296b6ffbc85f060ead | 1341972949647f9fb0ec334bb07b98813c41cbc01cdaee84763609acaf6b429b |
| reports/Phase_25_overtime_threshold_comparison.png | 7b144c76ac631b173c37a0eb6fe57d95f71984224d7e9c3f5426c559af4b191d | 34c5f4478fbf7e9cfc7d0edcdc3290e337ebb5163d962957ba581df6026c8523 |
| reports/Research_progress.md | caaed049cc582ece19dc57a80bdfc5e081100d240944f0e27c1f8b270b3e7427 | c2fcf75fed24cdb449ac470c99bca98d7ee1847bc797d96392c9d7dfe32a4e74 |

另对清单级 CSV 收紧了本地文件访问权限，文件内容与哈希保持一致。新增本修复报告、最终复验报告及归档清单。188 个受保护历史文件不包含以上授权改动的报告与图件，其哈希全部保持一致。

## CSV 归档决策

以项目 [Data Governance](../README.md#11-data-governance) 的授权研究人员及私有存储范围为边界。此次只作本地归档和 Git 路径分类，无暂存、提交、推送或对外传输。

| 文件 | 字段和关联性 | 归档 |
|---|---|---|
| Scheduling_sensitivity_integrated_results.csv | 2,080 行，效应、区间、样本数及队列/场景等分组。每组 50–200 个清单，无患者、病例或清单键。 | 单路径例外，可纳入获准私有 Git。 |
| Phase_25_capacity_migration_descriptive.csv | 8 行，容量档、原始及调整后场景、组大小和效应均值。每组 15–85 个清单，无患者、病例或清单键。 | 单路径例外，可纳入获准私有 Git。 |
| Phase_25_start_delay_decomposition.csv | 540 行，指标分量、区间、样本数及研究分组。每组 50–200 个清单，无患者、病例或清单键。 | 单路径例外，可纳入获准私有 Git。 |
| Phase_25_start_delay_list_level.csv | 600 行。无直接患者或病例标识，但 cohort、scenario、list_id 可与冻结清单连接，归入受控衍生数据。 | 保留既有忽略规则，限制工作副本权限，并在用户专用本地目录保存校验过的副本。 |

归档决定仅针对目前核验的四个具体文件及哈希。全局 CSV 忽略规则依旧有效。

### 受控副本与恢复

副本在当前 Windows 用户的 LOCALAPPDATA 下，精确相对路径及预期 SHA-256 见归档清单。工作副本和备份目录均限制为当前获准 Windows 研究账户、SYSTEM 及本机 Administrators。已在受控目录中使用临时文件验证恢复时的 SHA-256。该副本在同一台机器上。若需要防止设备或磁盘损坏，应由获准人员复制到机构批准的加密备份介质，保留访问限制，并在复制后用清单核对 SHA-256。

恢复至新工作区时，从仓库的 Unified_Dataset 目录执行下列命令。若目标已存在，先核对哈希，再由人工决定是否替换。此流程在写入数据之前为目标设置文件权限。

```powershell
$manifest = Get-Content -Raw -Encoding utf8 reports/Phase_25_deliverable_archive_manifest.json | ConvertFrom-Json
$entry = $manifest.csv_archive | Where-Object archive_mode -eq 'controlled_local_archive'
$backup = Join-Path $env:LOCALAPPDATA $entry.backup.relative_path
$target = Join-Path (Get-Location) $entry.relative_path
if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash -ne $entry.sha256) { throw 'Archive hash mismatch' }
if (Test-Path -LiteralPath $target) { throw 'Working copy already exists' }
git check-ignore --no-index -q -- $entry.relative_path
if ($LASTEXITCODE -ne 0) { throw 'List-level file is not ignored' }
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = [Security.AccessControl.FileSecurity]::new()
$acl.SetOwner($owner)
$acl.SetAccessRuleProtection($true, $false)
$roles = @($owner, [Security.Principal.SecurityIdentifier]::new('S-1-5-18'),
  [Security.Principal.SecurityIdentifier]::new('S-1-5-32-544'))
foreach ($role in $roles) {
  $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($role, 'FullControl', 'Allow'))
}
New-Item -Path $target -ItemType File -ErrorAction Stop | Out-Null
Set-Acl -LiteralPath $target -AclObject $acl -ErrorAction Stop
[IO.File]::WriteAllBytes($target, [IO.File]::ReadAllBytes($backup))
if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne $entry.sha256) { throw 'Restored hash mismatch' }
```

## 阶段边界

本轮只重新绘制了两张图，并从原始归档独立复核数学、数值、图片与哈希。没有启动 Phase 26.0，等待人工放行。

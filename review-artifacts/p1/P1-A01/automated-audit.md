# P1-A01 自动验收、证据和矩阵审计报告

- 任务：**P1-A01**（对应 P01-04，并复核 P01-01 至 P01-03 的自动部分）
- 审计者：Minis（自动化 agent）
- 审计时间：2026-12-13（Asia/Shanghai）
- 基线提交：`adb9b6d`（`docs: add phase 01 multi-agent task plan`）
- 工作分支：`agent/p1-a01-audit`
- 任务目录：`review-artifacts/p1/P1-A01/`
- 关联文件：`CLAIM.md`（认领书）、`audit_phase01.py`（审计脚本）、`audit-output.txt`（原始输出）、`audit-results.json`（结构化结果）、`findings.md`（问题清单）

## 0. 结论摘要

- **自动部分内部一致性：通过。** 46 项检查中 38 项 PASS，未发现 fixture/证据/矩阵/CI 之间的数量或链接错配。
- **2 项实质缺陷（均为低severity、不影响自动检查）**：`02-default/expected.jsonl` 末行缺换行；`transitions.md` 正文截断哈希后缀差一位。
- **3 项文档口径问题**：13 份文档复测条件位置与 README §9 不一致（低）；`p01-02-default` 有一个已声明但未被 `$Plan` 执行的 testcase（信息）；`docs/PROJECT_STATUS.md` 阶段 01 状态仍是「未开始」（中）。
- **实跑未执行**：本机为 Android/PRoot（Alpine aarch64），无 PowerShell/Windows Ren'Py SDK。`lint` / `test` / 三次逐字节复现 / 退出码断言**未在本环境执行**，本报告**不给出通过结论**；补证命令见 §7。
- **对 P1-M01 的建议**：文档一致性足以支撑“自动工程实现完成”，但正式验收仍缺 P1-V01–P1-V04 的人工观察证据；建议阶段 01 状态写“自动实现完成、正式验收部分完成”。

## 1. 范围与边界

审计对象（只读）：

| 对象 | 数量 | 路径 |
| --- | --- | --- |
| fixture | 14 | `compatibility-tests/fixtures/renpy/phase01/<id>/` |
| evidence 目录 | 14 | `docs/compatibility/evidence/<id>/` |
| JSONL 证据文件 | 28 | `actual.jsonl` + `expected.jsonl` |
| 行为文档 | 13 | `docs/compatibility/*.md`（`variables.md` 覆盖 B07/B08） |
| 矩阵行 | 14 | `COMPATIBILITY_MATRIX.md` B01–B14 |
| 检查入口 | 1 | `scripts/phase01-check.ps1` |
| CI | 1 | `.github/workflows/phase01.yml` |

遵守任务书第 2 节：**没有修改**任何共享文件（`docs/PROJECT_STATUS.md`、`PHASE01_VERIFICATION.md`、`COMPATIBILITY_MATRIX.md`、`docs/superpowers/plans/phase-01/README.md`、Issue #1），**没有覆盖** `docs/compatibility/evidence/` 基线，**没有修改** fixture 与检查脚本。所有写入都在 `review-artifacts/p1/P1-A01/`。

不越界声明：本报告不替 P1-V01–P1-V04 的人工 GUI / 像素 / 试听观察下任何“通过”结论。

## 2. 执行环境

| 项目 | 值 |
| --- | --- |
| 平台 | Android 15，PRoot 沙箱，Linux `6.6.118-android15`，aarch64 |
| 发行版 / shell | Alpine Linux，BusyBox `ash` |
| Python | 3.12.16（`apk add python3 py3-yaml`） |
| 其他工具 | `ripgrep 14.1.1`、`git 2.x` |
| 缺失 | `pwsh`（无）、`renpy.exe`（无）、Wine（无）、图形/音频设备（无） |
| 网络 | GitHub 直连 443 超时，克隆经 `gh-proxy.com` 镜像完成；`www.renpy.org` 可达 |

与仓库固定验收环境的差异：仓库要求 **Windows 11 x64 + PowerShell 7 + Ren'Py 8.6.1.26111705 SDK**。本环境只能做静态与语义层审计。

## 3. 方法与覆盖

1. **复刻可离线验证的判定**（对照 `scripts/phase01-check.ps1`）：
   - 第②步：`zz_evidence.rpy` 与 `harness/zz_evidence.rpy` 逐字节一致 → 检查 H01。
   - 第⑤步：`actual.jsonl` 非截图记录逐字节可复现 → 静态侧只能验证“已提交基线自身格式合法、字段齐全、键排序、无绝对路径”；真正的逐字节复现需实跑，未执行。
   - 第⑥步：`expected.jsonl` 是 `actual.jsonl` 的有序子序列 → 用 Python 复刻 `Test-Subsequence` + `Test-ValueMatch`（对象允许部分键、数组按位），14/14 命中。
2. **清单与计数核对**：fixture ↔ evidence ↔ `$Plan` ↔ 验收记录表格 ↔ 矩阵行 ↔ run.log。
3. **语义与文字核对**：等级词表、统计行、截图元数据、文档必备小节、复测条件、源映射与 fixture 源码逐行比对。
4. **引脚核对**：SDK SHA-256、引擎版本、对照提交在脚本 / workflow / 5 份文档 / 14 份 run.log 中的一致性（19 处）。

## 4. 复现命令

```sh
# 0) 环境
python3 -V

# 1) 全量静态审计（退出码 1 表示存在 FAIL，0 表示全部通过）
cd <repo>
python3 review-artifacts/p1/P1-A01/audit_phase01.py; echo "exit=$?"
# 输出同时落盘：review-artifacts/p1/P1-A01/audit-output.txt / audit-results.json

# 2) 单点复核：harness 指纹
sha256sum compatibility-tests/fixtures/renpy/phase01/harness/zz_evidence.rpy
sha256sum compatibility-tests/fixtures/renpy/phase01/*/game/zz_evidence.rpy | awk '{print $1}' | sort -u

# 3) 单点复核：末行换行
python3 -c "raw=open('docs/compatibility/evidence/02-default/expected.jsonl','rb').read(); print(repr(raw[-20:]))"

# 4) 单点复核：转场哈希
rg -n '0b7c5f' docs/compatibility/transitions.md
```

本次运行结果：`exit=1`，46 项中 PASS 38 / FAIL 2 / WARN 3 / INFO 3（FAIL 全部来自 §5 的 F-01、F-02）。

## 5. 检查项与结果

下表由 `audit-results.json` 直接生成；`FAIL` 为不一致且需处理，`WARN` 为口径/位置问题，`INFO` 为环境与事实记录。

| 编号 | 类别 | 检查项 | 结果 | 说明 |
| --- | --- | --- | --- | --- |
| `I01` | 清单/数量 | fixture 目录集合与 $Plan 一致 | **PASS** | 目录 14 个 / Plan 14 个；缺失=[] 多余=[] |
| `I02` | 清单/数量 | 每个 fixture 具备 game/script.rpy 与 game/zz_evidence.rpy | **PASS** | 缺失: 无 |
| `I03` | 清单/数量 | evidence 目录集合与 fixture 一一对应 | **PASS** | 目录 14 个；缺失=[] 多余=[] |
| `I04` | 清单/数量 | 每个 evidence 目录含 actual/expected/run.log（01-startup 另含 structural.json） | **PASS** | 14 组齐全 |
| `I05` | 清单/数量 | 仓库内不存在 PNG 本体（截图只存元数据） | **PASS** | *.png 命中 0 个 |
| `H01` | harness 副本 | harness 与全部 fixture 副本逐字节一致 | **PASS** | 14 份副本；不一致=无 |
| `H02` | harness 副本 | 验收记录中的 harness SHA-256 与实测一致 | **PASS** | 实测 014b9f54abc2dd1fc71d781ad00f7fdc0bccefcb9f8f4d5d4203416b0bff77b0；文档 ['014B9F54ABC2DD1FC71D781AD00F7FDC0BCCEFCB9F8F4D5D4203416B0BFF77B0'] |
| `S01` | 证据语义 | 全部 JSONL 为合法 UTF-8/LF/JSON 对象 | **FAIL** | 02-default/expected.jsonl: 文件末尾缺少换行 |
| `S02` | 证据语义 | JSONL 键顺序符合 README §3「键排序」 | **PASS** | 乱序记录: 无 |
| `S03` | 证据语义 | expected.jsonl 是 actual.jsonl 的有序子序列（复刻检查脚本第⑥步） | **PASS** | 14/14 命中 |
| `L01` | run.log/截图 | run.log 的 fixture/testcases/记录数/种类/截图与 actual.jsonl 一致 | **PASS** | 14/14 一致 |
| `L02` | run.log/截图 | 截图记录含 name/present/bytes/sha256（矩阵 §2 承诺） | **PASS** | 共 5 条截图记录 |
| `P01` | 轨迹路径 | 轨迹中 file 仅限 game/ 且不含 zz_evidence.rpy，字段无绝对路径 | **PASS** | 全部为仓库相对路径 |
| `V01` | 验收记录 | 验收记录 §3 逐 fixture 表与证据一致（名称/用例/记录数/lint/结果） | **PASS** | 14/14 行一致 |
| `V02` | 验收记录 | 验收记录 §4 证据路径表 14 行且链接可解析 | **PASS** | 行数 14；无效链接 无 |
| `V03` | 验收记录 | 验收记录 §5.1 声明的 5 个截图名与证据一致 | **PASS** | 文档 ['display_final_layer', 'menu_choice_shown', 'say_plain_narration', 'startup_at_start', 'transition_final']；证据 ['display_final_layer', 'menu_choice_shown', 'say_pla… |
| `M01` | 兼容矩阵 | 矩阵 14 行齐全、7 列非空、链接可解析、fixture 存在 | **PASS** | 14/14 行完整 |
| `M02` | 兼容矩阵 | 矩阵等级取值落在 README §8 词表 | **PASS** | 全部合法 |
| `M03` | 兼容矩阵 | 矩阵统计行（条数与编号区间）与表格一致 | **PASS** | 必须兼容 11 / 允许不同 2 / 暂不支持 1，共 14 条；统计行声明共 14 条 |
| `M04` | 兼容矩阵 | 矩阵 §4 声明（14 条均未人工确认）在每份行为文档中可核对 | **PASS** | 缺「自动轨迹 vs 人工观察」小节: 无；未写明未人工确认: 无 |
| `D01` | 文档/看板 | 每份行为文档含 README §2 规定的 7 个小节 | **PASS** | 13 份文档齐全 |
| `D02` | 文档/看板 | 行为文档「目标兼容等级」与矩阵等级一致 | **PASS** | 全部一致 |
| `D03` | 文档/看板 | docs/compatibility 下无未登记的行为文档 | **PASS** | 未登记: 无 |
| `T01` | fixture/文档细节 | 每个 $Plan testcase 都在 fixture 的 script.rpy 中定义 | **PASS** | 缺失: 无（19 个用例全部定义） |
| `T02` | fixture/文档细节 | fixture 无未纳入 $Plan 的游离 testcase | **WARN** | p01-02-default: ['default_after_load'] |
| `T03` | fixture/文档细节 | 每个 fixture 含 label start 与 testsuite 块 | **PASS** | 缺 label start: 无；缺 testsuite: 无 |
| `T04` | fixture/文档细节 | fixture 中声明的截图名与 actual.jsonl 一致 | **PASS** | 5 处截图全部对应 |
| `T05` | fixture/文档细节 | expected.jsonl 的记录种类都能在 actual.jsonl 中找到 | **PASS** | 14/14 一致 |
| `T06` | fixture/文档细节 | 文档缺失复测条件（README §9） | **PASS** | 无文档完全不写复测条件 |
| `T06b` | fixture/文档细节 | 复测条件写在「限制/复测条件」小节（README §9 位置要求） | **WARN** | 写在 自动轨迹 vs 人工观察 小节而非 限制/复测条件: B02:label.md；B03:jump.md；B04:call-return.md；B05:say.md；B06:menu.md；B07:variables.md；B08:variables.md；B09:display.md；B10:audio.md；B11:tran… |
| `T07` | fixture/文档细节 | 每份文档「上游代码路径与符号」指到具体 .py 文件 | **PASS** | 13 份文档齐全 |
| `T08` | fixture/文档细节 | 每份文档「fixture」小节点名对应 fixture 目录 | **PASS** | 13 份文档齐全 |
| `T09` | fixture/文档细节 | 矩阵「负责阶段」均含阶段 1 与至少一个下游阶段 | **PASS** | 14/14 行齐全 |
| `T10` | fixture/文档细节 | 验收记录 §7 下游决策表存在且每行有依据 | **PASS** | 行数 7 |
| `D04` | 文档/看板 | docs/compatibility 内相对链接全部可解析 | **PASS** | 全部可解析 |
| `W01` | CI | phase01 CI workflow 引脚与调用关系完整 | **PASS** | SHA/下载/脚本/runner 均匹配 |
| `C01` | SDK 引脚 | 所有 SDK SHA-256 引脚与固定值一致 | **PASS** | 共 19 处；异常 无 |
| `D05` | 文档/看板 | PROJECT_STATUS 的阶段 01 状态与仓库现状一致 | **WARN** | PROJECT_STATUS 写「未开始」，但 P1 任务书第 1 节称阶段 01 主要工程实现已提交、仅缺验收（属 P1-M01 职权，本任务只记录） |
| `D06` | 文档/看板 | 任务书声明的 fixture/evidence 数量与仓库一致 | **PASS** | 任务书 [('14', '14')]；实际 fixture 14 / evidence 14 |
| `D07` | 文档/看板 | README §8 等级定义存在且含三档 | **PASS** | §8 三档等级齐全 |
| `T11` | fixture/文档细节 | 文档中引用的截图 bytes/sha256 与证据一致 | **FAIL** | transitions.md: 0b7c5f…4514e4 不匹配任何截图 sha256 |
| `X02` | structural.json | structural.json 源映射与 fixture 源码逐行对得上 | **PASS** | label/define/screen 条目全部命中真实行 |
| `X03` | structural.json | structural.json 版本字段 | **INFO** | engine_sdk='renpy-8.6.1-sdk'，engine_version_reported=None（报告值为 null：`run --json-dump` 未回填版本，版本一致性由 run.log/验收记录承担） |
| `X01` | structural.json | 01-startup/structural.json 可解析且非空 | **PASS** | 顶层键: ['compile', 'engine_sdk', 'engine_version_reported', 'source_map'] |
| `ENV1` | 环境 | 本审计执行环境（与固定验收环境不同） | **INFO** | Linux-6.6.118-android15-8-g9bc34d5b0c79-abogki537459655-4k-aarch64-with；machine=aarch64；pwsh=False；renpy.exe=False；结论：phase01-check.ps1 的实跑（lint/test）在本环境不可执行，本报告不给出实跑… |
| `ENV2` | 环境 | 固定 SDK 归档可达性探测 | **INFO** | HEAD https://www.renpy.org/dl/8.6.1/renpy-8.6.1-sdk.zip -> HTTP 200, Content-Length 163957166 字节（未下载、未校验 SHA；校验需在 Windows/CI 侧执行） |

统计：PASS 38 / FAIL 2 / WARN 3 / INFO 3（共 46 项）。

## 6. 发现

完整描述、复现与建议归属见 [`findings.md`](findings.md)，摘要：

| 编号 | 严重度 | 检查项 | 结论 |
| --- | --- | --- | --- |
| F-01 | 低 | S01 | `02-default/expected.jsonl` 末行无 `\n`（28 个 JSONL 中唯一一个）；检查脚本不受影响 |
| F-02 | 低 | T11 | `transitions.md:99` 写 `0b7c5f…4514e4`，实测后缀 `…5514e4`（同文件第 88 行完整哈希正确） |
| F-03 | 信息 | T02 | `p01-02-default` 的 `default_after_load` 未在 `$Plan` 中执行；`variables.md:42,130` 已声明其不在范围内 |
| F-04 | 低 | T06b | 13 份文档的复测条件写在「自动轨迹 vs 人工观察」而非 README §9 的「限制/复测条件」（内容不缺） |
| F-05 | 中 | D05 | `PROJECT_STATUS.md` 阶段 01 仍「未开始」，与 P1 任务书和仓库现状漂移；修改权属 P1-M01 |
| F-06 | 阻塞（环境） | ENV1 | 本机无法实跑 `phase01-check.ps1`；非仓库缺陷 |

已核对且一致的关键事实（节选）：

- harness 实测 `014b9f54…bff77b0`，与验收记录一致，14 份副本逐字节相同。
- 19 个 testcase 全部在对应 `script.rpy` 定义；14 个 fixture 都有 `label start` 与 `testsuite`。
- 14 份 `actual.jsonl` 记录数（8/19/17/27/11/30/7/19/28/19/17/31/26/18）与验收记录 §3 表格、run.log 的 `total_records` 三方一致。
- 矩阵 14 行齐全，等级统计 11 必须兼容 / 2 允许不同 / 1 暂不支持，与统计行和编号区间一致；每条都链到存在且匹配的证据目录、fixture 与详情文档。
- 5 条截图记录元数据齐全；文档引用的 `bytes`（6108/7453/4908/7749/7127）全部命中，哈希仅 F-02 一处笔误。
- `structural.json` 的 4 条源映射（define×2、label×1、screen×1）逐行对上 `p01-01-startup/game/script.rpy` 的 18/19/27/9 行；`compile.exit=0`，`rpyc` 含 `script.rpyc`。
- CI workflow 的 SDK 下载 URL、SHA 校验、脚本调用与 `windows-2025` runner 与文档一致。

## 7. 未执行项与补证步骤

以下必须在 Windows 11 x64 + Ren'Py 8.6.1 SDK 上执行；本环境未执行，**不得视为通过**。

### 7.1 SDK 指纹

```powershell
$zip = 'renpy-8.6.1-sdk.zip'
Invoke-WebRequest -Uri 'https://www.renpy.org/dl/8.6.1/renpy-8.6.1-sdk.zip' -OutFile $zip
(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
# 期望：596c31be88b351de64166276708278a70f24e833be7181e7c37b8c106a0f0fdb（与脚本/workflow/文档一致）
Expand-Archive $zip -DestinationPath .\sdk
& .\sdk\renpy-8.6.1-sdk\renpy.exe --version   # 期望含 8.6.1
```

### 7.2 全量入口

```powershell
cd <repo>
pwsh -NoProfile -File ./scripts/phase01-check.ps1 -RenpySdk '<sdk>\renpy-8.6.1-sdk'
# 期望：==> Harness copies match (SHA-256 014B9F54…BFF77B0)
#      14 个 fixture 全部 OK，最后 "Phase 01 checks passed (14 fixtures)."，退出码 0
```

### 7.3 三次逐字节复现（脚本未覆盖的部分）

脚本只跑一次并与提交基线比较；README §3 要求“连续 3 次运行逐字节一致”。补证方式：

```powershell
# 同一 fixture 连续 3 次输出到不同文件，再两两 Compare-Object / 计算哈希
$env:SUIYU_EVIDENCE = "$env:TEMP\run1.jsonl"; & $renpy $project test startup_reach --savedir $saves
# …重复 run2/run3，比较 Get-FileHash，非截图记录须完全相同
```

### 7.4 单 fixture 复核（README §7 模板）

逐 fixture 执行 `lint --error-code` 与 `test <case> --savedir <dir>`，并用
`Compare-Object (Get-Content $Evidence) (Get-Content docs/compatibility/evidence/<id>/actual.jsonl)` 比较。

### 7.5 人工观察（不属本任务）

P1-V01–P1-V04 要求的 GUI/像素/试听观察仍需 Windows 图形环境，本报告不作任何结论。

## 8. 对 P1-M01 的建议（只建议，不执行）

1. 修 F-01、F-02 两处低风险文字/格式问题（不改动任何数值与等级）。
2. 对 F-03 作出决定：保留 `default_after_load` 并在 `$Plan` 注释说明，或移出 fixture；若保留，建议在矩阵 B08 行标注“该 testcase 不在自动检查范围”。
3. 统一 F-04 的复测条件位置（改文档或放宽 README §9）。
4. 按 P1 任务书第 1、4 节更新 `PROJECT_STATUS.md` 阶段 01 状态为“自动实现完成、正式验收部分完成（待人工观察）”，并在 `PHASE01_VERIFICATION.md` 保留“人工未执行”声明（F-05）。
5. 整合报告引用本目录的 `audit-results.json` 作为机器可读证据；Issue #1 的复选框仍应按任务书要求，仅在有实跑与人工证据后勾选。

## 9. 限制

- 本审计是**静态审计**：不验证 Ren'Py 实际执行、不验证 PNG 像素、不验证音频输出。
- `expected.jsonl` 有序子序列的判定已用 Python 复刻，但与 PowerShell 的 `Test-ValueMatch` 在极端类型强制（如数字/字符串混写）上可能有差异；本仓库数据未触发。
- 键排序检查依赖“键按字典序”的解释；README §3 原文为“键排序”，本审计按字母升序判定。
- 结论只覆盖 `adb9b6d` 这一基线的仓库内容，不覆盖 Issue #1 的讨论与外部 CI 运行历史（本环境无法访问 Actions 记录）。

## 10. 结论

在 `adb9b6d` 基线上，阶段 01 的**自动证据链在仓库内部自洽**：fixture、evidence、验收记录、矩阵、文档与 CI 引脚之间没有数量、链接或等级错配；两处低风险文字/格式缺陷与三处口径漂移已逐条列出。**实跑与人工观察仍未执行**，因此本任务只能支持“自动工程实现完成”的判断，不能替 P1-M01 给出阶段 01 正式验收通过结论。

## 11. 补记：推送后的 CI 实跑（2026-12-13）

§7 记录的“本机未执行”在推送后由仓库自带的 Windows CI 补上：

- **phase01**：[run 49123416309](https://github.com/yelusiku537/SuiYu-GameEditor/actions/runs/49123416309)，commit `1501c4a`，`windows-2025`，结论 **success**。日志含
  `==> Harness copies match (SHA-256 014B9F54…BFF77B0)`、14 个 fixture 的 `OK (N records)`、结尾 `Phase 01 checks passed (14 fixtures).`，进程退出码 0。
  这等于实测了本审计无法覆盖的四项：`lint --error-code`、`test <case> --savedir`、非截图记录与提交基线逐字节一致、`expected.jsonl` 有序子序列命中。
- **phase0**：[run 49123416288](https://github.com/yelusiku537/SuiYu-GameEditor/actions/runs/49123416288) 在同一次推送中失败，失败点为 `Ren'Py GUI window could not be activated`（GUI smoke 的窗口激活步骤），与本次文档/审计改动无关；同一 commit 在分支 `agent/p1-a01-audit` 上的 phase0 run 49123414381 为 success，属 runner 侧 GUI 波动，已重跑。
- 结论不变：**自动证据链在实跑层面成立**（CI 复核了基线与 harness），但 P1-V01–P1-V04 的人工 GUI / 像素 / 试听观察仍未执行，阶段 01 仍应为“部分完成”。

本节是对 §7“未执行”清单的补证说明，不修改 §5 的静态审计结论，也不改变 F-01/F-02 等文档缺陷的记录。

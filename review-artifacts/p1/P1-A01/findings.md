# P1-A01 问题清单（Findings）

- 任务：P1-A01 自动验收、证据和矩阵审计
- 基线：`adb9b6d`（工作分支 `agent/p1-a01-audit`）
- 审计日期：2026-12-13
- 审计者：Minis（agent）
- 全部问题都**只记录、不修改**：按任务书第 2 节，共享文档与既有 evidence 基线不在本任务写入范围。

## 汇总

| 编号 | 严重度 | 检查项 | 一句话 |
| --- | --- | --- | --- |
| F-01 | 低 | S01 | `02-default/expected.jsonl` 末行缺少换行符 |
| F-02 | 低 | T11 | `transitions.md` 正文的截断哈希后缀与证据差一位 |
| F-03 | 信息 | T02 | `p01-02-default` 定义了未纳入 `$Plan` 的 `default_after_load` testcase |
| F-04 | 低 | T06b | 13 份行为文档把复测条件写在「自动轨迹 vs 人工观察」而非 README §9 指定的「限制/复测条件」 |
| F-05 | 中 | D05 | `docs/PROJECT_STATUS.md` 阶段 01 仍写「未开始」，与仓库现状漂移 |
| F-06 | 阻塞（环境） | ENV1 | 本环境无法实跑 `phase01-check.ps1`（非仓库缺陷） |

除以上 5 条外，46 项检查中的其余 38 项通过；没有发现数目不一致、链接失效或等级/证据错配。

---

## F-01 `02-default/expected.jsonl` 末行缺少换行

- 严重度：低（格式瑕疵；`scripts/phase01-check.ps1` 用 `Get-Content` 逐行读取，不受影响）
- 现象：文件最后一个字节是 `}`，不是 `\n`；其余 27 个 JSONL 文件（14 actual + 13 expected）都以 `\n` 结束。
- 复现：

```sh
cd <repo>
python3 -c "raw=open('docs/compatibility/evidence/02-default/expected.jsonl','rb').read(); print(repr(raw[-20:]))"
# 实际: b' 99}\n{\"kind\": \"flow_complete\"}'   （末尾无 \n）
```

- 影响面：只影响“每行一个 JSON 对象”的格式一致性，不构成检查脚本失败。
- 建议归属：P1-M01 整合时一并修正（`printf '\n' >> ...` 即可），或明确在 README §3 写明“末行换行可选”。本任务不触碰证据基线。

## F-02 `transitions.md` 截断哈希后缀与证据不符

- 严重度：低（文档笔误；该文档同节第 88 行引用完整哈希是正确的）
- 现象：`docs/compatibility/transitions.md:99` 写 `sha256: 0b7c5f…4514e4`，而 `evidence/03-transitions/actual.jsonl` 的 `transition_final` 实测哈希是
  `0b7c5f19a3cba34ee8bafb3fb6fc0ac954b13ad1e73082dacca0c27f745514e4`，正确后缀应为 `…5514e4`。
- 复现：

```sh
cd <repo>
rg -n '0b7c5f' docs/compatibility/transitions.md
python3 -c "import json;[print(r['sha256'][-6:]) for r in map(json.loads,open('docs/compatibility/evidence/03-transitions/actual.jsonl')) if r.get('kind')=='screenshot']"
# 实际: 5514e4
```

- 影响面：读者按正文哈希回溯证据会对不上；不影响自动检查（脚本只比 `name`+`present`）。
- 建议归属：P1-M01 或 transitions.md 维护者，一个字符修正。

## F-03 `p01-02-default` 存在未运行的 `default_after_load`

- 严重度：信息（已有文档声明，非缺陷）
- 现象：`compatibility-tests/fixtures/renpy/phase01/p01-02-default/game/script.rpy:60` 定义了 `testcase default_after_load`，但 `scripts/phase01-check.ps1` 的 `$Plan` 对 `p01-02-default` 只跑 `default_lifecycle`；`run.log` 与 `PHASE01_VERIFICATION.md` 也只记录 `default_lifecycle`。
- 已记录处：`docs/compatibility/variables.md:42` 与 `:130` 明确写明该 testcase “不在本证据运行范围内”，跨进程读档由 `03-save-load` 覆盖。
- 风险：未来有人误以为该 testcase 已被 CI 执行；若 SDK 变化，这一条不在自动保护范围内。
- 建议归属：维护者决定——(a) 保留并在 `$Plan` 加注释；(b) 移出 fixture；(c) 若确需覆盖读档默认值，另立 P01 子项与证据。本任务只记录。

## F-04 复测条件位置与 README §9 不一致

- 严重度：低（内容不缺，位置不同）
- 现象：README §9 要求“在文档 **限制** 与 **复测条件** 中记录”；13 份行为文档把“复测条件”写成「自动轨迹 vs 人工观察」小节里的一条，只有 `startup-chain.md` 另有 `### 复测条件` 子节。
- 复现：`python3 review-artifacts/p1/P1-A01/audit_phase01.py | grep T06b`
- 影响面：机器检索/模板套用会漏；不影响语义。
- 建议归属：P1-M01 统一措辞，或在 README §9 明确“复测条件可位于自动轨迹小节”。

## F-05 `docs/PROJECT_STATUS.md` 阶段 01 状态漂移

- 严重度：中
- 现象：看板写阶段 01「未开始」，而 `P1-MULTI-AGENT-TASK-PLAN.md` §1 明确“阶段 01 的主要工程实现已经提交、尚未正式验收”，仓库里也有 14 个 fixture、14 组 evidence、矩阵与 CI。
- 影响面：对外状态口径不一致；但改状态属 P1-M01 职权（本任务任务书明令不得修改该文件）。
- 建议归属：P1-M01 在整合报告中给出“部分完成（自动实现完成、正式验收待人工证据）”的措辞并同步该行。

## F-06 实跑不可执行（环境阻塞，非仓库缺陷）

- 严重度：阻塞（对本环境而言）
- 现象：本机为 Android/PRoot 上的 Alpine Linux aarch64，无 `pwsh`、无 `renpy.exe`、无 X11/GPU；`scripts/phase01-check.ps1` 的 `Resolve-RenpyExe` 只认 `renpy.exe`，CI 也固定 `windows-2025`。
- 未执行项：`lint --error-code`、`renpy test <case>`、三次连续运行逐字节复现、退出码断言。
- 已做的替代核对：用 Python 复刻脚本第②（harness 逐字节）、第⑤（actual/expected 对比的语义部分）、第⑥（expected 有序子序列）步，对**已提交基线**做静态验证，14/14 通过。
- 补证步骤见 `automated-audit.md` §7。

## 附：已核对且一致的关键事实

- harness SHA-256 实测 `014b9f54abc2dd1fc71d781ad00f7fdc0bccefcb9f8f4d5d4203416b0bff77b0`，与验收记录一致，14 份 fixture 副本逐字节相同。
- 14 个 fixture × 19 个 testcase 全部在 `script.rpy` 中定义；每个 fixture 都有 `label start` 与 `testsuite`。
- 14 份 `actual.jsonl` 记录数与 `PHASE01_VERIFICATION.md` §3 表格逐行一致（8/19/17/27/11/30/7/19/28/19/17/31/26/18）。
- 矩阵 B01–B14 行齐全，等级统计 11/2/1 与统计行一致；每条都链到真实证据目录、fixture 与详情文档。
- 5 条截图元数据（name/present/bytes/sha256）齐全，文档引用的 bytes 全部对上（哈希仅 F-02 一处笔误）。
- `structural.json` 的 label/define/screen 源映射能逐行对上 `p01-01-startup/game/script.rpy`（18、19、27、9 行）。
- CI `phase01.yml` 与脚本、验收记录、矩阵、README §1 的 SDK SHA、8.6.1 版本、对照提交完全一致（19 处引脚）。

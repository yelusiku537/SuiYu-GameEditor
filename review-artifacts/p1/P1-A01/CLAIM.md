# 任务认领书 · P1-A01

- 任务：**P1-A01 自动验收、证据和矩阵审计**（对应 P01-04，并复核 P01-01 至 P01-03 的自动部分）
- 认领人：Minis（自动化 agent，非仓库维护者本人）
- 认领时间：2026-12-13 18:35（Asia/Shanghai）
- 基线提交：`adb9b6d`（`docs: add phase 01 multi-agent task plan`，任务书 baseline `35f9040` 之后）
- 工作分支：`agent/p1-a01-audit`
- 工作目录：`review-artifacts/p1/P1-A01/`
- 状态：**已完成（Done）**，2026-12-13 22:35 收尾；结论见 `automated-audit.md`，问题清单见 `findings.md`

## 1. 认领范围

1. 按 `scripts/phase01-check.ps1` 的校验逻辑，复核 14 个 fixture、14 组 evidence、`PHASE01_VERIFICATION.md`、`COMPATIBILITY_MATRIX.md` 与 CI workflow 的链接、数量与引脚是否彼此一致。
2. 检查 B01–B14 每一行是否都有等级、证据、fixture、负责阶段和详情文档。
3. 检查文档是否仍然明确区分自动轨迹与人工观察，且不把“未执行”写成“通过”。
4. 记录本环境下能否实跑全量入口；不能实跑时给出阻塞原因与可复现的补证步骤。

## 2. 边界（遵守任务书第 2 节）

- 只在 `review-artifacts/p1/P1-A01/` 写入结果；**不修改**任何共享文件：
  `docs/PROJECT_STATUS.md`、`docs/compatibility/PHASE01_VERIFICATION.md`、
  `docs/compatibility/COMPATIBILITY_MATRIX.md`、`docs/superpowers/plans/phase-01/README.md`、Issue #1。
- 不覆盖 `docs/compatibility/evidence/` 既有基线，不改 fixture，不改 `scripts/phase01-check.ps1`。
- 发现差异只记录，不在本任务内修正。
- 不替 P1-V01–P1-V04 的人工观察任务给出任何“通过”结论。

## 3. 计划交付物

- `review-artifacts/p1/P1-A01/automated-audit.md` —— 审计报告（命令、环境、发现、结论）
- `review-artifacts/p1/P1-A01/audit_phase01.py` —— 可复现的静态审计脚本（只读仓库，不改基线）
- `review-artifacts/p1/P1-A01/audit-output.txt` —— 本次运行的原始输出
- `review-artifacts/p1/P1-A01/findings.md` —— 问题清单（按严重度分级，含最小复现命令）

## 4. 执行环境（先声明，避免误读）

- Linux（Alpine，aarch64，PRoot 沙箱，手机端），无图形界面；无 PowerShell、无 Ren'Py 8.6.1 Windows SDK、无 Wine。
- 因此 `scripts/phase01-check.ps1` 的**实跑**（`renpy.exe ... lint/test`）在本环境不可执行；该部分按“未执行 + 补证步骤”记录，**不写成通过**。
- 可在本环境执行的部分：证据/文档/矩阵/工作流的静态一致性与语义包含关系复核（用 Python 3 复刻脚本第 ②⑤⑥ 步的判定逻辑，只作用于已提交的 `actual.jsonl` / `expected.jsonl`）。

## 5. 协作提示

同一阶段的人工观察任务（P1-V01–P1-V04）需要 Windows + Ren'Py GUI 环境。本认领只占用自动审计部分，不阻塞它们；若有人已在做 P1-A01，请在本文件下留言或直接关闭对应 PR。

## 6. 完成后的去向

结果先在本地提交（分支 `agent/p1-a01-audit`），由维护者审核后再决定是否推送；本任务不直接评论或修改 Issue #1。

# P1（阶段 01）多 Agent 协作任务书

- 生成日期：2026-12-13（Asia/Shanghai）
- 仓库：`D:\Project\SuiYu-GameEditor`
- 基线提交：`35f9040`
- 对应 Issue：[路线图 TODO 合集 · 阶段 01–14](https://github.com/yelusiku537/SuiYu-GameEditor/issues/1)

## 1. 当前状态判断

结论：**P1 尚未完成正式验收，但阶段 01 的主要工程实现已经提交。**

依据如下：

1. Issue #1 仍处于 Open 状态，`P01-01`、`P01-02`、`P01-03`、`P01-04` 全部未勾选。
2. 仓库当前已经包含阶段 01 的 14 个 Ren'Py fixture、14 组 evidence、行为文档、兼容性矩阵、验收脚本和 CI workflow。
3. `docs/compatibility/PHASE01_VERIFICATION.md` 记录了 `scripts/phase01-check.ps1` 在固定 SDK 上通过，14/14 fixture 均通过，退出码为 0。
4. GitHub Actions 的 `phase01` workflow 最近一次运行在提交 `35f9040` 上成功。
5. 同一份验收记录明确写明人工 GUI、像素、试听观察尚未执行。未确认内容包括主菜单与开始游戏点击、对白和菜单最终排版、层序遮挡、转场视觉与动画时序、音频听感以及 HUD/ATL 是否实际可见。

因此，本任务书把剩余工作定义为：

- 补齐或明确记录人工观察证据。
- 独立复核自动验收、矩阵和文档的一致性。
- 由整合任务决定 P1 是否可以正式标记完成。
- 在证据不足时保留“部分完成”状态，不用计划文档替代实跑证据。

## 2. 并行协作约定

所有并行任务从基线提交 `35f9040` 开始，只读现有源码、fixture、evidence 和文档。

每个 agent 必须遵守以下边界：

- 只在自己的目录写入结果：`review-artifacts/p1/<任务编号>/`
- 不直接修改以下共享文件：
  - `docs/PROJECT_STATUS.md`
  - `docs/compatibility/PHASE01_VERIFICATION.md`
  - `docs/compatibility/COMPATIBILITY_MATRIX.md`
  - `docs/superpowers/plans/phase-01/README.md`
  - Issue #1
- 不覆盖既有 `docs/compatibility/evidence/` 基线。
- 结果必须包含环境、命令或操作序列、预期、实际结果、证据路径、限制和结论。
- 需要截图或音频时，可以把原始材料放入自己的任务目录或仓库外临时目录。提交到任务目录的截图只作为人工复核材料，不改变既有自动化基线。
- 无法执行人工观察时，必须记录阻塞原因和可复现的补证步骤，不能把“未执行”写成“通过”。

推荐的基础环境：

- Windows x64
- Ren'Py SDK 8.6.1.26111705
- SDK ZIP SHA-256：`596c31be88b351de64166276708278a70f24e833be7181e7c37b8c106a0f0fdb`
- 仓库根目录执行自动检查：`pwsh -NoProfile -File ./scripts/phase01-check.ps1 -RenpySdk <sdk-dir>`

## 3. 可并行任务

### P1-V01 启动链与主入口人工观察

- 对应范围：P01-01、B01
- 难度：低到中
- 预计耗时：45–60 分钟
- 目标：
  - 使用 `p01-01-startup` fixture 或等价最小项目启动真实 Ren'Py GUI。
  - 观察 boot、compile、init、main menu、start 的可见入口和实际跳转。
  - 核对现有自动轨迹与人工观察是否一致。
- 输出：
  - `review-artifacts/p1/P1-V01/startup-observation.md`
  - 截图清单和哈希。原始 PNG 可放在该目录或仓库外临时目录。
  - 若无法完成，写明 SDK、显示环境或启动阻塞信息。
- 验收：
  - 记录 SDK 版本和 SHA-256。
  - 记录启动操作序列和到达 `start` 的实际结果。
  - 明确哪些结论来自自动轨迹，哪些来自人工观察。
  - 不修改共享验收文件。

### P1-V02 控制流、对白、菜单和变量人工复核

- 对应范围：P01-02、B02–B08
- 难度：中
- 预计耗时：90–120 分钟
- 目标：
  - 复核 `label`、`jump`、`call`、`return`、`say`、`menu`、`define`、`default`。
  - 重点观察 call/return 的回到位置、菜单选择后的继续位置、对白排版和默认值在读档后的表现。
  - 对照现有 `actual.jsonl`、`expected.jsonl` 和对应行为文档。
- 输出：
  - `review-artifacts/p1/P1-V02/control-dialogue-observation.md`
  - 每个行为的操作序列、预期、实际、差异和证据索引。
- 验收：
  - B02–B08 每项都有单独结论。
  - 对对白和菜单记录人工视觉结果。
  - 对变量和存档相关观察记录首次初始化、修改后和读档后的值。
  - 发现差异时只记录差异，不直接修改基线。

### P1-V03 演出、音频和转场人工复核

- 对应范围：P01-03、B09–B11
- 难度：中
- 预计耗时：90–120 分钟
- 目标：
  - 观察 `scene`、`show`、`hide` 的清空、同 tag 替换和层序效果。
  - 观察音频播放、停止和恢复。设备没有可用音频输出时，记录设备限制并保留 API 状态证据。
  - 观察转场是否执行、动画时序是否推进到后续语句。
- 输出：
  - `review-artifacts/p1/P1-V03/presentation-audio-transition-observation.md`
  - 截图清单、可复现操作序列和音频环境记录。
- 验收：
  - B09–B11 每项都有人工观察结论。
  - 不把视觉细节或听感结论从自动 JSONL 推断出来。
  - 对无法复现的音频或视觉项给出明确的补证条件。

### P1-V04 存档、读档、回滚与复杂特性边界复核

- 对应范围：P01-03、B12–B14
- 难度：中到高
- 预计耗时：90–120 分钟
- 目标：
  - 复核跨进程 save/load 的状态恢复。
  - 复核 rollback 对 store 状态和控制位置的恢复。
  - 观察 screen 显隐、ATL 登记和嵌入 Python 的静态可观察边界。
  - 确认 B14 仍然只覆盖静态可识别子集，不能扩展为完整 screen/ATL/Python 兼容承诺。
- 输出：
  - `review-artifacts/p1/P1-V04/state-and-boundary-observation.md`
  - save/load 和 rollback 的分步记录。
  - B14 的已观察项、未观察项和后续研究问题清单。
- 验收：
  - B12–B14 每项都有结论。
  - save/load 记录进程 1 保存、状态变更、进程 2 读取和最终恢复值。
  - rollback 记录回滚前后状态值和控制位置。
  - B14 明确区分静态子集证据与完整运行时能力。

### P1-A01 自动验收、证据和矩阵审计

- 对应范围：P01-04，并复核 P01-01 至 P01-03 的自动部分
- 难度：中
- 预计耗时：60–90 分钟
- 目标：
  - 在固定 SDK 上运行 `scripts/phase01-check.ps1`。
  - 核对 14 个 fixture、14 组 evidence、`PHASE01_VERIFICATION.md`、`COMPATIBILITY_MATRIX.md` 和 CI workflow 的链接及数量。
  - 检查 B01–B14 每一行是否都有等级、证据、fixture、负责阶段和复测条件。
  - 检查文档是否仍然明确区分自动轨迹和人工观察。
- 输出：
  - `review-artifacts/p1/P1-A01/automated-audit.md`
  - 完整命令、退出码、SDK 指纹和发现的问题。
- 验收：
  - 自动检查通过时记录退出码 0 和 fixture 数量。
  - 任何缺失、链接失效、数量不一致或文档过期都单独列出。
  - 不因为本地自动检查通过而替人工观察任务给出通过结论。

## 4. 最终整合任务

### P1-M01 阶段 01 验收整合与状态更新草案

- 类型：串行整合任务
- 依赖：P1-V01、P1-V02、P1-V03、P1-V04、P1-A01 全部完成
- 难度：中
- 预计耗时：60–90 分钟
- 工作内容：
  1. 汇总五个任务目录中的报告和证据索引。
  2. 对照 P01-01 至 P01-04 的原始要求，逐项判断完成、部分完成或未完成。
  3. 只在证据充分时更新：
     - `docs/compatibility/PHASE01_VERIFICATION.md`
     - `docs/PROJECT_STATUS.md`
     - `docs/compatibility/COMPATIBILITY_MATRIX.md`
  4. 生成 Issue #1 的更新草案，包含每个 P01 子任务的状态、证据路径、命令、退出码和已知限制。
  5. 重新运行全量检查，确认整合后的文档和基线没有被破坏。
- 输出：
  - `review-artifacts/p1/P1-M01/integration-report.md`
  - `review-artifacts/p1/P1-M01/issue-update-draft.md`
  - 如需修改共享文档，必须在整合报告中列出修改文件和理由。
- 通过条件：
  - 自动检查仍然通过。
  - 每个 P01 子任务都有可追溯证据。
  - 人工观察缺失项仍被明确标记。
  - 只有在四个 P01 子任务均满足对应验收条件时，才建议把 Issue 中的四个复选框改为已完成。
  - Issue 评论或复选框更新需要单独确认后执行，本任务只生成草案。

## 5. 建议的执行顺序

并行启动：

`P1-V01`、`P1-V02`、`P1-V03`、`P1-V04`、`P1-A01`

并行任务完成后串行执行：

`P1-M01`

如果人工 GUI 或音频环境不可用，仍然先完成 P1-A01，并让对应人工任务输出“未完成 + 补证步骤”。最终状态应保持为“自动工程实现完成，正式验收部分完成”，直到缺口获得实际证据。

## 6. 当前决策记录

- 本任务书把现有阶段 01 实现视为可复用基线，不要求 agent 重写已经存在的 fixture、evidence 或检查脚本。
- 本任务书把人工 GUI、像素和试听观察作为正式验收缺口，因为仓库验收记录明确声明这些观察尚未执行。
- 本任务书不直接评论或修改 GitHub Issue。先在本地生成整合报告和 Issue 更新草案，审核后再执行外部更新。


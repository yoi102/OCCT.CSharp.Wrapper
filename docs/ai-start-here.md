# AI 工作入口

更新日期：2026-12-31

项目用 SWIG 将正式 OCCT 封装为模块化 C# NuGet，支持双目标框架基线 **`net6.0;netstandard2.0`**（覆盖 `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`，见 D196），首期 RID 为 Windows x64（`win-x64`），未来可扩展更多 RID。全部开发指令覆盖此前 P0/P1 限制；2026-10-23 用户已允许本机验证，版本采用 OCCT 版本加 preview 编号；2026-12-27（D195）用户要求去除硬编码的 `G:\proCache`，本地编译/测试独立工作副本改为可配置目录，默认位于当前仓库根目录下的 `.work/`（通过 `generator/config/workspace.json`、`artifacts/local-workspace.json`、`OCCTWRAP_CACHE_ROOT` 或 `--cache-root` 配置）；用户还明确要求使用 SWIG 批量生成，不逐类手工迁移。Windows Sandbox 仍禁止。

## 阅读顺序

| 文件 | AI 应从中取得的信息 |
|---|---|
| [AGENTS.md](../AGENTS.md) | 仓库执行规则、技术边界和状态要求 |
| [progress.md](progress.md) | 当前已完成什么、未完成什么、下一任务 |
| [project-state.json](project-state.json) | 可解析的阶段、任务、证据及状态 |
| [progress-archive.md](progress-archive.md)、[project-state-history.json](project-state-history.json)、[decisions-archive.md](decisions-archive.md) | 较早记录的原文归档；只在追溯历史证据时查阅，不必每次通读 |
| [实施规格书](../.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md) | 技术设计、平台范围、P0 至 P7 的验收 |
| [implementation-plan.md](implementation-plan.md) | P0/P1 的任务依赖、输入、输出和通过条件 |
| [validation.md](validation.md) | 如何记录和判定生成、构建、运行和包消费 |
| [decisions.md](decisions.md) | 已决定事项、候选方案、必须实测的问题 |

先用状态定位当前阶段，再完整阅读规格。Word 文件供人阅读，AI 应优先读取 Markdown 和 JSON。

## 当前快照

以下是 2026-12-31 的状态摘要；逐条记录在 [progress.md](progress.md)，更早的在 [progress-archive.md](progress-archive.md)。本节保持简短，不再逐条复制进度。

- **目标与版本**：OCCT 全部模块、全部公开 API 的 SWIG C# 包装已完成 FULL-01 至 FULL-05 及 D194–D197 实施。当前最新 MIT 候选为 **8.0.1-preview.28**（D197，2026-12-30–31，双基线 **`net6.0;netstandard2.0`** + 统一 **`occt/native/`** 子目录部署，消费端 exe 根目录零原生 DLL/SO 泄漏，三平台严格对齐同一 934 份冻结源码）：`win-x64` 桌面 **`p113`**（9 包 116.08 MiB，179,602 成员原生/`net6.0`/`netstandard2.0` 三侧全归因、`pending: 0`、ABI `E40526D5…`）已通过全量消费扫描 `cp113-01`（177,015/179,602）、严格 `REGEN-01`（`p113` vs `r112` 15,579/15,579 零差异）、全多框架矩阵 `mtfm113-01`（`.NET 6–11` + 6× `Viewer.Wpf` + `netstandard2.0` 双宿主 + `.NET Framework 4.6.2–4.8.1`）、5 份示例 `s113-01` 与亮屏自动 UI `ui113-03`（9/9；保留熄屏失败 `ui113-01`/`ui113-02`）；`win-x64` GLES **`g87`**（9 包 117.96 MiB，179,194 成员三侧归因）已通过全量消费扫描 `c87-02`（176,644/179,194；保留 `c87-01` 上游越界写失败并补 `RunAlone`）与 `c87-netfx-01`（`netstandard2.0` + `.NET Framework 4.6.2–4.8.1`）；WSL `linux-x64` **`lp43`**（9 包 276.38 MiB，179,451 成员三侧归因）与跨 RID 契约比对（`p113` vs `lp43`，`status=different`）已完成，Linux 消费矩阵 `lc43-01`（WSLg `:0`）通过 `collecting` 165/165 及 164 项功能与 `occt/native/` 校验、在 12h 超时线处完成约 89% 扫描，完整重跑 `lc43-02` 按用户要求安排为后续项；证据归档 `reports/preview28-20261230/`（89 文件 + `SHA256SUMS`），发布暂存于 `G:\proCache\OCCT.CSharp.Wrapper\release-staging-8.0.1-preview.28\`；2026-12-31 已推送 `main`（`56176c2`）并将 `win-x64` 桌面版 9 包提交至 NuGet.org（`yoiri`，待验证与索引）。先前候选 `8.0.1-preview.27`（D196）、`8.0.1-preview.26`（`win-x64` 桌面 9 包已提交 NuGet.org）与 `8.0.1-preview.25`（已发布 NuGet.org 与 GitHub Prerelease `v8.0.1-preview.25`）见[归档](progress-archive.md)。
- **包结构**：25 个模块（各一个程序集和一个 bridge）发布为 7 个产品包加 Essentials、All 两个元包，共 9 个 NuGet 包（D164、D165）。
- **当前源码本机验证（2026-11-19）**：桌面 p60 完成 SWIG、native/managed 编译和 9 包 Pack，并通过 feed 检查；PowerShell 消费矩阵 c60-03 通过（两种部署各 51/51，7 个负例）；示例 s60-01 通过（Viewer.Wpf 只构建）。GLES 配置补齐 27 个漏掉的类别（D172）；g60 在 Clang 诊断审核失败，改用 GLES 独立审核清单（D173），g61 复用 g60 的 OCCT 和 AST 打包完成，GLES 消费矩阵 c61-01 通过（两种部署各 51/51，7 个负例）。
- **SWIG 输入覆盖**：159256/172082 = 92.55%，剩 12826 个成员（D163）；p60 实际生成 156835 个成员，索引分母 170388。
- **未运行**：Viewer.Wpf 人工验收未做（自动 UI 检查 `ui113-03`/`ui107-03`/`ui106-01`/`ui105-01` 九项均通过）；`8.0.1-preview.28` Linux 全量扫描 `lc43-02`（`--timeout-seconds 86400`）待补跑。干净系统 `CONSUME-02`、CI、签名与 GLES/Linux 独立公共发布未执行或未授权。
- **生成器单测**：852 项，850 通过，2 项平台跳过，0 失败（2026-12-30，含 D196 `test_frameworks.py` 与 D197 `occt/native/` 根目录零泄漏校验）。
- **本机缓存**：G:\proCache\OCCT.CSharp.Wrapper 已于 2026-11-19 重建（D166）；当前输入与证据目录和已替代目录分别登记在 [manual-cleanup.md](manual-cleanup.md)。
- **Cadoryx 缺口（D174）**：W1/W2/W4/W5/W6 已在生成器实现；p61、p62 的失败均已修正；桌面 p63 已打包，消费矩阵 cp63-01 56/56 通过；GLES g62 与消费矩阵 c62-01 56/56 通过（都仅本机矩阵）。Cadoryx 换包消息未送达，见 reports/full-coverage/20261119-local-validation-01/cadoryx-p63-migration.md。
- **Linux（D176）与 Windows 回归（D177）**：linux-x64 本机全流程通过（lp16、lc16-03）；当前共用源码的 Windows 回归 p67/cp67-01 通过，覆盖与 p63 相同。细节见 reports/linux-x64-20261120/README.md 与 D177。待办：合包、Linux GLES、干净系统与 CI；版本已升为 preview.3（D178）：桌面 p68/cp68-01、Linux lp17/lc17-01、GLES g63/c63-01 均通过（仅本机）。
- **代理析构跨线程缺陷（D180，2026-12-04）**：preview.5 至 preview.16 的生成析构在释放代理后才摘登记并按地址刷新调用帧，多线程下会读到别的线程的代理（Cadoryx 的崩溃与挂起）。已在 `native/common/BindingOwners.*` 修复，有修复前失败、修复后通过的原生测试与托管探针证据；GLES、Linux 已随 preview.18 重建（D181）；Cadoryx 升级后需用其探针复验。
- **FULL-04 第十六批（2026-12-07）**：扫描第 8 步覆盖数组参数（定长数组合成、只能由数组构造的类型），cp96-09、c75-12 本机矩阵通过，Linux lc31-18 本机矩阵通过；运行归因成员 101511；仍有 1000 个类型从未构造；`NCollection_Handle` 由对象构造的所有权缺陷待修（D179 第十六批）。
- **NCollection_Handle 所有权修复（D181，2026-12-08，完成）**：由对象构造时改为接管参数的独立副本；preview.18 p97/g76/lp32 打包，cp97-01、c76-01、lc32-01 本机矩阵通过，两个构造在扫描中不再结束进程；开发版本升为 8.0.1-preview.19。
- **保存字符串地址的成员（D182，2026-12-11，源码完成）**：13 个原成员会保存已释放的封送字符串，改为显式 `Utf8Symbol`；preview.18 及以前的包有此缺陷，随 preview.19 构建与验证。消费者用例和扫描的非空符号在第十九批三平台拷贝源码之后再写。
- **Linux 待办归零（D183，2026-12-11，源码完成）**：`LDOM_XmlReader::ReadRecord` 与 `getInteger`，随 preview.19 构建与验证；消费者用例在 `tests/Production.Consumer/RetainedTextCases.cs`。
- **工具锁（D185，2026-12-11）**：Visual Studio 更新后 win-x64 工具锁以 `vs_servicing_update` 迁移重新冻结；构建若再停在“Toolchain differs from its frozen production lock”，先按 D185 的方法比较 `observed-tools.json` 与锁。
- **求值函数回调（D184，2026-12-11，源码完成）**：C# 委托可充当 OCCT 的四个抽象求值函数类，见 [evaluator-callbacks.md](evaluator-callbacks.md)；随 preview.19 构建与验证。第十九批在 preview.18 上未通过（cp97-05、cp97-06），剩余运行并入 preview.19，不做 c76-04、lc32-05。
- **扫描 schema 14（2026-12-11，已在作者目录）**：在 schema 13（并行分段、原始地址与数组参数、Draw 会话初始化）上增加第 11 步（用返回的对象和派生类的对象）和更好的默认输入；preview.18 的包上试跑 f21w 通过，205227 个目标，覆盖试算 162231/179383；正式运行随 preview.20 矩阵。
- **preview.20 构建与 schema 15（2026-12-12，完成，本机三平台）**：三个平台已打包（桌面 179383、GLES 178975、Linux 179232 个成员）。扫描加入第 12 步（`SweepRetries.cs`），矩阵先跑一遍 `--collect-continuously`，示例新增 EssentialsSuite。桌面 cp100-01、GLES c78-01 通过，运行归因成员分别为 167774/179383、167427/178975（均约 93.5%）；示例 s100-01 与自动 UI ui100-04 通过；Linux 第一次矩阵因用例未跟上 D186 失败，lc34-02 重跑通过（165445/179232，92.3%）。
- **补类型缺口与构造（D187，2026-12-12，完成，本机三平台）**：成员别名与部分成员不可实例化的模板实例（D184 补充所列以 `IntPtr` 传递的类型）、七个 math 抽象函数类的委托版本（见 [evaluator-callbacks.md](evaluator-callbacks.md)）、DrawFairCurve 的 `void *` 构造按审核类型接收（`typed_void_pointers`）。ABI 变化，版本升为 preview.21；三平台已打包，桌面与 GLES 矩阵第一次因主机睡眠失败，扫描修正后重跑的 cp102-03、c80-03 已通过（本机），Linux lc36-01 因断电中断，重跑的 lc36-02 也已通过；新增 5 个消费用例。
- **没执行完的成员（D188，2026-12-14，进行中）**：`tools/Classify-UncompletedBindings.py` 给没有运行证据的绑定逐个分出原因（cp102-03 的 12465 个，不是证据）；扫描第 13 步（`SweepWorkflows.cs`，schema 16）按固定工作流造出视图、存储、造型与 STEP 交换对象作为接收者和参数。第二批（schema 17）加 STEP 写出、IGES、STEP/IGES 模型实体、FSD 分段读取与 AppDef。只改消费者，ABI 不变；首轮矩阵 cp102-04、c80-04、lc36-03 被主机睡眠与会话注销中断；preview.21 包上的重跑 cp102-05、c80-05 通过（schema 17），lc36-04 因 WSL 崩溃转储超时失败。第三批（schema 18）加 GeomInt/BRepApprox 近似、按成员选面的曲面适配器、IVtk 选择对象、草图规律、Expr 函数、扫掠与转换类，cp102-06、c80-06、lc36-05 通过（桌面、GLES 没有运行证据的降到 10373、10321 个）。第四、五批（schema 19）按成员选接收者与参数，冒烟新追踪到约 5000 个，矩阵用 preview.22 的包（D188 第 14–17 点）。
- **基类视图与抽象类的可用版本（D190，2026-12-16，源码完成，未打包）**：见 [base-views.md](base-views.md) 与 [evaluator-callbacks.md](evaluator-callbacks.md)；留给 preview.23。
- **返回对象与裸指针（D189，2026-12-16，进行中）**：返回的引用计数对象按实际归属包装并登记给接收者，HLR 等的 `void *` 参数按代理类型接收，二进制输出流返回 `byte[]`；preview.22。
- **基类视图、分配器内存中的对象、模板成员（D190–D192，2026-12-16，进行中）**：容器与引用计数类的其他基类用 `As<基类>()` 取得，五个抽象类有 C# 可用的版本；网格模型的部件代理保持模型；`IntPolyh_Array` 三个实例的成员；preview.23。
- **未完成成员的审核规则（D188，2026-12-16）**：`tools/uncompleted-bindings-reviewed.json` 记录已核对源码、不能或不会跑到结束的成员及原因，分类工具据此把其余的列为 open。
- **保存地址的参数、副本与返回值（D186，2026-12-11，源码完成）**：见 [kept-references.md](kept-references.md)。preview.19 只有桌面包 p99，cp99-01 因求值函数被提前回收而失败，已被 preview.20 取代；D182、D183、D184 随 preview.20 在三平台构建与验证。
- **FULL-04 第十七批（2026-12-10，完成）**：扫描第 9 步运行包装层自有的分配与引用计数成员，22 个默认值确定的 gp 值类型计为有效参数；cp97-03、c76-02、lc32-03 本机矩阵通过；桌面运行观察成员 101514 → 141574（共 179383）。第十八批（两阶段扫描，cp97-04、c76-03、lc32-04）2026-12-11 三平台通过，桌面 149012；第十九批并入 preview.19（D179、D184）。
- **FULL-05 与 8.0.1-preview.24（D193，2026-12-25，三平台本机通过）**：集中落地实施计划登记的全部 7 项复核与安全修复（可修改引用写回/借用视图、`hidden_friend_operator` 排除原因、`BVH_Transform<float/double, 4>`、对象数组指针改 `NativeAddress`、`StdObjMgt_ReadData::CreatePersistentObject` 审核成员模板、`OpenGl_GlFunctions::load` 寿命保持、VrmlData 迭代器类型化回归 49→31），三平台打包/不可变候选/消费矩阵（p105/cp105-02、g84/c84-01、lp39/lc39-07）、示例 s105-01 与自动 UI ui105-01（9/9）均通过；跨 RID 托管契约比对确认平台差异（保持独立 RID 候选）；REGEN-01 复现比对证明全部 15,578 个 `.cs`/`.cxx`/`.props` 逐字节一致，仅 `modules.cmake` 含 50 处运行目录绝对路径导致严格比对 `status=failed`（已如实登记为后续改进项）。证据在 `reports/full05-20261224/`。
- **D194（2026-12-26，`8.0.1-preview.25`，三平台本机完整通过）**：按所有者决定确立 Wrapper 采用 **MIT License**（根目录 `LICENSE` + 随包 `LICENSE_MIT.txt` + `.nuspec` 声明由 `inspect_feed` 强校验），完善 `THIRD-PARTY-NOTICES.md` 与 [release-checklist.md](release-checklist.md)，修复 `modules.cmake` 50 处运行目录路径。三平台 MIT 打包、不可变候选与全量消费矩阵全部一次通过（桌面 `p106`/`cp106-01` 177,027/179,602、`s106-01` 5/5、`ui106-01` 9/9、严格 `REGEN-01` 15,579/15,579 零差异；GLES `g85`/`c85-01` 176,652/179,194；Linux `lp40`/`lc40-01` 177,210/179,451 WSLg `:0`；跨 RID 契约比对 `p106` vs `lp40` 确认 `status=different`），三平台生成 `.cs` 较 `preview.24` 零差异，持久 PATH 不变；证据完整归档于 `reports/d194-20261225/`（72 文件 + `SHA256SUMS`）。
- **下一任务**：提交并推送 `8.0.1-preview.28`（D197）至 `main` 并将已全量通过验证的 `win-x64` 桌面版 9 个包（`feeds\8.0.1-preview.28-p113`）上传至 NuGet.org，随后补跑 WSL Linux 全量扫描 `lc43-02`（`--timeout-seconds 86400`）；外部发布门禁（干净系统 `CONSUME-02`、人工 UI、手动 CI、包签名及 GitHub Prerelease/GLES/Linux 分发）见 [release-checklist.md](release-checklist.md)。

不要启动 Windows Sandbox、CI 或公共发布。历史失败和来源证据不得删除；废弃目录经核对、归档校验后由 AI 直接删除（用户 2026-11-25 授权），登记到 [manual-cleanup.md](manual-cleanup.md)。

## 收到不同请求时

| 用户请求 | 执行边界 |
|---|---|
| 完善文档、先给方案、先不要改代码 | 更新文档和必要的只读证据，不执行工程实施任务 |
| 开始做、按文档实现、完成 P0/P1 | 从 P0-01 或当前可执行任务继续，完成 P0/P1 全部适用 Gate |
| 继续 | 保留此前授权范围，核对最近状态后继续下一未完成任务 |
| 审查或汇报进度 | 读取实际文件和证据，区分历史记录与本轮验证 |
| 发布 | 识别明确授权的目标，先形成可审阅候选，按真实步骤分别报告 |

## 换 AI 或上下文恢复

1. 读 AGENTS、进度和 JSON；确认当前用户请求是否仍要求实施。
2. 检查任务引用的文件与日志存在，输入版本、RID、配置与上轮一致。
3. 找到首个依赖满足的未完成任务；依赖失败时先处理失败项。
4. 只重跑受输入变化或证据缺失影响的验证。不要为追求全绿删除失败、延期或未运行记录。
5. 完成本轮后更新进度、JSON、实际 run 记录和必要决策。

## 可直接复制的实施提示词

以下文字用于用户以后主动启动开发，本次不执行：

```text
请在此仓库开始实施 OCCT CSharp Wrapper。
先读 AGENTS.md、docs/ai-start-here.md、docs/progress.md、
docs/project-state.json、.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md、
docs/implementation-plan.md、docs/validation.md 和 docs/decisions.md。
根据实际状态继续全部开发任务，按配置批量生成 SWIG 输入，不逐类手工迁移。
只支持双基线 net6.0;netstandard2.0（覆盖 .NET 6–11、.NET Standard 2.0/2.1 与 64 位 .NET Framework 4.6.2–4.8.1，D196）/ win-x64，使用 SWIG，冻结官方最新正式 OCCT。
遵守用户要求，不使用 Windows Sandbox；未执行的干净系统验收单独记录。
允许从官方渠道下载所需源码和工具；先核验现有环境并校验下载。
遇到可修复问题直接修复并保留日志，无法运行的 Gate 如实记录。
在可配置的独立工作副本（默认仓库内 `.work/`，可通过 `OCCTWRAP_CACHE_ROOT` / `artifacts/local-workspace.json` / `--cache-root` 修改）进行适用本机生成、编译、测试和包消费。
不要启动 Windows Sandbox、CI 或公共发布；干净系统验收延期。
版本前三段与冻结 OCCT 一致，后缀为 -preview.N；当前最新 MIT 候选为 8.0.1-preview.28（D197，双基线 net6.0;netstandard2.0 + 统一 occt/native/ 子目录部署：win-x64 桌面 p113/cp113-01/r112/mtfm113-01/s113-01/ui113-03 与 win-x64 GLES g87/c87-02/c87-netfx-01 全过，linux-x64 lp43 与跨 RID 契约比对完成，lc43-02 待补跑）；干净系统、人工 UI、CI、签名与 GLES/Linux 公开分发独立待办。
```

## 文件维护方式

技术需求维护在规格书，执行规则维护在 AGENTS，任务细节维护在实施任务，实时状态维护在 progress 和 JSON，设计取舍维护在 decisions。不要复制整份规格到多个文件，以免版本分叉。

progress.md 和 project-state.json 只放当前状态与最近记录。记录变旧后原文移入 progress-archive.md 和 project-state-history.json，较早的决策原文在 decisions-archive.md（decisions.md 保留索引），归档只追加、不改写；本文件的“当前快照”只写摘要，不逐条复制进度。


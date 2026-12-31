# AI 开发规则

本文件适用于整个仓库。项目使用 SWIG 封装 OCCT，当前支持双目标框架基线 **`net6.0;netstandard2.0`**（覆盖 `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`，见 D196），首期 RID 为 Windows x64（`win-x64`）。2026-10-24 用户明确要求“OCCT的全部模块都弄到swig做成C#的包装器，要全部覆盖”，2026-12-28–29 用户进一步要求支持 `.NET 6/7/8/9/11`、`.NET Standard` 与 `.NET Framework`。已允许本机生成、编译和测试；干净系统、CI 和发布状态仍分别记录。实际状态以 docs/progress.md 为准。

## 进入仓库时

依次读取以下文件，不要只读 README 就生成工程：

1. [AI 工作入口](docs/ai-start-here.md)：本次工作的范围、阅读顺序和恢复流程。
2. [当前进度](docs/progress.md)与[结构化状态](docs/project-state.json)：已完成、失败、未运行和下一任务。
3. [实施规格书](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)：技术要求及验收标准。
4. [实施任务](docs/implementation-plan.md)：带依赖关系的 P0/P1 工作项。
5. [验证规则](docs/validation.md)与[决策记录](docs/decisions.md)。

用户最新明确要求优先。技术需求以实施规格书为准，本文件定义执行方式；状态以真实文件和运行证据为准。Word 是阅读副本，不能覆盖 Markdown 中的技术要求。发现冲突先查源码和证据，记录最小修正；不要静默扩大范围或把矛盾当作已解决。

## 固定技术边界

- SWIG C# 后端生成代理、P/Invoke、C++ wrapper；bridge 为普通 C++，不使用 C++/CLI。
- 目标框架为双基线 **`net6.0;netstandard2.0`**（D196）：`lib/net6.0/` 服务 `.NET 6–11+`（零外部 NuGet 依赖，裸 P/Invoke 库名兼容 Windows/Linux/macOS CoreCLR）；`lib/netstandard2.0/` 服务 `.NET Standard 2.0 / 2.1` 类库与 64 位 `.NET Framework 4.6.2–4.8.1`（仅 `OCCT.Wrapper.Modeling` 在 `netstandard2.0` 依赖 `System.Memory 4.5.5`，并通过 `#if NETSTANDARD2_0` `.dll` `NativeLibraryName` 与 `build/`+`buildTransitive/` `.targets` 自动部署 `win-x64` 原生库与 `x86` 拦截）。继续使用冻结的 `.NET SDK 10.0.402` 构建，不引入旧式 `packages.config`、非 SDK 风格项目或单独安装 .NET Framework Developer Pack。
- 首期 RID 仅 `win-x64`；Linux、macOS、ARM64 是未来目标，不等于已支持。
- 用户明确要求不要使用 Windows Sandbox。禁止启动或依赖它；以本机隔离目录、PackageReference 和实际发布输出验证，干净系统验证未执行时单列记录，不自动视作通过。
- 用户此前的“暂不进入 P2”已由全部开发授权覆盖，后来“你可以用本机验证”恢复本机生成、编译、测试、打包和包消费。继续全部开发与适用本机检查；不自动执行干净系统、CI、签名或公共发布。实现状态与验证状态分开，历史通过不能冒充新源码通过。
- Wrapper 版本前三段与冻结的 OCCT 正式版一致，后缀为 `-preview.N`，N 从 1 递增。当前最新完成全量多框架与 `occt/native/` 统一子目录部署本地验证的 MIT 候选为 **`8.0.1-preview.28`**（D197，2026-12-30–31，双基线 `net6.0;netstandard2.0` + 统一 `occt/native/` 子目录部署，exe 根目录零原生库泄漏；三平台对齐同一 934 份冻结源码：桌面 `p113` 179,602 成员三侧归因 / 9 包 116.08 MiB / ABI `E40526D5…`、`cp113-01` 177,015/179,602、严格 `REGEN-01` `p113` vs `r112` 15,579/15,579 零差异、`mtfm113-01` `.NET 6–11` + 6× `Viewer.Wpf` + `netstandard2.0` 双宿主 + `.NET Framework 4.6.2–4.8.1` 全过、示例 `s113-01` 5/5、自动 UI `ui113-03` 9/9（保留夜间熄屏失败 `ui113-01`/`ui113-02`）；GLES `g87` 179,194 成员三侧归因 / 9 包 117.96 MiB / ABI `AA6B0626…`、`c87-02` 176,644/179,194（保留 `c87-01` 失败记录并补 `RunAlone`）、`c87-netfx-01` 全过；Linux `lp43` 179,451 成员三侧归因 / 9 包 276.38 MiB / ABI `031CD975…`、跨 RID 契约比对 `p113` vs `lp43` 确认 `status=different`；Linux 消费矩阵 `lc43-01` WSLg `:0` 通过 `collecting` 165/165 及 164 项功能与 `occt/native/` 校验、在 12h 超时线处完成约 89% 扫描，完整重跑 `lc43-02` 按用户指示安排为后续项；持久 PATH 不变；证据归档 `reports/preview28-20261230/`，发布暂存 `G:\proCache\OCCT.CSharp.Wrapper\release-staging-8.0.1-preview.28\`；2026-12-31 经所有者授权已推送 `main`（`56176c2`）并将 `win-x64` 桌面版 9 包提交至 NuGet.org（`yoiri`，待验证索引）；干净机 `CONSUME-02`、人工 UI、CI、签名与 GLES/Linux 公开分发尚未执行或未授权）。先前候选 `8.0.1-preview.27`（D196，`p111` 桌面多框架验证）、`8.0.1-preview.26`（`p107`/`g86`/`lp41`，`win-x64` 桌面 9 包已提交 NuGet.org）、`8.0.1-preview.25`（D194，已发布 NuGet.org 与 GitHub Prerelease `v8.0.1-preview.25`）、`8.0.1-preview.24`（D193，FULL-05）保留不变；ABI 指纹变化必须递增 N（D178）。新版本同步生产配置/项目/消费者/示例，不改写历史 Bootstrap 报告和旧包。
- 全量分母必须联合 `adm/MODULES` 与源码 `PACKAGES.cmake`；包括 Draw、渲染后端、第三方集成及未列入 adm 的目标。输入配置、生成、双侧编译、打包、运行分别统计。缺少模块和不支持的公开 API 继续作为待办，不以排除表或原有 30 项任务通过宣布全量完成。共享后端源与 DRAWEXE 可执行程序按实际形态处理，不伪造重复 C# 类型或 DLL。
- OCCT 文档基线为 8.0.1，SWIG 文档基线为 4.5.1，版本坐标读 [.doc/references/upstream-baseline.json](.doc/references/upstream-baseline.json)。它不是已验证的构建锁。
- 实施冻结前核实官方最新正式版；如更新，统一修改版本组并重跑适用 Gate。不要把历史查询当作永久最新，也不要在构建中浮动获取 latest。
- 历史 Bootstrap 实测工具及官方归档锁见 versions/toolchain.lock.json；生产 Python 3.11+、Clang 和完整工具/SDK 描述另行采集到 versions/production/<rid>.lock.json。win-x64 已实际采集并冻结，不用模板代替真实锁；冻结输入不等于构建通过。升级须记录迁移并重跑受影响的本机检查。
- 一个产品模块一个托管程序集及对应 bridge；原生 Toolkit、第三方文件、资源均唯一归属，不建携带全部 native 的大包。
- NuGet 包是分发单位，不等于模块：2026-11-19 用户确认把对外的包合并为 7 个产品包（Modeling、Visualization、Rendering、OCAF、DataExchange、IVtk、Draw）加 Essentials、All 两个元包。分组写在生成配置的 `nuget_package`，包间依赖由模块依赖推导；不得为减少包数合并程序集或 bridge，也不得让一个文件出现在两个包里。
- 类型唯一拥有者，跨模块使用 `%import`；同时验证 C# internal 访问、继承转换和指针辅助成员，不能仅凭 SWIG 生成成功宣布拆包成功。
- 使用 `lib/net6.0`、`lib/netstandard2.0`、`native/<rid>/`（通过 `build/`+`buildTransitive/` `.targets` 统一部署至消费输出目录的 `occt/native/`，保持 exe 根目录零原生库泄漏，D197）、`contentFiles/any/any/occt`、`build/`、`buildTransitive/` 的 NuGet 结构。托管包和程序集依赖无环，禁止重复打包解决依赖环。

## 实施工作循环

1. 明确用户授权范围，按 docs/implementation-plan.md 继续全部开发工作；当前开发允许越过延期的验证 Gate，但不将 Gate 标成通过。
2. 检查当前文件和工具，先确认命令入口存在。文档中的未来路径不代表文件已经实现。
3. 实施满足任务所需的最小改动。遇到环境缺项先尝试现有工具或用户已允许的官方下载，并继续可独立完成的工作。
4. 当前允许本机验证：运行改动涉及的生成、编译、测试和包消费；为每次尝试使用独立报告/产物目录。未执行的生产步骤与平台检查明确记录。
5. 保留首次失败及修复重试，不删除日志、不降低既定验收标准。未授权的 CI、干净系统和公共发布不能自行执行。
6. 更新进度、结构化状态和必要的决策。只有存在对应成功证据才标记 passed。
7. 当前可继续后续开发；不可把后续阶段代码量当作当前 Gate 的替代证据。development_status=implemented 仅表示源码实现，status 仍按真实验证记录。
8. 2026-10-29 用户进一步要求“先让SWIG覆盖全部吧”：新增工作优先补齐全部公开 API 类别的 SWIG 输入与 C# 生成，完整 native/managed/运行验收随后集中补齐。已有活动作业保持真实状态，不因这一排序自动取消；生成、编译、运行、包消费分别记账，不透明占位及未映射 API 不计为全量生成完成。
   2026-10-30 用户进一步确认减少逐小改动的编译开销：按类别批量推进输入与生成，中间仅做必要的源检查；不每补一点就启动完整构建或长循环。新增 bridge/managed 编译、运行和包矩阵在生成阶段完成后集中执行，状态保持未运行；既有已启动流水线自然完成。

## 生成与原生安全

- 不直接编辑 `generated/`，修复输入 `.i`、typemap、生成规则或 adapter，然后重生成。
- 不直接改 OCCT 原始源码；确需补丁时保存独立补丁和设计记录，不隐瞒上游差异。
- owning 代理拥有自己的 native 包装；OCCT Handle 代理析构 Handle，不直接 delete 底层 transient。
- Shape 返回内部引用时优先复制值包装。保留父 C# 引用不能解决父对象显式 Dispose。
- 所有 native 导出入口转译异常，托管端检查 pending exception；不允许异常穿过 P/Invoke。
- Dispose 幂等；释放后的实例调用及参数传入须在托管端失败，不能进入悬空 native 指针。
- 同一代理调用与 Dispose 的并发不在首期承诺内，不擅自宣称 OCCT 全局线程安全。
- 不通过公开任意 IntPtr 构造器、吞异常、忽略编译警告或跳过失败测试掩盖问题。

## 验证与产物

详细规则见 [验证规则](docs/validation.md)。必须区分 SWIG 生成、native 编译、managed 编译、运行、NuGet 消费和发布。

- P0 手写加法或版本探针只证明工具链，P1 必须通过真实 SWIG gp_Pnt/gp_Vec。
- P1 包消费只引用本地 nupkg，不以 ProjectReference 或开发机 OCCT PATH 代替。
- 干净环境须有实际日志；本机清理进程环境后运行不能自动宣称“干净机器验证通过”。
- 后续编译、测试、缓存和大体积中间产物使用可配置的独立工作副本目录（默认仓库根目录下的 `.work/`，定义在 `generator/config/workspace.json`，可通过 `--cache-root`、`OCCTWRAP_CACHE_ROOT` 或 git 忽略的 `artifacts/local-workspace.json` 覆盖；历史本机运行曾位于 `G:\proCache\OCCT.CSharp.Wrapper`）；入口为 `tools/New-LocalWorkspace.py`。作者目录保留源码、文档和必要结果摘要，不复制旧 bin/obj/generated/产物到新副本，不删除历史证据。
- 2026-11-25 用户要求“如果不需要的、你直接帮我删除、不需要我确认”，取代 2026-10-29 的“只登记、由用户手动删除”：本项目自己产生的废弃工作副本、诊断目录、日志和旧包，AI 核对归档后可直接删除并登记到 docs/manual-cleanup.md 及对应 JSON 台账；有疑问的保留或先问。删除前核对当前锁和活动进程，并完整归档、逐文件校验唯一来源与失败证据；待满足条件的目录与必须保留的输入分别记录。
- 输出按版本、RID、配置和 run ID 隔离。一次失败不能复用旧产物冒充本轮成功。
- 用户要求构建/验证不得再污染 PATH。工具和 SDK 路径只放当前进程或子进程环境，禁止持久写入用户/系统 PATH；每个隔离 .NET 入口必须显式设置 `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0`，不能仅依赖继承的用户设置或已失效的 `DOTNET_SKIP_FIRST_TIME_EXPERIENCE`。新建 `DOTNET_CLI_HOME` 的验证应核对运行前后持久 PATH 不变。
- 覆盖率未知时使用 null 和 not_measured；排除方法单列原因，不用空表或生成文件数伪造覆盖率。
- 公共发布、签名、CI、人工 UI 与平台运行分别记录；本地通过不能替代其他状态。

## 状态维护

`docs/progress.md` 是人类可读进度，`docs/project-state.json` 是同一状态的结构化镜像。两者必须在同一次任务更新中保持一致；真正事实由文件和运行证据决定。

两个文件只放当前状态和最近记录，保持可通读。记录变旧后原文移入 `docs/progress-archive.md` 与 `docs/project-state-history.json`；`docs/decisions.md` 保留基础决策、仍在生效的规则来源、最近决策和全部编号的索引，其余原文在 `docs/decisions-archive.md`。归档只追加、不改写、不删除，进入仓库时不必通读。`docs/ai-start-here.md` 的“当前快照”只写摘要，不逐条复制进度。

允许状态为 `not_started`、`in_progress`、`passed`、`failed`、`blocked`、`deferred`。`blocked` 需说明阻塞、已尝试方案和缺少的条件，不能用它代替尚未实施。

passed 任务必须附可定位的证据；延期和未运行不得计入 Gate 通过。P0/P1 工作项 ID 与依赖关系不得在没有迁移说明时重编号。

技术规格变更时同步 Word 阅读版；只修改状态或 AI 工作文档时无需重生成未变更的技术规格 Word。不要把运行日志粘到 Word 中。

## 每轮交付

简明说明本轮结果、修改文件、实际验证、未运行或失败项及下一任务 ID。需要恢复时，以进度和 run 记录为起点，不从头重做已通过且输入未变的任务。

不得把“文档齐备”“代码已写”“能编译”“发布成功”混为同一状态。当前继续本地源码开发和本机验证，不包含公共发布。

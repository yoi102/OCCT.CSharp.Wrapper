# OCCT CSharp Wrapper

当前开发目标已扩大为 OCCT 全部模块与公开 API 覆盖，最新通过三平台全量本机验证的 MIT 候选为 **8.0.1-preview.25**（D194：MIT 许可证确立、LGPL 2.1/第三方合规完善与严格 REGEN-01 修复；桌面 `p106`/`cp106-01` 177,027/179,602 + 严格 REGEN-01 15,579/15,579 零差异 + 示例 `s106-01` 5/5 + 自动 UI `ui106-01` 9/9、GLES `g85`/`c85-01` 176,652/179,194、Linux `lp40`/`lc40-01` 177,210/179,451 与跨 RID 契约比对均已通过并归档于 `reports/d194-20261225/`；干净系统、人工 UI、CI、签名与公共发布仍独立未执行，操作步骤见 [发布检查清单](docs/release-checklist.md)）。全量当前状态与最新证据以 [progress.md](docs/progress.md) 为准；下述 preview.1 数字仅作历史有限范围记录保留。

使用 **SWIG** 将 **Open CASCADE Technology** 封装为按功能安装的 C# NuGet 包。

已完成首期 .NET 10 / Windows x64 的模块化源码开发和本机包验证。生产绑定采用 OCCT 元数据 → Clang AST → SWIG 批量生成；11 个模块包已在完整 p14 候选中构建，FDD/SCD 各 41 项业务场景及 7 类部署负例通过。查看器九项本机自动 UI 检查通过；干净系统、CI、签名、其他 RID、人工 UI 和公共发布分别记录，详情见当前进度。

**交给 AI 开发时，从 [AGENTS.md](AGENTS.md) 和 [AI 工作入口](docs/ai-start-here.md) 开始。** [实施任务](docs/implementation-plan.md)提供 P0/P1 的依赖、预期产物与完成条件；[验证规则](docs/validation.md)定义证据；[当前进度](docs/progress.md)、[结构化状态](docs/project-state.json)和[决策记录](docs/decisions.md)用于持续开发与恢复。

- **许可证**：本包装项目源码采用 **[MIT License](LICENSE)**；随包分发的 Open CASCADE Technology 8.0.1 采用 **GNU LGPL 2.1 + OCCT Exception**，第三方原生依赖许可及对应源码说明见 [THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) 与 [许可与发布策略](docs/release-policy.md)。
- 首期：**.NET 10 (`net10.0`) / Windows x64**，不支持 .NET Framework。
- OCCT：**8.0.1**，于 2026-10-22 从官方 release 核实为最新正式版，固定提交构建。
- 生成器：**SWIG 4.5.1**，从固定官方源码构建；旧 preview.1 准入接口已生成并编译，当前全量接口仍在开发，PCRE 未启用。
- 后续：Linux、macOS、ARM64，按 RID 独立构建和验收。

阅读 [实施规格书](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)，开始开发时使用 [启动指令](.doc/OCCT.CSharp.Wrapper_AI_Kickoff.md)。[Word 阅读版](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.docx) 与 Markdown 同步。

## 构建与运行

**本机验证已恢复，编译/测试使用 G:\proCache 的独立副本。** 主解决方案当前含 27 个项目（25 个模块和 Essentials、All 两个元包），发布为 9 个 NuGet 包；桌面与 GLES 配置并集覆盖全部 75 个上游目标，最新 `8.0.1-preview.25`（MIT）已完成 Windows 桌面（`p106`/`cp106-01`）、GLES（`g85`/`c85-01`）与 Linux（`lp40`/`lc40-01`）三平台本机打包、不可变候选与全量消费矩阵验证，以及严格 `REGEN-01`（15,579/15,579 零差异）、5 个示例（`s106-01`）和 `Viewer.Wpf` 九项自动 UI 检查（`ui106-01`）。生产入口和源码说明见 [自动生成开发文档](docs/generator.md)。

要求 PowerShell 7.4+、.NET SDK 10.0.402、MSVC v143 14.44、Windows SDK 10.0.26100.0、CMake 4.4.2 和 Ninja 1.13.2。生产实际冻结信息见 [生产工具链锁](versions/production/win-x64.lock.json)，官方归档和历史 Bootstrap 另见 [原锁](versions/toolchain.lock.json)。脚本可从官方来源下载并校验所需源码/工具。

```powershell
# 先准备隔离副本，再在输出的 workspace 中构建；工具锁必须由本机实际采集。
& <Python路径> ./tools/New-LocalWorkspace.py --output G:/proCache/OCCT.CSharp.Wrapper/<新run-id>
Set-Location G:/proCache/OCCT.CSharp.Wrapper/<新run-id>/workspace
pwsh -NoProfile -File ./build.ps1 -Profile Production -Action Pack -Modules All -Python <Python路径> -ToolDescriptor <本机描述文件.json> -ToolchainLock versions/production/win-x64.lock.json -RunId <新run-id>
```

Production 入口核对冻结输入，构建 OCCT、运行 Clang/SWIG、编译两侧并打包；运行时与包消费使用独立入口，不因 Pack 成功自动通过。产物位于 G 盘副本的 `artifacts/production/<rid>/<run-id>/`，日志位于其 `reports/runs/<run-id>/`。可打开 [解决方案](OCCT.CSharp.Wrapper.sln)；不要手改 generated。

原来五个项目的最小链路保留为 OCCT.CSharp.Wrapper.Bootstrap.sln，使用 -Profile Bootstrap 重现；InteropProbe 仅用于测试，不是产品模块。主解决方案和生产配置对应本次完整模块候选。

## 已验证范围

当前版本为 **8.0.1-preview.1**，前三段跟随冻结 OCCT，后续预览递增 preview 编号。完整索引为 5,045 个头文件、4,914 个候选类、126,749 个公开成员槽位；生成 4,209 个类、78,417 个准入成员，所有准入成员均有 native 导出及 managed IL 归因。运行归因成员为 135，不能以编译计数冒充运行覆盖。127 项生成器规则为 125 通过、2 Unix 专属跳过。

本地候选与逐项证据见 [进度](docs/progress.md)及 [候选索引](reports/local-candidate.json)。当前是 development candidate，尚未公共发布。

以下为历史 Bootstrap 0.1.0-preview.1 的结果：

26 项独立行为场景在工程测试、本地 nupkg 消费者及 self-contained 发布输出中分别通过，涵盖坐标/运算、跨程序集传值、异常、重复和释放后使用、10,000 次创建释放。当前覆盖为 2 类、20 个精选成员签名，包含构造函数，不是整个 OCCT 的覆盖百分比。

NuGet 使用标准 RID 资产和精确模块依赖；通过 PE 扫描和包哈希核对唯一原生文件归属。Windows **VC++ x64 Runtime 是应用运行前置条件**，self-contained .NET 发布不会自动提供它。

用户要求不使用 Windows Sandbox，最新决定继续全部开发并使用本机验证，干净系统验收延期，已覆盖此前不进入 P2 的范围限制。严格 Gate 保留未通过，公共发布未授权。[离线验收包](docs/acceptance-kit.md)属于历史 Bootstrap 候选；旧顶层报告已归档，当前顶层摘要指向 p14。

规范包含版本下载、模块归属、SWIG 生成、Handle/Shape 生命周期、异常、NuGet/RID、原生加载、跨平台约束和阶段验收。P0–P7 开发任务已记录实现及独立验收状态，严格 P1 干净系统 Gate 仍延期。

Markdown 为维护源；修改后同步 Word 和启动指令。上游查询信息见 [版本证据](.doc/references/upstream-baseline.json)。

Word 同步脚本为 `.doc/tools/sync_word.py`，需 Python 与 `python-docx`。同步后须重新打开并检查分页、表格和代码块。

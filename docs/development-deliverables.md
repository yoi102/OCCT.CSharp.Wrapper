# 开发交付索引

2026-10-24：30 项开发任务源码已实现；完整 p14 的适用本机验收已完成。技术边界保持 net10.0 / win-x64 / SWIG，开发与外部 Gate 分开。实际证据见 [进度](progress.md)和 [本轮摘要](../reports/runs/20261024-package-validation-01/run.json)。

| 范围 | 主要入口 | 实现及验证边界 |
|---|---|---|
| 批量生成与覆盖 | generator/occtwrap、generator/interfaces | 完整 5,045 头文件、唯一类型/模块归属、准入/排除、traits、SWIG 和逐层归因；p14 全链通过 |
| 生命周期/异常/编码 | native/common、generator/interfaces/common、tests/Production.Consumer/LifetimeCases.cs | 共享 Handle、值副本、父 Data 保留、异常恢复/线程隔离、UTF-8、10,000 次循环；实际包场景通过 |
| 原生所有权 | tests/NativeOwnership | 8×10,000 登记表归零；AddressSanitizer 范围检查通过，非整个 OCCT 泄漏证明 |
| 容器与几何 | containers.py、ContainerCases.cs、GeometryCases.cs | 十一族批准容器、精确键/hasher、曲线/曲面/导数和释放；实际包场景通过 |
| 建模与 STEP | ModelingCases.cs、samples/ModelingStep | Box/布尔/变换/圆角倒角/修复/有效性/体积/边界/Unicode 和重复 IO；实际包场景通过 |
| OCAF/XDE | OcafCases.cs、XdeCases.cs、samples/Common | 事务、保存重开、装配共享实例、名称/颜色/位置往返；实际包场景通过 |
| Mesh/Poly | MeshCases.cs、samples/Common/MeshSnapshot.cs | 独立网格副本、索引/位置/方向/有向体积和合作取消；实际包场景通过 |
| 模块化交付 | packaging.py、binary.py、managed/Module.props | 11 包、精确版本、标准 RID 布局、Toolkit/资源唯一归属、真实依赖闭包；p14 通过 |
| 加载与来源 | OcctRuntime.cs、DeploymentManifest.cs、consumer_assets.py、LoadedNativeModules.cs | 实际 restore/锁/缓存/发布/deps/加载路径与哈希，FDD/SCD 和 7 负例通过 |
| 示例与查看器 | samples/*、tools/Test-ProductionSamples.py | 4 个包发布与来源核验、3 console 和 STEP→OBJ 运行通过；WPF 自动 UI passed_automated_local_ui，人工验收独立 |
| 工具/重现/候选 | provenance.py、delivery.py、tools/ManagedContract | 实际工具/源码锁、全成员导出/IL、第二目录逐字节生成比较、不可变本地候选通过 |
| CI 与许可 | production-candidate.yml、docs/release-policy.md、packages/licenses | 手动 CI 和发布工程源码完成；CI/签名/公共发布未运行，公共许可证待所有者发布前决定 |
| 其他 RID | build.sh、versions/platforms.json、NativeLong.i、unix_consumers.py | 跨平台入口、标量宽度、ELF/Mach-O 扫描及 Unix 消费代码完成；其他 RID 未运行、不宣称支持 |
| 跨 RID 契约与合包 | managed_contracts.py、multi_rid.py、Compare-ManagedContracts.py、Merge-RidCandidates.py | 真实程序集元数据工具及合成合包/清单规则通过；真实跨 RID 比较/合包待目标平台产物 |

## 本机验证入口

以下为可复现命令；本轮实际参数、退出码和哈希见 progress 引用的报告。Clang 与完整工具组已实际冻结，生产构建在可配置的独立工作副本执行（默认仓库根目录下的 `.work/`，见 `generator/config/workspace.json`）。所有后续失败都保留，不能通过跳过场景或放宽容差让状态变绿。

```powershell
# 自动绑定与生产包：会构建 OCCT、运行 Clang/SWIG、双侧编译并打包。
pwsh -NoProfile -File ./build.ps1 -Profile Production -Modules All -Action Pack -Python <Python路径> -ToolDescriptor <本机描述文件.json> -ToolchainLock versions/production/win-x64.lock.json -RunId <生产run-id>

# 使用同一候选的本地 feed。RunDir 必须给新的矩阵输出位置。
pwsh -NoProfile -File ./tools/Test-ProductionConsumers.ps1 -RunDir reports/runs/<新run-id> -BuildRun reports/runs/<生产run-id> -Python <Python绝对路径> -Feed artifacts/production/win-x64/<生产run-id>/feed -WrongArchitectureBinary <独立构建的x86或ARM64-DLL>

# 仅生成器规则的源码场景。
<Python路径> -m unittest discover -s tests/Generator.Tests -p "test_*.py"

# 独立原生生命周期程序；运行环境仍须具备该候选 OCCT 依赖。
cmake -S tests/NativeOwnership -B artifacts/ownership/<新run-id> -DCMAKE_PREFIX_PATH=<同候选OCCT安装目录>
cmake --build artifacts/ownership/<新run-id> --config Release
ctest --test-dir artifacts/ownership/<新run-id> -C Release --output-on-failure
```

Unix 目标机的消费命令见 [平台矩阵](platforms.md)。test_unix_consumers.py 包含环境隔离、实际架构负例准备和进程失败/超时记录的场景源码；其中进程组场景只适用于 Unix。tests/LoadedModuleCollection 提供不依赖 OCCT 的 OS collector 场景入口。生成器规则、Windows collector 和 p14 生产矩阵已通过；Unix 入口仍需独立实际运行。

运行源码用例不能自动证明所有方法，运行本机矩阵不能自动证明干净系统、签名、CI、发布、其他 RID 或 UI。Windows Sandbox 继续禁止。

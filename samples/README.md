# 生产包消费示例

五个示例已在 `8.0.1-preview.25`（`s106-01`）通过本地 nupkg 的发布构建及资产来源检查；四个控制台示例及 STEP→OBJ 实际运行通过。WPF 自动 UI 状态为 `passed_automated_local_ui`（`ui106-01` 九项通过），人工验收独立。历史有限范围 p14 证据及最新运行证据均见 `docs/progress.md`；新运行默认输出到可配置的本地工作缓存目录（默认仓库根目录下的 `.work/`，可通过 `OCCTWRAP_CACHE_ROOT`、`artifacts/local-workspace.json` 或 `generator/config/workspace.json` 配置）。

示例解决方案是 OCCT.CSharp.Wrapper.Samples.slnx。它与产品模块解决方案分开：先从同一冻结工具组生成/构建/打包生产模块，然后让示例消费精确版本 8.0.1-preview.25 的本地 nupkg。示例不引用产品工程、不复制私有 native DLL，也不自行写 P/Invoke。

| 示例 | 目标 | 内容 |
|---|---|---|
| ModelingStep | net10.0 / win-x64 | 创建 10×20×30 盒体，读取体积，检查 STEP Transfer/Write 状态 |
| XdeAssembly | net10.0 / win-x64 | 一个零件的两个实例、名称、颜色和位置，导出 STEPCAF |
| MeshExport | net10.0，默认 win-x64 | 盒体或 STEP 输入，按面复制网格并输出 OBJ |
| EssentialsSuite | net10.0 / win-x64 | 只引用元包 OCCT.Wrapper.Essentials：加载全部 23 个模块，XDE 装配经 STEP 往返，网格，OpenGL 查看器上下文；确认未部署 Draw 与 IVtk |
| Viewer.Wpf | net10.0-windows / win-x64 | WPF Viewport3D 网格宿主，STEP/盒体、后台加载、旋转/缩放/适合窗口 |

Common 内是消费端的工作流源码。OcafDocuments/AssemblyModel 管理应用文档操作与示例装配；MeshSnapshot/MeshExtraction 使用生成的 BRepMesh/Poly/TopoDS API，应用 TopLoc 位置并处理面方向。它们不是 Wrapper 公共产品 API，也不把这些组合操作塞进生成的 OCCT 类。

## 使用方式

批量本机验证入口为 `tools/Test-ProductionSamples.py --build-run <成功Pack报告目录> --descriptor <实际工具描述> --output <新的工作缓存目录>`。它保留实际示例工程的 PackageReference，记录还原/发布命令和逐文件来源，运行四个控制台示例及 MeshExport 的 STEP 导入。WPF 在这里只编译；自动界面检查用 `tools/Test-ViewerUi.ps1 -Viewer <发布的 Viewer.Wpf.exe> -StepFile <ModelingStep 写出的 STEP> -Output <新目录>`，旋转与缩放只在鼠标键盘空闲时发送真实鼠标输入。人工界面验收保持独立。

先按 docs/generator.md 构建候选包，设置只从该 feed 解析 OCCT.Wrapper.* 的 NuGet package source mapping。生产消费矩阵会自动生成这种配置；手动运行示例也应使用相同候选与独立输出目录。

```powershell
# 示例路径。<候选NuGet.Config> 中固定本地候选 feed；SDK/runtime pack 可来自官方 NuGet。
dotnet restore OCCT.CSharp.Wrapper.Samples.slnx --configfile <候选NuGet.Config>
dotnet build OCCT.CSharp.Wrapper.Samples.slnx -c Release --no-restore
dotnet run --project samples/ModelingStep -c Release --no-build -- "输出目录/盒体.step"
dotnet run --project samples/XdeAssembly -c Release --no-build -- "输出目录/装配.step"
dotnet run --project samples/MeshExport -c Release --no-build -- "输出目录/网格.obj" "输入目录/模型.step"
dotnet run --project samples/Viewer.Wpf -c Release --no-build
```

所有示例先显式初始化 OcctRuntime，使用部署清单的资源与 ABI 检查。VC++ Runtime 仍是单独前置条件；.NET self-contained 不包含它。错误直接保留状态/异常，不将导出文件存在当成成功证据。

## 查看器生命周期与范围

一次加载在一个后台线程内完成，所有 OCCT 代理也在该线程释放。UI 只接收冻结的托管模型与复制后的网格，不持有原生 borrowed 指针。取消会在 native 操作之间、面之间生效，不能中断已经执行中的 OCCT 算法；关闭窗口只提出取消请求，不从 UI 线程销毁正在使用的代理。

拖动左键旋转，滚轮缩放；加载新模型成功后替换旧显示，失败保留旧显示并提示。显示时平移网格到包围盒中心以减小渲染坐标量级，不更改原生模型坐标或导出结果。示例只显示面网格，不承诺装配树编辑、拾取拓扑或原生 AIS 功能。

当前 Viewer 只提供 WPF 宿主源码。Common/MeshExport 的托管部分保持平台独立，但 Linux/macOS/ARM64 仍须独立的 native 包、构建和设备/UI 验收，不能据此宣称已经支持。

## 验证边界

tests/Production.Consumer 新增变换、单边圆角/倒角、ShapeFix、重复 STEP、OCAF 二进制持久化、XDE 语义往返、Poly 复制、Mesh 索引/方向/位置/有向体积与取消场景。WPF 的人工验收清单仍包括打开 Unicode STEP、响应性、取消、窗口关闭、加载失败后恢复和旋转缩放。业务场景已在 p14 的 FDD/SCD 各 41 项中通过；自动 UI 以本轮独立报告所列动作为准，人工验收和其他设备/平台仍未运行。

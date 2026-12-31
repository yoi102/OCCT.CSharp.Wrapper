# OCCT CSharp Wrapper 实施规格书

版本 2.4 · 2026-12-29 · 面向开发人员与开发 AI

本项目使用 SWIG 将 Open CASCADE Technology 的全部模块和公开 C++ API 封装为 C#，按功能模块交付 NuGet 包。2026-10-24 用户明确要求全部覆盖，覆盖此前有限 API 范围的完成条件；2026-12-28–29 按用户要求（D196）将目标框架由单一 `net10.0` 扩展为双基线多目标 **`net6.0;netstandard2.0`**（覆盖 `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1` 类库及 64 位 `.NET Framework 4.6.2–4.8.1`）；2026-12-29–30 按用户要求（D197）进一步将全部原生库统一收纳部署至 **`occt/native/`** 子目录（应用 `exe` 根目录零原生库泄漏），当前版本为 `8.0.1-preview.28`。首期 RID 为 Windows x64（`win-x64`）；构建和包结构允许增加 Linux、macOS 和其他 CPU 架构，但每个平台必须独立构建、测试后才能声明支持。

采用在线核实并已冻结的 OCCT 正式版 8.0.1 与 SWIG 4.5.1。本文定义技术要求和验收标准；当前实现、运行证据和未完成验收以 docs/progress.md 及 reports 为准。精选接口通过不代表全量兼容，也不代表整个阶段已验收。用户明确要求不使用 Windows Sandbox，该限制不自动豁免干净系统验证。

## 1 执行规则与范围

1. 按 P0 至 P7 顺序实施。先完成 Foundation 最小生成、编译、打包和消费闭环，再扩大 API 范围，禁止一次生成全部 OCCT。
2. C# 库采用双基线多目标框架 **`net6.0;netstandard2.0`**（D196）：`lib/net6.0/` 服务 `.NET 6–11+`（零外部 NuGet 依赖，裸 P/Invoke 库名兼容 Windows/Linux/macOS CoreCLR）；`lib/netstandard2.0/` 服务 `.NET Standard 2.0 / 2.1` 类库及 64 位 `.NET Framework 4.6.2–4.8.1`（仅 `OCCT.Wrapper.Modeling` 在 `netstandard2.0` 依赖 `System.Memory 4.5.5`，通过 `#if NETSTANDARD2_0` `.dll` 库名与 `build/`+`buildTransitive/` `.targets` 自动部署 `win-x64` 原生文件并拦截 `PlatformTarget=x86`）。继续使用冻结的 `.NET SDK 10.0.402` 与 SDK 风格 `PackageReference` 构建，不引入旧式 `packages.config` 或 .NET Framework Developer Pack 依赖。
3. 使用 SWIG C# 后端生成代理、P/Invoke 和 C++ bridge；bridge 使用普通 C++，不使用 C++/CLI 或 `/clr`。
4. 不修改 OCCT 原始源码，适配放入 `.i`、typemap、规则或最小 C++ adapter。无法避免的上游补丁须独立保存、说明影响并记录决策。
5. 不手工修改自动生成目录。干净环境须能从固定输入重建。示例命令属于实施模板，只有真实日志才能证明执行成功。
6. 每个 C++ 类型只有一个生成拥有者；每个 RID 下每个原生文件只有一个 NuGet 包拥有者；程序集与包依赖必须无环。
7. 优先关闭所有权、异常、跨程序集访问和原生加载风险。环境缺失时报告阻塞与未运行 Gate，不得虚构工具版本或测试结果。
8. 本文中的目录、脚本、配置和接口描述目标要求。实际实施状态写入 `docs/progress.md`，不能根据设计清单推断全部已实现。

### 1.1 功能目标

- 基础数学、值类型、字符串及选定容器实例。
- 曲线曲面、TopoDS、TopExp、BRep、实体与布尔运算。
- STEP 写出和读回，之后扩展 OCAF、XDE、Mesh 和可视化。
- 继承、重载、枚举、异常转译和正确的所有权管理。
- 模块化 NuGet、可复现生成、示例和真实包消费测试。

### 1.2 全量覆盖目标与实现边界

全部模块和公开 API 覆盖是当前完成目标。模板实例、复杂回调、裸指针、借用返回、嵌套类型和运算符必须建立可验证的 C# 映射及所有权规则；尚未支持的类别只能记录为待办，不能因生成器默认排除而算作完成。不能为了扩大计数开放任意 IntPtr 构造、吞异常或制造悬空引用。删除的、私有的或没有可调用原生定义的声明按真实 C++ 语义单独记账，不能伪造实现，也不能隐藏其与公开声明分母的关系。

完整清单同时读取 adm/MODULES 与 src 下 PACKAGES.cmake。当前冻结源码有 75 个目标，含 Draw、DRAWEXE 和未列入 adm 的 TKHelix；OpenGL 与 OpenGL ES 共享源码，必须保持类型唯一性并真实处理后端选择。DRAWEXE 是可执行入口，不伪装成 DLL。模块选入配置、SWIG 生成、两侧编译、打包与运行测试是不同状态。具体全量任务见实施计划 FULL-01 至 FULL-05。

NativeAOT、裁剪、single-file、移动端、浏览器、多个 OCCT 版本同进程共存及其他 RID 仍需各自验证，不能由本机 API 覆盖推断。CI、干净系统、签名和公共发布保持独立权限与验收边界。

## 2 上游版本与下载冻结

### 2.1 已核实的基线

| 项目 | 基线 | 状态与要求 |
|---|---|---|
| OCCT | 8.0.1，标签 `V8.0.1` | 2026-10-22 在线核实为最新正式版；发布于 2026-07-30 |
| OCCT commit | `b8f597c677811d1f9f4d8a97f5ae2825c0353a42` | 官方 tag ref 指向的 commit；构建使用固定提交 |
| SWIG | 4.5.1，标签 `v4.5.1` | 官方下载页当前稳定版，作为待验证生成器基线 |
| SWIG commit | `88649f559942c29a228fa783dd01581e217bcb20` | 已将 annotated tag 解析至 commit |
| .NET | 双基线 `net6.0;netstandard2.0` | 继续使用冻结的 `.NET SDK 10.0.402` 编译，覆盖 `.NET 6–11`、`.NET Standard 2.0/2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`（D196） |
| C++ | C++17 | OCCT 8.0.1 源码默认标准，bridge 保持一致 |
| Windows 工具链 | MSVC v143 x64，Release，动态 CRT | 首轮候选，P0 实测后固定完整版本 |
| CMake 和构建工具 | 支持所选工具链的固定稳定版 | 在 P0 检测固定；上游最低版本不等于推荐版本 |

首次构建前可重新查询最新正式版；若有更新，先评估差异、统一修改锁文件，再运行所有适用 Gate。同一轮生成、编译、测试、打包必须使用同一冻结版本组，不得在构建中解析浮动 `latest`、分支 HEAD 或通配版本。

`.doc/references/upstream-baseline.json` 保存本次版本查询证据，是文档基线，不是已经验证的构建锁文件。归档 SHA-256、工具实际版本、编译选项及第三方库信息由 P0 产生，未知值不得伪造。

### 2.2 获取源码

优先从官方 OCCT 固定源码构建，以便控制 ABI、CRT、第三方依赖和 RID。不能混用不同来源或版本的头文件、import library 和动态库。

```powershell
# 实施模板；external 目录存在后执行
git clone --branch V8.0.1 --depth 1 https://github.com/Open-Cascade-SAS/OCCT.git external/occt
git -C external/occt rev-parse HEAD
# 输出必须等于本规格固定 commit，否则停止。
```

归档方式可使用 `https://github.com/Open-Cascade-SAS/OCCT/archive/b8f597c677811d1f9f4d8a97f5ae2825c0353a42.tar.gz`。首次取件记录来源、最终 URL、日期和 `Get-FileHash -Algorithm SHA256` 结果，经确认纳入锁文件；之后下载必须匹配该哈希。未完成校验的归档不能进入发布构建。

SWIG Windows 包从官方下载页获取 `swigwin-4.5.1.zip`，Unix 可从固定源码构建。记录归档哈希、`swig -version`、`swig -swiglib`，确保程序和 SWIG library 来自同一发行版；不能只检查 PATH 中存在 swig。

## 3 架构与目录

调用链为：业务 C# → SWIG C# 代理 → 生成的 P/Invoke → 每模块 C++ bridge → OCCT 动态库。生成器读取固定头文件及构建元数据，输出显式模块、类型拥有者、模板实例和排除规则，再调用 SWIG。

```text
OCCT.CSharp.Wrapper/
  README.md
  .doc/                              规范、Word、启动指令、上游证据
  global.json                        固定实际 .NET 10 SDK
  Directory.Build.props              统一多目标与版本默认属性
  OCCT.CSharp.Wrapper.sln
  CMakeLists.txt / CMakePresets.json  原生构建入口
  build.ps1                          Windows 统一编排
  build.sh                           跨平台阶段再实现
  versions/                          工具、源码、归档哈希锁文件
  docs/                              架构、所有权、打包、决策、进度、兼容矩阵
  external/                          本地源码依赖，不提交大二进制
  generator/config/                  模块、类型、Toolkit、模板、排除规则
  generator/interfaces/common/       typemap、异常、Handle、字符串
  generator/interfaces/              每模块 .i
  native/common/                     原生辅助与错误处理
  native/adapters/                   少量 C++ 适配
  native/modules/                    每模块 bridge CMake target
  managed/OCCT.Wrapper.<Module>/      SDK-style 双目标（net6.0;netstandard2.0）类库
  generated/cpp/<Module>/            自动生成 C++
  generated/csharp/<Module>/         自动生成 C#
  packages/                          打包清单、可选校验 targets
  samples/                           FoundationSmoke、ModelingToStep
  tests/                             生成器、原生、托管与包消费测试
  reports/                           环境、依赖、覆盖、包与测试报告
  artifacts/<RID>/<Configuration>/   隔离的 install、输出和 nupkg
```

这是目标结构，P0 不必创建所有空模块。生成器可先由 Python 驱动规则与 SWIG，稳定后再决定是否建立 C# 工具项目，避免推迟最小绑定验证。

程序集统一命名为 `OCCT.Wrapper.<Module>`；NuGet 包把若干模块合并发布，包名取其中一个成员模块的名字（见 3.1）。命名空间为 `OCCT`。bridge 逻辑名为 `OCCT.Wrapper.<Module>.Native`：`net6.0` 目标的 P/Invoke 保持无扩展名裸名（兼容 Windows/Linux/macOS CoreCLR）；`netstandard2.0` 目标因 Win32 `LoadLibraryExW` 在 `.NET Framework` 下不会为含点号的文件名自动补 `.dll`，通过 `#if NETSTANDARD2_0` 常量使用 `OCCT.Wrapper.<Module>.Native.dll`（D196）。Windows 输出 `.dll`，Linux 输出 `lib*.so`，macOS 输出 `lib*.dylib`，实际文件名必须由构建和加载测试确认。

### 3.1 模块和原生库归属

采用每模块一个 C# 程序集、一个 SWIG bridge 及其独有 OCCT Toolkit 文件。不建立收纳全部 native 文件的 `OCCT.Wrapper.Native` 大包。共享第三方依赖可建独立小包，仍须遵守唯一拥有者规则。

| 模块 | 目标包族 | Toolkit 候选与说明 |
|---|---|---|
| Foundation | Standard、gp、基础字符串和容器 | TKernel、TKMath |
| Geometry | Geom、Geom2d、基础几何算法 | TKG2d、TKG3d、TKGeomBase |
| Topology | TopoDS、TopExp、BRep | TKBRep |
| Modeling | 实体、布尔、倒角、修复 | TKGeomAlgo、TKTopAlgo、TKPrim、TKBO、TKBool 等 |
| OCAF | TDF、TDocStd、TDataStd | TKCDF、TKLCAF、TKCAF 及选定持久化库 |
| DataExchange | 数据交换共同服务 | TKDE、TKXSBase 等 |
| STEP | STEPControl、底层 STEP 类型 | TKDESTEP，同时提供 XDE 所需的该 Toolkit |
| XDE | XCAFDoc、STEPCAFControl 等 | TKXCAF 及选定持久化库；依赖 OCAF 与 STEP |
| Mesh | BRepMesh、Poly 相关接口 | TKMesh 等，Poly 类型与库归属按源码确认 |
| Visualization | AIS、V3d、Graphic3d | TKService、TKV3d、选定后端；后续独立验收 |
| All | 依赖全部已发布模块的元包 | 不包含重复 DLL |

本次已读取 OCCT 8.0.1 的 `adm/MODULES`，确认含 TKDE、TKDESTEP、TKXCAF 等。上表是产品设计候选，不等于已经验证的 Toolkit 拥有者清单。最终映射须联合检查 Toolkit PACKAGES、EXTERNLIB、CMake target、安装文件和二进制依赖。

模块是生成、类型归属、程序集和 bridge 的单位；NuGet 包是分发单位，一个包可包含多个模块。各包携带成员模块各自的程序集、bridge、独有 Toolkit 和部署清单，包间依赖由成员模块的依赖推导，同样必须无环。分组写在生成配置的模块条目上（`nuget_package`），当前桌面配置为 7 个产品包加 2 个只含依赖的元包：

| NuGet 包 | 包含的模块 |
|---|---|
| OCCT.Wrapper.Modeling | Foundation、Geometry、Topology、Modeling、Mesh |
| OCCT.Wrapper.Visualization | Visualization、MeshVS |
| OCCT.Wrapper.Rendering | Rendering、D3DHost |
| OCCT.Wrapper.OCAF | OCAF、TObj |
| OCCT.Wrapper.DataExchange | DataExchange、STEP、XDE、IGES、STL、VRML、OBJ、PLY、GLTF、MeshExchange、Cascade、Express |
| OCCT.Wrapper.IVtk | IVtk |
| OCCT.Wrapper.Draw | Draw |
| OCCT.Wrapper.Essentials（元包） | 依赖 Modeling、Visualization、Rendering、OCAF、DataExchange |
| OCCT.Wrapper.All（元包） | 依赖 Essentials、IVtk、Draw |

渲染后端单独成包，因为桌面 OpenGL 与 GLES 是二选一；VTK 集成和 Draw 测试台体积大且多数应用不需要，也各自成包。分组只改变文件装在哪个 nupkg 里，不改变原生文件的唯一拥有者，也不等于把全部 native 装进一个大包。

STEP 与 XDE 共享 TKDESTEP 时禁止重复打包；TKXCAF 的实际依赖可能迫使调整边界。分别建立类型图、bridge 链接图、Toolkit 二进制图和 NuGet 依赖图。发现强连通分量时合并模块或重分配类型，不用循环 ProjectReference/PackageReference 维持表面拆分。

### 3.2 跨程序集 Gate

`%import` 防止重复生成类型，但不会自动解决 C# 代理 internal 构造函数、`getCPtr`、继承转换和 P/Invoke 辅助类访问问题。P1 必须建立最小第二模块，使用 Foundation 类型作为参数和返回值，实际编译、运行跨程序集调用。

优先验证按依赖方向生成最小 `InternalsVisibleTo` 或受控 typemap，签名程序集须匹配公钥。禁止公开任意 IntPtr 构造函数或指针访问器作为通用修补。若无法安全拆分，记录合并方案并保持 Gate 未通过，不能宣称已经完成模块化。

## 4 SWIG 生成器

### 4.1 输入与流程

- `modules.json`：产品模块、头文件、准入范围、依赖、生成顺序。
- `type-owners.json`：C++ 完整类型身份、唯一模块、C# 名称与继承关系。
- `toolkit-owners.json`：每个 RID 的动态库和资源文件唯一包拥有者。
- `templates.json`：允许实例化的容器和 Handle 类型组合。
- `excluded-apis.json`：完整签名、排除原因、替代方案、阶段与跟踪项。

先用精选最小接口，再建立自动索引。任意 C++ 声明不得仅用正则解析；可用 Clang AST 辅助索引，编译参数和宏须与 OCCT 构建一致。索引工具不替代 SWIG，也不转为另一套手写 P/Invoke 生成器。

步骤：输入校验 → 声明索引 → 唯一拥有者 → 依赖图与 SCC → `.i` 与模板实例 → SWIG → native 编译 → C# 编译 → 包消费。固定排序、路径、编码和版本，在两个干净目录重建并比较生成物。

### 4.2 调用模板

以下只说明形式，并非已验证能直接处理 OCCT 8.0.1 全部头文件的接口。须补齐前置声明、宏和 typemap。真实 include 目录来自 install 配置，不能假定源码头文件平铺。

```swig
%module OCCTFoundation
%{
#include <gp_Pnt.hxx>
#include <gp_Vec.hxx>
%}
// 此前引入版本匹配的声明和通用 typemap。
%include <gp_Pnt.hxx>
%include <gp_Vec.hxx>
```

```powershell
# 先创建两个 generated 输出目录，include 路径以实际安装为准
swig -c++ -csharp `
  -Iexternal/occt-install/include/opencascade `
  -Igenerator/interfaces `
  -namespace OCCT `
  -dllimport OCCT.Wrapper.Foundation.Native `
  -outdir generated/csharp/Foundation `
  -o generated/cpp/Foundation/Foundation_wrap.cxx `
  generator/interfaces/Foundation.i
```

SWIG 自带规则不能被假定为正确支持所有 OCCT 宏、嵌套类、运算符和 Handle。局部适配保留原始 C++ 签名和诊断，用于审计。主绑定保留 OCCT 类名及方法名；便利 API 可后续另建一层。

### 4.3 覆盖率

按模块统计候选类/方法、排除及原因、生成成功、native 编译成功、managed 编译成功、运行时测试覆盖。百分比必须带分母和筛选定义。`SWIGTYPE_p_*` 等不透明占位不计作可用类型；生成文件数不代表可用覆盖率，一个方法通过不代表整个类已验证。P5 再基于真实扫描设置目标，不提前承诺无依据的 90% 或 100%。

## 5 所有权与生命周期

### 5.1 类型规则

| 类别 | C# 代理拥有的对象 | 释放和返回规则 |
|---|---|---|
| gp 等值类型 | 独立 C++ 值包装 | Dispose 删除自己的包装，不假定为 C# struct |
| TopoDS 值包装 | 独立 Shape，内部 TShape 共享 | 内部引用优先复制 Shape 包装，不直接 delete TShape |
| 引用计数对象 | 独立 OCCT Handle 包装或受控 adapter | 析构 Handle 降低计数，不直接 delete 底层 transient |
| borrowed 指针或引用 | 默认无独立释放权 | 优先复制或共享 Handle，处理父对象显式 Dispose |
| 明确转移的新对象 | 经审核的 owning 包装 | 适用时 `%newobject`，确保单一释放者 |
| 不明所有权或 void 指针 | 默认不暴露 | 记录排除原因，审核后开放 |

Handle 规则基于 8.0.1 实际声明实现，不将其视为 `std::shared_ptr`，不直接套用 `%shared_ptr`。验证空 Handle、复制、继承、动态转换和引用计数。裸对象 API 和 Handle API 并存时须统一所有权，防止双重释放。

### 5.2 Dispose 和并发

所有 owning 代理提供幂等 Dispose。释放后的实例调用、作为参数传入、继承转换等应抛出 `ObjectDisposedException`。SWIG 默认生成代码不能被假定满足这些要求，应由 typemap/生成规则实现。终结器只负责最后的原生回收，不依赖终结顺序完成业务操作。

保留父代理或 `GC.KeepAlive` 只能延长 GC 生命周期，不能阻止手动 Dispose。borrowed 返回默认采用复制或共享 Handle，不用托管引用掩盖悬空指针。SafeHandle 仅在与特定包装模型兼容并验证后使用，不强行替换全部 SWIG 代理。

首期同一代理的调用与 Dispose 不保证并发安全，调用方须串行化。不同对象并行也须遵循具体 OCCT 算法约束。回调、调用期间释放和跨线程共享须另行设计与测试。

### 5.3 异常边界

全部 native 导出入口覆盖 `Standard_Failure`、`std::exception` 和未知 C++ 异常，包括构造、访问器、辅助函数和 adapter。异常不得穿过 P/Invoke。使用 SWIG pending exception 或受控错误协议，生成的托管调用必须检查并抛出；仅 catch 后返回空指针不合格。

错误状态按线程隔离，调用后清理；验证失败后下一次正常调用和多线程错误不串扰。区分参数、状态、文件、转换和一般 OCCT 错误并保留消息。访问冲突等内存破坏不是可恢复业务异常，不能承诺 `catch (...)` 后继续安全执行。

### 5.4 字符串 容器和回调

- 分别规定 `char*`、AsciiString、ExtendedString、文件路径的编码、长度、空值与释放；AsciiString 不是任意 Unicode 容器。
- UTF-8 typemap 须明确分配释放，不依赖 Windows ANSI 代码页。真实测试中文、日文、空格文件名。
- 验证输出引用、数组、枚举、布尔、`size_t` 的宽度及符号。处理 Windows LLP64 与 Unix LP64，不将 C++ `long` 无条件映射为 C# `long`。
- 容器仅开放批准模板实例，规定越界行为、复制成本和元素生命期，不无限展开。
- 后续 directors/delegate 验证注册注销、GC 保活、线程和异常。CancellationToken 不能自动终止阻塞 native；合作取消映射 OCCT 进度机制，强制取消另用 Worker 进程。

### 5.5 必测场景

1. 创建和读写、重复 Dispose、释放后调用、将释放后的代理传作参数。
2. Shape 复制、继承转换、共享 TShape，任一代理释放后剩余对象仍可用。
3. Handle 空值、复制、转换失败、父对象先释放、混合 GC 与显式释放。
4. 可控原生异常后正常调用，多线程错误隔离。
5. Release 下至少 10,000 次构造释放与 GC 循环，记录原生泄漏和托管统计；工作集稳定不能单独证明无泄漏，未回落也不能单独证明泄漏。
6. 连续 STEP IO 与失败输入，记录资源、对象数和稳定性；在可用平台使用 sanitizer 或专用原生泄漏工具。

## 6 NuGet 与原生加载

### 6.1 资产布局

```text
OCCT.Wrapper.Modeling.<version>.nupkg
  lib/net6.0/OCCT.Wrapper.Foundation.dll
  lib/net6.0/OCCT.Wrapper.Geometry.dll              （其余成员模块同理，零外部依赖）
  lib/netstandard2.0/OCCT.Wrapper.Foundation.dll
  lib/netstandard2.0/OCCT.Wrapper.Geometry.dll      （服务 netstandard2.0/2.1 与 .NET Framework 4.6.2–4.8.1，仅 Modeling 依赖 System.Memory 4.5.5）
  native/win-x64/OCCT.Wrapper.Foundation.Native.dll
  native/win-x64/OCCT.Wrapper.Geometry.Native.dll
  native/win-x64/TKernel.dll
  native/win-x64/TKMath.dll                         （经 .targets 统一部署至消费输出目录的 occt/native/，exe 根目录零原生库，D197）
  contentFiles/any/any/occt/manifests/Foundation.json  （每个成员模块一份，全框架共享）
  icon.png / licenses/ 与 third-party notices
  build/OCCT.Wrapper.Modeling.targets
  buildTransitive/OCCT.Wrapper.Modeling.targets
```

文件由实际构建扫描决定，上例为当前多框架 + 统一 `occt/native/` 子目录布局（D196、D197）。新 RID 增加对应 `native/<rid>/` 文件。初期采用按 RID 独立单 RID 包的方式；体积或跨 RID 契约条件满足后再评估合包或拆 runtime 包。

使用 SDK-style `PackageReference` 与包内 `native/<rid>/` + `build/`/`buildTransitive/` `.targets` 统一部署方案（禁止 `runtimes/` 展平到 exe 根目录，不引入 `packages.config` 旧式布局）。包内 `.targets` 在全部非 `.NETStandard` 宿主上自动将 `native/<rid>/**/*` 与 `occt/**/*` 部署至消费输出目录的 `occt/native/` 与 `occt/`，由 `CheckOCCTSingleRid` 在编译期拦截不匹配 `RuntimeIdentifier`，并在 `.NETFramework` 下拦截 `PlatformTarget=x86`；现代 `.NET` 通过每模块 `[ModuleInitializer]`（`managed/Common/OcctNativeResolver.cs`）注册 `NativeLibrary.SetDllImportResolver(..., OcctRuntime.ResolveNativeLibrary)` 精确定位 `occt/native/`，Windows 侧由 `OcctRuntime.Initialize()` 配置 `AddDllDirectory` + `SetDllDirectoryW`（`.NET Framework` 宿主已占用时回退 `LoadLibraryExW(..., LOAD_WITH_ALTERED_SEARCH_PATH)`），Linux 侧由 `DT_RUNPATH=$ORIGIN` 直接解析。

全包组使用相同 Wrapper 版本和 OCCT ABI 指纹。Wrapper 版本的前三段必须与所封装的 OCCT 正式版一致，后缀使用 `-preview.N`，N 为从 1 开始的预览编号。当前版本为 `8.0.1-preview.28`（D197），旧候选 `8.0.1-preview.1` 至 `8.0.1-preview.27` 保持不可改写；同一版本号只对应一个 ABI 指纹，指纹变化时必须递增 N；OCCT 升级时同步前三段。NuGet 精确依赖使用 `[8.0.1-preview.28]` 这样的范围，裸版本下限不等于严格锁定。消费者可用 lock file 与 locked restore。打包检查重复路径、同名不同哈希、缺失依赖、MIT/LGPL 许可证、128×128 包图标、双目标框架元数据与 `occt/native/` 零根目录泄漏约束。

### 6.2 bridge 与传递依赖

.NET 根据 P/Invoke 逻辑名加载 bridge；bridge 所需 OCCT Toolkit 与第三方库由 OS 加载器解析。bridge 定位成功不代表其传递依赖可找到。

先验证标准 RID 布局。若需自定义加载器，使用 `NativeLibrary.SetDllImportResolver`，每个定义 P/Invoke 的程序集只注册一次，并在首次 native 调用前完成。resolver 只影响该程序集的 P/Invoke，不能自动代替 OS 解决任意传递依赖，不应扫描不可信路径或修改全局当前目录。

Windows 检查 PE 导入和实际加载模块；Linux 检查 ELF 依赖与 `$ORIGIN` RUNPATH/RPATH；macOS 检查 `@rpath`、`@loader_path` 和 install name。不依赖开发机 PATH、OCCT 安装位置或工作目录。

若失败，先定位缺失文件、资源、架构、CRT 和搜索路径，再记录 resolver、flags 或依赖预加载等最小修复。保留底层错误，不吞掉异常。

### 6.3 资源与运行时

审计 STEP、OCAF、可视化所需 resource、配置、消息、shader 等，不只打包动态库。按实际版本和功能选最小集合，规定唯一拥有者及目录结构，通过显式初始化或安装规则定位；在没有 OCCT 环境变量的消费者验证。

VC++ Runtime 不属于 .NET Runtime。必须记录安装前置条件或允许的 app-local 部署策略并测试。第三方动态库与许可同样纳入清单；self-contained .NET 发布不会自动消除这些依赖。

### 6.4 干净消费者矩阵

| 场景 | 状态要求 | 核心证据 |
|---|---|---|
| `.NET 6 / 7 / 8 / 9 / 10 / 11` Console，win-x64，本地 feed | 必须（D196） | 只引用 nupkg，FDD/SCD/连续 GC、168 用例、7 负例与资产溯源 |
| `.NET Standard 2.0` 类库（`net48` + `net10.0` 双宿主） | 必须（D196） | 仅引用 nupkg，验证 `lib/netstandard2.0/` 编译、溯源与跨宿主运行 |
| `.NET Framework 4.6.2 / 4.7.2 / 4.8 / 4.8.1`（x64） | 必须（D196） | 无 RID `buildTransitive/` 自动部署、显式 `-r win-x64`、全 25 桥接运行、7 负例与 `x86` 构建拦截 |
| 上层模块传递引用 Foundation | 首期必须 | bridge、Toolkit 与资源完整到达最终应用 |
| framework-dependent publish | 首期必须 | 从 publish 目录运行，记录已安装 .NET runtime |
| self-contained publish | 首期必须 | 独立输出可运行，不借开发机 OCCT 路径 |
| Unicode、空格路径、不同工作目录 | 首期必须 | native 加载和 STEP IO 成功 |
| 错误架构、缺失文件、混装版本 | 首期必须 | 清晰失败，不静默加载错误文件 |
| single-file、trimmed、NativeAOT | 后续 | 分别建立发布与运行 Gate |
| Linux、macOS、ARM64 | 后续 | 对应 RID 原生构建和运行证据 |

至少有一个未安装 OCCT SDK、未配置其 PATH/环境变量的验证环境。只在开发机改环境变量后运行不足以代替干净消费者证明。

## 7 构建和平台扩展

### 7.1 Windows 首期

P0 检测 OS/架构、.NET 10 SDK、MSVC v143、Windows SDK、CMake、构建工具、Python、SWIG 和 OCCT 来源。global.json 固定实际 10.x SDK，并记录 roll-forward 策略。不安装 .NET Framework Developer Pack。

OCCT 和 bridge 使用相同编译器、C++ 标准、CRT、架构、配置及 ABI 选项。Release 默认 `/MD`；Debug `/MDd` 单独输出，禁止混装。关闭首期不需要的 Draw、可视化、样例和可选第三方功能，开关以 8.0.1 源码为准。

```text
ValidateEnvironment → VerifyLockedInputs → ConfigureBuildInstallOCCT
→ GenerateManifests → GenerateSWIG → BuildNative → BuildManaged
→ TestLifetimes → PackLocalFeed → TestCleanConsumers → CollectReports
```

统一入口规划为 `./build.ps1 -Configuration Release -Rid win-x64 -Modules Foundation`。子命令检查退出码，失败则停止下游；输出按版本、RID、配置隔离，并保留命令和日志。

### 7.2 C# 项目模板

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFrameworks>net6.0;netstandard2.0</TargetFrameworks>
    <GeneratePackageOnBuild>false</GeneratePackageOnBuild>
    <Nullable>enable</Nullable>
    <AllowUnsafeBlocks Condition="'$(TargetFramework)' == 'netstandard2.0'">true</AllowUnsafeBlocks>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="../../generated/csharp/Foundation/**/*.cs"
             LinkBase="Generated" />
  </ItemGroup>
</Project>
```

共享类库不永久锁死 `PlatformTarget=x64` 或全局 RuntimeIdentifier；消费者 restore/publish 指定 win-x64，测试工程可显式 x64。只有 win-x64 资产时不能宣称支持其他架构。若 SWIG 代码未满足 nullable，在生成规则或生成文件专用设置处理，不压制全部手写代码警告。

### 7.3 平台矩阵

| 平台 | 当前状态 | 正式支持的前提 |
|---|---|---|
| Windows x64 / win-x64 | 首期目标，未验证 | MSVC、所有权、包、publish 与运行 Gate |
| Linux x64 / linux-x64 | 预留 | glibc 基线、GCC/Clang、libstdc++ ABI 与部署 |
| macOS ARM64 / osx-arm64 | 预留 | Apple Clang、deployment target、库布局和按需签名 |
| Windows ARM64 / win-arm64 | 预留 | 独立工具链、依赖及原生设备运行 |
| Linux ARM64 / linux-arm64 | 预留 | glibc、第三方依赖及设备运行 |
| macOS x64 / osx-x64 | 按需求评估 | 独立构建测试，不以 ARM64 结果替代 |

glibc 与 musl 不等价，不声称 linux-x64 包可在 Alpine 直接运行。容器构建不能证明图形宿主集成。Viewer 按 WPF、Avalonia 等宿主分别设计；核心产品库保持平台中立的双基线 `net6.0;netstandard2.0`，Windows UI 另建 `net*-windows` 平台工程。

## 8 阶段与验收门槛

| 阶段 | 工作 | Gate |
|---|---|---|
| P0 环境和冻结 | 下载校验、工具锁定、最小原生测试、构建入口 | net10.0 可加载自建 bridge，ABI/CRT/路径有证据 |
| P1 SWIG 最小闭环 | Foundation、gp_Pnt/gp_Vec、第二模块探针、NuGet | 坐标、运算、10,000 次释放和跨程序集传值；干净 nupkg 消费 |
| P2 生命周期 | Shape、Handle、继承、借用、异常、字符串 | 第 5 章适用测试通过，无已知悬空或双重释放 |
| P3 建模与 STEP | Box、布尔、reader/writer、必需资源 | 有效性、几何量、Unicode IO 往返检查 |
| P4 模块化交付 | 多包、DAG、唯一归属、RID 和 publish | 第 6 章首期消费矩阵通过，无开发机隐含依赖 |
| P5 扩大覆盖 | Geometry、Modeling、OCAF、XDE、Mesh | 每个新增模块独立关闭所有适用 Gate |
| P6 发布工程 | CI、复现性、许可、版本与兼容矩阵 | 产物可追溯，本地与 CI 状态分别记录 |
| P7 多平台及查看器 | 按需增加 RID、图形宿主 | 每个平台独立运行验证，未运行保持未验证 |

### 8.1 P1 完成定义

必须经过真实 SWIG 生成的 C#、P/Invoke 和 bridge 使用 gp_Pnt/gp_Vec。手写 native 加法探针只能证明 P0 工具链，不能代替 Wrapper MVP。

从干净目录 restore 本地 nupkg，创建 `gp_Pnt(1,2,3)`、读取坐标、运算和释放；验证重复 Dispose、释放后调用、跨模块参数与返回值。交付包内容、原生依赖闭包、拥有者与加载位置。未运行的必需项意味着 P1 未通过。

### 8.2 P3 业务正确性

Box 尺寸为 10 × 20 × 30，检查有效 solid 和预期体积 6000。STEP 写出读回须检查状态、非空、拓扑有效性以及在预定义容差内的体积和包围盒等量。布尔至少覆盖相交、分离和失败输入。

仅生成 STEP 文件或能在 viewer 显示不足以证明正确。往返后不无条件要求拓扑编号和面数相同，而验证预先定义的几何与语义要求。保留失败输入、版本、容差和日志，不通过放宽标准掩盖失败。

### 8.3 报告和状态

要求 `environment.json`、`build-manifest.json`、`dependency-graph.json`、`native-manifest.json`、`package-contents.json`、`coverage.json` 及测试报告。manifest 包含源码提交/哈希、SWIG 及 library 路径、SDK、编译器、CMake、第三方版本、RID、配置、开关、产物哈希与资源列表。

状态取未开始、进行中、通过、失败、阻塞、明确延期。实现、生成、编译、本地运行、干净消费、CI、人工 UI 和公共发布分别记录，不互相替代。实时阶段状态见 docs/progress.md 和 docs/project-state.json。

## 9 风险与决策

| 风险 | 处理和证据 |
|---|---|
| OCCT 8.x 声明不兼容 SWIG | 最小接口验证，局部 adapter 与可检索排除 |
| Handle 双重释放或 borrowed 悬空 | Handle 包装、复制规则、父对象先释放测试 |
| C# 跨模块内部成员不可访问 | P1 第二程序集探针与受控 friend/typemap |
| 类型和 Toolkit 依赖环 | SCC 报告、调整边界，禁止重复分发 |
| bridge 可定位但传递依赖缺失 | 二进制扫描、干净环境及不同工作目录运行 |
| STEP/OCAF 隐含资源依赖 | 最小资源清单、唯一拥有者及显式定位 |
| Unicode 或整数 ABI 差异 | 编码、宽度定义和各 RID 验证 |
| 原生算法挂起或崩溃 | 合作取消另设计，强制中断用进程隔离 |
| 同名 OCCT 动态库混装 | ABI 指纹、哈希和实际加载模块枚举 |
| RID 文件夹被误认为跨平台支持 | 目标平台未运行就标记预留 |

决策记录写入 `docs/decisions.md`，包括背景、选项、决定、影响和证据。以后若有旧 OCCT 宿主集成需求，另建任务；当前不以特定旧业务宿主或 Framework 约束基础设计。

## 10 许可与发布

OCCT 使用 LGPL 2.1 并附加 OCCT exception，具体以冻结源码许可文本为准。Wrapper 自身许可由项目所有者决定，不能替代 OCCT 许可。动态链接不等于无需履行再分发义务。发布前整理对应源码获取方式、许可及例外文本、修改记录和第三方 notice，检查所有依赖再分发条件。

P6 先形成可审阅的本地候选包。签名、公共 NuGet 上传、GitHub release 和对外发布是独立动作，单独记录真实状态。本次完成文档不表示工程已完成或已发布。

## 11 开发交付要求

启动实施时先读本规格与同目录启动指令，只做 P0/P1。不确定 API 先建立最小重现再改设计；未通过当前 Gate 时可以修复阻塞，不进入全量扩展。

每阶段提供修改文件、实际命令、通过/失败/未运行结果、产物和包内容、类型/原生拥有者、覆盖率分母、阻塞和下一步。生成代码、adapter、测试和报告均追溯到同一冻结版本组。

## 12 官方资料

版本与源码入口于 2026-10-22 在线核实。技术资料用于实施参考，兼容性仍以冻结工具组测试为准。

- OCCT 最新正式版 API：https://api.github.com/repos/Open-Cascade-SAS/OCCT/releases/latest
- OCCT 8.0.1：https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8.0.1
- 固定源码：https://github.com/Open-Cascade-SAS/OCCT/tree/b8f597c677811d1f9f4d8a97f5ae2825c0353a42
- 模块表：https://github.com/Open-Cascade-SAS/OCCT/blob/V8.0.1/adm/MODULES
- 构建入口：https://github.com/Open-Cascade-SAS/OCCT/blob/V8.0.1/CMakeLists.txt
- SWIG 下载：https://www.swig.org/download.html
- SWIG C#：https://www.swig.org/Doc4.5/CSharp.html
- SWIG 模块：https://www.swig.org/Doc4.5/Modules.html
- .NET 10 元数据：https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json
- NuGet 原生文件：https://learn.microsoft.com/en-us/nuget/create-packages/native-files-in-net-packages
- .NET RID：https://learn.microsoft.com/en-us/dotnet/core/rid-catalog
- 原生加载：https://learn.microsoft.com/en-us/dotnet/standard/native-interop/native-library-loading
- NuGet 版本：https://learn.microsoft.com/en-us/nuget/concepts/package-versioning

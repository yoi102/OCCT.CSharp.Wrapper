# 成熟 SDK 的绑定方式与本项目采用方案

核实日期：2026-10-29。用户要求参考 ODA 等成熟 SDK；本记录说明采用方式，不改变 OCCT 全部模块、全部公开 API 的目标或现有验收要求。

## 官方资料确认的做法

| 参考 | 官方说明 | 本项目采用方式 |
|---|---|---|
| [ODA Drawings.NET 与 Classic](https://www.opendesign.com/faq/product-descriptions) | 现代 Drawings.NET 用 SWIG 生成 C#，通过 P/Invoke 调用 C++；Classic 使用手工 managed C++，覆盖较少 | 继续 SWIG 批量生成，保留 OCCT 类型、方法、参数和状态语义；不逐类重写另一套托管对象模型 |
| [ODA 部署 FAQ](https://www.opendesign.com/faq/build-issues) | 托管包装仍需要完整 C++ 依赖；多数原生模块有对应托管 DLL，部分模块合并 | 每产品模块一个程序集与 bridge；按真实依赖图决定分组，Toolkit、资源和第三方库唯一归属。使用标准 NuGet RID 资产并核对实际加载来源 |
| [GDAL C# bindings](https://gdal.org/en/stable/api/csharp/index.html) | SWIG、P/Invoke，名称接近 C++，代理实现 IDisposable | 原生 API 层保留名称，生成确定性 Dispose；便利操作可另层提供，不能取代原生入口或缩小覆盖分母 |
| [SimpleITK 回调](https://simpleitk.readthedocs.io/en/main/link_FilterProgressReporting_docs.html) | SWIG directors 支持 C# 派生 Command，ProcessObject 与 Command 有引用跟踪 | 作为剩余回调类别的设计参考，补齐注册、注销、托管保活、异常和释放协议后再启用；不因其他 SDK 使用 directors 就全局开启 |

以上是公开文档描述，不是对 ODA 内部生成器实现的推断。具体 OCCT Handle、TShape、借用存储和 Draw/Tcl 生命周期需要依据 OCCT 实际源码设计。ODA 文档中提及 PATH 部署方法；本项目继续使用进程环境和应用输出布局，不修改持久用户或系统 PATH。

## 自动生成与适配的边界

通用路径保持 `CMake 元数据 → Clang 声明/traits/链接索引 → 唯一拥有者及依赖图 → SWIG 输入/typemap → native/C# → NuGet`。新增一类映射时，把可复用规则写入生成器、合同数据或公共 typemap，再对匹配的真实声明批量应用。模板仍需要选择可实际实例化的具体类型；未定义或不能实例化的原函数体必须保留真实失败，必要的等效 API 单独标注。

人工工作集中于无法从 C++ 签名推导的语义：谁负责释放、指针长度、是否保留输入、借用何时失效、回调何时结束及错误如何传播。SWIG 按这些规则生成代理和封送代码。规则一旦通过资格即可复用，无需手工维护每个类的 C# 或 P/Invoke。

| 类别 | 已有实现入口 | 当前证据与剩余工作 |
|---|---|---|
| 模块、类型、Toolkit 唯一归属 | `generator/config/production*.json`，`generator/occtwrap` | p42 的 25 产品模块已生成、双侧编译和 Pack；当前源码及全部模块包消费、运行仍需资格 |
| 值、Handle、Shape 与异常 | `generator/interfaces/common/AutoSafety.i`、`Handle.i`、`ExceptionTranslation.i`，`native/common/BindingOwners.*` | 有独立类别回归；不能从这些回归推断所有公开 API 生命周期通过 |
| 字符串、数组、借用视图 | `owned-storage.json`、`buffer-views.json`、`argument-vectors.json`、`retained-cstrings.json` 及公共 typemap | 精确源码和生命周期合同准入；保留名称指针的精确类别使用显式进程寿命 `Utf8Symbol`，其他未知保留关系继续待办；见[寿命约定](retained-cstrings.md)，不以生成代替运行 |
| 具体模板与转换 | `inline-template-storage.json`、`inline-template-views.json`、`unsigned-vector-abs.json` | 十类型及 uint 子集分别已有资格；十一类型转换闭包为 D105，须保留旧用例并实际重跑后才能生产选择 |
| 回调、迭代器、Draw 生命周期 | 现有异常回调通道与索引台账 | 不等于公开 directors 已支持；继续 FULL-03/04，逐类别实现及运行，不用排除表关闭目标 |
| 原生部署和消费者 | `packages/`、生产构建与消费者工具 | 包内容、ABI、资源、加载来源及 PackageReference 行为分别验收；干净系统、CI 和公共发布独立记录 |

## 接下来的实施顺序

1. 完成 D105 十一类型及八个新增转换实例的真实资格，保留全部十类型旧用例、故障、GC 与跨程序集检查；成功后才更新两份生产选择。
2. 以同样的类别规则推进 bool、byte、size_t、UInt64、其他模板、指针、回调、迭代器及 Draw。每个类别仍核对公开声明、生成、双侧编译与实际行为。
3. 完成当前源码完整生产及全部模块 PackageReference、格式、渲染后端和 Draw 运行矩阵，最后复核全量分母及清理可确认废弃的目录。

官方参考只支持技术路线选择，不能提供本项目的通过证据。真实状态统一见 [progress.md](progress.md) 和 [project-state.json](project-state.json)，后续任务仍为 FULL-03，并推进 FULL-02/04；全量目标尚未完成。

## 用户提供的 ODA 27.9 本机 SDK

已只读检查 `E:\1.Program\.Net\ODA\27.9` 的十个 ZIP，包含六个 .NET 包。完整目录索引、六个 .NET 归档 SHA-256 及十个选择性解压示例的哈希保存在 `G:\proCache\OCCT.CSharp.Wrapper\oda-reference-20261029-01`；原归档没有修改。当前归档未包含 `.i`/`.swg`，也未发现 MemoryManager 实现源码，不能据示例推断其内部算法。

| 实际查阅的归档内文件 | 观察 | 对 OCCT 包装的采用方式 |
|---|---|---|
| Drawings.NET：`Swig/SwigODAExamples/Dgn/CSharp/ExDgnSimpleProjectSwig/Sources/Program.cs`，68–70、104–151行 | 根内存事务与局部内存事务分层，结束局部事务后继续使用外层数据库，最后关闭服务 | 参考明确的释放范围及先释放对象、后关闭服务的顺序。OCCT 的 Handle/值仍独立拥有，不全局登记/批量销毁所有代理；内存释放范围不等同于 OCAF undo/commit 事务 |
| Visualize.NET：`Swig/SwigODAExamples/Visualize/CSharp/OdExVisualizeFormatsConverterSwig/Sources/Program.cs`，92、127–139行；STEP.NET：`Swig/SwigODAExamples/Step/CSharp/ExStepReadFileSwig/Sources/Program.cs`，587–599行 | 在 finally 结束内存事务，随后关闭渲染环境或 SDAI session | 生成对象保持 IDisposable，消费者与未来 Draw/渲染 session 使用 try/finally 或 using；根据 OCCT 实际依赖关闭 session，不仿造一个全局 OCCT 初始化入口 |
| Drawings.NET：`Swig/SwigODAExamples/Drawings/CSharp/OdDrawingsExamplesLib/Sources/ExExecuteCommands/OdExCommandReactor.cs`，30–46行，及 `OdExCmdDatabaseReactor.cs`，44–61、84–89行 | C# 派生 native reactor，在构造时注册，在 Dispose 或明确事件中注销，保留相关上下文 | 剩余回调类别采用显式注册对象、托管保活和注销协议；先停止 native 通知，再释放回调/上下文。幂等、父先释放、回调中注销、线程与异常须由本项目真实资格，不能仅照搬示例 |
| Kernel.NET：`exe/vc16_amd64dll/` 的 `OdSwig_*_27.9_16.dll`、`OdSwig_*_Mgd.dll`、`OdSwig_*_Net5.dll` | 原生桥与托管模块分别分发；当前检查未发现已编译 Net10 DLL，尽管存在 Net10 AssemblyInfo 源文件 | 保留每产品模块程序集/bridge和完整原生闭包；本项目仍只生成 net10.0，不因参考包包含 Mgd/Net5 等目标就增加旧 TFM 或推断平台支持 |

这里采用的是观察到的生命周期与模块组织方式，不将示例源码或 ODA 二进制纳入产品。未编译、激活或运行 ODA，未声称已验证其回调/内存内部实现。来源和本轮范围见 [本机参考审查摘要](../reports/full-coverage/20261029-sdk-reference-01/status.json)。

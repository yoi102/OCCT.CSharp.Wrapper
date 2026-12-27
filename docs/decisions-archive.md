# 决策记录归档

归档日期：2026-11-19。以下决策从 decisions.md 原样移入，顺序与原文件相同，内容未改写；相对链接与原文件相同（同在 docs/ 下）。其中指向 G 盘缓存目录的路径在 2026-11-19 核对时已不存在。索引和仍在使用的决策见 [decisions.md](decisions.md)。

## D024 实际执行的成员归因与有界 AST 索引

日期：2026-10-23。四层成员归因最小端到端场景已通过，完整生产候选仍待运行。

运行归因在 SWIG 输入的异常边界内记录完成的 native 动作 ID，由 Foundation bridge 保存显式的线程局部作用域。追踪默认关闭，分配失败单独使证据读取失败，不在成功的 native 构造之后抛出追踪分配异常。仅通过场景的实际 ID 可计数，必须对应同一 ABI、native 导出、托管 IL 和实际加载文件哈希；一个成员的全部准入参数形式均观察到才计成员。辅助方法及未追踪工作线程不充当原生成员覆盖。该证据不替代行为断言、泄漏工具、包来源或干净机器检查。

真实 Clang 试跑的单头 AST 约 330–400 MB，因此按模块/包分组共享解析，最多两组同时展开 JSON，保留全部 5,045 个输入头文件及精确压缩 AST。traits 仅过滤本轮唯一探测命名空间，不改变被求值类型。独立副本使用八路只读哈希/复制和逐文件复核，规范 Windows 扩展长度路径前缀后再做物理路径归属检查。

首次 native fixture 编译确认 TypeMismatch/NullObject 派生自 DomainError，原 catch 次序错误；调整为派生异常在前，重试验证对应托管异常和随后正常调用。证据入口：reports/runs/20261023-production-development-01/run.json。

日期：2026-10-22。以下区分已确定的产品要求、设计约束与待实测候选，避免后续 AI 把候选当作事实。

## D012 批量容器与原生所有者保留

日期：2026-10-22。状态：源码实现中，未生成/编译/运行。

继续使用 Clang AST → 规范化 SWIG 输入 → SWIG C# 后端；容器由真实类型签名及别名发现，批准 Array1/Array2/Sequence/List 类别，归属按元素模块确定，不逐类迁移或重复生成别名代理。公开 using 声明恢复 OCCT 主动公开的基类方法；不可独立销毁的基类只作继承视图。

TDF_Label、属性 Handle 和父依赖容器使用 Foundation bridge 的共享原生登记表保留独立 Data Handle。选择原生所有者保留，是为了覆盖父代理显式 Dispose 和跨程序集/基类 Handle 转换；仅保存 C# 父引用不足以满足要求。结果返回独立包装，输入 guard 覆盖完整原生调用及输出转换，修改/异常时刷新所有者，最后一个包装注销后释放保留的 Data。

实现：generator/occtwrap/ownership.py、containers.py、native/common。消费源码：tests/Production.Consumer、tests/NativeOwnership、tests/Generator.Tests。上述路径只是源码依据，没有运行证据；更广泛父依赖类型、模板和全量覆盖继续开发，完整目标未完成。

## D013 业务工作流留在消费者，查看器使用复制网格

日期：2026-10-22。状态：源码已编写，未编译/运行/UI 验收。

建模、OCAF 文档、XDE 装配和网格提取通过 SWIG 生成的原生 API 组合实现，组合代码放 samples/Common 与消费场景中，不添加逐类手写 P/Invoke 或替换原生操作状态。OCAF SaveAs/Open、STEP/STEPCAF 和布尔错误状态均由调用方显式处理。

首个查看器宿主使用独立 net10.0-windows WPF 工程，核心模块继续 net10.0。后台操作完成时释放所有 OCCT 代理，UI 接收复制数据构建的冻结 MeshGeometry3D；应用 TopLoc 位置、面方向与变换奇偶。取消只在 native 操作之间/面之间检查，不能声称能中断正在执行的 OCCT 算法。其他平台仍待对应 native 包与独立验收。

实现：samples/Common、samples/Viewer.Wpf、samples/MeshExport、OCCT.CSharp.Wrapper.Samples.slnx。业务场景：tests/Production.Consumer。所有运行结果保持 not_run。

## D014 生产交付使用独立工具身份与不可覆盖候选

日期：2026-10-22。状态：源码已编写，工具采集/构建/打包/CI 均未执行。

历史 Bootstrap 锁不足以标识生产 Clang、SDK 与其他 RID。生产描述文件使用绝对工具路径和 SDK 根，采集程序/库/SDK 哈希与 ABI 后才能形成生产锁；构建不能自动接受新工具。每 run 单独保存构建树、生成快照、包、源码身份和命令。生成项目依赖放生成 props，不重写作者 csproj，防止候选源码身份在构建中漂移。

PE/ELF/Mach-O 静态依赖检查及 nupkg 实际内容检查分别保留；runtime 的实际架构/依赖检查、加载模块来源和独立错架构 DLL 场景不与静态结果合并。CI 只手动触发，不发布。脚本没有执行，当前无生产候选或跨平台通过证据。

## D015 native long 采用稳定托管宽度

日期：2026-10-22。状态：类别规则与独立 bridge 场景源码已写，未生成/编译/运行。

Windows LLP64 与 Unix LP64 的 native long 宽度不同。生产使用固定 C# long/ulong 和 64 位 bridge 参数，转换前检查 native 数值范围；引用参数用实际 native 类型临时值，并在退出/异常路径复制回。避免不同 RID 的 API 只因 native long 宽度变化而改变 C# 参数类型，也避免把 64 位 ref 当作 32 位 native 指针。

这不等于全部跨平台 API 已一致。所有 RID 仍需比较条件编译声明、枚举/别名/重载及实际 ABI，未来多 RID 合包不能直接混合单 RID nupkg。

## D016 HArray/HSequence 按类别生成 Handle

日期：2026-10-22。状态：源码已编写，未生成/编译/运行。

OCCT 8 的 NCollection_HArray1/HArray2/HSequence 同时继承值容器和 Standard_Transient。将它们作为批准模板类别，从实际签名/别名发现实例，不逐类迁移；只公开其 intrusive Handle 包装。底层 Array1/Array2/Sequence 返回副本，外部 buffer 和可变借用 ChangeArray 不开放。保留原生索引、共享身份和空 Handle 语义。

容器包含标签、属性 Handle 或嵌套容器时，按元素递归获取 Data 所有者；AsStandard_Transient 与 DownCast 共享登记身份，修改/清空后的权威所有者快照替换旧保留。测试源码涵盖共享/副本/空值、上转后释放父包装及清空释放 Data。Map/DataMap 等其他模板继续单独开发和记录排除。

## D017 Map 实例保留原生键和 hasher 身份

日期：2026-10-22。状态：源码已编写，未生成/编译/运行。补充 D016 的 Map 待办。

Map/DataMap/IndexedMap/IndexedDataMap 使用类别规则自动发现，按键、值及 hasher 的模块依赖选唯一拥有者。显式默认 hasher 与省略默认参数去重，自定义 hasher 只有精确键类型已批准时开放；TopTools_ShapeMapHasher 的 IsSame 语义与 TopoDS 默认 IsEqual 不合并。未知组合保留具体排除原因，不猜测相等关系。

Find 等读取返回副本，无序容器通过 KeysSnapshot 复制键，不承诺顺序。保留 Bind/TryBind/RemoveKey 的实际返回语义；不开放可变借用 ChangeFind。DataMap 同时保留键和值引用的 Data，重新绑定和 Clear 时刷新。实现与场景：containers.py、Containers.i、BindingOwners.hxx、OcafBindingOwners.hxx、ContainerCases.cs、OwnerCases.cxx。

## D018 包消费必须追溯实际解析和发布文件

日期：2026-10-22。状态：检查器和矩阵集成源码已编写，未执行。

只复制 project.assets.json 不足以证明用到了本轮包。consumer_assets.py 要求实际生产 Pack 报告，检查原始/复制 feed、精确包组、restore 与锁、缓存归档与解包文件、publish/deps 哈希和图。拒绝 ProjectReference、额外缓存与未知包；本地 MSBuild 配置隔离防止祖先工程注入包装库源码。Windows 矩阵在每次启动正例消费者前运行检查，失败留记录并停止。

来源报告只描述磁盘资产；实际加载路径、业务正确性、干净机器和 CI 分别保留状态。当前未运行检查器或矩阵，不将 authored 源码当成通过证据。

## D019 Unix 消费复用包规则，模块来源读取 OS 加载器

日期：2026-10-22。状态：源码已编写，未编译/运行。

Linux/macOS 使用显式 Python 消费入口，复用实际 nupkg 和 consumer_assets 规则，不依赖安装 PowerShell。FDD/SCD、Unicode/空格路径、不同工作目录和部署负例保持与 Windows 对应；子进程使用环境白名单和独立进程组，超时只终止本次命令。必须以目标 RID 的成功 Pack 为输入，没有真实错架构库时矩阵保持不完整。

消费程序集通过 Windows Process.Modules、Linux dl_iterate_phdr 和 macOS dyld 读取实际加载镜像；这些少量 OS 声明只存在测试消费者，不改变 SWIG 产品绑定路线。Unix 使用 realpath 解析目录与文件链接，检查部署根、basename 和 hash，ABI 调用过的 bridge 必须出现在快照中。同步快照不承诺应用并发卸载安全；进程/OS 架构分别记录，不将 host RID 字符串当作原生硬件证据。

独立采集器场景核对实际 CoreCLR 路径及 Unix 路径解析；生产消费者核对 OCCT。两者均只写源码，不能互代 Gate，也没有运行记录。Windows Sandbox 仍禁止。

## D020 跨 RID 共享托管资产前比较实际元数据与精确源码

日期：2026-10-22。状态：工具、生产入口集成和场景源码已写，未编译/运行。

使用 .NET 10 PEReader/MetadataReader 读取实际程序集，避免 Assembly.Load 或执行 P/Invoke。覆盖全部类型/成员（含内部辅助）、枚举/默认常量、继承/泛型/布局、custom attributes、MarshalAs 和 native import；对尚无规则的嵌入资源、RVA 数据、多文件与类型转发明确失败，不悄悄略过。

只比较 API 不足以选择一个共用 managed DLL。候选还必须具有相同作者源码指纹、逐字节相同的生成 C#/props、模块图和类型拥有者，且报告 SHA-256 与实际 nupkg 程序集一致。候选目录 checksum 及生成输入均复核。metadata 比较不包含 MVID/debug/方法 IL，所有 RID 的 native ABI 独立；以后真正合包后重新做每个 RID 消费，不能沿用原单 RID 候选的运行结论。

同时收紧生产子进程环境为白名单，防止外部 MSBuild 条件/SDK 或 loader/startup hook 改变同一源码的构建。当前没有元数据输出、兼容性通过结果或合并包；只写源码并保持全部验证 not_run。

## D021 多 RID 合包保留独立 ABI，并重新消费

日期：2026-10-22。状态：合包、清单选择、消费集成与场景源码已写，未执行。

在 D020 的严格源码/托管契约一致前提下，从至少两个独立单 RID 候选选择一组共同 managed DLL，标准 runtimes 目录保留各 RID native；资源/许可必须一致。拒绝已签名输入和位于输入候选内的输出目录，保存原候选身份与证据，并核对合包的实际内容。候选比较也在创建报告目录前拒绝写入输入。

共享清单采用 schema 2 的 variants，每个变体仍使用 schema 1、自己的 RID/ABI/native 哈希，并更新共用托管 DLL 哈希。OcctRuntime 以进程平台选择变体，禁止缺失、重复、嵌套或重定向的 RID；targets 要求显式 RuntimeIdentifier。保持标准 NuGet/native 加载，无新增 resolver。

Windows/Unix 消费入口支持独立合包输入，缓存检查所有 RID 资产，portable restore 与 RID restore/publish 分开核对；负例只修改选中变体。合包不能继承原候选运行结果：每 RID 的 runtime/consumer/clean-machine/CI 重置为 not_run。签名与发布均不执行。当前只有源码和未执行场景，没有真实合包或新增平台通过证据。

## D022 最低能力检查不代替自动生成或可用覆盖率

日期：2026-10-22。状态：源码与场景已写，未执行。

required-surface.json 定义规格/消费者所需的最低类型、方法名/参数形式、枚举和容器。它只检查类别规则的输出，不能限制其余安全声明的批量生成。准入或重载选择丢失最低能力就保留具体缺项并停止，不把一个缩水的生成结果报告为完成。名称和参数个数仍不证明重载可用性，必须由后续真实编译与业务场景验证。

默认构造、复制和析构可访问性由相同 Clang 配置下的标准 type-traits 常量表达式读取，包含 BRep_Builder 的隐式默认构造；不写逐类构造补丁。非 int32 枚举在专门规则完成前明确排除，不能沿用 SWIG int32 转换静默截断。所有 trait 观测当前均未执行。

输入覆盖按模块及接收者/签名计数，每个候选有准入或排除记录；隐式构造/辅助方法不冒充原生声明。SWIGTYPE_* 占位拒绝发布生成树。生成/编译/运行数量在成员归因证据接入前保持 null，不按输入数、文件数或项目成功回填。源码交付审查与之后的验证继续独立。

## D026 AST 模板作用域与 alias 重声明

2026-10-23。真实 BVH AST 显示 ClassTemplatePartialSpecializationDecl 和普通模板实例一样，不能将其内部 typedef 提升为命名空间成员。未批准的模板类别继续不生成代理。math_Vector 在多个头文件存在合法的同名同目标 alias 重声明；合并时只接受完全相同的目标与嵌套属性，保留所有 header/module 位置，优先同名头文件作为稳定展示位置。alias 本身不拥有生成代理，类型拥有者仍由解析后的实际类型决定。不同目标、record 或 enum 定义仍保存冲突并阻止生成。

## D027 真实声明身份、普通 delete 与 STEP 样式边界

2026-10-23。真实编译表明 `std::is_destructible` 不能证明 owning 包装可以执行普通 delete：NCollection_ListNode 的释放由分配器管理。traits 另行求值 delete 表达式；无普通 delete 的非 transient 类型不生成 owning 代理，受保护析构基类仍只作为继承视图。完整 traits 批次失败后继续采集其他批次，但整体仍失败；绝不把部分值当作完整索引通过。

Clang 的匿名枚举 typedef 由 EnumType 的声明 ID 取得命名身份；类外嵌套定义由 parentDeclContextId 取得父类型。未实例化模板的依赖 alias 不进行词法展开。按值指针的顶层 const 不是 C++ 函数参数类型的一部分；只去掉该层限定，指向内容的 const、指针引用和输出指针限制保留。

实际 STEPConstruct_RenderingProperties API 同时引用 STEP 渲染实体和 XCAFDoc 材质，STEPConstruct_Styles 又公开引用该类型。将这两个类型的托管拥有者移至 XDE，保留原生名称、方法和唯一类型；TKDESTEP 仍唯一属于 STEP，XDE bridge 链接它。显式配置只决定拥有者，不充当 API 白名单。完整策略诊断的程序集图无环；实际多程序集编译、包与运行 Gate 仍单列等待。

AST 读取使用最多两个进程；冻结 Python 3.12.14 的 max_tasks_per_child 探针在工作进程回收后停滞，失败记录保留，因此不启用该参数。多轮 AST 重放逐级核验原始命令/哈希、工具、完整头文件和安装文件，当前读取器重新解释原始 AST，不直接复用旧声明 JSON。证据入口为 reports/runs/20261023-foundation-native-01/run.json。

## D028 托管名称、复制函数体与实际原生链接资格

2026-10-23。完整 Foundation 的真实 SWIG 发现命名空间扁平化造成同名类型冲突。命名空间值类型和枚举使用 C++ 限定名对应的下划线前缀，Handle 沿用既有限定名规则；命名空间函数放在限定名加 Functions 的类中，避免与 SWIG 的命名空间符号冲突。原生签名和成员稳定 ID 保留，托管名称与成员归因同步。

真实编译还表明 std::is_copy_constructible 只检查声明，不能证明模板复制函数体有效。值类型增加实际 new T(const T&) / delete 的批量语法编译，失败时二分定位，只有独立头文件对照通过才记录该复制不可用；环境或头文件失败仍使整个检查失败。不复制上游实现，不修改 OCCT 原始源码，禁用的是没有可编译实现的复制路径，引用操作继续按原所有权规则准入。

链接阶段出现已声明但没有可链接定义的 API，包括无导出属性的内部接口及某些平台没有实现的方法。当前读取器采集 mangledName、同一 TU 内可见定义和虚方法信息，再与实际安装库的导出函数核对。缺少定义的方法单列原因；值析构缺失时不创建 owning 包装；缺少默认/复制构造定义时不能通过隐式构造补发绕过。准入仍必须满足 required-surface，真实 bridge 链接仍是独立 Gate，导出表不能替代链接和运行。

Foundation SWIG XML 超过 2.5 GB，成员归因改用流式解析并移除已完成节点，不保留符号表副本。完整 5,085 项旧映射逐项一致；覆盖清单也预先按接收者/签名索引排除记录，保持原分母与排除理由。首次命名、引用 guard、复制与链接失败均保留；最新证据见 reports/runs/20261023-full-foundation-01/run.json。


## D029：显式释放与终结器的 native 异常处理

SWIG 默认 C# Dispose 只执行 delete P/Invoke，未检查 native pending exception。输入 typemap 现在在 delete 后立即取出异常：显式 Dispose 传播；终结器路径清除但不抛出。无论成功与否均在 finally 清空 native 指针，并执行派生类的基类清理。真实 SWIG fixture 的抛异常基类/派生类析构、重复 Dispose、后续调用及 GC 终结器场景在 ocw29 通过；不将其视作完整生产生命周期已验收。

登记型代理的 delete 也必须异常安全：DeleteProxy 在析构期间保留 owners，随后以 scope cleanup 无条件 Untrack，防止异常路径留下已释放地址并被退出 guard 再次读取。ocw31 实际复现，ocw32 SWIG 运行及 ocw33 含 TDF_Data 的 8×10,000 场景通过。


## D030：匿名命名空间是内部声明，不提升为公开 API

不同 TU 中同一匿名命名空间头文件的辅助类型具有不同的内部链接符号。读取器保留匿名上下文，类型/别名/枚举/函数按头文件和上下文记入 excluded_declarations，后续写入 excluded-apis；不以删除符号差异或任取一个定义消除真实身份差异，也不计入公开 API 分母。真实 p10 冲突和新规则回归保留。

MSVC 虚析构的 vbase 辅助符号使用非虚函数类别，完整析构按 AST virtual 信息匹配 Q/U、I/M、A/E 类别，且必须在当前 DLL 实际观察到该符号。Box/布尔/STEPCAF 的最低能力恢复不能通过跳过析构可链接性检查实现。

## D031：容器代理名称长度与 Handle 身份辅助方法

完整 Topology 生成中，嵌套 Map 代理文件超过 Windows 工具路径限制。仅对超过 100 字符的容器托管名称使用前 83 字符加下划线和规范化完整 binding identity 的 SHA-256 前 16 位；包括 Handle 外层身份。短名称不变，生成清单保留完整 C++ 类型及别名；哈希不代替碰撞检查，发现同名不同身份仍失败。

Handle 身份比较辅助方法统一命名 IsSameHandle，避免遮蔽 OCCT 原生 IsSame 方法。实际 fixture 验证两个值相同但身份不同的对象：原生 IsSame 为真，IsSameHandle 为假；共享 Handle 的身份比较为真。真实方法和辅助方法分别保留语义，不能靠 SWIG warning 516 忽略原生方法来通过归因。

## D032：完整原生类型与构建辅助头文件

OCCT 的部分已安装公开头文件引用源码中的 `.pxx`，安装步骤未携带它们。bridge 生成从已冻结源码的 FILES.cmake 收集这些实现头文件，逐字节复制到生成快照的 native-includes，并保留相对来源及 SHA-256；同名不同归属直接失败。它们只用于构建，不产生公共代理，不改上游文件。`%import` 不会将被导入接口的 C++ include 写进当前 bridge，因此根据所有准入参数、返回值、基类及容器依赖补入完整定义头文件。

私有重载仍参加 C++ 重载选择，默认参数可能使公开无参方法调用歧义。完整参数形式通过带准确参数/返回值/const 的成员函数指针选定公开重载，虚派发保持有效；不删除公开方法或调用私有实现。实际 SWIG 的值代理和 Handle 场景验证此行为；完整生产仍须单独通过。

## D033：导出动作归因与窄字符/枚举引用

完整模块的 SWIG XML 会膨胀到数十 GB。固定后端实际生成的每个原生导出函数体已包含稳定 binding_id 的调用记录；直接提取此精确动作 ID，并与 C# 标记和 P/Invoke 入口关联，不以方法名相似或单独 helper/声明算成功。Foundation/Topology/Geometry 共 15,736 项与 XML 逐项相同，真实最小 SWIG/native/managed/runtime 仍通过。XML 改为可选交叉核验，有 XML 时任何映射差异仍失败；native 导出、IL 和运行层的要求不变。旧失败/中断/XML 保留。

批准枚举容器的可写引用采用 int 临时值，经 ref int 的 P/Invoke 转回公开 ref enum，避免不透明指针及别名重解释。const 引用保持按值输入，不执行 argout。native char 以一个字节的字符编码值对待，通过显式 UInt16 ABI 暴露 char/ref char 并拒绝超过 255 的输入，输出保留 8 位值；signed/unsigned char 的数值语义和 UTF-8 字符串规则不变。实际跨程序集 Map、负枚举值、字符边界与异常恢复已有独立运行证据，完整生产仍待验证。
## D034：实际虚表链接与不可用内联入口（2026-10-23）

ocw43 实际 bridge 链接确认 BinTools_ShapeWriter 的隐式复制和 PCDM_DOMHeaderParser 的隐式构造会引用未导出的虚函数体。普通虚调用仍可通过已有对象的虚表完成，因此仅限制需要在 bridge 内构造虚表的隐式/内联构造与复制，保留实际导出的构造。限制记录在 native-linkage.json，不用生成成功代替链接成功。

LDOM_BasicText::SetData 和 LDOM_MemManager::Hash 的可见内联体调用了私有未导出的实现；STEP 的 StepFile_ReadData 内联析构也调用了未导出的 ClearRecorder。generator/config/native-linkage.json 记录这三个确证的签名、依赖符号、失败证据与排除原因；如果依赖符号变为已导出或方法不再内联，必须重新审核规则。未修改上游，不是逐类手工绑定。ocw57 的七场景实际 SDK 回归通过，完整 bridge 仍须单独验收。

## D035：抽象继承视图、分配器与托管 GetType（2026-10-23）

抽象值基类采用非 owning 继承视图，由具体派生代理释放实际对象；需要专用 allocator 的类型仅保留已有 Handle 操作，不合成普通 new。AST 必须保留所有访问级别的名字隐藏，public using 才可重新引入基类方法。释放检查通过 object.GetType 取得托管类型，避免与 OCCT 原生 GetType 名称冲突，保留原生 API 名字。

命名空间自由函数容器生成 static class，不暴露实例、Dispose 或虚假的 native 所有权。C# 签名确实隐藏 object 或已生成基类方法时显式声明 new，不关闭编译告警。

## D036：可见内联体的私有依赖与 PE 数据导出（2026-10-24）

实际链接确认 BRepMesh_Delaun::ProcessConstraints、LDOM_BasicAttribute::SetValue、Select3D_SensitiveCircle 的四参数内联构造依赖未导出实现/虚表。仅排除确证签名，保留导出的三参数构造。依赖规则允许多个符号，任一符号变为已导出即要求复核；内联依赖检查包含 PE 数据导出，普通函数归因仍只读取函数。11 个实际 SDK 正反例及三个模块实际编译/链接已通过，完整候选另行验证。

## D037：原生异常与 STEPCAF 样式往返（2026-10-24）

Standard_NoSuchObject 继承 Standard_DomainError，DataMap 缺键按现有统一映射抛 ArgumentException，并检查错误后 Bind/Find 恢复。STEPCAF writer 将 ColorGen 转为 surface 和 curve styles，reader 分别恢复 ColorSurf/ColorCurv。原装配仍验 ColorGen，往返同时验两个颜色类别；RGB 0.25/0.5/0.75 及 1e-6 容差不变。首次 35/37 失败记录与 37/37 重试均保留，未更改 Wrapper 异常或 OCCT 行为。

## D038：真实 Windows 与 NuGet 资产来源（2026-10-24）

WSOCK32.dll 是 Microsoft Windows Socket 32-Bit DLL，加入精确系统依赖集，不扩大未知第三方豁免。NuGet 不传递 contentFiles 的直接选择，传递包可使用 contentFiles/any/any/_._ 的 None/不复制标记；buildTransitive 及缓存和 publish 的所有资源仍逐字节检查，直接包不能借该标记省略资源。

NuGet 7 的 WPF assets 使用项目别名 net10.0-windows，lock 使用 canonical net10.0-windows7.0。来源检查须核实 assets 内 targetAlias/framework 的精确关系，再比较 lock 的 canonical 名称；不接受任意框架或 RID。此修复仅涉及独立验证工具，不影响生成、编译和包内容；新工具验证旧不可变产物时分别记录工具来源与产物来源。

## D039：隔离消费入口与产物身份（2026-10-24）

生产环境不继承 PATHEXT。PowerShell 既用它查找命令，也用它判断流水线中的完整路径是否为可执行文件。消费者入口仅设置 `.EXE` 并显式解析 `dotnet.exe`，不继承脚本关联。不存在的 PowerShell 路径、命令查找失败和完整路径分类失败三次启动记录均保留；ocw77 第四次使用同一 p14 feed 完成 FDD/SCD 各 39 项总检查和 7 个部署负例。验证工具指纹与 p14 产品指纹分别记录，不回写不可变候选。

## D040：本机 UI 验收与目录清理（2026-10-24）

WPF 使用 p14 PackageReference 实际发布输出，九项本机 UI 检查通过，加载中关闭的进程退出码为 0；人工验收和其他设备/平台仍独立。保留 UIA 缓存/焦点错误和第一次部分摘要，以后续截图及进程退出记录确认恢复。

遵照用户整目录清理要求，先验证归档内容的 SHA-256，再删除被新候选替代的工作目录及作者目录旧产物。历史失败日志和输入索引通过归档映射继续定位，已删除的中间二进制/AST/XML明确列为 omitted，不能冒充仍可恢复。当前候选、验证证据、冻结工具和 AST 重放祖先继续保留；目录清单与实际删除/空间记录见 local-workspaces.md。

## D041：当前包直接 gp 验收与开发目标关闭（2026-10-24）

完成审计不以旧 Bootstrap 的 gp 测试替代当前生成产品。Production.Consumer 增加坐标/运算、幂等释放及跨模块参数保护、异常恢复、10,000 次值类型生命周期与 GC 四个场景，保留原 37 个场景。ocw78 使用同一 p14 feed，两种发布方式各 43 项检查和 7 个部署负例通过；未改产品包、容差或既有断言。全部授权开发已完成，严格干净系统与其他独立外部 Gate 继续延期/未运行。

## D042：用户全量范围与不可变候选分离（2026-10-24）

用户明确要求 OCCT 全部模块和公开 API 全部覆盖，新增 FULL-01 至 FULL-05，原有限范围完成审计不能用于关闭新目标。开发版本递增为 8.0.1-preview.2；旧 p14 包及验证证据不变。联合 adm/MODULES 与源码 PACKAGES.cmake 发现 75 个目标，含未列入 adm 的 TKHelix。当前配置 49 个，26 个未接入；清单选择不等于生成或运行。

OpenGL/ES 共享 package 源，DRAWEXE 是 executable，必须按真实形态实现，不能重复声明 C# 类型或伪造 DLL。此前排除的公开 API 保留为待实现，不降低所有权和异常保护以扩大计数。AST 扩展重用只允许新增头文件；既有头的哈希、模块、Toolkit、package 均须不变，完整工具/SDK 与安装头哈希、每批命令和原始 AST 仍验证。旧声明 JSON 不复用，新增批次真实执行 Clang。

## D043：普通方法枚举引用准入（2026-10-24）

已有 EnumReferences.i 的 signed-int32 临时值与回写规则扩展用于普通原生方法，const enum 引用保持输入值，可写 enum 引用公开为 ref enum。重载及继承隐藏检查加入枚举类型信息，不能把 ref 与输入值重载合并。宽枚举仍需独立 ABI 实现，不通过本规则放行。ocw80 的真实跨程序集 fixture 检查负值、返回值、回写与公开 ref 参数类型，并保留全部旧场景，16 成员/17 形式通过。原 p14 有 177 条以枚举引用为拒绝原因为记录的候选；该数量不是新生产准入或运行计数。正在运行的 p15 来自更早不可变快照，本修复须再进入后续完整生产运行。

## D044：依赖内容身份、显式特性与 IGES 头上下文（2026-10-24）

glTF 接入使配置达到 50/75 目标、22 项目、5,819 头；尚未全量完成。OCCT 的模块和可选依赖开关全部显式写入配置，拒绝缺项/拼写错误，实际 CMakeCache 与请求值核对。第三方官方归档 SHA-256、固定 commit、完整安装清单、路径、许可证和 native 文件唯一拥有者单独冻结；共享 DLL 必须另有匹配的 ABI、工具锁及成功构建命令。依赖指纹进入 Wrapper ABI、上游安装复用与 AST 重放校验，依赖改变不得复用旧 SDK/AST。打包再次核验安装清单，第三方 DLL 参与已有真实导入依赖闭包检查，许可按拥有者入包。当前仅 RapidJSON 进入生产锁，其他依赖的编译通过不等于 OCCT 集成通过。

p15 的 5 个 IGES 批次失败都来自 Standard_OStream 前置声明，未生成生产 SWIG 输入；在 package prerequisites 中添加官方 Standard_OStream.hxx，不改上游。74 个原始失败单头重试经真实 Clang 检查通过，147 项生成器回归通过、2 项平台跳过。p16 使用新快照完整重跑 OCCT/生成/编译/打包，保留 p15 不可变证据。

Tcl/Tk 固定官方 8.6.16 commit；Tcl nmake 第一次缺 Windows SDK 环境标记，第二次在归档源码中尝试 git rev-parse 失败。第三次仅从已验证 commit 生成上游构建目标 manifest.uuid，明确记录该生成文件，不伪造 Git checkout；Tcl/Tk 和 FreeType 2.13.3 构建安装通过。初次 Tcl Unicode/zlib smoke 误将文本直接当 byte array；重试显式 UTF-8 编解码，保留版本、Unicode 和无损往返断言。Tcl 和 FreeType smoke 通过，Tk 图形运行尚未执行。VTK 归档与 OCCT 冻结 vcpkg SHA512 一致，长路径解压失败后在短目录重新解压并开始构建。所有失败日志与重试来源保留。

## D045：真实 Toolkit 上下文和上游可执行目标（2026-10-24）

桌面配置选入 73/75 个上游目标、6,098 头、25 产品模块加 All。GLES 后端及其测试目标仍为必做，不能以桌面配置关闭全量目标。共享源 package 读取 canonical 路径和变量，重复 flattened 类型仍拒绝；DRAWEXE 分类传递到链接与打包，真实 EXE 参与 PE 导入检查，不作为 DLL 或 bridge 链接库。其他 RID 的 EXE 路径尚无实现，不做自动兼容声明。真实 Tcl shell PE 和源发现测试不能替代 DRAWEXE 运行。

索引参数由各 Toolkit 的实际 compile_commands 条目取得，处理 Windows 外部 include。头批次、构造/复制 traits 按编译上下文隔离；bridge 使用相应宏和 include，排除上游 EXPORTS 宏，冲突宏直接失败。生产驱动从选定模块导入 Draw/VTK CMake target，VTK_DIR 来自冻结安装。154 项回归和 p17 的四个真实代表头检查通过；p17 不可变指纹 E85C083C2D46AFF1360057B61167F067615FF1817E0EC91AB76C0476066E6C88，完整生成/双侧编译另验。

VTK 已完成实际编译安装，带许可的冻结安装共 57 native、53 许可文件，原构建和 staging 清单分别保留。Tk 隐藏控件初始化、Unicode 文本查询与事件处理通过，不算人工 UI 验收。ANGLE 按 OCCT 固定微软 registry 的 chromium_7258 port 构建；VS 内置 vcpkg 的 manifest 限制、独立新版工具/旧 schema 不匹配、默认 host triplet、RC/MT 与 SDK include/lib 路径问题均逐次保留。最终使用官方 2025-10-16 工具（GitHub release digest 已核对）、指定 MSVC/SDK、独立 run-08 构建安装成功。尚须源码/工具/实际导入与运行审计，尤其 Tcl 和 ANGLE 各自产生 zlib1.dll，必须解决唯一归属和实际兼容验证后才能进入同一包组。

## D046：命名运算符和独立引用返回（2026-10-24）

普通算术、比较及批准的复合赋值运算符按类别生成显式 OperatorAdd/OperatorSubtract/OperatorEqual/OperatorAddAssign 等 C# 方法，调用原 C++ operator，不用已有命名方法替代。托管重载按实际公开名判重，冲突保留逐项记录；native 调用签名和成员 ID 不改写。复合赋值修改接收者，引用结果仍按现有所有权规则复制为独立包装，不暴露可悬空的内部引用。分配/释放、索引、解引用、转换等类别继续待实现；特别拒绝将 unary operator* 当成乘法放行。不可复制的借用结果、不可见/删除/未链接方法仍按原规则拒绝。

ocw86 保留全部原场景并新增 6 个值运算符的运行验证，检查数值、接收者修改、引用结果独立存活、已释放参数、异常与后续恢复。真实 SWIG/native/managed/IL/运行归因 22 成员、23 参数形式通过；159 项生成器回归通过、2 项平台跳过，托管编译无警告/错误。该类别证据不计入生产覆盖；p16/p17 快照早于此改动，后续生产必须重新验证。

## D047：GLES 隔离验证与实际依赖（2026-10-24）

新增 production-gles.json 作为隔离的生产验证输入，使用同一版本、命名空间和共享类型拥有者。桌面 73 目标与 GLES 70 目标的源码选择并集为 75/75；这只证明清单选择，不证明两个后端的 managed contract 相同、能够混装，或最终包方案已完成。IVtkDraw 的真实 EXTERNLIB 明确依赖 TKOpenGl，仅由桌面配置覆盖。GLES 的 Draw 模块关闭整体构建，用上游 BUILD_ADDITIONAL_TOOLKITS 逐项选择；实际导出组件仍含 Draw，不能因 BUILD_MODULE_Draw=OFF 丢失 bridge 所需 target。生产驱动支持明确的 --config，并从生成 All 依赖图构建准确的托管项目集合，不靠另一后端的 authored solution 创建空程序集。

ANGLE 及其构建脚本、下载工具、补丁、PLY 环境、实际 MSVC/Release CRT 命令和源码归档独立审计。EGL/GLES 的两个真实库路径明确冻结，任意第三方 CMake 变量仍拒绝。D3D11 WARP 的 ES3 离屏创建、清除/16 像素读回与释放通过；实际加载路径/哈希核对，不宣称物理 GPU 或 OCCT 包装运行通过。p18 的独立 G 盘输入和每次失败保留。

## D048：固定枚举的存储和引用 ABI（2026-10-24）

按已测定的 fixed_underlying_type 为 signed/unsigned 8/16/32/64 枚举生成特定 typemap；C# enum 底层类型、P/Invoke 值/ref 类型、native 临时值和回写宽度一致，native 编译静态断言 sizeof 及 underlying signedness。int32 保留原 fallback，不把所有枚举 reinterpret 成 int 指针。完整 uint64 和 int64 最小值使用显式、可编译的 C# 常量，保持 native 真实类型和调用。long 按 RID 的 LLP64/LP64 区分；其他 RID 仍未运行。非固定底层的大值、bool/char 和嵌套枚举继续待办，不由值大小猜 ABI。

ocw90 的真实 SWIG/native/managed/运行与 IL 归因通过，保留全部旧场景并增加所有固定宽度的边界、const/ref 回写、跨程序集以及 uint64 容器测试，共 29 成员/30 参数形式，托管编译 0 警告/错误。旧 int32-only 回归预期的首次失败在 ocw89 保留；修改为拒绝真实未支持的 128-bit/嵌套/未测默认大值，同时检查已实现 fixed uint64 准入。p16 的两个 traits 失败另通过原 128 个接收者的四项原检查，未把复制体 Gate 或完整生产改成通过。

## D049：Tcl 随附预编译 zlib 的来源修正（2026-10-24）

真实 PE 导入审计发现 Tcl 安装的 zlib1.dll 依赖系统 msvcrt.dll；进一步核对 nmake 规则与 SHA-256，确认它复制自官方 Tcl 源码包 compat/zlib/win64 的预编译文件，并非本轮 MSVC 编译。这修正 D045/D047 早期“构建产出”的宽泛归类；原文件、运行、锁和审计不改写，新作者包输入明确排除该 payload。

统一选用已从官方 zlib 1.3.1 源码实际构建的 Release 动态 CRT 文件。官方 tag commit、归档 SHA512、port 补丁、实际命令和安装哈希已核对；Tcl 实际依赖的全部 15 个命名导入在新 DLL 中存在。ocwgles02 以这一精确 DLL 在同进程完成 Tcl UTF-8/zlib 与 ANGLE ES3/WARP 像素验证。第三方锁显式建立 Tcl/ANGLE → zlib 的无环依赖，zlib 唯一归属 Foundation；未使用的预编译 DLL 不因仍在原安装清单内而被打包。p17/p18 快照仍对应旧输入，不能拿它们验收新包组。

对 p17 成功上游安装与新运行依赖的静态检查覆盖 130 个实际二进制（含 DRAWEXE）、2,045 条导入。10 个新增 OS 分类名称的 System32 文件产品信息/哈希保留，精确分类不扩展为 PATH 搜索或任意名字匹配；单独回归验证相似未知名称仍拒绝。没有以静态闭包代替 bridge 编译、实际模块运行、最小 OS 或干净系统验收。

## D050：后端头适用性和实际对象 target（2026-10-24）

p17 上游编译/安装成功，但索引因 OpenGl_GLESExtensions 的 GLES 专属上下文及 IVtkDraw 前置声明失败，未发布 SWIG。桌面发现将 GLES 专属头和源码哈希记录为 inactive，而 GLES 索引它并先包含 OpenGl_GlNative；不把该头当作不支持 API 排除。桌面为 6,097 个有效头加 1 inactive，GLES 为 6,090 有效头。IVtkDraw 增加 NCollection_Vec2/Standard_Handle 前置头。ocw95 的实际 Clang 定点检查通过，早期未修完整 EGL flags 的失败保留。

共享 OpenGL/GLES 源码路径不能代表实际编译所属 Toolkit。参数选择以 compile_commands 的 CMakeFiles/<target>.dir 为准，只有缺少对象 target 元数据才使用源路径；回归拒绝将 GLES 参数冒充不存在的桌面目标。p19 从 ocw95 以此输入重跑完整 GLES Pack，完成前不能关闭 FULL-02。

## D051：嵌套枚举的原生身份和 C# 唯一名称（2026-10-24）

公开的具体嵌套枚举保持原生 Owner::Enum 类型，不为 owner 伪造命名空间。生成仅供 SWIG 的唯一别名枚举，native alias 指向原始类型；C# 使用完整限定名的扁平名称，并在所有程序集生成前检查与类、Handle、容器和函数工具类的名称冲突。值、const/ref 和可写 ref 均显式使用测定的标量宽度及临时值/回写，native 静态断言真实宽度和符号性。枚举无需依赖 owner 本身已有值代理；私有枚举不准入，模板依赖上下文保留并等待具体实例化。

ocw96 首次测试暴露缺失 owner 限定名的旧负例，新增规则拒绝这一畸形输入，保留原负例。ocw97/98 的真实 SWIG、native、managed、IL 和运行归因均为 33 成员/34 形式，全部旧用例保留；涵盖同名枚举、未包装 owner、已有 Point owner、宽值、跨程序集和值/ref 语义及释放保护。最终 174 项生成器回归通过/2 Unix 专属跳过；托管编译 0 警告/错误。csbase 使用 SWIG 官方 replace 属性明确替换枚举底层类型，消除重复 enum base 警告，没有屏蔽告警。该输入晚于 p19，必须通过后续完整生产验证。

## D052：枚举的实际存储、转换后常量和新生产失败（2026-10-24）

真实 Clang 索引会在类内方法参数保留 Kind 等短名。归一化根据已索引声明的最近词法作用域解析类型，局部具体声明优先于全局同名 typedef；不解析源码文本。ocw98 的实际索引失败和 ocw100 修复检查保留。

每个具体枚举以所在 Toolkit 的实际编译上下文执行宽度、符号性和转换后常量探针，生产 emit 拒绝没有测量的枚举。bool/char 不由 RID 猜测符号；未显式指定底层类型的大初始化值也不意味着 64 位。当前 MSVC 兼容模式的 fixture 默认枚举实际为 int32，AST 中转换前的大值与 native 最终 0/-1 分别保留；生成 C# 使用真实 native 值，运行逐项与 MSVC 返回比较。原始 AST 不改写，native 静态断言核对生成时所用 ABI，C4309 原生截断警告与刻意抛异常析构的 C4722 均保留，未屏蔽。

ocw104 保留全部旧场景并通过 36 成员/37 形式的实际 SWIG/native/managed/IL/运行归因，C# 0 警告/错误。ocw107 对 p20 的 573 候选枚举中 572 个具体枚举完成 Clang 测量及实际 MSVC 的 ABI/4,356 常量静态断言；BVH_Tools 模板内枚举等待实例化，不计通过。首次 bool AST 值解析、默认底层宽度误判及两个生产头上下文失败均保留。BRepGProp_Gauss 增加 Face/Domain 前置头，XCAFDoc_AssemblyGraph 增加 TDF_Label 前置头。177 项生成器回归通过/2 平台跳过。这些是测量和类别证据，不能代替完整包装生成。

p19 GLES 和 p20 桌面均完成上游编译安装，之后在同一 ShapeFix_Solid 的 47 类型 traits 批次失败；前置 Message_ProgressRange 修复后，原四项检查全部通过。新生产可按原规则核验并复用其上游安装及合格原始 AST；Wrapper 与新的测量/traits 必须重新执行，不能改写原失败。

## D053：Python SDK 漂移须显式迁移，不放宽旧锁（2026-10-24）

p21/p22 在工具预检即失败，尚未执行 OCCT 配置、SDK/AST 复用或包装生成。版本输出仍为 Python 3.12.14，但 SDK 有 3,953 文件差异；完整观测比较中仅 Python 可执行文件及 Python SDK 清单变化，其他编译工具、SDK 和 ABI 身份未变。旧冻结锁、p19/p20 成功上游安装以及 p21/p22 失败均保留，不能将同一版本号视作相同内容。

当前 Python 的完整实际清单已按 SHA-256 固定到 G:\proCache\ocwtools01\python，descriptor-03 指向固定副本；不修改应用原有 runtime。固定 Python 下的 177 项生成器回归/2 平台跳过、36 成员/37 形式真实类别验证通过，新的完整工具采集另行记录。下一步仍需冻结并审计显式迁移、资格验证及生产重试；不得仅修改旧锁哈希或忽略 Python 节点来复用历史构建。

## D054：有界的 Python 迁移和原生输入沿用（2026-10-24）

G 盘实际生产上下文的完整采集确认：只有 Python executable/SDK 内容改变，其他编译器、SDK、ABI、环境和完整 OCCT 源码身份相同。旧 production 锁逐字节保存到 history；当前锁指纹 AD8EA2DEFBF55AABF42CA077FFFA231D9D6A7CA84B63C92DEBB9852111534226。单步迁移记录同时绑定两锁的文件 SHA-256、身份指纹、当前 Python 和真实资格日志，不能仅凭相同版本号或删除差异节点接受变化。

完整当前工具预检保持严格。只有保留的第三方 native 构建输入、成功 OCCT 安装和原始 Clang AST 可以在核验这一精确 receipt 后跨越 Python 替换；编译器/SDK/CRT、环境或 OCCT 源码任何变化仍拒绝。原安装/命令/头文件/AST 哈希、编译参数和来源链检查全部保留，原始 AST 使用当前读取器重读，traits 重跑；旧 Wrapper、SWIG、C# 或运行结果不能复用。新的 native bridge/C# 构建、打包和运行仍需完成。

ocw110 保留迁移实现的 183 项通过/2 跳过及真实类别 36/37；ocw111 增加完整生产工具预检仍要求当前 Python 的负例，总计 184 通过/2 跳过。负例还覆盖任意 native 环境/编译器/ABI/源码变化、旧锁/当前锁/资格/日志改写以及没有 native/runtime 的空资格。实际桌面/GLES 冻结依赖收据与 native feature identity 验证通过，详细记录在 ocwtools01/migration-01；这不算新生产通过。

## D055：原生 conversion 的显式 C# 方法和 ref 限定（2026-10-24）

公开 CXXConversionDecl 使用 OperatorConvertTo_* 命名，调用实际 C++ conversion；不添加隐式 C# 转换或用同名便利方法替代。结果和所有权沿用统一类型策略，内部引用复制为独立值/Handle，指针或未批准类型继续等待映射。native 调用使用已归一化的结果类型限定名，解决类内嵌套/typedef 短名的调用上下文。AST 保留成员 &/&& 限定并写入签名；&& 成员等待所有权转移协议，不在普通左值代理上调用。确切成员函数指针保留 & 限定。

ocw116 的实际 Clang 声明/定义与 lvalue/rvalue 分类通过；保留全部旧场景，SWIG/native/managed/IL/运行归因 46 成员/47 形式，C# 0 警告/错误。包含 bool/double/嵌套 enum、引用复制后的父释放、Handle 转换/null、释放保护、异常恢复；实际 OCCT gp_Vec → gce_MakeTranslation → gp_Trsf 跨程序集调用检查三个平移分量及独立结果。ocw114 的链接失败确认 gce 实现属于 TKGeomBase，fixture 增加真实 ModelingData target 和对应部署闭包；原日志和 ocw115 45/46 中间成功均保留。

p23/p24 已核验工具、旧成功上游安装和 AST 来源，目前索引活动；两轮早于本节代码，不能用于本类别的完整生产验收。

## D056：复制体头控制和 Windows JSON 原子发布（2026-10-24）

p23/p24 的普通 traits 已完成，复制体单头控制确认 IntPatch_PolyhedronTool 的内联实现需要完整 IntPatch_Polyhedron；两个配置增加最小前置头，ocw118 在原两后端编译参数下分别重跑原头控制及原复制表达式，全部通过。不能把缺头误判为类型不可复制。p24 的 2,606 个候选复制体验证及 6 个真实复制体拒绝保留，完整阶段因该头失败，不能写成 passed。

p23 另在替换活动 copy-traits.json 时遇到 WinError 5，完整错误及部分报告保留；不能归为仅有上述头失败。独立真实 Win32 reader 不分享 FILE_SHARE_DELETE 时可重现同一错误，并不证明原 reader 的身份。write_json 保持临时文件和原子替换，只对 Windows 5/32/33 做最多七次、总等待约 1.575 秒的重试；永久权限错误仍失败，旧完整报告不被截断。模拟永久/短暂错误的回归与实际 reader 释放后的成功发布均通过；没有屏蔽错误或跳过验证。188 项回归通过/2 平台跳过，新生产仍需执行。

ocw117 为转换类别补充实际 TKernel/TKMath/TKG2d/TKG3d/TKGeomBase 的加载路径和 SHA-256，均匹配明确选定的历史 SDK 部署文件；这只证明该类别 fixture 的实际 native 来源，不代表新生产包或干净系统。

## D057：赋值、位运算和前后置增减保留原生调用（2026-10-24）

operator=、二元 operator&、operator&=、左右移位及复合移位、operator++/-- 映射为显式 Operator* 方法，调用原始 C++ 运算符。前置零参数和后置 int 参数保持原生形式，包含显式非零后置 marker，不制造 C# 赋值或短路语义。引用返回沿用独立复制/Handle 策略；取地址、裸指针、不可复制借用、删除/私有/缺定义及右值限定仍受原有规则约束。

ocw121 的真实 Clang 核对全部 11 个新增原生形式和前后置 arity；191 项回归中 189 通过/2 Unix 专属跳过。保留全部旧场景，真实 SWIG/native/managed/IL/运行归因 59 成员/60 形式，含接收者修改、独立复制、父/参数释放、无符号回绕、异常恢复及真实 OCCT 转换；C# 0 警告/错误。五个实际 OCCT Toolkit 的路径与哈希匹配显式选定的 SDK。p25/p26 早于本改动，类别结果不代替新生产。

## D058：枚举引用重载按类型身份比较，标量 ABI 不变（2026-10-24）

p25/p26 的 Foundation 实际 SWIG Warning 516 丢弃 CSLib::Normal 的 NormalStatus 重载。EnumReferences 的 INT32_PTR typecheck precedence 使 SWIG 忽略不同枚举类型；同宽 top-level/wide 枚举甚至 int& 也可能被判成重复。遵循 SWIG 自带 C# enum typemap 的 POINTER precedence，启用 native ltype 身份比较，保持原有 width-specific ctype/imtype/cstype 及临时值回写，不更改为指针封送、不压制警告。

ocw122 新增原缺陷回归后真实生成归因失败；ocw123 源码快照与其唯一差异是 EnumReferences.i 修复。真实 Clang 核对两条五参数 CSLib::Normal、六个 EnumOverload 和两个 signed-int32 原生枚举；完整 SWIG/native/managed/IL/运行归因 70 成员/71 形式，C# 0 警告/错误。两条真实 Normal 的成功/退化状态不同，法向输出正确；同宽 top-level/nested/wide 枚举与 primitive ref 的六条跨程序集静态重载均调用正确 native 实现，释放参数仍在托管端拒绝，全部旧场景保留。实际 Toolkit 加载路径/哈希匹配 SDK。

p25/p26 不含修复，继续保留其原始 SWIG 警告并等待严格生成归因结果；不能将其 exit 0 或当前类别修复计入全量生产通过。

## D059：函数调用运算符使用显式方法及既有复制规则（2026-10-24）

operator() 生成 OperatorCall，保留原生参数个数及值/Handle 调用路径，既有类型审批、异常、null Handle 和 Dispose 规则保持适用。内部引用结果仍复制为独立值，不暴露可悬空引用；裸指针和不可复制借用继续有待办原因。原生 const/mutable 映射冲突仍由统一重载策略逐项记录，不能以新增映射宣布该类别全部 API 无遗漏。

ocw126 的实际 Clang 记录 Point 零/单参数、Transient 单参数、gp_Mat const/mutable 二参数共 5 形式。真实 SWIG/native/managed/IL/运行归因 76 成员/77 形式，包含全部旧场景；C# 0 警告/错误，生成器 190 通过/2 平台跳过。普通值的独立子复制、Handle 的 null/释放/异常恢复均通过；实际 gp_Mat 调用 const 复制形式，核对 1 起始行列、SetValue 修改后的新旧结果、越界异常及父释放后的标量独立性。五个实际 Toolkit 的路径/哈希匹配显式选定 SDK。

p27/p28 包含 D057/D058，但快照早于 D059；本类别只取得定点证据，仍需新生产验证。

## D060：SWIG 按模块有界并行，发布仍须完整归因（2026-10-24）

SWIG 的跨模块依赖读取已发出的 .i，不读取其他进程的生成目录。新增独立 --swig-jobs 1/2（默认 1），与 Clang/native jobs 分开；每项模块输出、可选 XML、日志和命令收据唯一。收据保持计划顺序；并行失败等待已启动工作结束并保留所有收据，不替换当前活动生成输出。无论进程退出是否成功，完整 opaque/成员归因及原子发布均保持原检查；没有复用旧 Wrapper 输出。全量重试错开后端，控制高峰内存。

ocw127 的并行失败/重复输出路径及工作数上限负例通过，全部回归 192 通过/2 平台跳过。真实 Foundation/Geometry 两个 SWIG 进程重叠，同一生产 generate 入口的串行/并行 43 个 C#/C++ 文件逐字节一致；并行输出通过 native/managed/IL/运行 76 成员/77 形式，C# 0 警告/错误，5 个实际 Toolkit 来源匹配。最初误用测试助手绝对路径作基准，C++ 的 SWIG 宏注释与生产相对路径不同，首次失败保留；最终用一致入口重新生成比较，没有修改或归一化任一输出。定点资格不代表全量生产通过。

## D061：保留编译器的返回类型身份，禁止事后词法重绑（2026-10-24）

ocw130 首次 Foundation native 编译在五条 wrapper 返回语句报 C2440：MathLin_Jacobi 中通过 using namespace 使用的 EigenResult 实际是 MathUtils::EigenResult；同一 namespace 后来又定义 MathLin::EigenResult。Clang JSON 的漂亮打印短名不足以恢复声明当时的语义，合并全部头后查最近声明会改写正确类型。不能靠删函数、改原生源码、把两类视作相同或手工补丁生成输出处理。

使用已冻结 Clang SDK 原有 libclang.dll 的 C API，以同一 TU、编译参数和具体 native symbol 读取 canonical return。库完整 SHA-256 已在现有 production SDK 锁中，未替换/下载工具或放宽迁移资格。规范结果单独保存在 Method.canonical_result；原始 JSON/pretty type 和实际语义结果分别保留，归一化不重新词法解析规范结果。解析错误、C API 错误、缺失或冲突身份均失败，不猜测。

ocw131 实际 Clang 同时区分三个 MathUtils 返回声明及一个 MathLin::EigenTridiagonal 返回声明；196 项测试中 194 通过/2 平台跳过，保留全部旧场景的 76/77 类别运行通过、C# 0 警告/错误。ocw132 将这四个语义声明用于原 p25 索引的定点修复，Foundation 5,132 成员/5,413 形式有真实 SWIG、native PE 导出和 managed IL 归因。C# 保留 2 个 CS8981（原生小写类名 gp/math）警告，native 弃用/转换警告未屏蔽；未运行该整模块运行/包消费，也不把旧索引当作当前全量 canonical TU/traits 通过。p29/p30 早于此修复，下一次完整生产仍须覆盖新读取路径。

## D062：实例所有权限制不连带删除独立静态入口（2026-10-24）

75 目标台账发现七个 TKXSDRAWDE/GLTF/IGES/OBJ/PLY/STEP/VRML 没有准入调用。它们的 DEFINE_STANDARD_ALLOC 位于 public 之前，实际 traits 不允许普通 delete，但公开静态 Factory(Draw_Interpretor&) 有真实 native 导出。实例准入和静态入口分别判断；静态 facade 保留原生类名，生成 C# static class，不生成构造/Dispose。被排除的实例类型仍不能作为值参数或结果。显式 exclude_types、未实例化模板、方法可访问性/删除/链接/参数/返回规则、重载和类型名称冲突仍拒绝；依赖及 native Toolkit 链接照常计入。静态能力不能满足值表示或构造能力要求。

ocw136 的 199 项回归中 197 通过/2 平台跳过，保留全部旧场景，真实 SWIG/native/managed/IL/运行归因 80 成员/81 形式通过，C# 0 警告/错误，5 个实际 Toolkit 来源匹配所选 SDK。首轮指定的旧 SDK 缺失，CMake 错选注册表中不完整构建；重试显式固定 OpenCASCADE_DIR 并关闭 package registry。第二轮总是抛异常的函数没有完成动作，只有 79/80 运行归因；保留失败，fixture 增加同一函数的 bool 成功/失败路径并实际调用恢复路径，没有减少计数要求。跨程序集值复制、内部引用的独立副本、释放参数保护和私有默认重载选择均通过。

七个真实 Factory 的新 Clang 声明、语义返回、traits 与当前 PE 导出通过；当前 emitter 在历史 p29 完整索引上准入七个入口，共 50 个静态 facade。这不替代真实 Factory 的 SWIG/双侧编译/运行或完整生产。源码另发现 Draw_Interpretor 析构调用 Tcl_Exit(0)，其 native 可复制 traits 也不证明 Tcl 所有权安全；当前普通 owning/copyable 代理须建立生命周期协议，尚未解决。任何运行探针必须在独立子进程中要求显式阶段完成证据，不能将提前退出的零退出码计作完整通过。

## D063：来源目录缺失时停止复用，不能补造历史证据（2026-10-24）

p31 的初始来源资格检查后，消费重放 AST 时找不到 ocw101/p20 的祖先命令文件，最终索引有 300 条失败；完整 SWIG 输入没有发布。已完成的 166 个语义返回 TU 成功及 1 个不适用报告仍保留，不能当作完整索引通过。原生产报告和终态收据不修改。当前多个旧 SDK、AST 祖先和 p14 候选路径不可用，原因/操作者未证实；历史通过只表示原观察，不能再用于当前复验或复用。

p31 的 SDK 副本内容指纹仍匹配保留的复用收据，足够明确选择类别 fixture 的本轮 native 文件并核对加载哈希；原始成功安装清单与完整来源链缺失时，不能由这一指纹补造原构建收据。后续完整生产须恢复精确原来源，或从冻结源码重新构建并捕获 AST。p32 从未启动且早于 D062，现有来源也不可用，作为已被取代的准备记录保留。

## D064：迁移资格证据缺失时用真实新运行重新资格（2026-10-24）

p33 从冻结源码完整重建的尝试仍在 OCCT configure 前失败：完整工具身份匹配，但第三方原生输入的 Python 迁移资格引用 ocw110 的 fixture/logs，目前路径不存在。不能把它视作旧资格通过、补造原日志或取消资格检查。原 p33 失败、旧迁移收据和原工具锁逐字节保留。

同一固定 Python 在 ocw136 的新实际 SWIG/native/managed/IL/runtime fixture 有 80 成员/81 形式及 197 项生成器回归通过，日志全部存在。新 migration-02 资格绑定该运行、每条命令日志 SHA-256、p33 已完成的完整工具观测和 Python executable 哈希；旧/新锁的 native compiler/SDK/ABI/environment/OCCT source 身份仍完全相同。当前工具身份指纹保持 AD8EA2DEFBF55AABF42CA077FFFA231D9D6A7CA84B63C92DEBB9852111534226，仅锁的资格引用元数据更新，原当前锁保存到 history/win-x64-before-requalification-20261024.lock.json。新锁文件 SHA-256 为 A31E8865D1B5D35F5DAEDCEE29D525F6713C89AF8AF57B971C80264AA15C50FB。

新独立 receipt 为 versions/production/migrations/20261024-python-runtime-requalification.json；旧 receipt 不修改。正常 verify_native_input_lock 和完整 native feature/dependency profile 已实际通过。新资格不重建缺失的旧 OCCT/AST 来源、不准许旧 Wrapper 输出复用，也不代表新完整构建通过。

## D065：真实 Draw 静态入口与提前退出分别验收（2026-10-24）

新增 DrawFactoryFixture 独立可执行消费者；定点输入来自 D062 新实际 Clang 声明/traits，不手写 Factory 的 native 签名。仍走生产 emit/generate 和真实 Foundation/Draw 两个 bridge/程序集。七个 Factory 及 Draw 默认构造、Init、Eval 共 10 成员/10 形式完成 SWIG、native PE、managed IL 及运行归因；Tcl 确认七个命令在注册前不存在、各次调用后存在。C# 0 警告/错误，原生闭包部署和加载路径/哈希一致。

测试仅在独立子进程中执行。先写完整 Factory 调用收据，再调用普通 Dispose，尝试写第二份返回收据；实际子进程零退出，但第二份不存在，真实复现 Tcl_Exit。前一份收据只证明 Factory 调用，绝不证明 Dispose 安全或整个 Draw 模块通过。ordinary owning/finalizer 及复制/Tcl 别名协议仍未解决。首轮父验证误将托管 PE 记录为 native，失败及原输出保留；修正采集范围后新目录完整重试，分别核对托管 artifact 和实际 native 模块。

## D066：维护实际可重跑的完整类别验证入口（2026-10-24）

源码审查发现 Test-RuntimeMemberEvidence.py 仍固定 29/30 计数、未传入当前 fixture 必需的实际枚举 ABI 索引，也只部署两个 Toolkit。此前新类别的 G 盘独立运行证据有效，但该仓库入口已落后于当前源码，不能据旧文档宣称它仍可直接复跑。

入口现在明确要求 --enum-abi-index，核验已有 SDK 配置，固定 OpenCASCADE_DIR 并关闭 CMake package registry，部署 TKernel/TKMath/TKG2d/TKG3d/TKGeomBase。归因必须覆盖当前计划全部成员/形式，另保留 80/81 最低要求，不能随计划缩小而悄悄降低验收；五个实际 Toolkit 路径/哈希仍须匹配所选 SDK。ocw139 通过该仓库入口实际执行 199 项回归（197 通过/2 跳过）、全部 80/81 的 SWIG/native/managed/IL/运行，C# 0 警告/错误。它仍是类别验证，不代替完整生产或 NuGet 消费。p34 已冻结，不含这项验证脚本修订；产品生成规则未变化。

## D067：公开字段按真实表达式和独立拥有者映射（2026-10-24）

Clang 保留具名公开字段的语义类型、静态/位域属性和定义身份；语义字段路径仅含具名声明作用域，不能把翻译单元文件名误当作用域。实际 Clang 分别测量从 const 接收者复制字段与整字段赋值表达式。读取映射 GetField_，允许原生赋值时才生成 SetField_；const/不可赋值字段没有 setter，位域保持原生截断行为。静态字段必须有 inline/constexpr 定义或实际 native data export。与原生方法冲突的访问器名必须显式失败。

值、Handle 和批准容器的读取返回独立包装，保留既有所有者登记与 Dispose 防护；不公开 raw pointer。字段声明与访问器成员分别统计，不以两个访问器冒充两个原生字段。指针、引用、数组、回调及未批准模板/嵌套/匿名聚合字段仍属 FULL-03 待办。

ocw146 保留 208 项生成器测试（206 通过/2 平台跳过）、111 成员/112 形式的 SWIG/native/managed/IL/运行；原 81 形式逐项保留，含 28 个访问器、15 个受支持字段和实际 OCCT BaseDef 四字段/八访问器。真实 Clang 测量 35 个读写表达式，C# 0 警告/错误，五个 Toolkit 来源匹配。ocw141 的错误语义路径、ocw143 的匿名枚举失败及 ocw145 的 C# fixture 名称冲突均保留。完整生产字段索引和剩余字段类别未通过。

## D068：匿名枚举 typedef 保留原生别名，不引入 enum tag（2026-10-24）

p34 的 25 模块 SWIG 生成归因通过后，IVtk native 编译有八条 C2664/C2679：SWIG 为 typedef 匿名枚举产生函数局部 enum tag，使 NCollection_List 的元素身份不同。仅把 SWIG 声明改成 typedef enum 仍实际失败，失败输出保留；不修改上游或 generated 文件。索引现在显式保留 anonymous_typedef，采用真实 C++ 类型别名和独立 SWIG 托管枚举适配，与嵌套枚举使用同一身份桥接规则。

ocw146 重新索引并测量 IVtk_Types.hxx 的三个实际匿名枚举，原生成员值与 ABI 均与 p34 一致；在保留 p34 完整索引上重生成七模块依赖闭包。Foundation 5,141/5,428、IVtk 339/363 成员/形式具有实际 native PE 归因；七个 C# 程序集均构建并完成 IL 归因，保留 gp/math 的两个 CS8981 警告。该旧索引不含当前新字段声明，不代表当前完整生产通过。

ocw147/ivtk-runtime-03 在独立消费者实跑具体与虚接口 GetSelectionModes、两个 SetSelectionMode 形式、原生枚举列表复制/增删端点查询、共享 Handle 与释放保护；归因观察到 IVtk 四成员/五形式，其中两个 GetSelectionModes 形式均执行。54 个实际加载原生库路径/哈希匹配部署闭包。两个父脚本准备错误及各自未运行边界保留在 runtime-01/02。该验证使用直接程序集引用，不是 NuGet 消费，也不是全部 IVtk API 运行覆盖。

## D069：公开嵌套 record 的命名、存储与原生类型身份（2026-10-24）

不再把具名公开嵌套 record 一律排除。索引保存完整 public 可达链，并采集所有访问级别的非静态具名字段及全部基类用于所有权分析；这些内部存储字段不提升为公开 API。字段类型使用同一 Clang SDK 的 semantic canonical identity，缺失身份不能按名称猜测。匿名聚合存储仍标为未证明。当前嵌套普通值只准入由已知独立值子对象组成、真实构造/复制/释放 traits 已测量的类型；含指针、引用、Handle 子对象、未批准模板或需额外 retained-owner 的值仍待专门协议。嵌套 transient 则沿用既有 intrusive Handle 和 owner registry，不直接 delete transient。

SWIG 声明使用内部 C++ using 别名，别名仍精确指向原生 Outer::Inner 类型；不能把 class 作用域当成 namespace，也不新造一个 C++ record。C# 名称由完整原生路径展平并检查唯一性，公开签名和成员 ID 仍指向原始声明。深层嵌套、全局限定名、跨模块参数/返回/继承和嵌套宽枚举都使用同一映射；内部别名不能泄漏为额外 C# 公开类型。声明台账不把 alias 算作新原生类型。

`tools/Test-NestedRecordEvidence.py` 是可重跑的 G 盘独立源码副本入口，要求实际 descriptor 及带自包含成功 SDK inventory 的生产 run。nested-05 实跑七个嵌套类型（六值类型、一 Handle）及一个借用类型的独立静态 facade，SWIG/native PE/managed IL 为 52 成员/53 形式，运行观察为 48/49；本次纳入的全部非 Standard_Transient 原生形式均执行，四个未调用的基础类成员不计运行通过。两个实际 AIS_Manipulator 嵌套 options 的六个字段、fluent 引用返回、复制及父 Dispose 后访问通过；另含深层同名类型、跨程序集继承/Handle、disposed/null 防护和嵌套 64 位枚举。C# 0 警告/错误，15 个 native 加载路径/哈希匹配。

原 111/112 类别在相同生成器与单元测试输入下完整回归通过，214 项单元测试中 212 通过/2 Unix 跳过。首次缺 Standard_Handle.hxx、fixture FILES.cmake、父脚本 CMake 路径转义、漏调四种形式及枚举集合假设的失败均保留。上述是类别资格；p35 冻结早于本节代码，仍需后续完整新索引/traits/生产、包及全模块运行。252 个历史非模板嵌套候选不能据七个类型的定点通过全部计为完成。

## D070：固定数组字段映射到有边界的元素访问（2026-10-24）

固定数组尺寸从 Clang canonical 类型取得，并用实际 std::rank/std::extent 静态断言验证；读取/赋值 traits 测量实际元素表达式，不沿用此前整数组不可赋值的结论。未知、零/超出索引范围的尺寸及指针/引用数组仍待专门映射，不猜测长度。GetField_/SetField_ 使用 Int64 索引，每一维在访问前检查，越界通过 Standard_OutOfRange 转为 ArgumentOutOfRangeException。只读元素没有 setter；getter 返回独立值、Handle 或批准容器的复制。GetField_<name>Extent 是维度查询 helper，不计为额外原生声明；与原生成员冲突必须失败。

arrays-03 的十二个原生数组字段产生 23 个访问器成员，覆盖二维索引、只读/静态 uint64、静态 facade、跨程序集值/Handle/批准容器数组和 Handle 接收者的数组字段。真实 BOPAlgo_MakePeriodic::PeriodicityParams 四个数组的默认值、修改、Clear、复制及原对象 Dispose 后访问均实跑；越界、空/已释放接收者和已释放元素参数被拒绝。全部类别共 77/78 成员/形式完成 SWIG/native/managed/IL，运行观察 73/74，全部选定非基础类形式均执行，原 53 个嵌套类别形式逐项保留。C# 0 警告/错误，15 个实际 native 路径/哈希匹配。未支持的指针/借用数组及完整生产仍待完成。

## D071：可复制构造但不可赋值的值返回（2026-10-24）

arrays-01 的实际 MSVC 编译发现两个 C2280：嵌套 Value 含 const 数组，复制构造有效，复制赋值被 C++ 删除；SWIG 默认局部返回值先构造再赋值，因此失败。保留失败及原只读数组/复制测试，不能删除该场景来使构建通过。

真实 traits 新增 is_copy_assignable 与 is_nothrow_destructible。对于不可复制赋值且析构已测为不抛出的值，显式启用 SWIG valuewrapper，使用构造式临时值封送；不要求一个原生不存在的赋值操作。未证明临时析构安全时不放行该构造式值传递，但可继续使用不复制的引用参数。arrays-03 的 Value、Derived 和 Consumer 三个实际不可赋值类型通过 native/managed/IL/运行。任意复制/分配失败与全部异常边界仍须依完整安全 Gate 验证，此定点结果不代替全量异常审计。

## D072：原资格路径再次缺失时严格刷新证据元数据（2026-10-24）

本轮发现 ocw143 字段索引及 ocw136 迁移资格 fixture/log 路径当前不存在，原因/操作者未证实；arrays-02 的旧路径回归尝试在预检失败，未执行构建。新增 Measure-MemberFixture.py，用保留的 p34 自包含成功 SDK 重新取得实际当前字段语义、traits 和枚举 ABI；新输入下原 111/112 完整运行通过。旧测量和旧资格不补造，不改写历史收据。

新增 qualification_evidence_refresh 收据种类，仅允许完整工具身份、OCCT 源码和所有非证据冻结字段逐项相同，且仅修改 native_input_migrations、freeze_note、qualification_refreshed_at。同样必须绑定真实通过的 SWIG/native/managed/运行及每条命令日志；Python/编译器/SDK/ABI/环境/源码或其他冻结字段变化仍拒绝。它不准许 Wrapper 输出复用，也不跳过当前读取器/traits。专门负例及完整 223 项单元检查通过（221 通过/2 跳过）。

新资格绑定 arrays-03 的 111/112 执行及 p35 已完成的完整当前工具观测。原 A31E8865... 锁保存到 history/win-x64-before-evidence-refresh-20261024.lock.json；旧收据全部保留。当前锁 SHA-256 为 457D670969F19C55619C7E40E39F2801C3DF6FDF82ED2CE55863871F8388A581，工具身份指纹仍 AD8EA2DE...。新增原 Python 迁移的 requalification-02 收据及同身份 native-evidence-refresh-01 收据，分别允许正常核验 B98BBA7A... 第三方输入和 A31E8865... p34/p35 SDK/原始 AST 输入。正常 resolve_build_profile 全部严格检查通过，特性指纹仍 758BFA20...。p35 快照及其旧锁不修改；后续完整生产须重新冻结当前源码。

## D073：值封送本身也必须转译异常并避免多余构造（2026-10-25）

SWIG 的值参数复制及返回包装分配发生在 `%exception` 的 `$action` 之外。marshalling-01 的 output、input、default 三个独立故障子进程均实际退出 3221226505；进入故障前的收据和原始日志保留，不能把仅保护 `$action` 当作完整异常边界。

共享 `ExceptionTranslation.i` 供动作和独立 in/out typemap 使用，值复制/分配各自捕获异常，所覆盖路径的 std::bad_alloc 转为 OutOfMemoryException。全部编译器实测析构不抛出的普通值显式启用 valuewrapper，既支持不可赋值值，也避免 SWIG 在保护区域外先默认构造可赋值值。批准容器显式启用 valuewrapper 并静态断言安全析构；UTF-8 字符串赋值/分配有独立捕获，临时字符串默认构造/析构由静态断言确认不抛出。不修改 generated 或上游源码。

marshalling-03 的真实 SWIG/native/managed/IL 为 88 成员/89 形式，正常运行 84/85，四个未调用的 Standard_Transient 基础成员不算运行通过。四个独立 output/input/default/allocation 子进程各十次循环通过，包括受控分配失败、异常后正常调用及 native 对象计数归零；15 个实际加载文件来源/哈希核验通过，原 111/112 类别与 221 项单元通过/2 Unix 跳过保留。作者目录的 11 个相关源码文件与该资格副本逐字节匹配。完整 p36 准入值槽的析构 traits 审计无缺项，但仅证明 traits，不证明每个导出入口的异常边界。

本项尚未统一 tracked-owner 的异常映射或加入其分配故障注入，也未关闭 UTF-8 全部失败路径、Draw 进程退出/生命周期、回调和完整异常审计。p36 早于本项，且已因缺 VTK 头失败；当前 p34 SDK/AST 来源和原依赖安装树缺失，后续完整生产需要重新建立真实资格。详见 `reports/full-coverage/20261025-marshalling-01/status.json`，不改写原始失败或资格收据。

## D074：缺失依赖从固定源码重建，完成的单项严格复用（2026-10-25）

原 ocwdeps01/03/04 目录及 p34 来源缺失，不能重建历史成功日志或以空目录冒充原输入。新增 Rebuild-LocalDependencies.py、Qualify-LocalDependencies.py 和 Verify-DependencyCandidates.py，在新的 G 盘目录核验完整冻结工具身份，校验官方归档并记录构建前源码清单，重建 Tcl/Tk/FreeType；VTK 原始安装仍在，2,660 文件与冻结的 original_inventory 完全一致，原成功命令/日志与归档实际核验后复制复用。zlib/ANGLE 保留安装全部重验。作者目录仅保留源码、锁、迁移和摘要。

Tcl/Tk NMake 使用实际冻结 SDK 标识；GitHub 归档没有 .git，manifest.uuid 是由上游 makefile 模板和真实冻结提交号生成的构建元数据，单独记录，不取其他仓库的 HEAD。Tk 必须使用匹配 Tcl 私有源码和其构建树，不能仅提供已安装头；复用该源码时逐一核对全部 pristine 文件和版本元数据。CMake 工具路径使用正斜杠，MT 使用 CMAKE_MT。完整保留 SDK 标识、Git 元数据、Tk 输入路径及 FreeType 路径转义四次失败。

同一合成恢复运行可在后续依赖失败前完成部分依赖；只允许按每项独立的成功收据、归档、安装清单、全部命令和输入记录、相同工具锁/ABI 重验复用。合成运行的失败不会被改写为通过，未完成单项必须重建；改动或失败的单项明确拒绝。归档越界、链接、多根目录、大小写碰撞、安装漂移和失败命令复用有负例。当前 231 项生成器/恢复检查中 229 通过、2 Unix 跳过。

独立普通 C++ 资格程序实际通过 Tcl/Tk 8.6.16 初始化/隐藏窗口生命周期、Unicode 经 UTF-8 的 zlib 往返、错误后恢复，FreeType 2.13.3 创建/释放及 VTK 9.3 数据/渲染对象创建；未调用实际 Render，不声明物理渲染通过。57 个 native 资产隔离部署、41 个实际加载文件位置/哈希匹配。首次资格编译的 Tk/X11 宏污染失败保留，修复为先解析 C++ 头并使用常规 Windows 宏隔离，未修改依赖源码或屏蔽编译警告。

随后在独立元数据目录按冻结 OCCT 源码全清单运行正常 resolve_build_profile，桌面/GLES 的归档/安装/构建收据/迁移资格/许可证全部严格通过，才晋升两个新依赖锁；旧锁保存至 history，迁移见 20261025-dependency-rebuild.json。工具锁和 OCCT 基线未改变，官方正式版重新查询仍为 V8.0.1。该迁移只证明依赖输入与选定行为；不授权复用缺失 p34 SDK/AST，不证明 Wrapper 全量生成、编译、打包或运行。下一完整生产从当前源重新取得 SDK 和 AST。

## D075：带所有权登记的值复制及输出获取使用统一异常转译（2026-10-25）

ownership.py 的专用值 typemap 覆盖了 D073 的通用 SWIGTYPE 映射，但仍将全部 std::exception 转为 ApplicationException。owner-fault-02 用真实生成、原生编译和 .NET 调用复现：构造登记正确转为 OutOfMemoryException；输入复制、输出复制和输出 owner-policy 获取的 std::bad_alloc 却均为 ApplicationException。三个错误结果及此前漏链接诊断属性的 fixture 编译失败保留。

另在 owner-fault-09 实际复现四条路径的 OCCT Standard_OutOfMemory 被共享基类规则错转为 InvalidOperationException；共享转译现在先识别该原生内存异常并转为 OutOfMemoryException，四个失败收据保留。输入复制改用共享 OCCT_AUTO_CATCH，输出先在内部 catch 清理尚未发布的复制对象再重抛，由外层共享规则区分内存、OCCT 及普通 C++ 异常。不修改 generated、上游源码或 native 登记实现，不加入产品故障注入入口；构造登记路径保留原实现。返回包装只有复制和所有权获取均成功才发布。

新增独立 Test-OwnerFaultEvidence.py 和 OwnerFaultFixture，调用实际生产 _value/_namespace/typemap/trace 规则。最新 owner-fault-10 的 11 成员/11 形式有 SWIG、native PE、独立托管库 IL 及每种模式的运行归因；四条路径分别测试 std::bad_alloc、Standard_OutOfMemory、Standard_OutOfRange、std::runtime_error，共十六个独立子进程模式、每种十次（合计 160 次）。每次检查错误类型、后续正常调用、幂等 Dispose、已释放参数、源先释放后的复制值，以及 native 值/登记 proxy/identity/非空保留 owner 引用/实际 Standard_Transient owner 存活数，最终全部归零。C# 0 警告/错误；231 项当前生成器检查中 229 通过、2 Unix 跳过。早期空 owner 的正向资格及 Ninja 相对路径读取失败也独立保留。

诊断输入为活动 p37 已实际产出的 TKernel DLL/import library 与 Ninja 测得的 159 个编译头，全部哈希绑定并在结束时复核；不将部分 Toolkit 当作成功的全 SDK，不复用缺失 p34 来源。p37 源码冻结早于本项，继续保留其真实结果，不能据它验收 D075。p37 全 SDK 随后完成真实编译、安装和完整清单，最新源码原 111/112 已全部运行通过；嵌套/固定数组/值故障类别保留 88/89 编译、84/85 运行、四种故障模式及 15 个实际加载来源核验。首次入口误要求整个 Wrapper 运行已终止的失败保留；现在仅在真实上游 build/install exit 0 和完整 SDK 清单匹配后允许活动的 Wrapper run。最新 Wrapper 全量生产及包消费仍待完成。

本项只关闭上述复制/owner-policy 获取的定点异常类别。实际 registry allocator 失败回滚、guard 刷新与返回发布顺序、UTF-8 全部失败路径、Draw 生命周期、回调和全部异常审计仍未完成；十一项 synthetic 成员不计为新的 OCCT 公共 API 覆盖。详见 `reports/full-coverage/20261025-tracked-faults-01/status.json`。

## D076：动作结束时完成所有权刷新，再发布返回值（2026-10-25）

owner-refresh-01 用实际生成/双侧编译的 fixture 复现两种泄漏：输入 guard 析构发生在 out typemap 或构造结果发布之后，刷新失败使 C# 没有收到已分配的 owning 结果。动作异常与刷新异常同时出现还重复设置 SWIG pending exception，触发子进程异常退出。失败日志及计数保持不变。

生成的输入 guard 现在只登记调用 frame，析构只移除 frame；OwnerCallScope 在 native 动作之后、out typemap 之前显式刷新全部当前调用参数，包含动作异常路径。嵌套调用按上下文隔离，不重复刷新。普通值构造使用专门异常规则，刷新失败清理仍具有实际类型的 raw pointer；Handle Create 返回值保留普通值封送。显式构造的原生声明、member/binding ID 和 trace 保持，隐式复制/default 构造及嵌套别名也采用构造清理规则。析构允许失效代理释放，删除后 guard 不访问已解除登记的存储。

刷新失败将登记的共享 identity 标为失效，保留旧 owner 到释放；接收者/引用在动作前检查，值参数在复制前检查，新的同 identity 别名也拒绝登记。不能假设失败后新 owner 已成功保留，所以不允许继续访问这些 native 对象。两个异常合并保留原始原因，单个异常沿共享类型映射转译；固定缓冲区不为消息另行分配。owner-refresh-02 又复现 MSVC rethrow 的 catch 内 what() 指针在离开 handler 后失效，现于 handler 内复制到缓冲区，原两个错误消息收据保留。

owner-refresh-03 实际通过 15 成员/15 形式 SWIG、native PE、managed IL，32 种故障模式各十次（320 次）；包括构造/输入/输出/owner 获取、值/构造/标量刷新、动作与刷新双重失败，各配 std 内存不足、OCCT 越界、普通 C++、OCCT 内存不足。失效代理的接收者、值参数与复制构造在 native body/copy 前拒绝，显式释放幂等且全部 native/registry/owner 计数归零，正常错误不误将成功刷新的代理失效。

真实 OCAF/Handle 的 native 11 场景各 10,000 次通过：标签修改到新 Data 后故障，释放新 Data 形成真实悬空存储，RequireValid 在读 native 标签前拒绝，标签释放安全并释放旧 owner；共享 Handle 的既存/新别名同时拒绝，嵌套调用仅刷新自身 frame。此 native fixture 未采集实际加载路径，不能宣称该项已作模块加载审计。原 111/112、嵌套/数组 88/89 编译、84/85 运行及四种值故障回归通过；嵌套 fixture 的 15 个实际加载路径/哈希匹配。owner-refresh-05 仅新增两个单元，233 项中 231 通过/2 Unix 跳过，全部产品和运行 fixture 源码与 owner-refresh-03 逐字节相同。

p37 已结束，包含较早的 D073/D074，不能验收本项；其完整 SWIG 108,265/115,067 通过而 Topology 因未导出的 BRepGraph_UsagePath::IsEqual 链接失败。实际 registry allocator、UTF-8 全失败路径、Draw、其余 API 及最新完整生产仍未关闭。证据见 reports/full-coverage/20261025-owner-refresh-01/status.json 与 p37-result.json。

## D077：未导出的真实原生实现单元由唯一 bridge 编译（2026-10-25）

p37 的完整 SDK、索引和 25 模块 SWIG 已完成，但 Topology 的内联 operator== 最终调用 BRepGraph_UsagePath::IsEqual，TKBRep 没有导出其符号；HashCode 同样已有真实 .cxx 定义但没有导出。该问题不能通过把内联 API 标为已实现或悄悄排除来解决。

新增 native-definitions.json 和严格解析器，仅允许审核过的完整原生实现单元：源文件必须列在实际发现 package 的 FILES.cmake，原头文件及 .cxx 的 SHA-256 必须匹配；原生声明签名、MSVC symbol、访问级别和缺失导出状态必须逐项相同。上游开始导出、源码漂移、重复单元/归属、声明身份或 package 改变均要求重新审查。全部 recipe 校验后才改变准入，失败不部分放行。生成时再次核对并逐字节复制到独立 native-sources/<Module>，由正常 modules.cmake 唯一编译进所属 bridge，并保存来源清单。

本项没有修改 OCCT 原文件、没有另造算法实现、没有伪造 Toolkit 导出或额外 DLL，也没有将私有声明变成公开 API；原 source 与许可证保持。索引中的缺失原生 export 仍为真实历史输入，准入层单列 bridge_source_definition。实际编译/链接与行为资格仍是独立必需步骤。

native-definitions-03 使用 p37 实际 Clang 记录和完整成功 SDK，真实生产 emit/generate/native plan 编译两个 bridge 和两个程序集。9 成员/9 形式完成 SWIG/native PE/managed IL/运行，其中 8 个 OCCT 成员及一个仅供应非空路径的 synthetic helper；原 IsEqual/HashCode/operator== 都实际调用。10,000 次包括空、一/二步哈希、相等/不同长度/不同末步、复制、源先释放及 Dispose 防护，3 个实际加载路径/哈希符合部署闭包，C# 0 警告/错误。238 单元中 236 通过/2 Unix 跳过。首次 fixture 漏 All 元包配置的 StopIteration 失败保留，产品修复未改变。

本项只证明该真实实现单元；其余不导出或缺失定义的 API 仍逐项待办。p37 原始失败不改写；最新 D076/D077 必须通过后续完整生产及包/全模块运行。证据见 reports/full-coverage/20261025-native-definitions-01/status.json。

## D078：下标运算符保留 const/mutable 入口及安全结果策略（2026-10-25）

operator[] 不再因运算符类别整体排除。C++17 的单参数实例成员按实际身份生成命名方法；const 为 OperatorIndex，mutable 为 OperatorIndexMutable。C# 没有接收者 constness，使用不同名称保留可能具有不同行为的两个原生入口，不能让旧重载去重规则默默丢弃 mutable 形式。每个原生声明/selector/trace 仍独立归因；枚举与整数索引沿用真实 ABI 与重载规则，不把索引转换为猜测的长度/指针。

返回沿用既有类别所有权：标量复制，值/容器独立复制，Handle 共享包装；引用结果不向 C# 暴露可写 native 别名，父显式 Dispose 后结果仍可用。原生 mutation 和 bounds/error 行为由实际方法决定；没有通用长度时不捏造边界。raw pointer、不可复制借用结果、排除类型、右值接收者和无效 C++17 成员身份仍待专门协议，不能因新增名称直接放行。

新增实际 Clang fixture 与 Test-SubscriptEvidence.py，选取原生 record/enum/traits/字段/链接身份后走生产 emit/generate/native plan；包含跨程序集值、const/mutable 不同行为的普通值、intrusive Handle 的值/共享/null 返回和高位 uint64 枚举。真实 Graphic3d_FrameStatsData/Tmp 的四个下标形式测试 counter/timer 重载、64 位 counter、default/reset/copy 和源先释放。诊断用 Foundation/Geometry 分组不作为生产模块归属或包验收。

subscript-03 的全部 21 成员/21 形式经 SWIG、native PE、managed IL 和 10,000 次运行归因通过；5 个实际 native 加载位置/哈希与本轮闭包一致，C# 0 警告/错误。源代码与资格副本逐字节对应；240 单元中 238 通过/2 Unix 跳过，原 111/112 回归通过。subscript-01 的 factory 表示方式假设错误、subscript-02 漏调一个已选构造的归因失败保留；最终补齐构造及已释放输入参数场景，没有减少必测成员。

p38 冻结早于本项，仍在正常完整生成，不能据它验收 D078。公开 owner/元素类型缺项、其余模板/指针/借用/回调/Draw/backend 以及包和全模块运行继续待办。证据见 reports/full-coverage/20261025-subscripts-01/status.json。

## D079：真实 registry 分配器失败须同时检验回滚和 C# 异常（2026-10-25）

D075 的 policy 人为抛异常不能证明 unordered_map/vector 自身的分配回滚。新增独立 AllocationCases.cxx，仅在测试可执行程序替换普通 operator new，链接未经修改的生产 BindingOwners.cxx，不用替代登记器、不添加产品测试开关。先实际测量各操作的分配次数，再逐点失败，不能凭硬编码次数宣布触达真实分配。

五个实际场景为新 label 登记、相同 attribute identity 的新 proxy、保守 owner 并入、已修改 Handle 的 identity 切换和调用帧 owner 并集。每个测得的分配点各 10,000 次，合计 120,000 次；逐步检查失败不发布半个登记/owner snapshot、不丢旧 Data、新 Data 引用不泄漏、真实刷新失败使代理失效，以及后续正常调用。并通过实际更大的 bucket 分配失败检查 identity/proxy 两张表扩容的回滚和恢复。冷启动先在全新进程测得五个真实分配点，再分别在五个全新进程注入并重试静态初始化，不以已暖机的表代替冷启动。全部登记计数和相关 Data 引用最终恢复基线，原生命周期 11 场景各 10,000 次保留。

另外扩展 OwnerFaultFixture，仅诊断 DLL 替换 operator new，fixture policy 先提供真实非空 owner snapshot，再启用登记阶段故障；生产 registry/typemap/异常规则均未修改。map 第一/第二个实际分配分别通过 C# 普通构造、复制构造、值输出包装六个模式各十次。全部实测为 OutOfMemoryException，未发布结果正确释放，原 source 继续可用，真实 owner/值/登记最后归零。17 个成员/形式完成 SWIG/native PE/managed IL 和每种模式的运行归因；原 32 种失败模式全部保留，总计 38 模式/380 次。两个实际 native 路径/哈希核对，C# 0 警告/错误；240 单元中 238 通过/2 Unix 跳过。

registry-alloc-01 的 fixture lambda decltype MSVC 编译失败、registry-alloc-04 漏调已选 Reset 的归因失败保留，最终补齐调用，未减少必测成员。NativeOwnership 的故意始终抛出析构产生 C4722，原 warning 保留且该生命周期用例实跑通过，没有全局压制；native fixture 未采集实际加载路径，该限制单列。Allocator 定点通过不代替 UTF-8、Draw、回调、所有公开 API 或最新完整 Wrapper/包/平台 Gate。证据见 reports/full-coverage/20261025-registry-allocator-01/status.json。

## D080：UTF-8 使用显式字节长度，错误消息与失败清理同样需要实跑（2026-10-25）

实际 SWIG/.NET 复现 std::string 输出在内嵌 NUL 处截断、输入拒绝 NUL、非法 UTF-8 被静默替换为 U+FFFD，原三项失败保留。std::string 现在使用 8-byte little-endian uint64 长度及精确 UTF-8 字节的 packet；输入为一次 CLR byte[]，native 在异常保护内按长度复制，输出一次 malloc，managed 严格解码且 finally 释放 packet 基址。长度与分配溢出有明确检查，不依赖指针对齐、ANSI 或 Windows long 宽度。const/mutable std::string 引用结果复制为独立字符串；mutable 引用参数尚无 in/out 协议，继续待办。char* 及实际 C-string OCCT 构造 adapter 在 native 前拒绝 NUL，避免静默截断。

异常回调复用 SWIG 原注册入口和 pending 状态，但消息及参数名 delegate 显式 LPUTF8Str，静态引用保活，保留原异常类型/inner exception。真实系统 ACP1252 下中文/日文/emoji 消息与参数名在 GC 后仍正确。OwnerCallScope.Complete(current_exception()) 后显式 throw，使编译器不能推断的跨 DLL 异常路径不会落到未初始化返回；三条 catch 同步修改，无警告压制。

测试 fixture 替换普通 new/delete，并仅改自身 DLL 中两个已核验原目标为 UCRT 的 malloc/free IAT 槽，所有正常操作仍转发实际 UCRT，不引入产品故障开关。早期定义 __imp_malloc/__imp_free 的 LNK2005 失败保留，未使用 /FORCE。utf8-fault-05 的 13/13 SWIG/native PE/managed IL/运行归因含两个实际 OCCT Length，其余 synthetic；编码 adapter 另实跑，不虚报原 API 数量。正常 10,000 次及十一种实际分配失败各十次、共110次均通过，精确观察失败分配点、OutOfMemoryException、恢复和零存活；七种非法 UTF-8、非法 UTF-16/null/超大长度等通过。两个实际 native 路径/哈希匹配，C++/C# 零警告/错误。

原111/112、tracked17/17的38种故障、nested88/89编译及84/85运行和四种值故障、D077原source-definition9/9及10,000次回归保留；241单元中239通过/2 Unix跳过。全部产品/测试/工具输入与资格副本哈希一致。该 packet 是内部 wrapper ABI 变化，全部模块、两侧程序集和包必须同时重新生成编译，不得用 p38 或旧包验收当前源码。p38 已终止：25模块生成108,267/115,069通过，Mesh私有实现缺少导出导致链接失败，原警告/失败均保留；全量生产、Draw、其余API、包与运行仍开放。证据见 reports/full-coverage/20261025-utf8-01/status.json 与 p38-result.json。

## D081：公开内联入口所需的私有实现使用冻结原始源码范围（2026-10-26）

p38 的三项 Mesh LNK2019 是公开 operator() 调用未导出私有定义。不能排除公开入口，也不能整份编译含已导出构造/析构/RTTI 的实现单元。按实际 TKMesh Clang 上下文解析原 cxx，精确核对 mangled symbol、私有签名、public inline roots 及原始字节范围；以完整源码/header/range SHA256 固定十一处私有定义，必要的原 license/include/匿名 namespace 支持保留。normal source-definition recipe 仍只准入公开方法；private slice recipe 完全不改变 API 准入，异常/漂移/重复归属均原子失败。输出只加确定性 #line 指令，不修改算法、上游源或对象布局。

mesh-closure-10 实际通过12/12成员/形式，其中四个真实公开 operator()、八个诊断初始化/观察 helper；10,000次实际直线边离散并核对端点、普通方形无交叉和bowtie两边交叉、按索引/Handle修复真实UV缝隙、释放接收者及参数拒绝，12个实际加载路径/哈希、context存活归零，native/managed零警告。测试专用显式模板实例化取得私有成员指针，只用于原算法初始化，不进入产品生成输入。Parameters为静态只读，原checker完整基类析构后才释放模型holder，避免fixture本身借用数据悬空。

03缺manifest、04缺真实IMeshData alias/测试size_t窄化、05缺MinSize的原tessellator失败、06/07模型先于checker base析构的访问冲突全部保留。最终保留原行为断言，未删用例。原111/112和D0779/9回归、245单元中243通过/2 Unix跳过。该资格仅在有效初始化上下文证明原公开入口及原实现闭包；任意构造参数引用/borrowed storage生命期仍开放。最新全部生产/包和全模块运行必须另验。证据见 reports/full-coverage/20261026-mesh-closure-01/status.json。

## D082：宏定义匹配原始头，其他上游警告逐项保留（2026-10-26）

p38有38,480项C4701、509项C4996、两项C4005及一项C4267，原日志不改写。D080的显式throw已修C4701控制流，仍需全量重编译确认。实际产品configure_bridge在WIN32_LEAN_AND_MEAN无replacement参数时，MSVC默认值1与pristine WNT/OpenGl头中的空replacement冲突；现显式设置空replacement。两份真实头分别以正常原始source include路径编译，旧配置精确产生两项C4005，新配置零警告。第一次fixture仅使用imported external W0头未复现，错误资格被拒绝并保留，未压制警告或修改上游。

509项C4996对应用户要求覆盖的deprecated上游公开API，原调用和诊断保留，报告逐消息登记，不能靠排除或全局禁用宣称零警告。C4267位于原始TCollection::NextPrimeForMap从NCollection_Primes的size_t返回int，当前未修改原算法/语义，后续仍需兼容设计与验证。本项只关闭两项宏冲突，不关闭全部原生warning或覆盖Gate。官方GitHub latest于2026-10-26重验为正式V8.0.1，响应及SHA保存。证据见 reports/full-coverage/20261026-native-warnings-01/status.json。

## D083：可变 std::string 引用使用唯一拥有的原生字符串对象（2026-10-26）

std::string& 参数使用 Foundation 唯一拥有、SWIG生成的 Utf8String 对象；该对象直接拥有原生 std::string，C# Value/Get/Set 使用 D080 严格长度协议。各模块通过%import/internal getCPtr使用同一对象，不开放任意IntPtr构造。相同参数对象保留C++别名，异常前已经发生的修改保留，不在 owning native 结果发布后再分配copy-back缓冲。构造参数无pre/post临时生命周期，复制独立、Dispose幂等及GC/finalizer按普通owning proxy处理。const/value参数仍为string，返回引用仍复制；托管重载签名单列Utf8String，两个原const/mutable入口均保留。helper唯一归属和元数据单列，不混入OCCT原始成员分母。存储传入引用的其他对象生命期仍属borrowed-storage待办。

原完整索引中的两个公开std::string&参数为ViewerTest_CmdParser::Arg；该类相关实现未导出。按D077规则冻结原始ViewerTest_CmdParser.cxx完整单元并唯一编译入Draw bridge，精确身份开放构造/AddOption/Parse/四个Arg的源链接；Parse仍因argv指针不准入，fixture仅为真实Arg准备合法原生argv，不假装完成指针类别。其他未审核方法仍未准入，不把整份source存在算作它们已支持。

mutable-string-08通过19成员/21形式，其中六个原OCCT成员与十三个synthetic，实际两个输出Arg和两个值返回Arg均调用；10,000次含const/mutable重载、同/异对象别名、构造/复制/异常前修改、Unicode/NUL、非法native UTF8拒绝并恢复、非法UTF16/空/已释放参数。四个实际加载来源匹配，native/managed零警告。测试独立CMake计划为两diagnostic bridges链接共享分配控制器与普通new/delete override，原UCRT兼容指针和固定表处理跨DLL释放；产品无测试开关。六类操作实测十一分配点，逐点十次共110个真实bad_alloc均转OutOfMemoryException，未发布owning结果和跟踪分配归零，恢复通过；64个abandoned buffer实际GC/finalizer释放。诊断trace自身会分配，故先完成正常成员归因，再关闭trace测量故障，不冒充全部OCCT allocator/全局泄漏检查。

首次fixture省略DRAWEXE executable元数据导致LNK1181，第二次仅抛异常成员无成功动作归因，失败都保留；最终补齐真实元数据和成功分支，原异常断言/分母不减少。原111/112、D08013/13及110故障、Mesh12/12、D0779/9回归，246单元中244通过/2 Unix跳过。p39冻结早于D083，只能验证旧源码；后续全部模块/包须新轮验证。Draw、复杂存储、其他类别、backend/包和全模块运行仍未完成。证据见 reports/full-coverage/20261026-mutable-strings-01/status.json。

## D084：审核过的标量指针使用生命周期受控的原生 view（2026-10-26）

指针返回仅按精确声明、符号、头文件哈希、元素类型、const权限和固定长度/原始长度accessor合同准入。首批实际OCCT入口为gp_XYZ::GetData/ChangeData，长度3；Foundation唯一拥有DoubleBufferView/UInt64BufferView，其他模块%import。view不复制数据、不公开任意IntPtr，不缓存可能失效的指针；每次读写先查owner token及原owner registry状态，再调用原accessor/长度。负长度、null、越界和只读写入明确失败。首期仍不承诺同对象调用与Dispose并发安全。

生成器为参与合同的类型和实际公共继承路径登记root/base地址，包括非零offset；Handle包装身份与底层transient身份不混同。构造/值返回注册失败须回滚全部已插入alias并删除未发布对象，删除前先使token失效。相同native地址的新对象取得全新token，旧view不会复活。C# view保留root CLR owner，Share扁平保留同一root，view Dispose释放该引用；父对象显式Dispose仍立即使全部view失效。

buffer-views-05完成33成员/34形式，其中6原OCCT成员、27synthetic，10,000次实际坐标/动态vector/只读/继承/地址复用及GC行为通过。八场景实测39分配点，每点十次共390个真实bad_alloc，异常转译、回滚、恢复及最终owner/alias/token/跟踪分配归零通过；非零offset场景亦包含真实失败。四个实际native加载路径及哈希匹配，C++/C#零警告。分配控制器仅由diagnostic CMake计划链接，产品无故障开关；不把wrapper分配测量当成所有OCCT allocator或全局泄漏证明。

四轮失败保留：单元fixture缺type_policy、const owner/size_t解析宽度、C#字面量/接口、最后SignedOwner.Size仅内部调用导致归因不全。最终增加原成员真实调用并保留全部异常断言和分母。原111/112、D083可变字符串、D080 UTF-8全故障、Mesh、D077及owner刷新/registry回归通过，250单元中248通过/2 Unix跳过。p39早于本项，其他指针/borrowed storage/Draw、Rendering、backend/全部模块包及运行仍未完成。证据见 reports/full-coverage/20261026-buffer-views-01/status.json。

## D085：不可访问嵌套析构的真实源码闭包与公开类型分离（2026-10-26）

p39的public隐式OpenGl_GraduatedTrihedron复制需要private Axis存储的未导出析构。原始cxx在Clang确认的range中为默认析构定义。生成器索引独立保存implementation_records，含enclosing type、nested access、header/module及真实native symbol/linkage；不进入公开records、traits探测或C#类型/成员分母。raw AST复用仍重新解析当前生成器规则，不能用旧结构化索引缺少private类型的结果代替本轮证据。

private_nested_destructor_slices仅接受精确private嵌套身份、public析构声明、缺失安装导出、外层实际copy trait及已导出构造/析构根。完整原文件、头文件和每段源码哈希冻结。仅编译原license/include preamble与Clang定位的析构定义，保持原默认析构语义，不编译外层完整cxx，不开放private API。Clang给defaulted declaration的range停在括号，资格入口同时核验其explicitlyDefaulted和紧随的原始default分号尾部，再保留完整原字节。编译对象的唯一外层相关定义是缺失的Axis complete destructor，没有重复外层构造/析构/Render/RTTI。

nested-closure-05用实际原头和OpenGl_Element base经Clang/traits/真实SDK导出、SWIG、双侧编译、IL与运行归因。7成员/7形式中四个原OCCT声明和三个fixture helper；实际C#隐式copy构造另有直接执行，但不冒充显式原声明新增分母。10,000次构造、复制、基类虚调用、owning return、原DumpJson及源先释放通过，已释放copy参数在C#拒绝。七个实际native加载来源及哈希匹配、双侧零警告，253单元中251通过/2 Unix跳过与原Mesh12/12闭包回归。诊断setup类型错误、fixture漏base导致未生成实际类、错误地在显式声明归因中查隐式helper的失败全部保留；最终恢复真实base并直接验证helper/运行，未伪造归因。

本项未初始化GL资源，不证明GPU渲染、初始化后资源复制、全部内存故障或全模块生产通过。p39早于D083–D085，下一完整源码须重建全部Wrapper；Draw、其他API/复杂存储、backend/包消费和全模块运行仍开放。官方最新正式版在2026-10-26重新查验为V8.0.1。证据见 reports/full-coverage/20261026-nested-closure-01/status.json。

## D086：审核过的 counted UTF-8 argv 在调用期间借用（2026-10-27）

真实 ViewerTest_CmdParser::Parse(int,const char* const*) 的原始实现按 argc 读取并复制字符串，不保存输入指针。按头/实现文件哈希、原声明和MSVC符号冻结仅调用期间借用的合同；不从双指针形状推断可变、保存或其他未知生命周期。Foundation唯一拥有 Utf8Arguments，严格UTF-8编码并拒绝内嵌NUL，调用时检查有符号计数与实际元素数，重建该前缀的以null结束的临时指针数组，在原生调用完整表达式内保持有效。保留原计数和原异常/部分修改语义，不公开任意指针。列表复制独立；空或已释放对象在托管端拒绝。首期不承诺同对象并发修改或Dispose。

argv-01实测12成员/14形式，其中7个实际Parser成员含Parse和5个fixture helper，10,000次原Parse/UTF-8/前缀/边界/异常/释放，7类22个真实分配点各十次共220失败，64个abandoned lists实际GC/finalizer，跟踪分配归零、四个加载来源匹配，双侧零警告。诊断allocator只覆盖实测wrapper普通new分配，非所有OCCT分配。原111/112和D083可变字符串20/22（包含新真实Parse）回归，256单元中254通过/2 Unix跳过。p40早于此类且已失败；存储或可变指针数组、Draw解释器生命周期、全量生产/包和运行仍待完成。证据见 reports/full-coverage/20261027-argv-01/status.json。

## D087：跨模块私有析构闭包由唯一 bridge 导出（2026-10-27）

p40完整SWIG生成通过、Rendering bridge已链接，但D3DHost使用同一OCCT值类型时，本地生成的copy需要原始private Axis的complete destructor；D085仅定义于Rendering object，尚未从该bridge导出。为避免每个消费者重复编译上游定义，native-definitions规则现允许对已审核的单一定义声明精确link_exports；符号必须匹配原Clang声明及其经MSVC析构ABI规则认可的complete符号，重复、非所属、漂移或非法名字拒绝。Rendering target以精确link选项导出唯一实现，其他bridge按原有无环程序集依赖图链接对应native bridge，并保留Foundation依赖。新增native符号用于模块间实现闭包，不生成私有C#类型，不把隐式copy伪装成显式原API成员。

bridge-exports-01以真实OpenGl_GraduatedTrihedron/base、真实源/头索引和原始默认析构范围构建Foundation、Rendering与D3DHost三个独立bridge。COFF仅有Axis complete destructor外层相关定义；Rendering的PE包含唯一导出，D3DHost PE实际导入它且自身不导出，真实C#跨程序集copy/value return在源先释放后仍可用。8成员/8形式、10,000次无GPU运行，8个native加载路径/哈希一致，双侧零警告。原Mesh闭包12/12和D086 argv12/14及220次分配失败回归，260单元中258通过/2 Unix跳过。p40冻结图25个模块、143条依赖均有目标，但该图核验不是当前源码全量编译。GPU资源初始化/复制、所有其他模块native/managed/package/runtime仍待独立验证；p40失败日志保留。2026-10-27官方最新正式版重验为V8.0.1。证据见 reports/full-coverage/20261027-bridge-exports-01/status.json。

## D088：精确审查的自有字符串可作为独立嵌套值子对象（2026-10-27）

此前嵌套值递归存储检查把所有指针字段视为借用，导致包含TCollection_AsciiString/ExtendedString的类型被排除。两者原始复制构造分别分配并复制非空字符数据，析构释放自有存储；空状态使用共享空哨兵。新增owned-storage合同，精确冻结头、完整实现、完整字段与类型、原生复制/析构符号和实际安装导出，要求实测copy/assignment/delete/nothrow destruction traits。只有经该合同验证的具体类型作为递归子对象才可视为独立；其余原始指针、引用、Handle和不完整模板继续逐项拒绝。禁止把一般指针形状推断为拥有关系。

owned-strings-04完成实际OCCT UTF-8/UTF-16字符串、真实Graphic3d_ShaderObject::ShaderVariable和合成UTF-16嵌套值，26成员/27形式中18原OCCT、8fixture，10,000次构造/字段赋值/副本独立/原owner先释放通过。三场景实测4个wrapper普通new分配点各十次，共40个真实bad_alloc及恢复通过；诊断allocator不覆盖OCCT DLL内部分配，不能宣称全局泄漏检查。未审核的合成int*嵌套值保持排除；4个实际native来源/哈希匹配，双侧零警告。原嵌套值88/89编译、84/85运行及四个故障模式、原111/112回归，263单元中261通过/2 Unix跳过。

对p40冻结完整索引执行当前desktop策略分类，7个以前排除的类型进入可准入，分属Topology3、GLTF1、OBJ1、PLY1、Visualization1；另5项仍因其他存储而排除，包括AxisAspect的NCollection_Vec3<float>，无新排除类型。此结果不证明实际SWIG/两侧编译或运行。desktop/GLES配置均将两种字符串列为required index并要求已审核buffer/argv合同；GLES构建/运行未执行。p41早于本项，待p41终态后按最新源码重建全部Wrapper；Draw、其他API、backend、包及全模块运行仍未完成。证据见 reports/full-coverage/20261027-owned-strings-01/status.json。


## D089：精确内联标量模板存储资格（2026-10-27）

仅对头文件哈希固定的 NCollection_Vec3<float>，使用实际 Clang specialization AST 核验唯一 float[3] 字段、无基类和 trivial copy/standard layout/trivial destructor，并通过 static_assert 核验布局；资格证据必须重新核对，其他模板和借用指针不自动准入。此合同只审查作为嵌套子对象的独立存储，不代表完整模板公开 API。真实 Graphic3d_GraduatedTrihedron::AxisAspect 及 fixture 经 SWIG、native/managed 编译、成员归因和运行：35 成员/46 形式、10,000 次、三个 wrapper 分配点共 30 次故障及四个实际 native 来源通过。265 生成器单元通过、2 跳过；自有字符串 26/27、嵌套值运行 84/85、原 111/112 回归通过；资格与回归副本只在状态文档不同。完整索引分类和全量生产、包及全模块运行未执行。p41 早于 D088/D089，不能充当本次全量资格。证据见 reports/full-coverage/20261027-inline-template-01/status.json。

D089 对冻结 p40 的 5,947 类型索引执行桌面策略对比，D088 保持开启，单独切换 Vec3<float> 合同：排除数 650 至 649，仅 AxisAspect 新准入、无新排除；分类不代表全量生成/编译/运行。后续在真实 Clang 上额外观察 Vec2<int>/Vec2<double> 独立标量存储，假设策略下六个 Visualization 和一个 Draw 类型可准入，尚未加入生产配置，也未验证这些类型的实际包装；首个对比脚本转义失败保留，修正脚本独立运行。详细证据见 reports/full-coverage/20261027-inline-template-01/status.json。


## D090：精确二维内联标量存储与真实嵌套记录资格（2026-10-28）

在D089同一规则中加入头哈希固定的Vec2<int>/Vec2<double>，每轮实际Clang验证唯一标量数组、布局与复制/析构traits；qualify重新解析已哈希绑定的AST，拒绝伪造摘要配合重新计算哈希的指针AST。六个AIS输入记录和IVtkWinParams的真实构造、公开标量字段读写、原生向量内容复制、源先释放及已释放参数拒绝均实跑。IVtkWinParams仅在诊断程序集移至Visualization，生产所有者保持Draw；fixture访问向量的helper单列，不冒充已开放的Vec2字段或全部模板API。

vec2-06资格88/99（71原OCCT、17辅助）、10,000次、6个wrapper分配点共60故障及四个实际native路径/哈希通过，双侧零警告。原自有字符串26/27、嵌套值88/89编译与84/85运行、原111/112回归，266单元/2跳过通过，测试副本和作者代码完全相同。p41冻结完整索引策略对比只额外解除七类型、无新排除；分类不替代全量生产。首次缺头上下文、缺Draw/VTK链接上下文、系统SDK丢失及隔离启动环境缺APPDATA等五次失败保留。外层Windows os.execv启动器曾提前返回，资格仅依据真实checks终态及命令/成员归因，后续启动器等待真实subprocess。

## D091：同版本官方SDK隔离恢复，新工具候选尚未晋升（2026-10-28）

系统共享.NET目录缺少10.0.402并出现10.0.403，原因/操作者未证实。按官方10.0 releases元数据和SHA-512下载10.0.402 ZIP至G盘独立安装；global.json仍严格固定10.0.402。descriptor-04使用隔离SDK，D090及回归已实跑。完整采集表明dotnet宿主/SDK库存变化、Cxx帮助输出新增D9007但二进制未变、Windows SDK新增555文件且无旧文件移除/变更。当前不自动判定历史native等价，不放宽既有复用Gate。新工具候选在G盘单独冻结，作者生产锁未变；依赖源/构建/运行和严格资格完成后才晋升。新依赖重建已实际启动，阶段和未重建VTK/zlib/GLES边界必须逐项记录。官方最新OCCT正式版同日重验为V8.0.1。证据见reports/full-coverage/20261028-vec2-01。

D091首个新候选在作者C盘采集，cxx /?出现D9007；在真实G盘独立源码上下文查询则无该提示。依赖首轮严格校验因此失败，尚未编译；两轮观察的可执行文件/SDK库存均一致，只有version_output不同。candidate-toolchain-02直接绑定真实G盘的完整观察，不删除或规范化该诊断；第二个依赖run独立启动，原候选/观察/失败保留。所有实际编译和依赖Gate仍需成功收据。


## D092：剩余依赖以当前工具重新构建，运行和完整生产独立验收（2026-10-28）

新增Rebuild-RemainingDependencies入口。VTK/zlib从冻结官方归档重新提取；ANGLE从原已哈希绑定的完整prepared-source审计复制原始源码及既有vcpkg/WebKit配方（并重新核验归档/完整源库存），不复制历史对象、构建缓存或安装DLL。ANGLE显式链接本轮新编译的zlib，GL/KHR等注册表头和许可仅按原库存哈希作为不可变文本输入保留。所有configure/build/install命令及新安装库存绑定当前候选工具锁；合并入口拒绝旧工具锁、失败收据及版本/归属变化，实际运行前不晋升作者锁。

基础Tcl/Tk/FreeType重建已完成安装/暂存，VTK和ANGLE新构建尚在运行。首个ANGLE因遗漏原vcpkg提供的GL/wglext.h编译失败，原日志/源码副本保留；补齐冻结注册表头后在native-g02重新提取/编译，不复用首轮对象。新GLES资格源码要求显式ES3/D3D11 WARP离屏像素和100次context/surface创建/释放、同部署Tcl/zlib兼容及每个实际加载DLL路径/哈希核验；它不等于物理GPU、OCCT GLES Wrapper或完整公开API通过。当前尚无该运行资格，状态以reports/full-coverage/20261028-native-rebuild-01为准。

D092终态：VTK2172步和全部其余native依赖当前工具重编译/安装通过；桌面57部署/41实际来源通过，新ANGLE实际OpenGL ES3.0/WARP像素及100次生命周期、Tcl/zlib和四个来源通过。ANGLE第二轮虽450步构建/安装成功，因遗漏原VCPKG_TARGET_IS_WINDOWS选项而输出_angle名字，资产Gate拒绝；恢复原选项后native-g03全新构建通过，未重命名旧DLL。新运行fixture首个WARP宏名错误亦保留，改用真实头中的D3D_WARP常量后新副本通过。两套严格输入均通过后，才逐字节晋升当前工具与依赖锁；旧锁和收据在history/migrations。该迁移没有声明旧native等价或复用资格；下一完整生产全新OCCT/AST/Wrapper。freeze_note为冻结时快照，现时晋升以20261028-native-input-rebuild迁移收据为准。

## D093：具体模板实例的真实声明、隐藏友元与默认参数（2026-10-28）

新增显式 `concrete_template_types` 入口，与内联标量存储合同联合资格；原普通 AST reader 不放开使用点实例。具体模板保留真实 C++ 身份及原成员签名，以独立内部 native alias 向 SWIG 提供普通值声明，不伪装 nested 类型；跨模块引用分析识别完整具体身份。traits 与复制体仍经实际编译器测量。

显式 class 实例化不会保证全部隐藏 friend 函数体被实例化。初次真实 MSVC 编译暴露全局限定 operator+ 无法找到隐藏友元的问题；现对审核的二元值运算符显式编译 ADL 调用，并在 namespace forwarder 保持不带全局限定的查找。所有友元进入自由函数台账，资格重新解析原 AST 并拒绝遗漏或改变。另发现具体实例 AST 省略未实例化的默认参数表达式，现依靠实际 TemplateInstantiationPattern 的主声明 ID 继承默认形式；构造/转换名字包含替换前后类型，不以文本相等作为身份条件，普通方法仍核对名字。没有改上游原文件。

当前 Vec2<int/double> 与 Vec3<float> 共148类成员声明、12友元声明；127成员/130形式实际 SWIG 归因通过，MSVC对象和C#编译通过，273单元通过/2跳过。33项继续排除：3函数模板、12裸指针、10可变引用签名冲突、8依赖未准入Vec2<float>的声明。MSVC保留原Vec2<int>::Modulus的C4244；诊断省略字符串类而Strings.i仍引用它们，两个SWIG303保留；C#零警告，未压制警告。

这只是当前源码的模板声明/对象/托管编译资格，未完成native链接、跨程序集、生命周期/故障运行、PE/IL运行归因、生产配置启用或包消费。p42冻结早于本项，继续按原输入运行，不能验收D093。初次build-header哈希拒绝、诊断配置/目录错误、ADL编译和模板主名称假设等失败均留在G盘独立目录；不得删除或将新结果回填旧失败。下一步FULL-03补真实跨程序集/链接/运行与剩余映射，之后启用生产选择并新建完整源码轮次。证据见 reports/full-coverage/20261028-concrete-templates-01/status.json。

## D094：流捕获分配故障与具体模板的运行、生产选择（2026-10-28）

D093支持入口以当前p42新SDK建立两个真实程序集和bridge，使用真实原始头的显式实例化、traits/复制体、SWIG、PE、托管IL及实际成员trace。初次诊断使用已移除的Standard_Failure::Raise，改为抛出实际异常；第二轮把行分隔trace误当JSON，保留全部10,000正常用例并修正夹具。第三轮在dump/1/1/False首次复现真实错误：ostringstream默认吞掉streambuf的bad_alloc而只设状态，C#拿到不完整输出。现所有生成capture均在调用前设置badbit/failbit异常掩码，原故障断言不变；错误由原既有std::bad_alloc转译为OutOfMemoryException，不让异常穿越P/Invoke。

qualification-04全部通过：127原OCCT成员/130形式及7辅助合计134/137；Foundation/Geometry唯一拥有者、实际cross-assembly参数/返回、源先释放的独立副本、重复Dispose/已释放参数、异常恢复及10,000循环。64代理finalizer、8类12个实测wrapper分配点各十次共120失败、outstanding为0，四个实际native路径/哈希匹配。故障控制器仅链接诊断bridge，不能当作所有OCCT allocator证明。原111/112类别保留通过。

SWIG的两个缺失字符串扩展警告以显式类型存在标记修正；旧Bootstrap未使用标记时保留原行为。当前SWIG与C#零警告，唯一native警告为原始Vec2<int>::Modulus的double至int转换，按具体源路径/258行/完整消息审查，未压制；(1,1)的原始整数截断1实跑。

成功资格后才把Vec2<int/double>与Vec3<float>同步选入桌面/GLES生产配置，并加入required_index_types；冻结运行代码82个相关文件与作者一致，运行快照和接入后快照只两份生产JSON不同。固定诊断索引显式设置空的具体模板列表，保持原用例范围及严格生产缺失检查；生产接入后273单元通过/2跳过。两套配置不等于GLES或最新全量生产已运行。三模板仍有33项待办：3函数模板、12指针、10可变引用冲突、8依赖未准入Vec2<float>的声明；Draw生命周期等其他类别继续未完成。p42已完成当前工具的全新OCCT SDK，但其raw AST还在运行，源码早于D093/D094，不能复用其Wrapper输出当作新源码证据。

清理仅尝试两个从未执行测试的源副本run-01/run-05；清单已独立保存。自动审批在创建进程前以blocked by policy拒绝全部guard/删除，两个目录仍在，不换机制重试。原全部失败及合格副本仍保留。详见 reports/full-coverage/20261028-concrete-runtime-01/status.json。


## D095：具体内联向量的指针和标量引用以保活视图映射（2026-10-28）

精确启用Vec2<int/double/float>与Vec3<float>。批准合同绑定原始头哈希、存储field/extent、实际公开声明及native symbol；未审查模板/成员不因形状相同获得指针准入。GetData/ChangeData保持只读/可变语义，两种指针转换映射AsReadOnlyBuffer/AsMutableBuffer；可变x/y/z/r/g/b引用用长度1的xReference等类型化view，避免C#不能区分接收者const而丢原入口。const getter保留原名字和值复制。新增Int32/Float32视图沿用生产owner/token/root保活，每次访问重取原accessor，父显式Dispose立即失效，Share保留根CLR owner，无公开任意IntPtr。native alias提前到lifetime traits之前，不修改上游源码或直接修改generated。

qualification-02四层归因201/206原OCCT+11/11辅助共212/217通过；10,000次、64 finalizer、15类56实测分配点/560失败、四个实际native加载来源/哈希通过。Int32极值、Float32 NaN/±Infinity/subnormal/负零位模式、只读/边界/Share/父释放全部执行，owner/alias/token及跟踪分配归零。故障分配器只跟踪Arm>0期间bridge普通new/delete，不代表全部OCCT allocator。SWIG/C#零警告，唯一原始Vec2<int>::Modulus C4244按实际源路径/258行/完整消息审查，未压制，整数截断语义实跑。

qualification-01正常与故障均执行，但Foundation运行归因200/205而期望201/206：漏调用Vec3(Vec2<float>)省略Z形式。原失败/归因保留；补new Vf(xy)与[2,3,0]断言，在新run-02完整重跑，未缩小分母。原33/34视图与111/112核心回归通过，run-01与最终run-02仅Program默认构造调用/文案不同。通过后才同步两生产JSON选Vec2<float>及视图开关；新run-03生成器278总计276通过/2跳过。其与资格快照只差两份生产JSON，产品代码一致。

四实例仍有4个未批准函数模板构造声明；其他模板/指针输入/回调/迭代器/Draw生命周期及全模块包消费/GLES继续未完成。p42已完成完整AST与25模块108496/115313生成归因，native尚在编译，冻结早于D093-D095；不可验收当前源码。最新源码必须新生产副本并严格资格p42 SDK/原始AST，全部Wrapper重生成/编译。全量目标保持in_progress，见reports/full-coverage/20261028-inline-views-01/status.json。


## D096：新增Python缓存使用显式完整输入迁移（2026-10-28）

p43在预检失败，未执行生产命令。完整逐字段对比仅有9个新增.pyc；原Python文件无变更/移除，解释器、源码、所有native工具/SDK/ABI/环境及OCCT完整源库存均相同。新增字节已独立归档；guarded PowerShell清理被自动审批在创建进程前以blocked by policy拒绝，全部未执行，未换机制删除。不能忽略缓存、修改校验器或把失败当成通过。

按既有python_runtime_replacement协议对实际完整库存建立新候选，原111/112成员/形式真实SWIG/native/managed IL/运行及全部278生成器单元（276通过/2跳过）通过；资格日志、实测工具和源库存全部哈希绑定。再由verify_native_input_lock与完整verify_tools重新验收候选，成功后才逐字节晋升；旧锁保存history，迁移收据绑定两锁/资格。新锁SHA256 07F0116AB47208891C86B825742260C2C9D7EB8D0FE0526A5DC5A512C3FDA911。该资格仅允许严格验证后的native输入复用，不复用Wrapper输出、不跳当前reader/traits/编译/运行。

启动器此前只有等待父Python带-B，真实subprocess未继承；后续对实际子进程也传-B/-X utf8并设置PYTHONDONTWRITEBYTECODE=1供worker继承。保留完整工具库存比较，不规范化或隐藏新增缓存。首次临时采集脚本str/Path错误、p43失败和清理拒绝均保留。下一新p44完整生产，p42按较早源码继续运行。见reports/full-coverage/20261028-python-cache-01/status.json。


## D097：成员模板构造按真实实例与原声明分别记账（2026-10-28）

新增显式同族转换开关，只在已选、头哈希/field/extent相同的独立标量存储之间实际调用原构造。Clang显式class实例化仍不实例化函数模板，故另加每个跨元素构造调用；从FunctionTemplateDecl中取得真实TemplateArgument、原始TemplateInstantiationPattern、函数体和mangled symbol，再作为独立CXXConstructorDecl进入普通SWIG管线。qualify重解析原AST和同一选择闭包，缺失/重复/改变来源/实参/体/访问均拒绝。普通AstReader仍不准入use-site成员模板。六实例与四个通用构造声明分别记账，不能把有限闭包等同于任意OtherElement_t完整支持。

返回仍为原OCCT构造的独立owning值，不在C#重写数值转换。进入原构造前检查浮点转整数的非有限/截断范围，以及有限浮点缩窄范围，避免调用原C++未定义域；定义域内保留原static_cast。异常沿原pending通道转ArgumentException；实跑错误后恢复与源先释放、已释放参数拒绝。新增native/common/BindingNumericConversions.hxx为桥接辅助，没有修改上游原文件或generated。诊断SDK可以通过D096既有严格Python迁移验证，但当前工具必须完整实测，不再复制旧观察当当前工具资格。

qualification-01成功：201/206原非模板槽+6/6明确实例+11/11辅助共218/223，SWIG/native PE/managed IL/运行归因一致；10,000正常循环、16类61实测普通bridge分配点/610故障、64finalizer、四native来源及owner/alias/token/跟踪分配归零。Int32截断边界、整数至float舍入、NaN/infinity、浮点缩窄负零/subnormal和越域恢复都执行。故障只覆盖Arm>0期间bridge普通new/delete，不宣称全部OCCT allocator。SWIG/C#零警告，原Vec2<int>::Modulus的C4244按258行/完整消息保留审查。原111/112回归通过；成功后接入两生产开关，281单元中279通过/2跳过，资格与接入快照在执行目录仅两份生产JSON不同。

全量目标未完成。真实p42完整索引文本引用另显示Vec3<double>/Vec4<float,double,int>/Vec3<int>及其他元素仍存在；搜索次数不是API分母。四通用声明及其他模板、指针/回调/迭代器、Draw生命周期、全模块消费者/GLES继续待办。p42已按较早D090源码完成Pack；活动p44只冻结D093–D096，早于本项，不能验收新转换。见reports/full-coverage/20261028-template-conversions-01/status.json。


## D098：Vec2/3/4同族闭包与真实元素域逐项推进（2026-10-28）

新增Vec3<int/double>和Vec4<int/float/double>存储/视图合同，共九类型。每个仍核对原始头哈希、实际唯一scalar array/布局与copy/destruct traits，具体模板/默认参数/ADL/函数模板来源由真实编译器和原AST证明；Vec4 W/alpha引用按原accessor返回长度1保活view，不直接读取猜测的私有偏移。构造从Vec2与Vec3+可选W、三维/颜色重排按真实声明，未给Vec4添加native不存在的归一化、modulus或单位向量。

qualification-01：624/639原非模板槽+18/18明确构造实例+16/16辅助=658/673，生成/native PE/managed IL/运行归因一致；10,000次、22类86实测分配点/860失败、四实际native来源、原64finalizer、5新proxy GC与Vec4 Share根CLR保活/释放通过。owner/alias/state及故障跟踪分配归零；只测Arm>0期间bridge普通new/delete，非所有正常分配/OCCT allocator。SWIG/C#零警告；原Vec2:258、Vec3:349的C4244按完整消息审查且保留，(1,1)与(1,1,1)整数sqrt截断实跑。

原111/112回归保留；九合同存储90/101增加两个helper，原Unreviewed{Vec3<double>}不删不改其成员，改为合法准入正例并实跑复制/源释放；Borrowed指针负例不变，新增StillUnreviewed{Vec3<unsigned int>}负例继续拒绝。run-01与主资格run-02仅ExpandedCases动态调用的显式object cast不同，不涉及产品/存储回归源码。完整资格后同步桌面/GLES九类型与必需索引，run-03执行目录只两生产JSON不同，281单元中279通过/2跳过。技术规格未改。

有限18构造实例不关闭九接收者的通用模板槽或其余元素域。实际全量索引出现short/unsigned/bool/byte/size_t等；7域Clang探针保留原始失败/警告。unsigned整类因cwiseAbs内std::abs歧义失败，但选定原构造/复制/ADL/min/max/指针及ULL最大值在MSVC实际运行成功，必须进一步按成员资格支持，不能整体排除或用语法成功当C#支持。Bool/byte警告亦未压制，不自动准入。p44/p45仍活动且早于D098，不能作当前源码验收；后续完整生产、全模块消费者/GLES/Draw及其他公开类别仍未完成。见reports/full-coverage/20261028-vector-families-01/status.json。

## D099：补齐标量视图与可定义转换域（2026-10-29）

新增short/unsigned int/unsigned char/bool四个BufferView实例与精确指针身份准入，Foundation唯一拥有，其余模块import。沿用owner token/root CLR引用、Share和显式Dispose失效，不开放任意指针。整数转换guard排除bool，保留原生±0为false、其余含NaN/infinity为true；其他浮点转整数以精确ldexp(1,digits)独占上界及有符号负下界检查截断值，避免MSVC long double将UInt64 max舍入到2^64。

原guard实际MSVC /W4 /WX编译后复现bool(2/NaN)误拒与UInt64(2^64)误放，新guard对照通过；诊断helper真正调用原OCCT转换构造验证short/uint/byte/bool/UInt64/Int64边界和错误后恢复，helper不计入原公开声明覆盖。资格55/56含gp_XYZ原6/6与49/50诊断，10,000次、四个Share根保活/释放、24模式95点/950失败、四个native来源及零registry/跟踪分配通过。故障仅Arm>0期间普通bridge new/delete。C++/C#零警告，280单元/2平台跳过、原111/112回归通过；九向量回归-01在runtime中断，-02新目录实跑中，未用旧结果代替。

p44/p45/p46进程均已缺失且无completion，恢复时系统boot时间可核实；没有补写原终态或假定编译错误，独立观察报告标记中断未通过，后续新run。未清理唯一证据或绕过历史删除拒绝，技术规格未变。见reports/full-coverage/20261028-scalar-views-01/status.json及20261029-resume-01/status.json。

## D100：真实Vec2<short>候选与未完成的长循环（2026-10-29）

沿真实原始头/主模板与具体实例身份扩展short独立v[2]存储、指针和标量引用视图；新增六个与int/float/double的原构造转换，完整保留九类型所有旧用例。候选计划668/684原非模板槽、24明确转换及17诊断辅助，共709/725；SWIG/native/managed已编译，但完整10,000次和最终归因仍运行，未标通过。short最小值cwiseAbs保持原MSVC窄化结果，Dot/SquareModulus保留提升后返回short的实现定义转换，未承诺其他RID相同；浮点到short原未定义域先拒绝。原已编译的边界、错误恢复、Share根CLR引用及16个finalizer独立预检查通过，不代替长循环。

首轮编译已完成，但Vec2:200原cwiseAbs的int至const Element_t C4244触发既有警告Gate失败。保存完整失败；只审核该原行/完整消息及Element_t=short上下文，保留原sqrt警告，不全局关闭诊断。诊断helper的动态标量按真正返回类型构造，避免C#测试将循环变量int错误传给short入口；所有旧assert和循环保留。两生产配置/required_index_types现将short作为待资格候选，source implemented/configured不代表runtime passed；p47同时冻结并重建，候选283单元通过/2平台跳过。技术规格未变。

首轮native目录已确认结束/被第二轮重建替代，计划无损归档37文件并逐项核验后删除整个目录；自动审批在CreateProcess前以blocked by policy拒绝，整条命令未执行，目录存在且未产生归档，未换机制重试。见reports/full-coverage/20261029-short-vector-01/status.json。

## D101：完整声明与逐成员原生body资格（2026-10-29）

concrete_template_member_types只允许显式selected concrete identities的无重复子集。对这些类型先用extern template class获得真实顶层显式specialization和完整声明/存储，再逐个显式实例化每个原public非模板成员；原普通AstReader使用点准入规则不变。每个source、诊断、命令与原AST都哈希绑定到manifest，qualify重解析完整台账并检查实际body资格；遗漏声明、改变body/日志/标记被拒绝。合并成功body及原转换/ADL后再进入同一extract、traits、linkage和SWIG管线。失败和警告成员保留在声明及manifest中，未作为完成或整类豁免。

真实Vec2<unsigned int>的40个非模板成员中39个编译且无Clang警告；原cwiseAbs因std::abs重载歧义失败，generic构造仍开放。实际index协议/改变body负例通过，283单元/2跳过。新的Test-ConcreteMemberIndex提供可复现--generate/--build入口；真实SWIG已为43成员/44形式生成，native configure首次因验证工具Windows反斜线路径失败，修正为as_posix后新目录继续。此前缺index.status与固定生成出口拒绝也全部保留，未绕过生产生成约束。双侧归因、runtime、所有权/异常故障、unsigned等效abs adapter与生产选择仍按实际结果单列，不能把39 body当成完整C#支持。见reports/full-coverage/20261029-member-bodies-01/status.json。

## D102：uint原成员子集的两程序集与实际运行资格（2026-10-29）

Test-ConcreteTemplateEvidence --unsigned-pair独立选择已通过D101真实body协议的Vec2<unsigned int>，保留原cwiseAbs歧义与generic构造待办。新ConcreteMemberFixture直接调用43原成员/44形式及8诊断，共51/52完成SWIG/native PE/managed IL/运行归因，10,000次、13模式52普通bridge分配点/520失败、64finalizer、Share/CLR根与显式父释放、跨程序集独立复制、四个加载来源及零registry/跟踪分配通过。只跟踪Arm>0期间普通bridge new/delete，不代表全部正常循环或OCCT allocator。

原头Vec2:153无符号取负C4146曾触发首轮Gate失败；完整保留，按类型选择/确切原行和完整消息审核，实跑-6/-8、零和2^31的模2^32语义；原258 sqrt窄化也保留且(1,1)截断实跑。未改上游或压制警告，SWIG/C#零警告。全部旧Copy helper声明仍在原fixture，只有uint Copy参与本次选择；旧九/十类型完整回归独立运行，不用该单类型快速资格替代它们。283单元通过/2平台跳过。

unsigned尚未生产配置，原abs等效适配、跨元素实际构造实例与其余类型/API/Draw、全部包消费/GLES仍待办；p47只冻结十类型候选，不能验收该未接入类型。该结果是已准入成员子集通过，不是完整类或全量目标完成。见reports/full-coverage/20261029-uint-runtime-01/status.json。

## D104：原unsigned abs失败与明确等效API分账（2026-10-29）

原Vec2<unsigned int>::cwiseAbs函数体因std::abs无符号重载歧义而不合法，不能以改definition_available或伪造原native调用解决。新增精确头哈希/类型/独立v[2]存储/原声明/已保留失败manifest的映射规则；只允许已证明copyable、heap-deletable、非Handle且析构不抛出的原值类型。无符号分量绝对值恒等，所以adapter执行原向量copy，返回独立拥有值；不修改OCCT源。普通type/模板/原指针准入规则不放宽。

原record保持definition_available=false、missing_native_definition，plan对该槽明确kind=semantic_adapter和original_native_body=not_callable_original_instantiation_failed。仍保存原函数体失败源/诊断/命令哈希，qualify在真实concrete body协议之后核对；source/维度/element/访问/参数/traits/Handle/manifest/失败诊断变更全部拒绝，禁用flag时不准入。该类别不是宣称原std::abs函数体通过，也不关闭通用构造或其他元素域。

最终qualification-02实际52/53（43/44原可调用槽+1/1等效槽+8辅助）四层归因、10,000次、14模式58普通bridge分配点/580故障、64finalizer、Share根CLR、源先释放/Dispose后拒绝与四native来源通过。只测Arm>0期间普通bridge new/delete，非所有正常循环或OCCT allocator。SWIG/C#零警告，原sqrt C4244及unsigned取负C4146完整消息保留；原111/112回归，289单元中287通过/2平台跳过。新隔离CLI home进程显式DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0，用户/系统PATH前后哈希、长度及注册表类型不变。首轮恢复launcher引用不可用process全局在spawn前失败，已保存、修复新命令未覆盖空日志；资格首轮通过后按更严格拥有权与plan语义记录复验，无删除失败证据。

p47现无实际句柄/终态，仅9条SWIG收据，停止原因未证实；p48冻结D103/D104当前源码在完整G盘副本重建，生产仍选择十类型，uint未生产选择。完整包/模块运行/GLES和CI/干净系统/签名/公共发布单列。技术规格未改，Word无需重生成。见reports/full-coverage/20261029-unsigned-abs-01/status.json。

## D105：保留十类型用例并验证十一类型转换闭包（2026-10-29）

资格入口新增--with-unsigned-conversions，保留全部十类型旧用例，并添加真实Vec2<unsigned int>与int/short/float/double八个有向构造实例，共计划32个明确实例。UIntCases覆盖高位、MSVC signed narrowing、float舍入、浮点转uint的可定义域、源先释放、Share根保活、finalizer及错误恢复；原uint失败abs body与等效API仍分账。源码已实现，首次资格/单元启动器因精确.NET输入与环境文件不存在，在测试进程启动前失败；不得称作SWIG/编译失败或通过。恢复官方精确归档及冻结库存、重新资格工具后用新run，成功前不接入生产uint选择。证据：reports/full-coverage/20261029-unsigned-conversions-01/status.json。

D105终态补充：qualification-02的真实子进程exit0，762成员/779形式（711/728原非模板、32明确构造、1等效、18辅助）、10000次、36模式147点/1470实际故障、4来源及全部旧十类型断言通过。外层exit1来自用户PATH在长窗口从626/REG_SZ变654/REG_EXPAND_SZ，修改来源未证实，不冒充PATH通过或自动归因于SDK。短进程序列中21:35准备仍626，下一21:36准备已654；当时本任务没有新的.NET CLI入口，已有C#循环仍运行。新CLI home显式flag的Console/build/runtime复验前后完全一致，原失败保留，不重写全轮结果。

类别成功后才接入两生产配置uint选择、成员模式、等效abs和required索引，并加精确存储合同。独立诊断覆盖生产选择时同时重置成员子集；不放宽selected_types严格子集及原有负例。接入后294单元292通过/2跳过、原111/112完整四层实跑通过。D108只是扩展精确元素规则且未生产选择；当前全量生产须新证据，不以类别资格代替。

## D107：手动清理掉的依赖按冻结来源恢复，保留的安装严格资格（2026-10-29）

p48真实exit1，完整索引在traits87因RapidJSON头缺失失败，未发布SWIG输入。用户明确确认手动清理过dependencies-20261028-02与third-party，其他路径缺失原因不据此推断。精确目录无回收站可恢复项；按当前锁的官方URL重新下载七份源归档，全部SHA-256匹配，未重写原下载/构建历史。已删除的Tcl/Tk/FreeType必须重新编译，新候选在独立目录验证，不以残存DLL或重建同名文件伪造旧安装/收据。

现存VTK原构建、安装库存和来源均需核验；Rebuild-LocalDependencies现支持原生新构建记录的严格保留，无需以历史relocation字段为前提或复制另一份完整安装。检查安装、成功命令/日志、输入记录和官方源归档；原生工具须完全同锁或走现有已资格Python迁移，任一缺失/漂移拒绝。GLES资格使用同一verify_native_input_lock，继续严格检查当前完整工具和实际native库存，且仍必须新运行像素/生命周期资格。不是接受任意工具差异。

新回归覆盖变更DLL、缺构建日志/输入记录、错源归档/未资格工具的拒绝与无重复复制的正例。完成本机回归、实际重建、桌面/GLES运行与严格两profile资格后才晋升候选锁，再新全量生产；p48不重启。当前G盘KEEP-INPUTS.md标注仍被引用的输入，清理前核对真实进程、工具/依赖锁与独有证据，不能仅凭位于proCache判定为无用。仍遵守用户的废弃整目录清理要求与既有删除审批边界。技术规格不变。

D107终态：完整293单元291通过/2跳过（八旧用例已恢复，新4项独立文件），首次Tcl安装混合斜线TEMP失败保留并以新Windows进程路径修复。native-r107-02完整成功，桌面57部署/41实际加载、GLES ES3/WARP100次像素/生命周期及4来源、两profile严格资格全部通过后才晋升依赖锁；原工具锁未改。新依赖指纹变化，后续完整生产必须新OCCT/raw AST/Wrapper。新元数据聚合明确绑定两项真实运行，不把聚合本身冒充native执行。见reports/full-coverage/20261029-dependency-restore-01/status.json。

## D108：bool、byte 与 UInt64 精确标量域继续批量资格（2026-10-29）

在D098已有原始诊断基础上继续实际引用的Vec3<bool>、Vec4<bool>、Vec4<unsigned char>、Vec3<unsigned long long>。只扩展独立标量数组的精确元素拼写，仍需真实头哈希、唯一字段/extent、标准布局/复制/析构、完整声明和逐成员body资格；不自动选择生产实例。size_t/uint8_t/uint64_t等别名仍须证明规范身份，不能为了数量重复生成同一个C++类型。新增回归保留原有指针/注入/存储负例，扩展精确元素正例及别名/指针拒绝。

新G盘副本使用Test-ConcreteMemberIndex --generate批量获取四实例的完整原声明、每个body诊断和SWIG。原bool/byte abs警告与UInt64 abs歧义不压制；这些成员、通用转换和随后两侧编译/运行/包资格仍为待办，生成成功不能关闭该类别。当前不改变完整生产覆盖或D105资格范围，下一FULL-03。

D108当前资格：四类型316声明中308非模板body已证明；SWIG与独立native/managed归因250/255通过，native/managed实际构建日志无新增警告，flags随命令保留。仍有82项拒绝声明/形式，包括abs、通用构造、未准入其他维度/类型等；不将它们当已完成。运行/故障/生命周期/包与生产选择未做，原10000次属于D105，不能借给本项。见reports/full-coverage/20261029-scalar-domains-01/status.json。


## D110：无符号标量向量的维度闭包与原始abs诊断分账（2026-10-29）

D108只选四实例造成跨维度返回与构造未闭合。扩展bool/unsigned-char/unsigned-long-long的Vec2/3/4九个精确身份，仍走原头哈希、独立数组traits、完整声明/逐成员body及原转换构造实例协议；不增加size_t/uint8_t等未经规范身份证明的重复类型。无符号abs恒等拷贝规则覆盖三维度：uint/UInt64原body歧义失败保持not_callable，bool/byte原body合法但Clang逐分量警告保持callable_original_instantiation_warned_not_admitted。后者要求精确原头/行号/完整消息/分量数量/exit0且无其他警告错误，不全局批准或压制诊断。原body与等效owning API分别记账。

独立九类型642/657、18原构造实例和9等效abs已实际SWIG/native/managed归因，native零警告；296单元294通过/2平台跳过、原111/112实跑通过。完整运行入口保留原十一类型所有断言，新增九类型及总116转换闭包，用BigInteger独立核对积分提升/模宽和UInt64高位，不将double比较冒充精确位宽。全部重排/默认/跨模块、view/Share/显式Dispose/GC与新分配故障和10000次正在新run执行，未完成前不生产选择。预检查第一次重复创建TEMP/TMP目录在.NET启动前失败保留；新目录修复exist_ok后C#编译零警告/错误，只作测试源码检查。p49不重启，且不能验收后加的D110。技术规格未变。见reports/full-coverage/20261029-scalar-closure-01/status.json。

D110首轮完整结果补充：20类型SWIG1479/1511、116原构造实例及10abs等效API已生成，native编译exit0但107条MSVC诊断触发Gate失败，未运行managed/runtime。原日志保留。按冻结三原头SHA-256及精确行号/代码/完整消息登记C4804 bool提升后回转、C4146 unsigned modulo语义；所有旧short/sqrt诊断原样保留，任意漂移/未知警告仍失败，没有关闭compiler warning。新增源/安装头漂移、错误位置/代码/消息、未选bool身份等负例，300单元298通过/2平台跳过。新完整资格PID28760/run-03/qualification-02继续；这不是忽略警告或运行通过，整数零除等未定义域另列安全待办。


## D111：分配运算符采用受控原生字节存储，优先完成生成层（2026-10-29）

RawStorage绑定原operator分配与匹配释放，不构造T对象、不公开任意地址；通过初始化范围、provider/kind和根/placement lease控制读写、别名与释放。不承诺同一存储并发访问/释放。普通new/delete、数组与placement六形式必须证明实际宏物理来源，不能仅凭同名签名准入；自定义allocator Handle仍待合同。

core-03已实际原生编译0警告，工具误用DLL模式检查EXE导致运行前失败，已改为显式executable，未修改PE验证器或旧日志。首两轮C4251/NLS编译失败保留，按方法导出及Windows头优先修复，未压制警告。SWIG source-02严格sdk_inventory后实际生成/检查根引用、pending先后、保留失败清理与内部IntPtr构造，未做C#编译/运行。source-01普通inventory误比较带size的SDK库存失败保留，不冒充真实输入漂移。302单元300通过/2跳过、实际gp_Pnt六AST宏位置和隐式static已验证。产品批量准入/生成接入/native和managed运行/包尚未完成，生产分子未增加。

用户最新“先让SWIG覆盖全部吧”把新增工作的顺序明确为全量公开API输入与C#生成优先，完整验证后续补齐，不透明或排除仍待办；现有p49/D110作业自然继续。p49全部25模块SWIG已通过109746/169671=64.68%，类生成范围89.26%，native正在编译；p42双侧编译64.23%单列。已有CAD资源排队协调下不新增独立heavy执行，当前source/light。技术规格验收标准未降低，Word不重生成。


## D112：分配宏家族批量接入SWIG，生成之后集中验证（2026-10-30）

用户确认不要每修改一点就完整编译。新增工作按公开API类别批量准入、生成，期间仅做必要源检查，完整native/managed/运行/包验证在生成阶段后集中执行；旧已启动流水线自然完成。Clang过滤AST仅执行-fsyntax-only以取得生成所需原声明，不产生目标文件或bridge，不把它称为双侧编译通过。

Method持久保存Standard_DefineAlloc.hxx的实际物理范围、原头/原body哈希和定义来源；六形式只按冻结宏字节、公开/static/定义、真实symbol及参数身份配对准入。类owning限制不阻断独立的未构造字节分配；原接收者和声明槽身份保留。每类Allocation静态入口由统一规则生成，RawStorage/Kind唯一归属Foundation并进入DAG/名称冲突检查，释放仍按provider/kind和lease失效合同。不伪造普通托管构造为raw operator覆盖。allocator Handle、自定义/未配对形式保持待办。

新增Index-AllocationMacros.py复用有来源的canonical index/traits，重查原SDK完整库存、源码和冻结Clang/SWIG身份，再用原成功TU命令取得小型过滤AST并匹配原mangled symbol，避免重载14GB完整压缩AST或重新构建OCCT。该批只到25模块SWIG和真实成员归因，不接入native/managed/Pack。历史首次新单元fixture缺package、首轮工具路径仅字符串比较失败均保留，已修为完整输入及解析后的物理路径比较；不是放宽原头或工具哈希。306单元304通过/2平台跳过，gp_Pnt六原槽输入已通过，全类生成PID37180进行中。旧64.68%保持已测口径，未完成批次不累计。证据见reports/full-coverage/20261030-allocation-batch-01/status.json。技术规格验收未变，Word不重生成。

D112后续观察：完整过滤索引12903个唯一原生符号完成，4758接收者/28528槽已进入生产emit，总输入138274/169671。首轮SWIG真实失败于Windows长输出路径，原始输出、完整索引与失败收据保留；通过New-LocalWorkspace将相同指纹源码放s01，PID41556仅重跑SWIG，不重复索引或双侧编译。既有p49和D110分别于00:15/00:14自然终结：p49双侧编译与26包通过、D11020类型1479/1511/10000次/6420故障及PATH通过。类别成功后才选择九新身份及存储合同，306单元304通过/2跳过；新选择尚不在较早11类型索引的生成重试内。各候选和验证层继续分账，最新生成覆盖未提前累计。


## D113：原生Handle结果与静态ASCII字面量采用类别合同批量映射（2026-10-30）

Standard_Transient::This按冻结原头/原cxx/精确声明和已安装导出调用原函数，将结果构造成独立拥有的Base Handle。原base operator=按原声明调用明确限定的基类实现，源Handle空值先检查；不改变接收Handle指向，不把派生赋值或引用计数修改混入。2630/2582接收槽共5212已进入输入，未执行新的双侧编译或运行。Delete/Increment/Decrement继续待专门生命周期协议。

静态/free C-string结果仅在实际Clang AST证明唯一无条件ASCII StringLiteral返回时复制为现有UTF-8 std::string ABI；不从指针拼写/方法名推断动态数据长度、编码或生命周期，非静态/分支/调用/变量初始化/空指针/宽字符/转义字节均拒绝。RTTI宏有StaticAssertDecl及额外NullStmt，二者无运行副作用，可在返回前准入；全部动态语句仍拒绝。原2607符号filtered AST只执行一次，后续按原命令、当前原头、AST与诊断哈希完全相同才重解析，无重复Clang。初两次较严格输入均仅准入1条，保留该事实，不将其当成整类通过。

20模板身份采用D110实际通过的全部声明、116构造实例、成员体manifest、traits及原友元重新资格，验证当前工具锁与原头一致；未复制fixture类型、函数、generated或编译产物。补9个实际scalar-storage AST后合入全量源索引，require_inline_template_storage继续严格，不降低Gate。合并快照144239/170388仅为当时输入；后续s04字面量修订尚未实际生成。316源单元314通过/2平台跳过，完整新源码编译/运行/包待全部生成之后集中完成。

另将生成输出目录检查前移，错误publish参数在任何SWIG进程/临时树之前拒绝；修复Index-AllocationMacros的唯一generated/production参数。既有s01 PID41556已在旧参数下启动，保持同一作业直到真实终态，源码生成/归因与末步目录登记分开记录，不重复执行已有25模块或冒充新快照通过。证据见reports/full-coverage/20261030-handle-literal-inputs-01/status.json。技术规格验收未变，Word不重生成。

D113输入终态：s04/combined-03实际exit0，2607个字面量声明已按StaticAssertDecl和无子表达式NullStmt的完整AST形态准入，总输入146849/170388=86.19%，316单元314通过/2跳过；复用旧AST，没有重复Clang或SWIG。当前两条实际SWIG作业均为较早快照，最终字面量规则及后来类别在后续批次集中生成，不提前写生成覆盖通过。Interface_EntityIterator的两Handle存储、自带共享游标、Destroy/Next/Value空游标风险与Content隐式Start副作用已保存源码审阅，仅作为下一类别入口，未准入/未加覆盖。


## D114：自持有Handle迭代器采用精确存储合同与无副作用所有权收集（2026-10-30）

Interface_EntityIterator与IFSelect_SelectionIterator原存储只含owning Handle/int，按原头/实现/FILES.cmake、完整Clang字段与traits、各受保护方法symbol严格准入。原生复制仍共享原Handle游标/序列；ValueOwnerTraits递归获取字段Handle的父级依赖，不调用Content/Start/More，不为了收集所有权改变游标。迭代器不再按名称整体拒绝，仅精确合同类型放行；持有裸游标、父级借用、其他迭代器继续待办。

为读取实际私有owning字段，adapter采用C++17显式模板实例化的成员访问规则，生成类型化pointer-to-member和内部ADL函数；不使用offsetof、reinterpret_cast或修改OCCT头文件。全部字段及实现哈希变化均拒绝，访问器/tag/地址不进入SWIG公开声明。新增默认/Destroy后cursor为空、int溢出、null输入/元素与同底层list的AddFromIter不终止保护，进入原native操作前失败；有效输入保持原生行为，保留普通Dispose/registry路径。继承和跨模块同类型traits按完整头上下文生成。

319单元317通过/2平台跳过；s06/实际syntax-01对两类型、9守卫、每个字段精确const引用类型及Default/OCAF策略实例化-fsyntax-only通过，零警告，未生成目标文件/桥/托管程序集/未运行OCCT。全量emit新增966槽，总147815/170388=86.75%输入，SWIG新快照未做。旧D112全部25模块SWIG、138274/169671=81.50%实际归因成功后最终目录参数失败已保留；D113旧PID51172退出1073807364，进程已不存在，20模块收据，原因未证实且无完整归因。没有重复启动旧作业。技术规格验收未变。


## D115：原生引用计数/删除采用独占转交的手动生命周期（2026-10-30）

普通Handle不开放对底层对象直接Delete或随意增减计数。新增NativeTransientLifetime只允许已登记、原生引用数恰为1、动态类型恰为当前T且可见操作是冻结Standard_Transient默认家族的Handle转交；类型化private entity成员访问完成后原Handle置空，以原Decrement把原Handle那一个引用减至0。独立State拥有现有对象及其真实父依赖；不伪造新对象、不暴露地址/任意IntPtr。实际原Increment/Decrement在State中配对操作，检查int上溢和0下溢，原计数归0才能Delete或RestoreHandle。默认最终释放平衡未归还的credits后通过原限定Delete释放对象，后者的虚析构遵循原生noexcept合同。该类别不承诺同一对象操作与Dispose并发。

继承接收者的原声明身份和每个SWIG action ID保留，7890槽/2630接收者由统一规则生成各ReferenceOperations静态入口；BeginManualLifetime为配套helper，不把它加到公开原生分母。自定义/隐藏/override Delete拒绝默认家族；基类Handle不能转交一个未经其精确T证明的未知派生对象。source Handle进入null后仍是有效null代理，token删除/恢复后再访问其对象会失败，父依赖在native State及现有owner registry中保留。metadata准备在转交前失败不改变源；已转交后的输出转换失败负责清理，不声称回滚源。

第一次core-fsyntax-only未带Foundation导出宏，12条dllimport/dllexport一致性警告使Gate失败；原日志保留。修正为实际Foundation导出上下文后core及两个真实类型field/operation模板语法检查exit0、0警告；不关闭诊断。322源单元320通过/2平台跳过，当前关键生产文件与执行副本逐文件哈希一致。定点SWIG实际生成Standard_Transient及Geom_CartesianPoint的6槽/6形式，并检查NativeTransientLifetime的内部IntPtr构造、Dispose防护和pending顺序形态，SWIG无警告；未做native/managed二进制编译、OCCT执行、GC/分配故障或包消费。本项仅source/syntax/focused generation通过。

完整输入增至155705/170388=91.38%。新s09/PID37524累计25模块仅SWIG，入口Generate-SwigCoverage重新严格准入当前完整canonical声明及源合同，使用唯一generated/production发布路径和短副本，明确不会调用Clang/.NET/CMake或运行OCCT。该批尚未完整实际归因，不提前更新SWIG生成覆盖；旧D11281.50%实际归因及最终目录登记失败分列，D113中断保留。最新报告reports/full-coverage/20261030-manual-lifetimes-01/status.json。技术规格验收未变，Word不重生成。


## D116：数学动态向量采用独立存储合同，默认参数从编译器类型读取（2026-10-31）

math_Vector与math_IntegerVector分别归一到math_VectorBase<double/int>，类型唯一归属Foundation，不建立别名重复代理。其std::array<Element,32>与NCollection_Array1<Element>组合采用单独的原头/.lxx哈希及实际specialization AST合同，不能套固定标量数组资格。类外.lxx成员沿真实TemplateInstantiationPattern/previousDecl及精确primary owner回溯原类内声明；循环、错owner/name与缺链拒绝，不按名字或签名猜原声明。两类型69/69原成员体全部成功，输入后轮复用完整原manifest并重新核对AST/命令/原头/诊断，不重复138次源编译。

两界原构造与Resize后的新增元素原本不初始化，adapter在原操作后清零，单列semantic_adapter及initialization_policy；所有权仍是独立值，裸指针构造和rvalue转交保持待办。构造/Resize/SetLower先做宽整数范围检查，gp_XY/XYZ到int先执行已定义标量转换检查。这些只是源与输入资格，不宣称数值域、native创建/借用实例、GC或失败行为已实跑。

Clang canonical打印可能省略默认模板参数，const math_VectorBase<> &不能用全局同名别名猜回double。canonical_types改用同一CXType的实际template argument递归展开，保持const、指针和引用限定；未观测的non-type默认值和后接嵌套声明保持原样未准入。6个定向语义TU实际读取92个record/272个身份，math_BFGS::Location恢复const math_VectorBase<double> &；所有非模板record的原canonical向量结果不再留空参数，无完整AST重索引/无二进制。

inputs-04误将DRAWEXE按DLL查找而失败，修为按toolkit_kinds仅检查library，不改变其EXE形态；inputs-05原输入156514/170530通过。语义补查inputs-06因BRepBlend缺Adaptor2d_Curve2d上下文失败，添加两profile的显式package prerequisite后，s16/inputs-07实际exit0，6语义TU零警告/错误。全部失败和原成员体manifest保留；332轻量单元330通过/2平台跳过，执行s15的Python/tests与s16逐文件一致，仅配置前置头后增。

最终累计输入156560/170530=91.81%，比D115增加855槽；仍未运行新数学家族SWIG，也未生产选择。完整实际生成仍为D115/s09的155705/170388=91.38%；不再为每次小改动重启全部25模块SWIG或完整native/managed构建，其他类别继续批量补齐，完整编译/运行/包矩阵留待生成阶段完成后集中执行。证据reports/full-coverage/20261031-dynamic-numeric-01/status.json，技术规格验收未改，Word不重生成。


## D117：NCollection allocator分配宏采用受控Handle转交与持有存储（2026-10-31）

原NCollection_DefineAlloc.hxx两形式依据真实Clang physical范围、原头/原body哈希、精确symbol与完整参数/static/public/definition资格配对，不能因同名签名放开自定义分配器。先前630个过滤AST日志保留，本轮复用并核对其中实际来源，取得28个非具体模板声明，无新增编译器调用；两math_VectorBase实例再从其已有精确声明AST读同一宏来源。最终15公开接收者/30槽进入输入，TDF_LabelNode的两声明为private，保留原始记录而不计公开API。

六个具体allocator的原头/实现共12文件、相关private字段的canonical身份及模块归属冻结。NativeAllocator转交前检查已登记的非空Handle、精确动态类型、引用计数/上溢、alignment、Acc块大小及WinHeap创建是否有效；Base/Heap没有批量Reset，可以持有其他Handle，其余四类必须是唯一原生引用。先准备元数据，再由原Handle.Nullify完成转交，不公开任意地址或IntPtr；未知动态派生及变更实现拒绝。BeginAllocatorStorage是配套helper，不加到原公开声明分母。

RawStorage保留allocator state和原匹配operator new/delete回调，释放核对原provider、kind及同一allocator context；所有块释放后才能RestoreHandle，源Handle被明确置空。Inc长度检查原unsigned块宽度，活动块计数上限保护Acc内部int分配计数。析构使用原生配对且原deallocation声明实为noexcept，static_assert验证；没有吞异常或修改OCCT源码。输出包装若在转交后失败，清理已转交的Handle，不承诺恢复原源代理。

GC终结器可与另一个存储根的分配交错，即使用户没有并发调用同一代理。每个allocator state以原生mutex串行Allocate/Free、活动块计数及Restore，active用atomic访问；RootLease元数据分配前解锁，失败清理重新获取同一锁，避免自锁。仍不承诺同一代理调用/Dispose并发，也不声称已运行证明这些生命周期、GC或故障行为。

qualification-01在工具读JSON时漏转Path而失败，未调用Clang；qualification-02 core语法exit0但typeid内get()引发一个潜在求值警告，Gate失败保留。先取对象指针修正该表达式，无警告压制。s20/qualification-03 core/adapter实际语法0警告，三个模块定点SWIG为Foundation18、Mesh10、Rendering2，共30/30原成员及形式，C++ action/PInvoke/C#逐成员归因且无opaque占位。336轻量单元334通过/2平台跳过。

最后内部GC锁变化仅影响BindingRawStorage.cxx，s21/syntax-04重查同一core及真实allocator-adapters，exit0/0警告；脚本逐文件核对生成规则、接口与合同字节不变，复用已通过SWIG，不重复生成或启动完整构建。累计输入156590/170530=91.83%；完整实际生成仍D115/s09的155705/170388=91.38%，新累计25模块尚未SWIG。原allocator Allocate/AllocateOptimal/Free的指针API以及其他模板/缓冲/流/回调/借用仍待FULL-03，新native/managed二进制、运行、GC/分配故障和包验收留待生成阶段后集中补齐。报告reports/full-coverage/20261031-allocator-storage-01/status.json。技术规格验收未改，Word不重生成。


## D118：直接allocator指针API映射为独立存储，并保留原虚调用（2026-10-31）

六种已冻结allocator的Allocate/AllocateOptimal/Free共18个原声明按完整signature、symbol、参数、public/static/const/virtual/deleted/template/variadic及真实linkage资格核对。visible_definition与virtual_dispatch保持原样，不把没有可见body的声明改为定义可用。使用独立MemoryOperations facade，原接收者和每个action ID不变；NativeAllocator、NativeStorage唯一归属Foundation，没有公开任意IntPtr或裸地址。

DirectAllocatorOperations先检查真实接收类型，再经原Allocate或AllocateOptimal虚调用返回受控storage；原匹配Free回调和allocator state保持至存储释放，元数据失败清理、mutex/active状态和父依赖继续保留。直接Free允许同一allocator的完整owned根，包括经冻结DEFINE_NCOLLECTION_ALLOC形成的块，因为该原delete仅调用allocator虚Free；通过明确回调调用原Free，不假冒class delete入口覆盖。外来allocator、普通new、placement和内部slice在进入原Free前失败。

AccAllocator零长度分配可得到backing block末端地址，原findBlock/Free不保证接受该地址；所有allocator-backed工厂在调用原分配前拒绝该组合，原声明仍保留，新增明确native_domain_guard。此源审阅不是原行为运行验证，后续必须测试零长度、错误恢复、跨base/derived释放、外来/内部view、GC/Dispose、metadata/allocator分配失败及全部旧用例。

source_batches仅对白名单中的已完成源输入收据开放累计生成，合并显式候选template选择并保留当前生产规则；工具链/feature仍取测量来源，emit在任何SWIG前重新资格原声明、各concrete实例及源合同。失败、活动、未知或仅SWIG成功的收据不能冒充输入资格；没有放宽native/managed/运行Gate。两个math候选保留在新累计输入中，未因合并而标runtime passed或改写旧生产配置。

首轮s22/qualification-01实际通过：core和所有18新调用/全部旧allocator宏adapter语法exit0/0警告，18/18成员与形式完成C++ action/PInvoke/C#归因，未生成opaque占位；342轻量单元340通过/2平台跳过，包含声明/虚性/参数/歧义/linkage漂移与源收据/候选负例。累计输入156608/170530=91.84%，不是新完整实际生成率。

本轮把D116-D118合并后只启动一次全25模块SWIG-only：2026-10-31 16:37:43 JST，s22/PID5484（Python child16308），swig-cumulative-20261031-01/generation-01。没有native/managed编译、运行或打包。观察进程仍live，无完整终态，不因观察超时重启；旧D115实际155705/170388=91.38%仍是最新完整生成。下一FULL-03标准异常基类（std::exception缺口造成112类型/344槽传递排除，仅审阅）及其余数组模板/指针/流/回调/借用。标准库支持类型及其helper不得混入OCCT原生声明分母。报告reports/full-coverage/20261031-allocator-operations-01/status.json；技术规格验收未改，Word不重生成。


## D119：真实标准异常继承基类与共享消息存储采用单独支持身份和递归锁（2026-10-31）

真实 MSVC exception/vcruntime_exception.h 的原头、Clang AST、canonical semantic identity及复制/析构traits按当前完整工具锁测量并严格重放，生产索引和独立CLI共用probe。std::exception作为Foundation唯一继承/转换view，禁止独立std构造/复制/返回API，内部IntPtr构造与no-op view析构不伪造拥有对象。支持record仅在emit内部复制中附加；OCCT records/公开成员/类分母不增加，class-stage证据也将其单列。

Standard_Failure::StringRef计数为非原子；仅放开继承会使复制/输出与CLR finalizer发生竞争。Foundation唯一实现noexcept SRWLOCK及TLS递归depth，exception类的原action/ctor/dtor、in/out转换和SwigValueWrapper特化均持锁；LockedExceptionValue将guard放首成员、native unique_ptr放后成员，确保临时析构先于最终解锁。原112家族的实际完整storage基类/字段及traits严格验证：Failure两StringRef指针，OutOfMemory自有char[1024]，其他无新增存储。未全局锁所有CAD调用，未宣称运行、跨native线程或OCCT全局线程安全。

实际新增229原公开槽，累计合格输入156837/170530=91.97%；112异常类型的9模块231成员/343形式定点SWIG/action/PInvoke/C#通过。先前344槽只是预审，不作新增承诺。原get-message/what/ExceptionType等C-string与Standard_ErrorHandler的TLS/longjmp/variant合同仍待后续类别，不因支持std基类自动算完成。

qualification01因定点脚本漏OcafBindingOwners.hxx失败；完整emit已具该include。qualification02实际源语法exit0但33条Transfer_TransferDeadLoop上游deprecated警告触发Gate。保留原API/全部警告，仅以精确完整消息、原头哈希和native类型身份审核，其他警告/漂移仍失败，无压制选项。source-check03对不同模块迭代顺序的归因列表作直接比较而误报，按binding-ID排序逐字段证明零内容差异。source-check04从s27严格核对182个原生成/native/tests输入不变，复用s25的9模块SWIG和8份syntax原收据，只补2份剩余源码-fsyntax-only；不重做未变生成。349单元347通过/2跳过，core加9份实际生成源码语法通过。所有首次失败与原始证据保留。

D118原s22/PID5484/16308作业已在18:01:46 JST自然exit0：25模块156608/170530=91.84%、163637调用形式、零缺失/opaque、完整generated/production登记。未重复启动。此冻结不含D119，未做新native/managed/运行/GC故障/包消费；继续先类别批量生成，之后集中完整Gate。报告reports/full-coverage/20261031-exception-support-01/status.json和20261031-cumulative-swig-01/status.json。技术规格未变，Word不重生成。


## D120：整个异常C-string类别按原实现与真实虚方法AST复制为独立UTF-8结果（2026-10-31）

限定D119已验证存储族的owning原生值/值复制和已知继承view；这些代理没有任意native pointer构造或外部插件派生view，未来回调/借用pointer不能自动沿用该合同。112个ExceptionType原native symbol、signature、const/virtual/参数/可见body及每个完整AST返回均严格核对为精确类名ASCII字面量；原getter调用保持虚分派，不通过限定基类调用替代原行为。原Standard_Failure what/GetMessageString/GetStackString及Standard_OutOfMemory what的四个声明和五个完整原头/实现SHA锁定，核对StringRef长度/终止以及内置char[1024]的原写入终止。异常族新增未知C-string override、字段/布局、符号、编译上下文或源变化均拒绝，不用const char*拼写推断一般字符串安全。

Foundation的CopyExceptionCString在已有原action锁下完成独立std::string复制，空结果先报native异常，不让std::string(nullptr)产生未定义行为。输出沿既有严格UTF-8 packet/pending/finally释放协议；成员原声明/virtual_dispatch/visible_definition不改写，source/action IDs沿用，标准库helper不增加OCCT分母。本项只有源与生成证据，UTF-8截断/非法字节、GC/Dispose、分配失败和并发等实际行为留待集中运行验收，不宣称OCCT全局线程安全。

新probe在生产索引和类别CLI共用，一次filtered AST取得112原getter/113个实际头（含前置头），资格重放逐哈希核对命令、source、原头、AST和诊断，不重复Clang。首轮缺math_NotSquare/math_SingularMatrix所需Standard_Handle宏而失败，原4个诊断保留；两profile登记精确header prerequisite，并通过同一header_context顺序生成TU。qualification02实际9模块SWIG已完成，Foundation的一条原GetMessageString deprecated警告使source Gate失败。保留该入口/全部诊断，以完整消息、原Standard_Failure.hxx SHA及59行原声明note审核；其他警告/漂移仍失败，不加压制选项。

最终s30/source-check03逐文件核对原生成/native输入不变，只有诊断分类器变化；复用s29已完成9模块SWIG和2份syntax原收据，补8份剩余源码检查，没有重索引、重emit或重SWIG。实际完整异常家族347成员/459形式、116个新原getter归因通过，core加9份实际生成源码语法通过。保留38条上游废弃类及1条getter警告（共39），355单元353通过/2平台跳过。累计合格输入156953/170530=92.04%，分母未改，13577槽仍逐项待处理；最新完整25模块仍D118/s22的156608/170530=91.84%，不含D119-D120。本轮无native/managed二进制、OCCT运行、GC/故障、包消费或发布。继续FULL-03批量类别生成，之后集中完整Gate。报告reports/full-coverage/20261031-exception-cstrings-01/status.json；技术规格未变，无需重生成Word。


## D121：C#签名冲突使用每调用形式的确定性别名，保留全部原生入口（2026-10-31）

原select规则会在C++ const/引用、宽度或ostream捕获映射后舍弃同C#签名。现在保持原优先顺序和既有可调用名称，对冲突形式增加Mutable或Overload别名；别名不能占用任一真实原方法签名，包括稍后遍历的声明。必要时追加源receiver/signature/arity/result的稳定hash，不靠遍历顺序或随机数。每arity保留独立名称，同一原成员仍只有一个member ID，多形式分别记录action/PInvoke/C#绑定；不复制原生类、参数和返回策略，不修改原声明flags或公开地址。value/Handle/namespace三个发射器均使用该名称表，继承签名集合也按实际别名统计。

当前78个被舍弃形式包含DDF_Browser::Information(int=0)的零arity；它在C++侧与Information()也歧义，不能只改C#名称后调用Information()。新source-only probe从真实冻结头/Clang AST读取原int默认0，严格核对mangled symbol、signature、const、原头/物理literal位置、int32类型和值、命令/AST/诊断哈希，桥入口显式传static_cast<int>(0)。第二轮复用该唯一成功AST并重新资格，没有重复Clang。未知表达式保持需要单独typed contract，不从文本/名字猜值。当前没有构造器冲突；未来这类情况仍需真实owning named factory，不把构造器改名伪造成功。

source gate实际恢复76原公开槽/78形式，旧164094形式全部保留，输入157029/170530=92.08%、当前164172形式；分母未改、13501槽仍待处理。8模块定点154成员/157形式实际action/PInvoke/C#归因，8份实际生成C++仅-fsyntax-only且0警告；78个别名/旧primary名称与action IDs、pending exception、实际public方法无重复签名，以及DDF原默认0转发均逐一源审核。361单元359通过/2平台跳过；首轮一个旧fixture要求舍弃原生操作，保留同一native/operator用例并改为要求两个入口，旧失败日志留存。首轮定点依赖闭包误把通用opencascade::handle模板当作具体代理，SWIG Warning302原样保留；闭包改为已准入type owners，没有删除任何真实API或压制警告。

D119-D121三个类别合并后只启动一次全25模块SWIG-only：s32/PID34484、真实Python14812，23:26:22 JST，swig-cumulative-20261031-02/generation-01。23:37:12 JST实际SWIG49656处理OCAF，尚未终态/全量归因；不因观察超时重启，最新完整实际仍D118/s22的156608/170530=91.84%。新native/managed二进制、运行、GC/故障和包消费全部未做，待生成阶段后集中执行。源码中未来默认表达式/工厂及其余API仍不能由本源资格宣布通过。报告reports/full-coverage/20261031-overload-aliases-01/status.json；规格未变，无需Word重生成。


## D122：固定长度数组引用使用唯一拥有的标量数组代理，按整类生成、集中编译（2026-11-01）

原索引整类共6公开声明/9数组参数，限int[3]、bool[3]和double[2]的const/mutable左值数组引用，分布于BRepMesh_Triangle、BRepMesh_DataStructureOfDelaun、BRepMesh_GeomTool和BRepMesh_MeshTool。冻结4份原头与2份实现SHA并核对FILES.cmake和完整方法身份。Triangle构造/Initialize复制到自身字段，Edges复制到输出；ElementNodes/IntLinLin/AddTriangle仅调用内借用数组。未知数组、裸指针、数组返回、回调及jmpbuf不自动套用本合同，仍在待办。无上游修改或原声明flags改写。

Foundation唯一提供Int32Array3、BooleanArray3、DoubleArray2，原生模板直接拥有零初始化T[Extent]，Elements返回真正const/mutable T(&)[Extent]。不使用reinterpret_cast、裸地址或vector<bool>；C#仅生成构造/值复制、Length/GetValue/SetValue、精确长度From和ToArray，保留内部指针构造、Dispose和pending异常路径。原方法直接使用同一native数组，避免临时CLR copy-back掩盖别名、原有不写分支或异常前部分写入。MeshTool的GetStructure真实getter亦冻结，空Structure在原AddTriangle之前报错；其余有效输入仍按原顺序调用。不做额外全量预检查改变原ElementNodes的部分写失败状态。这些是设计和源证据，不宣称运行行为已验证。

本批s33/qualification01实际新增6槽，累计合格输入157035/170530=92.09%、164178形式；旧164172形式全保留，辅助类型不进OCCT分母。Foundation+Mesh的6原成员/6形式完成真实SWIG/action/PInvoke/C#归因，3辅助代理的实际宏展开/唯一归属/生命周期源码检查通过，无警告/opaque；367轻量单元365通过/2平台跳过，首次即通过。用户再次指出小改即编译消耗时间，本批未调用Clang语法或native/managed编译、运行、GC/故障和包消费，不为6项新增启动新的全25模块作业；继续合并类别，生成阶段后集中执行编译运行矩阵。

原D119-D121/s32/PID34484/child14812全25模块SWIG保持原作业，11月1日00:04:28 JST实际SWIG49724处理Cascade，尚无completion，不因观察超时重启；不含D122。最新完整实际生成仍D118/s22 156608/170530=91.84%。继续FULL-03其他数组/缓冲/指针/一般字符串/模板/流回调/借用/ErrorHandler和owning工厂合同，不能因该整类完成宣称全API完成。报告reports/full-coverage/20261101-fixed-array-inputs-01/status.json。技术规格未变，Word不重生成；当前源与证据均保留，AI不删除目录。


## D123：内联实例C-string字面量使用真实原调用复制，复用原AST整类分类（2026-11-01）

从当前索引枚举全部未测量的公开、有定义、非模板C-string声明，包括1个自由函数，共71项。按原成功TU的header清单选择20个AST，核对原命令成功状态、压缩AST、原TU/source/安装头哈希后以Python重读原JSON；没有调用Clang或产生object/bridge/程序集。49个单一无条件ASCII字面量得到静态存储/NUL证据，22个动态字段、分支或其他返回不放行。生产AstReader通过同一可选instance-literal路径收集元数据；完整signature/native symbol/kind/access/static/const/virtual/参数/ref身份和原头/物理body哈希严格核对，不从方法名或const char*拼写猜安全。

实例开关instance_literal_cstring_returns与原静态规则分离。26个实际实例入口保持原native虚/非虚调用，之后通过CopyNonNullCString作独立std::string复制；不返回冻结字面量常数、不用限定基类调用替代虚分派。空结果先转异常，避免std::string(nullptr)；原生对象/参数在原调用复制结束前仍存活。2个新静态getter沿原静态调用路径；输出仍走严格UTF8 packet、pending-before-decode及finally释放。该合同只准入有上述源证明的getter；未审核借用/动态C字符串、编码、缓冲和外部任意地址不自动支持。运行/异常/GC/分配故障与二进制验证尚未进行。

初次TU选择把同一global namespace在不同模块的header集合混用，漏掉GLTF自由函数；保留失败，用owner+module选择并保留全部71项，复用前4个完整成功批次。资格脚本初次用signature字典对比所有原声明，碰到NCollection_Array1未实例化模板的两个同打印签名而误判；改为完整索引、owner/container顺序及逐原方法字段对比，只有已测量origin可改变。两次附加源码审核分别误用原嵌套名/DecodeAndFree格式以及JS替换字符串的dollar展开，均保留原失败；按实际C++ alias、Decode/finally free及字面插入修正审核器，没有修改产品/生成源码或重新SWIG。

最终s37/qualification02新增28原槽：OCAF24、STEP2、IVtk2，Foundation为0新槽import，共4模块28成员/28形式实际SWIG/source归因，无警告或opaque；373轻量单元371通过/2平台跳过，26实例+2静态原调用、虚分派、null Handle和C#pending/UTF8/finally源形态逐项审核通过。累计合格输入157063/170530=92.10%、164206形式，旧164178形式全保留；49字面量中另21个缺具体模板基类/完整存储的声明仍逐条登记，22动态也未计入通过。

本批不做C++语法/native/managed编译、运行、GC/故障或包消费；继续合并类别，生成阶段后集中验收。原D119-D121/s32/PID34484 child14812全25模块SWIG在11月1日00:32:32 JST仍为同一IGES/31236作业，不含D122/D123，不超时重启。最新完整实际仍D118/s22 156608/170530=91.84%。下一FULL-03具体模板继承/存储及剩余字符串、数组/缓冲/指针/流/回调/借用/ErrorHandler；不能以本输入通过代替完整API验收。报告reports/full-coverage/20261101-inline-cstrings-01/status.json，技术规格未改，无需Word重生成。


## D124：先测量持久化模板实际继承/私有实现与别名身份，观察不计准入（2026-11-01）

新增Inspect-PersistentTemplateAst.py只重读原压缩AST，不调用Clang。两批实际149记录去重127个完整record/51特化，56个特化观测全部TemplateInstantiationPattern关联到同批保存主模板；记录真实模板参数、字段、bases、definitionData、物理范围、parent IDs和private词法上下文。首版s38未包含访问上下文，保留后在s39补采缺失字段；两版观察均非代理输入。StdObjMgt_Attribute<T>::base与StdLPersistent_HString::instance为私有命名实现类；公开派生类不能通过伪造公开C#私有基类来消除缺口。JSON仍可把实际基类打印为StdLPersistent_Value::integer<T>等别名，下一步使用现有canonical_types.py/libclang实际canonical基类/声明身份测量，不用文本替换猜别名。尚未修改canonical index/准入策略，输入仍D123157063/170530，21个owner缺口不计通过。

原D119-D121/s32/PID34484 child14812作业已在11月1日01:11:33 JST自然exit0，25条SWIG命令全exit0，157029成员/164172形式实际归因、零缺失/opaque。14417发布源码文件共1277721620字节逐个SHA和完整集合核验通过；首次集合审核混用Windows/POSIX分隔符而失败，原失败保留，修正审核器后完整复核，没有重启SWIG。持久PATH不变。这是最新完整实际SWIG92.08%，不含D122/D123，不含新模板观察；当前没有活动全量生成。

终态日志实际有150条Warning404，6独立消息来自3组uint8_t/unsigned char容器重复实例化。保留所有诊断，标为开放缺口；不能把source action/CSharp标记归因当作类型闭包/双侧编译。下一FULL-03优先canonical容器别名唯一性，然后上述模板存储/继承及其他未覆盖API。源先行，新的语法/native/managed/运行/GC/故障/包消费均未执行。完整结果见reports/full-coverage/20261101-cumulative-swig-02/status.json，模板观察见20261101-persistent-template-inputs-01/status.json。验收标准未改，无需Word重生成；AI不删除目录。


## D125：外部标量别名由编译器测量，只归并容器身份并保留原API调用（2026-11-01）

完整s32日志的150条404来自3种uint8_t/unsigned char重复模板。新增container_aliases.py经一次冻结libclang C API解析取得三个独立字段的实际canonical unsigned char身份，严格绑定Windows x64、工具锁指纹、Clang/libclang字节、源/标准头/flags和成功结果。辅助namespace只在观察TU内，不入OCCT声明分母；生产索引加入同样观察。无object、DLL或程序集产生。

采用容器CanonicalKeys字典归并实例/别名查找，保持单份values和原依赖/owner；不全局改写原生参数类型和方法台账，避免改变原调用ID。三个容器696→693，显式/默认hasher和Handle backing/snapshot继续共用规范身份。仅实测全局uint8/std::uint8同义类型归并，未知Local::uint8_t、嵌套cv/ref和未批准指针不放行。无手改generated、上游补丁或warning屏蔽。

首轮s41/qualification01通过：原157063/170530输入和164206调用ID全保留，API分子不变；4模块11成员12形式及4个容器helper实际SWIG/source归因零警告/opaque，3规范代理唯一Foundation归属，31份实际C#源码无被忽略uint8代理引用，原native index除支持观察外逐字段无变化。379轻量单元377通过/2平台跳过，覆盖未知alias、cv/ref、3家族归并、字段/源/库/头/flags/目标漂移拒绝。

当前source修复只获定点资格，未做新全25模块SWIG、wrapper C++语法/native/managed、运行/GC/故障或包消费；旧s32完整实际92.08%和150条诊断不改写。当前输入仍92.10%。下一FULL-03恢复D124的canonical基类/别名语义测量及私有实现/公开继承/存储合同，51特化观察和21owner缺口仍未准入。之后合并类别再完整生成，生成阶段后集中二进制/运行/包验收。报告reports/full-coverage/20261101-container-aliases-01/status.json；技术规格未变，无需Word重生成。

D124后续语义测量更正（2026-11-01）：新增可选canonical_results.capture_bases及Measure-PersistentBaseIdentities.py，完整保留原TU/flags，实际测量21owner/21直接边的class声明USR/kind/access和源哈希，两批均成功，379单元377通过/2跳过。原源码明确定义private class template integer/string；之前“别名”判断不准确，实际类身份已由ClassTemplateSpecializationDecl与C API同时确认，未做任何猜测替换。隐式特化declaration_access0为未指定，不能替代原AST的private词法证据。SharedBase默认实参的打印省略仍须按实际语义/原AST闭合，接下来做完整公有/私有继承、存储、继承方法与Handle/OCAF所有权合同；尚无新模板准入或SWIG，全部wrapper编译/运行保持未执行。


D124完整继承重放补充（2026-11-01）：新增record_graph和persistent_templates模块及Replay-PersistentInheritance.py。实际CIndex返回隐式特化的定义身份但不枚举其bases/fields/methods；两批原语义图遗漏14/5个特化的成员，extern显式实例化声明不修复此限制，4次索引解析均保留且未产object/DLL。validate默认拒绝未证明完整的children，不能将空列表当空类/安全存储。随后用原JSON特化/主模板ID、原头哈希/位置、实际CXType参数和USR关联恢复全部21-owner继承，保留原声明而单列解析边；原始省略参数及显式实例化后的全参数打印同时保留，SharedBase两实参不猜替换，USR不解析为名称。

s48/inheritance-replay-05成功闭合72record/71边、49具体record（含特化中的普通嵌套类）、32名称可公开/17私有实现、190原方法/66存储字段，21owner均达Standard_Transient。3次重放失败分别暴露显式声明位置与原主声明位置差异、原默认参数缩写身份缺失，全部保留；最后复用4次已成功语义观察与原JSON，无新编译器调用。395轻量单元393通过/2跳过，实际图独立审核及持久PATH收据通过。此闭包未准入生产索引或SWIG代理，不以32个公开具体record/17私有实现冒充覆盖；当前157063/170530=92.10%和原164206形式不变。下一按整类批量完成公开traits、持久化模板独立资格、经私有基类继承的公开方法及Handle/OCAF所有权；wrapper编译/运行/GC故障/包仍生成阶段后集中执行。所有s43-s48与原证据保留，仅登记未来清理，AI不删除。技术规格未改，无需Word重生成。


D124公开traits与私有继承视图补充（2026-11-01）：probe_traits增加可选subject_validator，普通/标量/数值模板默认资格不变；持久化主体只来自完整原继承图且声明逐字段一致、名称公开、确属Standard_Transient，不靠字符串容许所有模板。53公开主体（32具体）按两个原工具包flags批量采集6项真实traits；首次TDataXtd等实参头缺失失败保留，依据实际索引的类型归属补include后两批零诊断，未排除类型。9个abstract无默认工厂，实际transient没有值复制body探针；无object/DLL或wrapper编译。

公开继承视图保留原storage/base元数据；仅将私有命名实现基类投影到最近公开基类，继承其public非构造/析构方法并保留原签名、符号和隐藏名称，实际public/protected/private名称隐藏按原类优先；using、公开字段、非public或重复基类路径若未来出现须先有独立合同，本批实际均无，不静默展平。独立审核53/53公开方法清单与完整72record原生图一致、33条私有继承记录和17私有实现均不变。Record增加persistent_template独立元数据，不混入既有scalar concrete_template资格；emit明确拒绝仅准备的投影视图，完整Handle/OCAF owner/source/linkage资格尚待实现，不能据traits或inheritance假定保活安全。401单元399通过/2跳过，s51再次读取复核53主体/投影不重复Clang。当前输入157063/170530=92.10%及164206调用ID不变，新SWIG/代理0；完整二进制/运行/故障/包仍生成后集中执行。下一FULL-03整family所有权、模板身份/继承方法准入及类别SWIG。源及失败全保留，AI不删除目录；技术规格未改无需Word重生成。


D124只读存储访问协议补充（2026-11-01）：新增native-only BindingOwnerFields.hxx与persistent_owners类别规则。auto成员指针通过C++17显式实例化取得private/protected字段，接收者为真实公开native类型，编译器保留实际声明类与继承偏移；const auto&返回不复制或修改存储。嵌套private类型从已测量字段值/Handle::element_type推导，仅存在内部native命名空间，不能进入SWIG/C#代理，不直接命名私有类型作公开namespace别名。字段同名歧义、bitfield、非完整存储与环形继承拒绝，Standard_Transient的原子引用计数仍由既有Handle协议处理。canonical_results新增可选capture_aliases，对实际underlying CXType、class USR及所有type argument递归采集，默认路径不变且不解析USR文本。

实际53公开family的44有存储receiver/174字段访问，32来自private实现；扩展两份已成功原AST的8个存储头观察（181记录/72特化观测，非准入数），再对11个私有存储类型16字段做真实索引。4批共190只读访问均零诊断，成员指针/static_assert与真实别名类型由Clang语义解析，0 getter/offset/reinterpret_cast/object/DLL。包括NamedData::pMapData、TreeNode::dynamic、HArray protected实例；公开typedef指向protected实际类型的存在已观察，后续代理需以真实可访问原拼写统一类型身份，不能伪造公开实际类型或丢弃alias覆盖。s55对4份原源逐字节重建/SDK和全部190CXType/USR参数复核，无新Clang，407单元405通过/2跳过。该协议不等于递归owner收集或Handle/OCAF运行安全；动态分派、环、NCollection内容/owned leaf源与文档刷新仍下一FULL-03，emit保持拒绝准备状态，当前157063/170530=92.10%/164206形式和全量分母未变，不能以190源码访问冒充新增生成覆盖。当前wrapper编译/运行/GC故障/包仍后续集中执行。全部源与证据保留，仅登记由用户以后手动清理；技术规格未变无需Word重生成。


## D126：隐藏属性共享identity登记与递归owner核心（2026-11-01）

持久化对象隐藏的TDF属性Handle不能靠父级平铺Data快照来跟踪通过另一代理重新关联文档的变化。TDF_Attribute::Label返回myLabelNode，TDF_Label在零事务Forget/Remove后允许重新Add；本轮为源码检查与风险推导，未运行复现。新增Foundation唯一实现的OwnerDependency内部Handle代理，和普通代理共享registry identity的文档owner；其快照必须authoritative且只含leaf owner。对象条目记录dependency代理数，leaf条目过滤所有依赖pin避免自身/交叉登记环；authoritative自pin输出必须先保留当前leaf owner，不能过滤pin时误丢Data。验证先在mutex内取得强引用，再锁外验证leaf代理；旧/丢弃owner在锁外释放，内部Handle先释放再Untrack，与普通DeleteProxy顺序一致。native-only类按成员导出，不生成C#类型、任意指针构造或重复DLL。

OwnerTraversal使用每次refresh独立的原生身份visited集合、const visitor、共享属性去重与旧pin复用。未知类型显式非authoritative，不能当安全空存储；它不修改或打断OCCT自身强Handle环。190实测字段的生成规则按实际继承识别30个attribute依赖、98 scalar、6 array、31持久化动态Handle、13私有存储Handle、6私有值、6顶层未映射leaf；数组元素中的未映射也保留，独立待办类型共5种Standard_GUID/StdObject_Shape/TCollection_HAsciiString/TCollection_HExtendedString/TopLoc_Datum3D。411生成器单元409通过/2跳过及实际190操作分类通过，只是输入证据。最终s57的native自pin修复未编译；原生语法/构建/跨DLL链接、运行/GC与allocator矩阵全部未运行，不以源码审阅替代。

原NativeOwnership源码11→15场景，allocator5→9场景，保留原10000迭代和旧场景，新增属性重关联、父级失效传播、自/交叉pin过滤、环遍历/pin复用及4个实际std::allocator故障场景，留待生成后集中执行。Foundation共用实现变化后，新候选须重建Foundation和所有依赖wrapper，不混用旧DLL与旧运行结果。当前未接family visitor/动态分派/OCAF trait和完整leaf/source/linkage资格，emit仍拒绝persistent准备元数据；新SWIG/API输入0，157063/170530=92.10%和164206形式不变。下一FULL-03完成上述合同、准入和类别SWIG。该实现不改变技术规格要求，无需Word重生成；全部源和历史证据保留，AI不删除目录。

## D127：完整leaf分类与native只读reader整类生成（2026-11-02）

继续遵守用户批量生成优先、不每小改动编译的要求。新增owner_neutral递归验证完整字段、基类、固定数组及已测量enum；raw pointer/reference/Handle不能推断为中性，仅两种已有精确自有字符串值合同例外。Standard_Transient只认可冻结的refcount存储；GUID、HAsciiString、HExtendedString和TopLoc_Datum3D四种源合同通过。Handle必须由访问器检查精确动态类型，合同不外推到未知派生类。StdObject_Shape保留为递归存储；一次必要的libclang索引补Shape/Location四字段及private TShape目标的真实持久化基类常量，未产object/DLL，未编译wrapper。canonical_results可选capture_constants只使用实际enum常量求值API，不改变默认观测路径。

合并原190项后194字段全部分类，未映射leaf为0只限定该字段计划，不能外推全量类型。persistent_visitors按原字段tag/alias/声明身份生成只读reader与const数组遍历，字段重复、遗漏、重绑定与未映射leaf拒绝；nested_source新增无include模式，原测量模式输出不变。s61一次批量产77种native-only reader源码：53公开主体、Standard_Transient/StdObjMgt_Persistent两根基类、11私有存储、2结构值、6数组与3中性Handle；71种transient按精确typeid匹配后做实际dynamic_cast和字段读取。私有类型仅通过已测量字段/Handle元素推导，不以私有canonical拼写生成公开代理。属性边使用OwnerTraversal.Attribute及调用方提供的AcquireAttribute合同；递归边统一经过visited分派，未知类型合并现有/调用owner并标为非authoritative。未知子类不会继承空owner合同，私有工厂动态类型尚不覆盖；不宣称完整动态分派或运行安全。

实际源码194处字段读取/71个exact guard复核，423生成器单元421通过/2平台跳过，持久PATH不变。新reader未接OCAF hook或生产owner/source/linkage资格，emit仍拒绝persistent准备状态；新SWIG/API输入0，仍157063/170530=92.10%、164206形式，完整实际25模块SWIG仍历史157029/170530=92.08%。全部wrapper语法/native/managed编译、运行/GC/故障、包消费未执行，D126新增原生用例仍仅源码。下一FULL-03补私有factory动态类型及正式准入，再类别SWIG；生成阶段结束后集中重建共用owner核心及依赖bridge。报告reports/full-coverage/20261102-leaf-storage-readers-01/status.json，s58–s61及来源/失败全部保留，目录只登记由用户手动删除。技术规格未改，无需Word重生成。

## D128：原生注册工厂与Handle载荷的精确动态类型闭包（2026-11-02）

不能用公开Static基类覆盖StdObjMgt_Attribute::Instantiate实际创建的private container；也不能调用会Import/Nullify存储的getter来查owner。新增Inspect-PersistentFactoryAST.py，直接以冻结TKStdL/TKStd flags索引两份原注册cxx，保存完整压缩JSON和零诊断日志。66实际工厂特化对应65种构造类型，12个为私有container；构造目标读取原CXXNewExpr内完整CXXConstructExpr的实际desugared类型，不解析或猜测原生声明。

JSON对模板参数本身为模板的TemplateArgument缺少payload。先用同AST RecordType的decl ID绑定现有编译器拼写；同一声明ID可有词法短名与限定名，身份来自ID而非字符串，选择已有最显式拼写，不制造参数。仍无RecordType的12个Collection::instance具体类型，使用编译器隐式default copy/move构造参数中的实际self类型，两者必须一致；词法作用域按原AST解析。未解析USR或mangledName内容，未将空CIndex成员当空类。原AST重放不再调用编译器，原观察和失败不改写。

新增native-only BindingOwnerTypes.hxx，以C++17显式实例化TypeAccess的参数合法命名私有/受保护实际类型，再通过friend返回的TypeIdentity在decltype中获取别名；不创建对象或公开私有C#类型。persistent_factories重放完整原字段与继承，沿源中实际Handle继续收集载荷。最终65注册类型+14存储接收者，共79接收者、248继承record、319字段语义身份在s71的一批libclang解析中零诊断。registered接收者要求实际StdObjMgt_Persistent基类，其他Handle载荷要求实际Standard_Transient，static_assert随成功源保存。最初路径类型错误、模板JSON缺项重放、私有模板实参头缺失、遗漏两Dependency载荷与一处测试fixture字段缺失均保留；未删除类型、压制诊断或重复成功原AST。总计5次必要索引（2原cxx，1失败/2成功字段类别），没有wrapper编译。

与D127的99项重复字段逐项核对实际类型/USR/模板参数一致，合并414项字段和127种reader，121个transient精确typeid guard；65工厂及14载荷类型都在reader集合，包含IgnoreData TShape、Expression/Relation私有载荷。新增gp_Pnt源中性值合同由完整存储递归证明，字段计划未映射leaf为0；未知外部派生仍非authoritative，不继承安全空合同。OcafBindingOwners新增默认兼容的OcafTransientOwnerTraits和仅接受真实TDF_Attribute的AcquireAttribute入口，但没有启用生成specialization或生产准入。既有非属性默认行为保持保守，生产emit仍拒绝准备状态。

s71成功生成的规则源码与s72一致，最后只修正测试fixture；431单元429通过/2跳过，源码414读取/121guard和接收者集合审核通过，不替代native行为证据。新SWIG/API0，157063/170530=92.10%、164206形式及历史完整92.08%均不变。下一FULL-03正式owner/source/linkage资格、公开模板/继承方法准入及类别SWIG；wrapper语法/native/managed编译、运行/GC故障、包消费仍生成阶段后集中执行，D12615/9原生场景未运行。报告reports/full-coverage/20261102-persistent-factories-01/status.json。全部s62–s72和失败/源证据保留，AI未删除或移动；技术规格未变，无需Word重生成。

## D129：持久化输入资格、OCAF根分派接入与实际SWIG（2026-11-02）

persistent_admission在emit入口复核哈希绑定的原继承/53主体traits投影、字段语义、414操作和127reader源码，源协议清单变化要求新source-contract；不能用prepared标志放行，也不能缩小或重复family。重新读取冻结SDK导出函数，将每个公开声明明确分类并重算构造vtable资格，21条无定义/导出声明保持待办，不伪造函数体。此资格只允许生成，native/managed/运行未通过。persistent metadata独立于已审阅标量concrete_template，不放宽后者；具体模板使用独立内部别名，C#仍采用原生身份命名，跨模块沿原唯一拥有者/%import。

OcafBindingOwners在policy定义前按生成宏包含资格header，仅一个OcafTransientOwnerTraits<Standard_Transient>特化，所有静态Handle<T>的非属性分支转换至该root后精确动态分派，避免重复canonical类型特化与定义时序问题；未启用宏时仍为原保守默认。Policy调用延迟至完整定义，生成/资格检查不创建OCCT对象；属性直接走真实TDF规则。所有依赖OCAF的bridge按现有依赖选择同一资格头，头逐字节/哈希复制到stage，owner协议指纹进入全候选ABI，Foundation registry仍唯一实现。没有新公开IntPtr或手写C#代理。

首轮q01发现旧std::exception观察的Record schema比D124少persistent_template字段；独立对比唯一差异为missing/None。support_bases只对此字段执行缺省None迁移，其余原声明、SDK头、traits、原日志哈希严格不变。q02实际OCAF零警告生成841新增槽，但额外全family审计发现21主体被类型归一化错误排除：TOKEN将实际Outer<T>::Static的Static在receiver上下文再限定一次。TypeNames保护已知具体限定声明，whole声明直接保留、Handle内部用已绑定身份暂存；保留普通短名的词法alias遮蔽，新增正/负回归及“全部资格主体必须进入type_owners”检查。未通过删除类型、忽略warning或降低53主体要求处理。

最终s76/q03完整53主体、32新具体record，当前158604/172082=92.17%合格输入、165747形式，原164206全部保留；新增1541槽/形式均在OCAF实生成。分母较原170530新增1552槽，来源为真实具体声明与完整继承面；剩13478，不以旧分母计算。OCAF11934成员/12407形式完成action/PInvoke/C#归因，0 warning/opaque；53/53实际Handle代理、9 abstract无直接Create、public任意IntPtr构造0、pending/Dispose及宏/头stage复制源码审核通过。437单元435通过/2跳过，本轮没有Clang或wrapper语法/native/managed编译、运行/GC故障/包消费。全25模块实际SWIG仍历史s32的157029/170530=92.08%，没有为本批重跑25模块，也没有以新输入冒充累计实际生成。

保留q01失败、q02的真实较窄成功范围、独立21代理缺失审计和q03修复；所有s73–s76、D124–D128及p49来源保留，仅登记手动清理。下一FULL-03剩余模板/原生方法定义、数组/缓冲/字符串/流/回调/借用/ErrorHandler及默认生产索引自动准备，之后集中编译/运行/包矩阵。D12615/9原生场景仍未执行，不与435生成器通过混同。报告reports/full-coverage/20261102-persistent-admission-01/status.json；技术规格未变，无需重生成Word。

## D130：保存AST中的可见header定义与构造上下文（2026-11-02）

D124重放部分具体record时，方法定义状态没有带入完整原AST的函数体集合；原HString::Value明确有CompoundStmt，原记录却为definition_available=false。另一些泛型函数体确因MSVC延迟解析根本没出现在AST，两种情况必须分开。新增header_definitions/Replay-PersistentHeaderDefinitions.py，复用D128两份成功cxx AST，在84个有真实mangled identity、未记可见定义的非函数模板符号中恢复48个header定义；没有新增编译器调用。普通函数模板9项及真实未导出.cxx定义继续待办，不用文本或猜参数填空。

定义解析先检查实际声明/previousDecl连通分量，再沿单向TemplateInstantiationPattern追原声明；绝不从primary反向借用其他特化。原声明族存在.cxx体时阻止header primary回退，redecl种类/名字/非空native identity必须一致；节点体、冻结header、实际物理范围字节与跨TU同symbol定义均核对。定义观察为源资格，不等于实例化或链接通过。已有ASCII单字面量合同用于新增PName映射，保留原虚调用和独立UTF8复制；任意表达式/分支仍拒绝。原始graph/traits和SDK源码不改，资格overlay单独保存header证据；ABI只纳入symbol与源字节身份，不纳入AST指针ID或缓存路径。

linked_projection补入两个非投影原生公共根基类再验证完整vtable资格，避免漏掉基类非pure final overrider；新增负例证明缺失基类定义仍会关闭派生默认工厂。最终s79以该上下文复核s78的53投影逐字段一致，未重复成功SWIG。恢复24默认Create是原Clang traits与现有header/SDK定义联合资格的辅助构造类别，不增加公开声明分母；9个abstract仍无Create。

实际OCAF11950成员/12423形式、16新公开槽/形式归因零warning/opaque；当前158620/172082=92.18%、165763形式，旧165747全保留，剩13462。53实际代理及24新默认Create源码、pending/Dispose/public IntPtr0通过，443单元441通过/2跳过。本轮Clang/wrapper语法/native/managed编译、运行/GC故障、包消费全部未执行；D12615/9原生场景仍源码。84观察中36未获header证据，与当前19条方法定义/导出待办口径不同；SharedBase两inline方法因当前AST延迟解析未给body仍待做，绝不从源码字符串推断。完整25模块实际生成仍旧s32/旧分母92.08%，没有重跑。

下一FULL-03继续剩余API类别、模板/原生定义和fresh生产索引自动准备，随后集中二进制/运行矩阵。来源s77–s79及所有历史证据保留，只登记手动清理，AI未删除或移动。报告reports/full-coverage/20261102-header-definitions-01/status.json；技术规格不变无需Word重生成。


## D131：自有集合/标量迭代器的完整源合同与类别SWIG（2026-11-02）

**2026-11-02 D131：自有集合迭代器整批输入与5模块SWIG完成，编译/运行未做。** 新增Expr三种迭代器、Interface_CheckIterator及TopOpeBRepBuild_BlockIterator共5种owning代理；恢复104个公开槽/119种调用形式，旧165763形式全保留，当前 **158724/172082=92.24%，剩13358，165882形式**。Express/Modeling/DataExchange/STEP/IGES实际83114成员/86731形式归因零warning/opaque，5代理/pending/Dispose/任意public IntPtr0及29处guard源审核通过。448轻量单元446通过/2跳过；生成源s81、最终资格/测试源s82，强化header库存与裸引用拒绝后5合同完全一致，未重复SWIG。[D131报告](../reports/full-coverage/20261102-collection-iterators-01/status.json)。

完整方法清单、真实storage/traits及原hxx/cxx/lxx哈希逐项绑定；集合元素必须是实际transient Handle，独立AsciiString复用已有自有存储合同，未知模板/裸指针/Handle引用不准入。只读类型化私有字段收集owner，不调用Start/Content/Next；保留原共享游标与集合，增加空Handle、Destroy后游标、整数游标/Extent溢出和同底层集合Merge保护。来源父目录缺失的首次失败及s80源保留，未删减API或降低规则。

本轮Clang/wrapper语法/native/managed编译、运行/GC故障/包消费全部未做；最新完整25模块仍历史s32的157029/170530=92.08%。Sweep/HLRBRep未初始化状态与其他借用迭代器继续待办；D130定义资格及fresh生产自动准备未关闭。下一 **FULL-03** 继续剩余类别，生成阶段完成后集中验证；s80–s82及全部原输入保留，只登记手动清理，无活动构建。以下D130及更早为历史快照。

技术规格与验收要求未变，无需重生成Word。


## D132：原AST自有CString快照与可空UTF8输出（2026-11-02）

**2026-11-02 D132：自有CString返回类别与7模块SWIG完成，编译/运行未做。** 31类型/56候选方法的原AST中38个原方法准入，新增87公开槽/91调用形式，旧165882形式全保留；当前 **158811/172082=92.29%，剩13271，165973形式**。7模块实际91504成员/95413形式归因零warning/opaque，新增91形式的MaybeNull、null/空区别、pending先于Decode与finally释放源码审核通过。455轻量单元453通过/2跳过；生成源s85，最终资格/测试源s87，38合同及实际输出规则完全一致，未重复SWIG。[D132报告](../reports/full-coverage/20261102-owned-cstrings-01/status.json)。

仅对实际this自有AsciiString/Handle字段、受既有存储合同保护的AsciiString根、字面量和null返回建立快照；所有return均从真实AST分类，局部临时、裸指针字段、偏移和未知转发继续待办。执行原调用一次后立即复制，NullableUtf8为内部结果类型，不产生公开代理或任意IntPtr构造；null与空串分别传递，分配失败仍抛异常。27次必要原cxx语义索引无诊断；重放全部复用成功输入、无新Clang。生产build_index已接自动准备入口，完整fresh生产尚未跑。

本轮wrapper语法/native/managed编译、运行/GC故障/包消费全部未做；最新完整25模块仍历史s32的157029/170530=92.08%。下一 **FULL-03** 优先审查保留型const char*输入（Draw_Drawable3D::Name存入myName，而当前字符串输入只覆盖调用期间），继续其余CString/缓冲/流/回调/模板/借用类别及持久化自动准备/定义资格；生成阶段后集中验证。s83–s87与全部原输入保留，仅登记手动清理，无活动构建。以下D131及更早为历史快照。

技术规格和验收要求未变，无需重生成Word。


## D133：显式进程寿命UTF8符号替代保留型临时串输入（2026-11-02）

**2026-11-02 D133：保留型CString输入迁移与Foundation/Draw SWIG完成，二进制/运行未做。** 55个原Name setter从临时string封送迁移为显式Utf8Symbol，原生成员ID/分母保持不变；**输入仍158811/172082=92.29%，剩13271，165973形式**。165918旧形式保留，55危险临时串形式由55符号形式替换，辅助类型不计新增OCCT槽。两模块实际13701成员/14276形式归因零warning/opaque，55实际setter、唯一Foundation符号代理及pending/Dispose/内部IntPtr源审核通过。458轻量单元456通过/2跳过；生成源s88，最终源码/工程清单s90。[D133报告](../reports/full-coverage/20261102-retained-cstrings-01/status.json)。

Utf8Symbol显式按UTF8内容去重，字节不可变并存续到进程结束，Dispose只释放当前值包装；因此原生Handle/浅复制仍可保留地址，不靠代理数量猜测原生可达性。Null符号与空串区分，嵌入NUL拒绝；提供唯一项/字节计数，普通字符串不自动intern。唯一名称持续增长会相应保留内存，此合同见[寿命说明](retained-cstrings.md)，不是无泄漏实测。

首次轻量检查发现新源文件放错工程生成函数，失败保留；已修正为Foundation唯一源，在s90独立重生成native清单。s88原错误清单保留为证据，实际SWIG/C++服务源码规则与最终源一致、55合同复核一致，未重复SWIG或直接改旧generated。新增真实Draw基类/虚调用、native副本及10000/并发/NUL/统计用例仅源码，C++/C#编译、运行/GC/故障/包消费均未运行。最新全25模块仍历史s32/旧分母92.08%，全量尚未完成。

下一 **FULL-03** 审查其余17种裸字符字段候选、Draw/TCL重新赋名/借用返回及其余模板/缓冲/流/回调/迭代器；持久化fresh自动准备/定义资格仍待办，生成阶段后集中当前源码完整验收。s88–s90与所有旧输入保留，只登记手动清理，无活动构建。以下D132及更早为历史快照。

技术规格和验收边界未改，无需重生成Word。


## D134：保留型CString值成员和构造类别的显式符号迁移（2026-11-02）

**2026-11-02 D134：保留型CString的值成员/构造类别输入与两模块SWIG完成，编译/运行未做。** BRepFill_AdvancedEvolved路径setter、Interface_FileParameter的CString Init及Interface_MSG六种构造共8个原方法/9种形式迁移为显式Utf8Symbol；只转换实际保留的参数，其他字符串/标量参数及real构造的原默认调用保持不变。旧165964形式保留，9临时串形式换为9符号形式，全部158811原生成员ID及172082分母不变；**当前仍158811/172082=92.29%，剩13271、165973形式**，本批没有新增OCCT槽。

Modeling/DataExchange实际33267成员/35498形式归因零warning/opaque；9形式的原setter/构造、8处非空符号guard、pending/Dispose/任意public IntPtr0及Foundation唯一符号源清单审核通过。461轻量单元459通过/2平台跳过。17种原裸字符字段候选已记录源码观察，复制/查找、直接保留、条件保留和整块借用分别标注，不能由复制输入推断其他存储生命周期安全。[D134报告](../reports/full-coverage/20261102-retained-cstrings-02/status.json)。

生成源s91；源检查发现新增native用例误把BRep私有字段当protected，s92改为真实类型化成员指针的显式实例化读取。原s91保留，全部生成规则/原生服务和63份当前合同与s92一致，未重复SWIG。新增真实BRep、FileParameter副本/null、六种MSG构造及key-only复制场景仍只有源码；Clang、wrapper语法/native/managed编译、运行/GC故障/包消费均未做。最新完整25模块仍历史s32/旧分母92.08%，没有当前累计生成或全量完成结论。

下一 **FULL-03** 优先处理ParamSet混合外部/页存储及长度、原始自有缓冲的浅复制/未初始化状态，并继续VTK/二进制缓冲/流、Draw/Tcl借用名、回调/视图、模板与持久化fresh准备/定义资格；生成阶段后集中完整验收。s91/s92及全部原输入和证据保留，只登记手动清理，无活动工具作业。以下D133及更早为历史快照。

技术规格和验收要求未变，无需重生成Word。


## D135：独立OCCT源码副本、CMake唯一替换及SDK修补身份（2026-11-02）

**2026-11-02 D135：ParamSet原生源码缺口的独立修补、生产选择入口及输入重发射完成；没有编译或新SWIG。** 两个精确C++副本处理FileParameter默认字符字段未初始化、ParamSet覆盖后续节点/重复计数、扩容错误重定位外部地址、重复Destroy及已销毁/下标范围访问；官方原文件和公开头/对象布局未改。原文件/头、替换规则、独立diff和结果SHA全部冻结；CMake延迟替换目标SOURCES，SDK复用要求同一修补身份，身份已加入wrapper ABI。[D135报告](../reports/full-coverage/20261102-source-overrides-01/status.json)。

实际CMake fixture为project NONE，两个源的选择、重复原文件拒绝、缺失必需target拒绝/未选择target记录三类通过；它不是完整OCCT配置或编译。首次检查误判CMake换行诊断的失败保留，修正只规范诊断空白，未降低拒绝条件；正例和负例原配置/源/hook/命令核对后重放，没有重跑成功测量。469轻量单元467通过/2平台跳过，新增生产reuse入口确证旧SDK在任何复制前被拒绝。

全部旧165973形式和158811成员ID保留，分母172082不变，**输入仍158811/172082=92.29%，剩13271**；本批新增API及实际SWIG均为0，只重发射25模块输入和正确native清单。生成/配置资格源s94，最终s95只增加production入口单元，全部生成/native/patch规则相同。当前输入ABI要求独立修补，新二进制验收必须重建TKXSBase和完整wrapper；p49仍可提供原头/AST，不能复用其未修补SDK充当新源码通过。

原生链表/混合页增长/默认空值/范围/重复销毁用例仅源码。完整OCCT配置、Clang、wrapper语法/native/managed编译、运行/GC故障/包均未做；最新完整25模块仍历史s32/旧分母92.08%，最近实际两模块SWIG仍D134。下一 **FULL-03** 补长度/整数溢出、自身页别名与分配回滚、借用结果及保留输入映射；继续其他缓冲/流/VTK/DrawTcl/回调/模板/持久化fresh准备。生成阶段后集中验证；s93–s95及所有旧来源保留，只登记手动清理，无活动工具作业。以下D134及更早为历史快照。

这些是源码发现和修补输入，不是native运行修复验收；剩余长度/分配/借用问题不能由它们推断通过。技术规格已有独立补丁要求，本轮未修改技术规格，无需重生成Word。


## D136：带长度的稳定串输入、追加准备与迭代链（2026-11-02）

**2026-11-02 D136：ParamSet带长度的稳定串输入与DataExchange SWIG完成，编译/运行未做。** 原Append(const char*,int,ParamType,int)迁移为显式Utf8Symbol；非负长度先按实际UTF8字节上界检查再复制，负长度保留借用语义，null借用与零长复制空串区分，原接收对象/分派/整数返回保留。冻结间接存储路径及精确SDK修补身份，字节长度帮助函数不进入公开C#；165972旧形式保留、1临时串形式由1符号形式替换，全部成员ID及分母不变。**输入仍158811/172082=92.29%，剩13271、165973形式**。[D136报告](../reports/full-coverage/20261102-paramset-inputs-01/status.json)。

DataExchange实际6691成员/7216形式归因零warning/opaque，新增入口的原调用/字节guard/整数返回/pending/Dispose及任意public IntPtr0源码审核通过。64份当前保留输入合同；472轻量单元470通过/2平台跳过。更新后的两源独立修补通过三类CMake project NONE选择/拒绝fixture：追加先准备输入/页/参数槽、成功后发布计数/节点，自身页别名先复制，整数边界检查；追加/索引/范围定位及唯一链清理迭代化。官方原件和公开布局未改，SDK身份更新为F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099，旧SDK不能用于本批二进制验收。

真实别名扩容、无效长度不改计数、null/空串、10000节点链/访问/范围/释放及外部列表Clear用例仅源码。底层DynamicArray在登记新块前已分配内存，其登记失败的清理仍未证明，不能宣称总分配回滚或无泄漏；借用结果/外部所有权继续待办。完整SDK配置、Clang、wrapper语法/native/managed编译、运行/GC故障/包均未做。最新完整25模块仍历史s32/旧分母92.08%；当前不是全量完成。

用户再次询问全部SWIG进度，后续 **FULL-03** 优先推进尚未纳入的API输入和生成；已从当前台账单列404个CString返回槽/166个原方法候选（未作寿命准入，不计覆盖），优先核实分支字面量、调用期输入/静态/RTTI字符串返回。现有借用/容器故障、其他缓冲/流/VTK/DrawTcl/回调/模板和持久化fresh准备/定义资格仍保留；二进制/运行集中在生成阶段后。s96及全部前序来源/证据保留，只登记手动清理，无活动作业。以下D135及更早为历史快照。

技术规格和验收要求未变，独立修补已受现有规格约束，无需重生成Word。


## D137：静态字面量/null完整控制流的CString批量映射（2026-11-02）

**2026-11-02 D137：字面量/null分支返回类别的输入与7模块SWIG完成，编译/运行未做。** 自动扫描134类/170原方法，从实际原源码AST按完整控制流准入24原方法，新增43公开槽/43形式，旧165973形式全保留。**当前输入158854/172082=92.31%，剩13228，166016形式**；分母不变，辅助NullableUtf8不计OCCT覆盖。[D137报告](../reports/full-coverage/20261102-literal-cstrings-01/status.json)。

不是逐条手写包装：通用AST规则处理if/else、条件返回、switch/default/贯穿/break及throw路径，所有正常出口均须实际静态ASCII字面量或null；未知动态值、局部/借用字段、循环或不完整路径继续待办。静态成员定义只凭同一mangled symbol的真实previousDecl链恢复。原调用/接收对象/虚分派保留，复用独立NullableUtf8快照；null与空串区分，pending先于Decode且finally释放。

7模块实际99894成员/103980形式归因零SWIG warning/opaque；43新增形式的可空返回、pending/释放、Dispose及任意public IntPtr源码审核通过。486轻量单元484通过/2平台跳过。首轮106次必要原cxx语义索引中RapidJSON的9条warning pragma诊断未审核而失败，原日志保留；精确绑定诊断/命令/Clang/源码和7个来源头后重放，无新增Clang。隔离副本审核清单路径误判的首次输入失败也保留，修复为原件及副本内容身份核验，没有抑制诊断或放宽警告集合。

当前源s100，输入lc01/inputs；s97–s99及全部首次失败/AST/来源保留，AI未删除目录。完整25模块仍历史s32/旧分母92.08%，本批不是当前全量累计SWIG完成。新修补SDK、wrapper语法/native/managed编译、运行/GC故障/包均未做，修补身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099继续要求新SDK。下一 **FULL-03** 按类别补其余CString/RTTI/借用/自由函数、模板/缓冲/流/VTK/DrawTcl/回调/视图及持久化fresh准备/定义资格，二进制/运行集中在生成阶段后；容器分配失败清理等旧缺口仍待办。无活动作业。以下D136及更早为历史。

技术规格和验收边界未改，无需重生成Word。


## D138：输出流引用原别名与原始字节捕获（2026-11-02）

**2026-11-02 D138：输出流原引用别名类别的原始字节输入与7模块SWIG完成，编译/运行未做。** 自动扫描125类/151原方法，136原方法从实际AST通过返回参数身份与正常出口闭合检查；新增182公开槽/185形式，旧166016形式全保留。**当前输入159036/172082=92.42%，剩13046，166201形式**；分母不变，内部字节结果不计OCCT槽。[D138报告](../reports/full-coverage/20261102-stream-aliases-01/status.json)。

输出参数收敛为独立byte[]，不把二进制解码为字符串；原调用一次，其余参数/默认形式/接收对象及虚分派保留。每个return须指向原输出流ParmVarDecl，原生返回后再比较实际流地址，其他流返回经异常通道报错，随后复制字节。badbit/failbit、pending先于复制、finally释放及Dispose/任意public IntPtr源码审核通过。调用方自有/保留/输入流、状态返回及15个转发或其他返回候选仍待办，不宣称完整std::ostream代理。

首轮s101的字符串版本实际SWIG自然完成，但源码发现BinTools真实write二进制，不能作为本批二进制API通过；完整源/输出/发现证据保留。s102改原始byte[]及长度包，136原方法定义/源/别名证明与首轮逐项一致；原122次必要cxx索引无诊断，重放新增Clang0。最终7模块实际54272成员/57245形式归因零warning/opaque；494轻量单元492通过/2跳过。新增NUL/非法UTF8字节、空值、长度/null拒绝的托管用例仅源码，未编译或运行。

当前源s102，输入sa01/inputs；s101/s102、全部原AST/首次尝试及s100/p49来源保留，AI未删除。完整25模块仍历史s32/旧分母92.08%，不是当前累计全量生成。新修补SDK、common字节封送及wrapper语法/native/managed编译、运行/GC故障/包均未做，SDK修补身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099未变。下一 **FULL-03** 继续按类别补转发流别名/状态流/自有与输入流及其余CString/RTTI/模板/缓冲/VTK/DrawTcl/回调/视图/持久化准备与定义资格；生成后集中二进制/运行验收，旧分配/借用问题仍保留。无活动作业。以下D137及更早为历史。

技术规格和验收边界未改，无需重生成Word。


## D139：自有内存流和调用期引用的批量映射（2026-11-02）

**2026-11-02 D139：自有原生内存流与调用期流引用类别输入/7模块SWIG完成，编译/运行未做。** 74类/131原方法候选中24原方法通过真实AST直接标准流使用检查，新增26公开槽/28形式，旧166201形式全保留。**当前输入159062/172082=92.43%，剩13020，166229形式**；分母不变，内存流辅助API不计OCCT槽。[D139报告](../reports/full-coverage/20261102-memory-streams-01/status.json)。

Foundation唯一NativeMemoryStream拥有真实二进制stringstream，Share/复制保留同一流和状态，最后包装释放存储；支持字节读写/Reset/快照、独立输入输出光标、SeekOrigin、EOF/fail/bad与清错。原方法一次调用，其他参数和状态/值/Handle返回保留；原流引用返回先核对实际地址，再返回独立Share包装。托管Read先检查释放与数组上界，字节编码/复制后finally释放；Input/Output只在native，任意public IntPtr为0。[接口说明](native-memory-streams.md)。

必要原cxx语义索引55次无诊断；source-02重放新增Clang0，24定义/源/分类逐项一致。504轻量单元502通过/2跳过。最终7模块实际55921成员/58785形式归因零warning/opaque；28新增形式、唯一Foundation代理、跨模块getCPtr、pending/Dispose/字节包及原地址返回审核通过。审核器首次把SWIG临时变量后缀当固定名字的失败保留，修正只匹配真实赋值操作。当前源/输入s106 ms01/inputs，s103–s106及全部证据保留，AI未删除。

107候选仍待源证明，包括未知转发/非成员插入提取、保留引用/回调/局部保留对象、三处std::istream与Standard_IStream声明拼写关联；虚分派体不能证明派生实现不保留流，继续待办。既有文本/字节捕获不改，原全局默认流省略形式不冒充内存流。新增原生共享/双光标/EOF/边界及托管字节输入用例仅源码。完整25模块仍历史s32/旧分母92.08%；本轮内存流/native/managed编译、运行/GC故障/包均未做，SDK修补身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099未变且仍需新SDK。下一 **FULL-03** 按类别补标准非成员流/实际callee图/保留与虚分派协议、精确流别名声明及其余模板/CString/RTTI/缓冲/VTK/DrawTcl/回调/视图/持久化准备与定义；生成后集中二进制验收，旧分配/借用问题继续保留。无活动作业。以下D138及更早为历史。

技术规格和验收边界未改，无需重生成Word。


## D140：真实调用目标与无假定的流转发求解（2026-11-03）

**2026-11-03 D140：真实标准流调用目标与转发图输入/7模块SWIG完成，编译/运行未做。** 同一74类/131原方法候选中，合格原方法由24增至53，按独立叶节点33/转发16/再转发4求解；新增29公开槽/35形式，旧166229形式全保留。**当前输入159091/172082=92.45%，剩12991，166264形式**；分母不变。[D140报告](../reports/full-coverage/20261103-stream-callees-01/status.json)。

同版Clang的libclang补充63次必要语义解析，无诊断且不产生对象/二进制；库实际版本/SHA及原工具链指纹另锁，原生产锁不改。每次调用的真实namespace/native symbol/canonical声明/源码范围/头文件来源和全部include哈希绑定；std字符插入提取与同名全局/自定义运算符严格区分。原AST重放新增Clang命令0。转发图从原节点重新证明，不信任旧通过标记；只有已证callee的真实符号、参数位置/方向和返回别名匹配才准入，未证循环继续待办。[规则说明](stream-call-qualification.md)。

原调用一次，NativeMemoryStream及原状态/值/Handle返回和默认形式保留，流返回仍核对实际地址后Share。7模块实际68242成员/71570形式归因零warning/opaque，35新增形式的getCPtr/Dispose/pending/字节及唯一Foundation代理审核通过。510轻量单元508通过/2跳过；首轮10个无关fixture因缺少Clang字段失败保留，已限定仅实际流候选进入语义资格。s109检查源与s110全部生成/工具/锁/测试相同，s110只另加说明文档；最终53合同及语义上下文重资格一致，未重复成功生成。

当前s110 sc01/inputs；s107–s110和全部初始/语义/AST/失败证据保留，AI未删除。78原方法候选及其余虚分派/保留引用/回调/标准操纵器/字符串/未知callee、三处精确流别名声明关联继续待办。完整25模块仍历史s32/旧分母92.08%；本轮wrapper语法/native/managed编译、运行/GC故障/包未做，修补SDK仍须新建，身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099未变。下一 **FULL-03** 继续上述流类别与其他模板/CString/RTTI/缓冲/VTK/DrawTcl/回调/视图/持久化准备和定义资格；生成后集中二进制验收，旧分配/借用缺口保留。无活动作业。以下D139及更早为历史。

新增工具资格补充锁不升级或替换OCCT/Clang版本；技术规格和验收边界未改，无需重生成Word。


## D141：自持有网格迭代器、样式属性identity pin与独立root游标复制（2026-11-03）

**2026-11-03 D141：网格迭代器/样式所有权输入与当前全部25模块SWIG完成，编译/运行未做。** 四种RWMesh迭代器批量新增68公开槽/77形式，旧166264形式全保留；**当前输入及本批实际SWIG均为159159/172082=92.49%，剩12923、166341形式**，分母不变。MeshExchange由234/319增至302/319=94.67%。[D141报告](../reports/full-coverage/20261103-mesh-iterators-01/status.json)。

抽象基类仅提供非拥有继承视图，具体不可复制迭代器拥有Shape/网格/样式；空/耗尽Next与UV/法线原生回退保留，真正解引用处检查current/下标。共享三角网格删除原有法线后，未初始化曲面适配器的回退在调用前拒绝。跨模块派生类型同步闭合基类和样式特征；抽象/不可复制值不再生成无效的by-value复制typemap。

Style、DocumentNode、DocumentExplorer、NodeAttributes独立提取文档所有者，材质/工具/NamedData使用现有共享identity pin跟随属性别名变更和失效。Explorer自动复制先复制值，再按原游标真实identity重绑定新root序列；默认/非首位/耗尽位置保留，不依赖原C#对象存活。全部旧原生调用形式保留。[映射说明](mesh-iterator-mapping.md)。

本批25模块SWIG的159159成员/166341形式均有实际导出/PInvoke/C#归因，零warning/opaque；8种代理的Dispose/getCPtr/pending/隐藏材质pin及复制factory源码审核通过，任意public IntPtr构造为0。519轻量检查517通过/2跳过。s111首次抽象复制typemap测试失败及标准流参数清单未归一化的输入失败、两次物理头名准备失败全部保留；s112仅输入成功，补跨模块闭包后用新s113完整生成。s114–s115只加行为测试/fixture源码和说明，277份产品/生成器测试/锁输入与s113相同，没有重复未变成功测量。

当前s113 mi01/inputs与generated，最新完整25模块生成已更新到本批，历史s32/旧分母92.08%保留。原生样式复制/材质重关联/独立节点及Explorer游标、托管真实网格/边界/父释放/共享法线变更用例仅源码，原生fixture只准备输入。新修补SDK、wrapper语法/native/managed编译、运行/GC故障/包均未做；SDK修补身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099未变。下一 **FULL-03** 继续TDF文档游标及其余自持有迭代器、模板/CString/RTTI/缓冲/GL函数回调/流/VTK/DrawTcl/持久化准备与定义资格；现有DynamicArray分配清理及借用缺口不关闭。s111/s112/s114已完整归档并逐文件校验，新增3个目录列为可手动删，共1993文件/1504307371字节；s113/s115、全部归档和其他失败/来源证据保留，AI未删除。见[手动清理](manual-cleanup.md)；无活动作业。以下D140及更早为历史。

未修改技术规格或上游原件；本批新增规则与测试源码不触发Word技术规格重生成。


## D142：TDF原生游标、移除属性尾链与按类别集中原生验证（2026-11-03）

**2026-11-03 D142：TDF文档游标输入与11模块SWIG完成，原生所有权fixture通过。** 三种游标20槽及DocumentNode的ChildIter字段2槽共新增22槽/28形式；**当前输入159181/172082=92.50%，剩12901、166369形式**，旧166341形式全保留。[D142报告](../reports/full-coverage/20261103-document-cursors-01/status.json)。

Child游标独立保留Data，ChildID同时保留内部游标和当前属性identity pin；Attribute游标保留真实当前/后续myNext链的Handle与文档pin，防止属性移除后只剩裸指针。只在原生空label解引用和Child耗尽递增前检查；ChildID/Attribute耗尽Next及null Value保留原行为。重新初始化释放旧pin，跨模块/样式闭包只生成一个Child owner trait；私有读器以decltype(auto)保留裸指针字段的顶层const。[映射与限制](document-cursor-mapping.md)。

11模块实际100965成员/105424形式归因，零SWIG warning/opaque；3种C#代理、复制/输出/Dispose/pending及Node字段源码审核通过，任意public IntPtr构造0。524轻量检查522通过/2跳过。fixture初始不存在的inline文件名、弃用接口诊断及错误首尾类型导致的三次访问冲突全部保留；改为真实inline清单/what及显式追加并先核验类型，既定所有权验收不变。原生6场景/8生成guard最终编译运行通过，零warning，每场景registry归零，三个实际OCCT加载来源匹配；该fixture仅使用源码未变的p49 TDF/TKernel/TKLCAF，不代表完整SDK/wrapper或托管运行通过。

当前s117 dc01/inputs与11模块generated；D141仍是最近完整25模块生成。s116首次测试fixture缺type_policy及新增字段审计过严失败保留，s118–s124只补测试/fixture工具与说明；281份产品/锁/生成器测试输入与s117一致，最终5份fixture源与作者目录一致，未重复成功生成。托管4场景仅源码。当前修补SDK、wrapper语法/native/managed、托管运行/GC故障/包均未做；修补身份F65EEDCE1A44A2CDFD8DE7FE3D013F895CAAEE4A36E814222D9B7837E47A8099不变。

AttributeIterator原始LabelNodePtr构造/PtrValue仍待办；另外发现现有TDF_Data.Destroy会销毁活动标签树且缺少重复销毁保护，其已有绑定入口的显式生命周期安全尚未解决。下一 **FULL-03** 继续这一缺口和其余迭代器/模板/CString/RTTI/缓冲/回调/流/VTK/DrawTcl/持久化；仍非全量完成。s116–s124及本批全部证据保留，只登记手动清理，新增可立即删目录0，AI未删除/移动；无活动作业。以下D141及更早为历史。

本批没有修改技术规格或上游原件；新增生成规则与测试无需重生成Word。原生fixture是本次完成类别后的定点验证，完整构建仍按批次集中，不恢复逐小改动构建。


## D143：沿用已有命名空间Functions类，避免重复实现转换（2026-11-03）

**2026-11-03 D143：TopoDS命名空间入口查找已核对，无产品变更。** s113实际生成的`OCCT.TopoDSFunctions`已有Vertex/Edge/Wire/Face/Shell/Solid/CompSolid/Compound及各自Mutable共16入口，s117输入逐项相同。原生转换调用、独立值复制、TypeMismatch到InvalidCastException及pending通道均由已有生成源码确认；不是缺失API，也不新增覆盖。通用命名空间查找清单另列22个静态类/603原槽。[消费命名说明](native-api-consumption.md)、[只读报告](../reports/full-coverage/20261103-topods-namespace-audit-01/status.json)。本次无Clang/SWIG/编译/单元或运行测试，覆盖仍159181/172082=92.50%，二进制/包状态保持D142未完成。下一FULL-03不变。

原C++命名空间与同名SWIG类会发生符号冲突，继续沿用通用Functions后缀。Mutable区别原native重载，返回值仍遵循既有独立值复制政策；不创建实时mutable别名，不增加OcctSharp兼容桥。技术规格未变，无需重生成Word。


## D144：原生标量引用同次调用赋值，不返回持久ref（2026-11-03）

**2026-11-03 D144：可写标量/枚举引用返回的通用赋值规则及累计输入完成，未运行SWIG/编译/测试。** 245个原生成员新增245个setter调用形式，涉及17个模块；原166369形式全保留。**输入覆盖仍159181/172082=92.50%，剩12901，输入形式166614**；辅助赋值不新增OCCT声明槽、不提高分子。[D144报告](../reports/full-coverage/20261103-scalar-references-01/status.json)、[签名与映射](scalar-reference-assignment.md)。

原getter保留；setter一次取得原方法的可写引用并直接赋值，保留参数/分派/空值及必要下标guard、异常和owner刷新，不暴露地址。值代理/Handle/命名空间与静态门面统一处理，继承签名/默认形式及真实SetX名称冲突按通用规则处理；一个同名native setter以确定性辅助名避让。BOPAlgo_ArgumentAnalyzer的SetStopOnFirstFaulty、SetArgumentTypeMode、SetSelfInterMode及其余7个bool模式、SetOperationType枚举共11项已准备输入。应用只查自干涉时必须显式写Stop/ArgumentType=false、SelfInter=true、其余模式=false；包装器不改原默认值。

当前s125 sr01/inputs；7份生成器/配置/工具/待执行回归源与作者目录一致。245条实际输入赋值与原槽异常trace源码审核通过；第一次源码审核未考虑既有具体模板native别名lowering的失败保留，按原alias映射核对后通过，无产品重生成。新增6项单元仅源码，未执行；Clang/SWIG/wrapper语法/native/managed/运行/GC故障/包均未做。最近实际受影响SWIG仍D142/s117、完整25模块仍D141/s113，旧C#文件尚无这些setter，不能视作可运行新包。SDK修补身份不变且仍需新建。下一 **FULL-03** 继续类别输入，后续统一SWIG并集中检验；TDF显式Destroy/HWND/其余生命周期缺口不关闭。s125及证据保留，只登记手动清理，新增可立即删目录0，AI未删除/移动；无活动工具。以下D143及更早为历史。

生成规则补齐既定引用映射要求，没有新增CAD工作流或改变技术规格；无需重生成Word。当前用户明确要求本次不小批编译/测试，全部验证状态保持未运行。


## D145：按真实虚函数与调用期所有权设计回调，保留应用跨距契约（2026-11-03）

**2026-11-03 D145：三个ShapeUpgrade跨距override的源码审查与回调方案登记完成，功能未实施。** 当前Handle代理的Compute不是C# virtual，未接通真实native派生director，也没有受控protected状态、注册/调用寿命及reverse-PInvoke错误协议。旧应用ExactCurve2dSpans/ExactCurve3dSpans/ExactSurfaceSpans的原生虚调用、所需字段、工具Handle保留与Init→Compute→Build链已核对；ShapeDivide会catch Standard_Failure并转换FAIL2，方案必须在外层保留回调原异常。[准确缺口与方案](scoped-virtual-callbacks.md)、[源码审查报告](../reports/full-coverage/20261103-scoped-callback-audit-01/status.json)。

本项仅登记5个类别缺口及选择性真实native派生/回调期状态token/Handle工厂/强pin/受控base调用和异常方案，不写业务积分兼容桥，不降低原面积分跨距和完整矩积分契约。无生成器/上游/generated变更，无SWIG/编译/单元或运行测试，覆盖与当前输入保持D144：159181/172082=92.50%，166614输入形式。下一FULL-03继续；回调能力仍未实施。

此项是方案和待办，不启用directors、不改变技术规格；未来需逐合同实现并集中实测后才能标为支持。


## D146：使用原C++默认省略形式，保留选定面pcurve表示（2026-11-03）

**2026-11-03 D146：省略默认标量指针的通用规则及累计输入完成，未运行SWIG/编译/测试。** 35个原生槽新增36调用形式，涉及Foundation/Topology/Modeling/Visualization；旧166614形式及245个D144赋值形式全保留。**当前输入159216/172082=92.52%，剩12866，166650输入形式**。[D146报告](../reports/full-coverage/20261103-default-scalar-pointers-01/status.json)、[准确C#签名与语义](default-scalar-pointer-forms.md)。

BRep_Tool.CurveOnSurface(edge,face,ref First,ref Last)及surface/location原重载的省略形式已准备；原函数负责选定face/方向和null/range行为，wrapper不换face、不增加投影/重建，保留原函数自身的平面投影分支。Adaptor可能解包trimmed至basis，复用实例遇null不Reset，因此不作为原始pcurve的完整等价替代。显式scalar pointer形式35项继续在待办，未开放IntPtr。

当前s126 dp01/inputs；8份相关产品/工具/待执行测试源与作者目录一致，两条真正原生pcurve调用及异常trace核对通过。新增6项单元仅源码；没有Clang/SWIG/wrapper语法/native/managed/运行/GC故障/包。本批新C#签名只是输入合同，旧s113/s117仍无这些重载。最近实际受影响生成D142/s117、完整25模块D141/s113保持独立；修补SDK仍需重建。下一 **FULL-03** 按用户进一步要求落实D145调用期真实native虚派发/protected状态/强pin与外层原异常的生成器及支持源码，不能停在方案；应用CN跨度和完整矩积分验收保留。s126及证据保留，只登记手动清理，新增可立即删0，无活动工具。

本项补齐原有默认参数映射，不改技术要求或上游；Word无需重生成。


## D147 调用期原生虚派发与 protected 状态输入（2026-11-12）

**2026-11-12 D147/D148，三个 ShapeUpgrade 调用期回调与异常来源合同的源码及累计输入完成。** `CreateCurve2d`、`CreateCurve3d`、`CreateSurface`、注册 `Tool` 与 `ScopedCallbackScope.Invoke` 名称已固定，提供28个状态方法。真实 C++ 派生工具通过原虚表派发，protected 状态使用当前帧 token，scope 取得独立 Handle Share 并保活注册/委托，原回调异常在外层优先重抛。[准确回调合同](scoped-virtual-callbacks.md)、[本批报告](../reports/full-coverage/20261112-scoped-callbacks-origin-01/status.json)。

共享registry只在Foundation编译，Modeling拥有三类状态与工厂。仅调用期间取得独立Share及托管强引用，原父工具继续遵循OCCT Handle合同。protected状态按原派生类合法访问，ComputeBase采用qualified原类调用。完整CN跨度与面积/十矩业务由应用维持。当前输入通过，二进制和行为资格等待集中执行。

## D148 保留原 .NET 类的 OCCT 异常来源（2026-11-12）

真实Standard_Failure家族经ExceptionType读取原类型名，在当前模块/线程的原pending Exception上写入两个Data键。包装层Guard类保留原OCCT继承关系并实现BindingGuardError，用于排除主动保护错误。std/owner/managed路径沿用原通道。元数据分配失败保留原Exception，标记可能缺失。当前仅源码/输入检查通过，集中验证按来源合同执行。技术规格未修改，Word阅读版沿用。


## D149 原生直接子形状游标的外部图保活（2026-11-12）

原游标保留节点位置但缺少根TShape Handle，按既有native owner registry保存该Handle，复制重复pin。Initialize在原调用前保存两图，成功后替换owner，保留原默认参数和当前位置语义。结构编辑采用原列表游标约束，由调用方同步和重新初始化。安全end sentinel单列，begin继续待映射。

## D150 ShapeSet原Read与受控virtual流调用图（2026-11-12）

同一NativeMemoryStream.Input引用直接传入原Read，继承和原虚表完成geometry派发。源资格绑定两个receiver类、Geometry默认handler及完整读取链，并在调用前核对实际native动态类型。自定义handler/其他派生类型的流保留寿命另行处理。应用采用原Add(member)的location先登记行为，ChangeLocations可写对象引用后续单列。

**2026-11-12 D149/D150，TopoDS直接子形状游标与两个ShapeSet Read的源码及累计输入完成。** 新增9个原生槽/14形式，其中游标核心6槽/10形式、独立空sentinel额外1槽/1形式、原生Read2槽/3形式。**当前输入159225/172082=92.53%，剩12857，166664形式，原166650形式全保留**。[本批报告](../reports/full-coverage/20261112-topology-cursor-streams-01/status.json)。

TopoDS_Iterator保持默认/shape构造、Initialize、More/Next/Value、cumOri/cumLoc与原直接子形状顺序。native registry独立保留源TShape与其列表存储，复制取得独立保活与原游标位置，Initialize在调用期同时pin旧/新图并在成功后替换。Value返回独立TopoDS值包装，构造失败统一DeleteProxy清理已登记pin。结构编辑需同步并重新初始化所有活动游标。begin仍待映射，end安全空sentinel单列。[准确游标合同](topology-cursor-mapping.md)。

TopTools_ShapeSet.Read(NativeMemoryStream)、含原progress形式及Read(TopoDS_Shape,NativeMemoryStream)保留void、同一输入游标及原虚派发，BRepTools_ShapeSet通过C#继承取得入口。graph读取限定已审查native类型和默认GeomTools handler，额外派生/自定义handler的保留流合同待补。ChangeLocations快照getter沿用，应用使用原Add(member)登记累计位置；通用可写对象引用单列后续类别。[准确Read合同](shape-set-memory-streams.md)。

当前s133 tc01/inputs，12份新增或变更产品/工具源与作者目录一致，9份游标与16份流读取链原文件绑定，实际Create/Copy/Initialize及三种Read调用文本完成源检查。s130低效检查循环、s131空sentinel清单预期与s132规范化顺序失败已修复并保留。D144引用setter、D146默认省略、D147回调及D148异常来源全部保留。应用已确认准确签名匹配，当前保持source/input安排，Clang/SWIG/编译/单测/行为/GC/包未运行，后续在应用全部源码迁移后集中检验。最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块；修补SDK仍需重建。下一 **FULL-03** 继续剩余类别，当前项目工具0、原生资源空闲。s130–s133及证据保留，新增可立即手动删除0。



## D151 写入期定长输出捕获形式（2026-11-12）

已准入ostream capture按同一原槽增加Bounded形式，调用方传maximumBytes。固定payload存储避免写入期容器扩容，sticky超限与最终状态检查共同拒绝部分结果，支持原输出位置/范围内seek。管理对象开销、成功后的封送复制及算法自身内存单独按实现分配。

## D152 owning列表/对象引用的同次赋值（2026-11-12）

复用标量引用helper的命名、原槽归因与异常转发规则，新增源资格确认的owning List/LocationSet const值参数及copy assignment。原getter快照保留，父依赖列表等待接收者权威owner遍历。原Assign失败后可能部分赋值，沿用原语义。

**2026-11-12 D151/D152，受限输出流捕获与可写对象/列表引用赋值的源码及累计输入完成。** 新增2023个bounded捕获形式、51个赋值形式，合计2074形式，原166664形式全保留。**当前输入159225/172082=92.53%，剩12857，168738形式**。额外形式归属原声明，原生槽分母保持原口径。[本批报告](../reports/full-coverage/20261112-bounded-value-references-01/status.json)。

BRepAlgoAPI_Algo提供DumpErrorsBounded(ulong maximumBytes)/DumpWarningsBounded，BooleanOperation经基类继承。原无参捕获保留。native捕获缓冲在写入前按调用方上限分配固定payload，单字符/批量写入预检与sticky标记拒绝超限，结束后复核；保留tellp、已写范围seekp及覆盖写入。结果复制在原写入完成后进行，固定管理开销及OCCT自身内存依原实现。[准确受限捕获合同](bounded-stream-capture.md)。

Handle_Law_Composite.SetChangeLaws(NCollection_List_opencascade__handle_Law_Function value)与TopTools_ShapeSet.SetChangeLocations(TopTools_LocationSet value)一次取得原可写引用并原生copy assignment，快照getter沿用。列表保留原顺序与Handle引用，异常后部分赋值状态沿用原Assign；Dispose/owner/异常/pending使用通用通道。3个文档父依赖列表赋值单列待补，须有接收者实际owner遍历。[准确引用赋值合同](value-reference-assignment.md)。

当前s135 bv01/inputs，10份相关产品/工具源与最终副本一致，全部2074新形式有原槽trace/exception输入标记，精确诊断和law/location native动作及缓冲安全源已核对。s134首轮输入保留，最终补seek/tell并移出3个父依赖形式。应用已确认准确名称与原Trim/顺序/诊断预算/圆角采样协议，当前Clang/SWIG/编译/单测/行为/GC/包未运行，待应用源码全部迁移后集中检验。最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块，修补SDK仍需重建。下一 **FULL-03** 继续剩余类别，项目工具0、原生资源空闲。s134/s135及证据保留，新增可立即手动删除0。



## D153 原生feature builder的受控protected状态快照（2026-11-12）

采用已有C++17 explicit-instantiation类型化成员指针读取真实BRepFeat_Form字段，沿用实际builder和构造函数。myMap按原const Seek取值，缺键输出独立空列表。源形状/边列表按原值复制，算法结果筛选与laterals工作流保留在应用。辅助动作在原公开声明槽外记账，源码/输入通过，实际SWIG/编译/运行继续集中执行。

**2026-11-12 D153，真实BRepFeat_Form分组状态快照的源码与累计输入完成。** Modeling新增静态类BRepFeatFormState，提供FirstSourceShape、LastSourceShape、MappedShapes、NewEdges、TangentEdges五个辅助动作。它们接收现有Prism/DPrism/Revol/Pipe builder的BRepFeat_Form基类，使用原构造和Perform流程。[准确C#合同](feature-form-state.md)、[本批报告](../reports/full-coverage/20261112-feature-form-state-01/status.json)。

原FirstShape/LastShape在源字段非空时直接索引myMap，缺键会抛Standard_NoSuchObject；新辅助入口读取真实myFShape/myLShape，按const myMap.Seek返回命中列表或独立空列表。复用既有C++17类型化成员指针读取机制，输出均为独立TopoDS值及保序列表副本，保留TShape/location/orientation与重复项。应用继续处理final map、canonical orientation和profile-edge Generated laterals去重。

**当前输入159225/172082=92.53%，剩12857，168738个原形式全部保留**，5个辅助动作另计，原cap getter槽及其他累计合同保持原台账。当前源/输入s136 ff01，8份相关产品/工具源与作者目录一致，5类声明/继承、5字段与20份原构造/实现/容器/hasher源绑定；除ABI指纹外仅Modeling输入新增支持include，真实继承与source字段/Seek/返回值源码核对通过。

当前Clang/SWIG/编译/单测/native/managed行为/GC/包均未运行。最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块，修补SDK仍需重建，完整调用/限制切割缺键/父释放及重建/跨模块资格等待应用源码全部迁移后集中执行。下一 **FULL-03** 继续剩余源类别，项目工具0、原生资源空闲。s136及本批证据保留，新增可立即手动删除0。



## D154 调用期const transient引用的局部Handle保活（2026-11-12）

在既有Policy/转发器中增加逐合同准入的参数映射，原声明身份与分母保留。八个GCPnts静态Length通过原声明、导出符号和完整同步调用链源码哈希资格。局部Handle仅增加引用计数，原const adaptor引用和真实虚派发继续由OCCT执行。

复用现有Handle代理、所有权registry、Dispose及异常通道，Geometry唯一拥有两个adaptor Handle。原构造/Init等保留引用类别继续待办。s137首轮消费摘要名称错误已修正，s138最终累计输入及源码核对通过；SWIG、编译、行为和包消费待集中执行。技术规格未变，Word阅读版沿用。


## D155 原生transient复制构造的owning Handle工厂（2026-11-12）

扩展D154逐合同调用期参数规则，接收真实public copy constructor的owning Handle输入。原公开构造槽保留，源对象局部pin后以原const引用直接new对应native类型，返回新Handle。四个曲线/曲面类型的原复制实现、数组/单位权重、descriptor及缓存行为依原源码执行，几何编辑由应用选择。

25份原源码、完整构造声明/导出符号、继承和实测类型特征完成输入资格，s139累计输入新增4槽/4形式，旧168746形式全保留。当前SWIG、编译、运行和包消费待集中验证。技术规格未变，Word阅读版沿用。[准确合同](native-geometry-copy.md)。


## D156 精确C++动态类型查询方案（2026-11-12）

原守卫需要真实typeid相等。当前通用IsInstance依据DynamicType，精确原生谓词缺口单独登记。拟定每个已准入Handle类的静态IsExactNativeType(Handle_Standard_Transient)，调用期根Handle保活并以编译期NativeType比较真实typeid。辅助动作、唯一拥有者及正常异常/Dispose协议沿用；24个原守卫目标及2683个Handle拥有者核对完成。

本项为方案，功能及输入待实施，不新增覆盖率。应用保留遍历/预算/evaluator等算法，后续集中验证未知派生类继承DynamicType的负例。[方案合同](exact-native-type.md)。


## D157 原生Surface Handle特化别名的拥有型parser view（2026-11-12）

**2026-11-12 D157，GeomLProp_SLProps真实别名的拥有型输入完成。** 原类型是GeomLProp_SLPropsBase<Handle_Geom_Surface>别名，原primary template因未批准模板而排除。基于原Clang primary声明生成真实别名的SWIG parser view，提供两个带Surface构造及21成员，包含Value/D1U/D1V、法线及全部曲率查询。mySurf按原值拥有Handle，gp引用输出独立值快照，算法、缓存及原异常沿用。位置变换/奇异图/反向曲率由应用处理。[准确合同与限制](surface-local-properties.md)、[D157报告](../reports/full-coverage/20261112-surface-properties-01/status.json)。

两个构造与SetSurface在原调用前要求非空Surface，维持实例非空字段。未指定Surface的(int N,double Resolution)构造待专门状态保护，隐式复制、具体模板AST/traits、其他别名及三个跨类消费者分别待办。23个别名动作单列，原覆盖仍159237/172082=92.54%，剩12845，168750形式全部保留。

当前源/输入s141 sp01，7份原源码及23个原动作、准确C#合同、所有生成器/工具Python AST和源码快照核对通过。s140首轮检查误将全Geometry的Value调用计入，s141已限定别名块核对，首次失败保留。当前Clang/SWIG/编译/单元/行为/GC/包未运行，修补SDK仍需重建，最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块。下一 **FULL-03** 按新请求实施D156精确类型谓词及UniformAbscissa调用期拥有Handle输入，后续集中验证。s140/s141及证据保留，新增可立即手动删除0。

具体模板AST与traits保持未测量，使用原别名和原Clang primary声明，无合成具体模板Record。未修改技术规格。



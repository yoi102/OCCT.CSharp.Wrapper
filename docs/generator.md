# 自动生成开发入口

当前模式：继续全部开发并进行适用本机验证，编译/测试在可配置的独立工作副本执行（默认仓库根目录下的 `.work/`，见 `generator/config/workspace.json`，可通过 `--cache-root`、`OCCTWRAP_CACHE_ROOT` 或 `artifacts/local-workspace.json` 覆盖）。具体计数与最新三平台证据见 progress.md。干净系统延期，Windows Sandbox 禁止，CI/公共发布不执行。

## 不逐类迁移

生产配置在 [production.json](../generator/config/production.json)，生成器源码在 generator/occtwrap。它读取冻结 OCCT 的 PACKAGES.cmake、FILES.cmake 和 EXTERNLIB.cmake，获得头文件、原生归属和依赖。Clang AST 提供公开声明和完整类型；生成器自动写规范化 SWIG 声明、引用关系和必要的安全适配，再由 SWIG C# 后端生成代理、P/Invoke 与 C++ bridge。

生产 driver 和 `python -m occtwrap` 均支持独立的 `--swig-jobs 1/2`，默认 1；`--jobs` 继续控制 Clang/native 工作数。SWIG 的各模块只读取已发出的 .i，独立写各自的输出和收据；全部工作结束后仍执行完整归因及原子发布。两进程资格验证见 D060，不能据此声称整个生产已通过。全量时按内存错开桌面/GLES，不同时叠加两套高峰 SWIG 作业。

不使用正则解析 C++ 声明，不实现另一套 P/Invoke 生成器，不逐类复制 OCCT API。元数据解析可以使用正则；类型依赖的词法检索仅处理 Clang 已产生的类型串。

## 目录和产物

| 位置 | 含义 |
|---|---|
| generator/config/production.json | 产品模块、Toolkit 拥有者、类型拥有者覆盖、资源和类别策略 |
| generator/occtwrap/source.py | OCCT CMake 元数据和模块 DAG |
| generator/occtwrap/clang_index.py | 原生编译配置到声明索引，保留每个头的诊断 |
| generator/occtwrap/policy.py | Handle、引用返回、指针、模板、继承和公开性准入 |
| generator/occtwrap/type_names.py | 展开 Clang 已索引的 typedef，按声明作用域解析；保留原始签名 |
| generator/occtwrap/overloads.py | 按托管参数签名选择重载，记录 const/引用/宽度映射重合而省略的原生签名 |
| generator/occtwrap/containers.py | 从实际签名与别名发现批准的容器实例、唯一归属与依赖 |
| generator/occtwrap/ownership.py、native/common/ | Handle、标签与容器共享的原生所有者保留规则 |
| generator/occtwrap/emit.py | 自动编写 SWIG 输入与签名级排除报告 |
| generator/config/required-surface.json、generator/occtwrap/surface.py | 最低产品能力检查与按模块的输入覆盖统计；不限制其他安全 API 的自动生成 |
| generator/interfaces/common/ | 通用释放、继承、异常、字符串、标量和 Handle 规则 |
| artifacts/bindings/<run-id>/ | 本轮 AST 输入、索引、SWIG 日志和绑定计划 |
| generated/production/ | 仅当整批 SWIG 成功时发布的 C#/C++ 生成树 |
| managed/OCCT.Wrapper.* | 按模块分开的 net10.0 工程，每个模块一个程序集和一个 bridge；Essentials 与 All 仅作元包，配置中以 `meta_package` 标记 |
| generator/occtwrap/packages.py | NuGet 包分组：模块条目的 `nuget_package` 指明所属包，包名取其中一个成员模块，包间依赖由模块依赖推导并检查无环。当前 7 个产品包加 2 个元包；只有领头模块的工程可打包 |
| OCCT.CSharp.Wrapper.Bootstrap.sln | 原 P1 探针工程快照；历史证据不代表新生产输入通过 |

## Handle 和借用

Clang 索引将冻结源码和安装 include 路径关联到同一头文件身份，后续执行时先比较源/安装头文件哈希。配置中的 required_index_types 缺失或整个索引为空时失败，不能生成没有目标声明的“成功”工程。函数返回类型从 Clang 类型串的参数列表前缀取得，支持 `T &(...)` 这样的引用返回；函数/数组指针返回仍排除。多种 C++ 重载映射为同一个 C# 签名时，按D121保留既有只读优先名称，并为冲突调用形式生成确定性Mutable/Overload别名；构造器冲突仍须单独的owning命名工厂，不伪造构造。

索引源码现增加同配置的 Clang type-traits 阶段：对非模板类及已证明 public 可达链的嵌套类分批求值 is_default_constructible、is_copy_constructible、is_destructible，保留源码/命令/诊断与 type-traits.json。以实际常量表达式判定隐式默认构造和复制/析构可访问性；不从类名推测。例如 BRep_Builder 没有显式默认构造声明，生成器将依据观察到的 trait 按通用类别补出构造。完整 p14 的 traits 及实际复制函数体检查已执行，无法构造/复制/释放的签名保留明确排除。

Standard_Transient 派生类映射到独立的 Handle_Type 代理。代理持有原生 intrusive Handle，不直接 delete transient。自动生成 Create、Share、AsBase 和 DownCast，以及符合准入规则的原生方法转发。转换保持原生共享或空 Handle 结果，方法调用空 Handle 时产生可诊断异常。禁止公开 raw pointer、手动 Delete 或引用计数增减。

普通可复制值的引用返回自动改成独立值包装，包含 TopoDS 返回；继承代理的释放清理基类和派生类指针。TDF_Label 的指针值依赖 TDF_Data，另持独立 Data Handle，不用父 C# 引用掩盖显式 Dispose。

属性 Handle、TDF_Label 与批准容器现在使用 Foundation bridge 中的同一原生登记表。每个绑定包装保留所需的独立 TDF_Data Handle；同一 transient 经 Share、基类转换和 DownCast 仍共享所有者信息。所有者随接收者/参数调用进入线程内调用帧，返回结果可继承它们，输出参数和容器变化在退出时刷新，包含异常路径。销毁时先删除包装，再移除其登记和所有者。登记表不会持有 C# 代理，也不直接拥有或删除 transient 本体。

刷新 guard 通过 SWIG typemap 的函数级局部变量持有，不能放在输入转换临时块中提前析构。普通 Handle 仍是 OCCT 原本的 intrusive Handle；不改变其布局。OCAF 策略递归处理 Array1、Array2、Sequence、List 中的标签、属性 Handle 与批准的嵌套容器，清空/改写后释放不再需要的 Data。上述规则只完成源码，尚无生产生成、编译或运行证据。

公开析构不可访问的非 transient 基类只提供继承视图，不能直接构造或按值返回；公开派生类型负责销毁实际对象。AST 的公开 using 声明用于恢复如 BRepAlgoAPI 的 HasErrors/DumpErrors 方法。未知基类不会被猜成普通值对象；公开字段和不支持的签名均记录排除原因。

未知所有权、任意模板、函数指针和未支持的类型必须进入签名级排除表，不能当作支持。排除报告的完整分母只有实际索引后才有，目前不填覆盖百分比。

当前枚举桥接以 Clang 实测的宽度、符号和转换后常量为准，支持已测量的宽枚举及具名作用域内嵌套枚举。匿名枚举 typedef 与嵌套枚举使用真实原生类型别名及独立 SWIG 托管适配，避免引入不同的 native enum tag；容器中的元素身份也须双侧编译及实际调用验证。模板上下文及其他未支持声明仍明确排除，不截断常量或猜测 ABI。见 D048/D051/D052/D068。

具名公开字段保留 canonical 类型、静态/位域和定义身份，Clang 测量实际读取复制与整字段赋值。GetField_/SetField_ 保持原生读写语义；只读字段无 setter，静态数据须有可见定义或实际导出。值、Handle、批准容器返回独立包装并采用既有所有者规则；字段声明和访问器分开计数。指针、引用、数组、未批准模板、尚无所有权规则的嵌套类型及匿名聚合字段仍待实现。当前类别的 15 个字段/28 个访问器通过不代表所有生产字段通过，见 D067。

具名公开嵌套 record 现在使用完整路径展平的 C# 名称和指向真实原生类型的内部 C++ 别名，成员台账保留原始身份。普通嵌套值须有真实 traits 和完整、独立的存储证据；所有访问级别的字段类型均采集 semantic identity 用于所有权判断，但仅公开字段产生访问器。嵌套 transient 采用正常 Handle 规则；借用/复杂存储类别仍待实现，不能从可复制 traits 推断生命周期安全。见 D069。

固定长度数组字段采用 GetField_/SetField_ 的 Int64 元素索引，并通过 GetField_<name>Extent(int dimension) 查询每维尺寸。Clang 测量元素表达式及全部维度，native 编译再次检查 extent；每维越界在解引用前转为 ArgumentOutOfRangeException。只读数组没有 setter，值/Handle/批准容器元素保持独立包装和既有释放防护。原生数组字段、元素访问器和维度 helper 分开计数。指针、引用、未知长度和其他未批准数组仍是待办。见 D070。

traits 同时测量复制赋值及不抛出析构。不可赋值但可复制构造且临时析构已测安全的值使用 SWIG valuewrapper，避免默认生成代码依赖不存在的赋值操作。该规则不等于所有临时值异常、分配失败或全模块生命周期均已验证，见 D071。

## 最低能力与覆盖记录

required-surface.json 列出实施计划与消费场景依赖的最低类型、方法名/参数个数、枚举值和容器实例。这是生成结果检查，不是逐类 Wrapper 声明或 API 白名单；其余符合策略的声明照常自动生成。检查在类别准入与托管重载选择之后执行，处理基类继承及隐藏规则。必需成员被排除、默认参数形式丢失或 Handle 表示改变时，保存 required-surface.json 与 excluded-apis.json，停止 SWIG 输入交付。

该检查只证明最低输入存在，不证明消费者调用选择了正确重载，也不替代编译与业务测试。Strings.i、Share/DownCast/Dispose、容器方法等类别辅助能力不冒充原生声明覆盖。新增曲线/曲面场景见 GeometryCases.cs：圆/平面参数值、导数输出及父包装释放；LifetimeCases.cs 增加 BRep_Builder 复合体场景。这些场景已在 p14 的 FDD/SCD 包消费者执行通过。

coverage.json 按模块记录候选类、公开成员、已写入输入的成员、排除成员和原因，并保存逐成员明细。分母是接收者/原生签名组合：值类使用直接声明和公开 using，Handle 包含继承转发，自由函数以命名空间作为接收者；隐式默认/复制构造与类别 helper 不计入原生成员分母。部分默认参数形式被省略时仍只计一个成员，并保留省略记录。每个候选必须有准入或排除记录，否则报告生成失败。

SWIG 完成后另检查生成 C# 中的 SWIGTYPE_* 不透明占位；发现后保留 staging/失败报告，禁止替换当前生成树。没有占位只是一项检查，不等于可调用。p14 的生成和双侧编译归因均为 78,417 个成员，运行归因为 135 个成员；完整 OCCT 的全部 API 分母仍未测量。生产 run 保存最低能力、traits、排除、输入覆盖和占位报告，具体定义见 progress.md。

member_evidence.py 按模块/接收者/原生签名生成 member_id，再给每个准入参数形式分配 binding_id。自动写入 SWIG feature 和 C# BindingMemberAttribute，覆盖值类、复制返回 adapter、Handle Create/转发及命名空间方法。隐式构造和类别 helper 仍不计入原生声明分母。编号不使用输出路径或参数名称，不需要逐类手写映射。

generated-members.json 将实际 C++ 导出函数体内的精确 binding_id、C# 标记和 P/Invoke 入口关联；单独 helper/声明、被忽略的重载或只有方法名相似均不算证据。可选 `--diagnostic-swig-xml` 保存 post-backend XML 并要求其逐项映射与导出动作相同。完整 Foundation/Topology/Geometry 的 15,736 项映射已逐项一致；该优化减少巨量 XML，不降低两侧编译和运行归因要求。缺少任一准入形式就保留失败 staging，不替换当前生成树。XML 中的地址噪声只作诊断证据，不参与逐字节复现比较。

Build 读取实际 bridge 的本地可执行导出（PE export、ELF dynsym、Mach-O export trie），生成 native-members.json；转发符号、未定义符号、数据或 resolver 不计作 bridge 函数。托管元数据工具另读真实方法 attribute 和 IL call/callvirt/newobj 关系，生成 managed-members.json；支持构造辅助方法，不把 ldftn 当调用。每层只有一个原生成员的全部准入形式均有证据才增加该层覆盖计数，运行计数保持独立。

2026-10-23 本机生成器场景 74 通过、2 个 Unix 场景跳过；实际 SWIG 两模块最小场景的 6 个成员/7 个形式均对应到生成代码及真实编译的 C# 代理，元数据工具/fixture 编译 0 警告/0 错误。记录见 reports/runs/20261023-member-version-local-01。这些是工具/类别场景，不是生产 OCCT 覆盖；后续完整 p14 已完成生产 native/managed 归因（各 78,417 个成员）和运行归因（135 个成员），两类证据分别记录。

## 可变 UTF-8 字符串引用

`std::string` 值及 const 引用参数使用 C# `string` 和严格 UTF-8 显式长度协议；可变 `std::string&` 参数使用唯一归属 Foundation 的 `OCCT.Utf8String`。后者拥有实际 native std::string，其他模块仅通过 `%import` 和 internal 辅助成员使用它。`Value`、`Get()`、`Set(string)` 仍采用严格长度协议，支持内嵌 NUL，非法编码不会静默替换。

```csharp
using var output = new OCCT.Utf8String();
bool found = parser.Arg("text", 0, output);
string value = output.Value;
```

同一对象传给两个参数保留原生别名关系；调用抛异常前已经发生的原生修改仍保留。不会在 owning 返回值发布后另作输出引用复制/分配。复制构造生成独立字符串，Dispose 幂等、释放后的参数在进入 native 前拒绝；同一对象的调用/Dispose 并发仍不在承诺内。const 与 mutable 参数分别为 string/Utf8String，避免重载去重丢失任一原入口。引用返回继续复制为 C# string；该映射不证明保存传入引用的其他对象具有安全 borrowed storage。

该 helper 单列于 binding-plan 的 support_type_owners，不计为 OCCT 原始声明。实际 ViewerTest_CmdParser 的两个 std::string& Arg 重载，以及别名/异常/构造/分配失败资格见 D083；原始 argv 指针、未批准模板及其他尚未实现类别继续列为待办。完整生产与包消费仍以当前 run 证据为准。

## 批准容器

只实例化实际声明/别名中出现的 NCollection_Array1、Array2、Sequence、List，HArray1、HArray2、HSequence 的 Handle，以及 Map、DataMap、IndexedMap、IndexedDataMap。元素须是批准的标量、枚举、可独立析构的可复制值、Handle 或受控嵌套容器（递归上限 4）；其他模板继续排除。单元素容器归元素模块所有，标量容器归 Foundation。嵌套实例按子实例在前排序；原生别名记录在 binding-plan 中，不重复生成 C# 类型。

例如原生 TDF_LabelSequence 对应唯一代理 NCollection_Sequence_TDF_Label，TColgp_Array1OfPnt 对应 NCollection_Array1_gp_Pnt。Value/First/Last 返回独立元素包装，容器返回引用改成容器值复制。List 的索引访问在 adapter 内使用原生迭代器，不暴露借用迭代器。复制可能有线性成本，保留原生索引边界和越界错误。

HArray/HSequence 只生成 intrusive Handle 包装，例如 Handle_NCollection_HArray1_gp_Pnt。Create 构造实际原生容器，Share/AsStandard_Transient/DownCast 保持共享身份，Nullify 只释放当前 Handle。Array1/Array2/Sequence 返回独立值副本；不提供裸 HArray 构造、外部 buffer 借用或误导性的可变借用 ChangeArray 返回。标签与嵌套 Handle 容器递归保留 TDF_Data，并在修改/清空后刷新共享身份的所有者。上述类别规则已在 p14 生成/编译，适用容器和所有权消费场景通过。

Map 类别按键、值和 hasher 的依赖选择唯一且无环的拥有者；无法确定时记录具体排除原因。默认 hash 只接受标量、枚举、Handle 和配置中已查过源码的键类型；自定义 hasher 按精确键类型批准。显式 NCollection_DefaultHasher 与省略默认参数归为同一实例，TopTools_ShapeMapHasher 则保持独立：它用 IsSame 忽略方向，与 TopoDS_Shape 默认 IsEqual 不同。

Find/FindKey/FindFromIndex 返回独立副本；无序 Map/DataMap 通过 KeysSnapshot 返回键序列副本，不承诺迭代顺序。DataMap 的 Bind/TryBind、索引边界和删除返回值保留原生语义，不提供借用 ChangeFind。键和值都递归保留所需的 TDF_Data，重新绑定和 Clear 后刷新所有者。测试源码见 ContainerCases.cs 与 OwnerCases.cxx；p14 包消费和独立原生所有权场景已通过。本期批准范围为上述十一族；其他模板和特殊 views 保留明确排除，不将无限扩展列为完成条件。准入与所有权仍须按规格逐项审查。

## 消费源码与后续执行

tests/Production.Consumer 只引用精确版本的 OCCT.Wrapper.All nupkg。已有 Handle/Shape/标签/属性/字符串/事务、Box/布尔/几何量/Unicode STEP 场景源码；tests/NativeOwnership 对 Data 引用保留与释放、异常路径和嵌套容器提供独立原生场景源码。tests/Generator.Tests 记录别名、模板准入、using 和继承规则的生成器场景。p14 消费者 FDD/SCD 各 41 场景通过；原生所有权 8×10,000 和范围明确的 AddressSanitizer 检查通过。最新生成器规则 125 项通过、2 Unix 场景跳过。

消费源码现还包含变换、圆角/倒角、ShapeFix、重复 STEP、OCAF 二进制持久化、XDE 装配/名称/颜色/位置/STEPCAF、Poly 独立复制和 Mesh 索引/方向/有向体积。samples/Common 的组合操作属于消费端，产品绑定继续保留 OCCT 原生方法与状态。独立的 Samples.slnx 包含建模、XDE、OBJ 导出和 WPF 查看器；见 samples/README.md：四个样例的包发布和来源检查通过，三个控制台及 STEP→OBJ 运行通过，WPF 九项本机自动 UI 检查通过。

tools/Test-ProductionConsumers.ps1 用于已构建候选的本地包矩阵。它复制指定候选 feed 和消费者源码，使用独立包缓存及包源映射，发布到含中文/日文/空格的目录，再从其他工作目录运行。运行超时会停止本脚本创建的进程并保留日志。缺 bridge、混装版本、错误 RID 清单、哈希错误和缺资源分别在新的进程及副本中检查。错误 RID 清单不等于实际错误架构 PE 验证；本机隔离运行不等于干净机器验收。源文件和命令详见 [开发交付索引](development-deliverables.md)。

该矩阵接受 BuildRun/Feed 或 MergedCandidate，并要求 Python；运行程序前使用 consumer_assets.py 核对原始与复制 feed、实际 restore 资产、锁文件、缓存归档/解包文件、发布资产和 deps 图。源码 ProjectReference、额外缓存、混合版本/RID、未声明 OCCT 文件或文件哈希变化均失败。资产来源报告、程序结果和实际加载模块已在 p14 的 FDD/SCD 中核验；干净机器证据仍未运行，分别保存。

Unix 消费入口 tools/Test-ProductionConsumers.py 复用同一 PackageReference 消费者和来源检查；LoadedNativeModules.cs 使用 dl_iterate_phdr/dyld 提供实际加载快照。详细命令、原生架构负例及采集边界见 [平台矩阵](platforms.md)。这只是以后执行的源码入口，不表示已有跨平台通过结果。

## 模块化

被实例所有权规则排除的非模板类型可单独生成公开静态入口，保持原生类名和 C# static class 形态。实例构造、删除、值参数和返回仍受原限制；显式排除、方法类型规则和准确重载选择保持适用。静态入口计入独立 static_class_owners/emitted_static_facades，不伪装成可拥有的值类型；依赖、Toolkit、完整成员归因照常核验。最新类别证据见 [D062 摘要](../reports/full-coverage/20261024-static-facades-01/status.json)。Draw_Interpretor 的进程退出及 Tcl 复制生命周期仍未解决，静态入口准入不能替代 Draw 安全运行协议。

原生 Toolkit 拥有者与 C# 类型拥有者分开。TKDESTEP 依赖 TKXCAF：DataExchange 携带共用 TKXCAF，XDE 生成相关公开类型并依赖 STEP/DataExchange；同一个 Toolkit 不重复入包。真实扫描若发现产品图成环，生成失败并保留诊断，不复制类型、指针辅助成员或 DLL 来掩盖。

所有模块统一版本和 ABI 指纹，包依赖为精确版本。资源通过独立的 buildTransitive 内容规则复制；原生库仍走 SDK 的 runtimes/<rid>/native。OcctRuntime.Initialize 显式检查文件、实际原生架构、包组依赖和资源后设置必要的进程资源变量，不修改 PATH、当前目录或 DLL resolver。生成的项目引用/friend 图放生成 props，编译使用每 run 的生成快照，不重写作者项目。

NativeLong.i 固定 C# long/ulong 的 64 位签名；Windows 的 native long 仍按 32 位范围拒绝超限输入，引用参数使用 native 临时值及退出时复制。Windows 实际 SWIG/native/managed/运行标量场景已通过；其他 RID 仍须独立验证，见 tests/NativeScalars。

## 本机执行入口

2026-10-23 补充：win-x64 工具锁已实际采集；生产使用 clang++ 的 `-isystem` SDK 参数，处理 AST 空子节点。索引按模块/包每组最多 32 个头文件、最多两组并发，保留精确压缩 AST、命令与诊断。traits 按唯一探测命名空间过滤输出，仍由 Clang 求值。六个真实头文件及 BRep_Builder 默认构造探测已通过，完整 5,045 头文件验证另行记录。

运行成员证据由显式、线程局部的原生追踪作用域记录，普通应用默认不追踪。每个已标记的 native 动作成功返回后记录 binding ID；追踪分配失败使证据读取失败，不影响 native 动作或泄漏构造结果。消费者仅接受通过场景的 ID，失败/崩溃/未追踪工作线程不计数；成员必须覆盖全部准入参数形式。`tools/Attribute-RuntimeMembers.py` 对应编译报告、实际加载 bridge 哈希、托管程序集哈希和 ABI，输出独立 runtime-members 与 coverage。它只证明被观察到的执行，不等于全部语义正确、泄漏自由或生产 Gate 通过。

可重复的当前类别端到端入口为 `tools/Test-RuntimeMemberEvidence.py --descriptor <实际工具描述> --occt-install <冻结安装> --enum-abi-index <实际Clang测量索引> --field-index <实际Clang字段索引> --output <新的工作缓存目录>`，在独立源码副本运行。测量索引必须含 bool/char/默认底层枚举的 measured_abi；字段索引须匹配当前 Fixture.hxx 并包含实际 canonical/读写测量，不能省略后用假值补齐。入口固定实际 OpenCASCADE_DIR 并禁用 CMake package registry，部署及核验全部五个 Toolkit。运行归因须等于本轮计划全部成员/形式，同时不得低于已保留的 111/112；原 29/30 和后续 80/81 固定计数已随新增类别更新。该类别入口已实际通过，但其计数不进入生产覆盖。

需要 Python 3.11+、锁定 SWIG 和实际可用 Clang，以及完整编译器/SDK 身份。按 [交付入口](delivery.md)使用实际工具描述和 versions/production/<rid>.lock.json。win-x64 已完成工具锁和 Clang 最小实跑，完整生产构建仍须独立成功证据。

嵌套类型的独立入口为 `tools/Test-NestedRecordEvidence.py --descriptor <实际工具描述> --sdk-run <含原始SDK清单的生产run> --output <新的工作缓存目录>`。先用 New-LocalWorkspace.py 建立独立源码副本，再从副本执行；入口拒绝在作者目录生成。它实际索引、测量 fixture 与两个 OCCT AIS 嵌套类型，走生产 emit/SWIG、两侧编译、IL 和运行归因，要求本次选定的全部非基础类参数形式执行。原始 SDK 的完整 inventory、实际依赖资产及 native 加载路径/哈希均核对。该直接程序集测试与全量生产、NuGet 消费分别记录。

该入口现还包含固定数组字段、不可赋值的可复制值及实际 BOPAlgo 周期参数。标准 111/112 fixture 的新测量入口为 `tools/Measure-MemberFixture.py --descriptor <实际工具描述> --sdk-run <含原始SDK清单的生产run> --output <新的工作缓存目录>`；将其 index.json 同时传给 Test-RuntimeMemberEvidence.py 的 --enum-abi-index 和 --field-index。实际重新测量不冒充旧路径恢复，也不自动关闭完整生产 Gate。

    pwsh -NoProfile -File ./build.ps1 -Profile Production -Modules All -Action Pack -Python <真实Python路径> -ToolDescriptor <本机描述文件.json> -ToolchainLock versions/production/win-x64.lock.json

该命令会进行真实构建和打包，应在独立工作副本中执行。它不运行运行时测试、消费矩阵、CI 或公共发布。运行失败必须保留本轮目录并修复，再使用新 run ID。项目不能在没有生成输入时编成空包装库，打包不能在缺失原生/资源清单时假装完成。

## 独立覆盖报告

`tools/Report-ProductionCoverage.py --build-run <原生产run> --output <新的工作缓存目录>` 检查生成快照哈希、实际公开代理声明，以及存在时的 native 导出、程序集哈希、托管元数据/IL 证据，输出类级清单和精简成员摘要。不会回写构建 run。加入 `--runtime-members <已归因的runtime-members.json>` 时，先核对原编译/消费/加载证据的路径和哈希，再统计运行。

类分母为索引中的原生类，不将命名空间工具类或合成容器实例塞入该分母。native 类计数要求非空准入成员的全部参数形式均归因到实际导出；没有可归因成员的类单列不计。managed 类要求实际程序集中的 public 类型和全部准入成员 IL。运行分别给出至少一个原生动作被通过场景执行的类数，以及全部准入参数形式均被执行的类数；两者都不表示该类全部行为或生命周期已穷尽验证。未测量阶段保持 null。

## 标量指针与嵌套实现闭包

D084的buffer view仅按generator/config/buffer-views.json的精确原声明、符号、头哈希及长度/权限合同准入。Foundation唯一生成DoubleBufferView/UInt64BufferView，其他模块导入；每次访问验证owner token和公共base alias，再读取原accessor/长度，不缓存vector重分配前指针。显式父释放立即失效，地址复用不能复活旧view；Share保留root CLR owner，view释放清除该引用。工具为tools/Test-BufferViewEvidence.py --descriptor <实际工具描述> --sdk-run <原SDK生产run> --output <新的工作缓存目录>。定点通过不代表其他指针/借用存储、并发Dispose或全模块通过。

D085的tools/Test-NestedClosureEvidence.py使用同类参数，真实索引OpenGl_GraduatedTrihedron/其base和独立implementation_records，再验证原cxx析构的Clang范围。private_nested_destructor_slices只把审核过的原默认析构闭包唯一编入所属bridge，私有记录不产生C#类型或公开API分母。工具同时检查实际COFF定义、真实C#构造/复制/虚调用、托管IL和运行来源。隐式copy是生成helper，实际执行但不伪造为显式原声明。未初始化GPU资源，完整渲染和初始化后资源复制须另验。均须先用New-LocalWorkspace.py建立独立源码副本。

D086的 tools/Test-ArgumentVectorEvidence.py 在独立源码副本中验证 generator/config/argument-vectors.json 的精确源码、声明、符号和仅调用期间借用合同。Foundation唯一生成 Utf8Arguments，其他模块通过import使用；受检count、null终止的临时数组及列表owner均保留到原生调用返回。该测试包含真实 ViewerTest_CmdParser::Parse、UTF-8和引用生命周期、故障及finalizer；未审核的可变/持久化指针数组仍不准入。

D087的native-definitions link_exports将审核过的私有实现符号仅从实际拥有的bridge导出；native targets按既有无环模块图链接其他bridge。tools/Test-NestedClosureEvidence.py实际核验COFF定义、Rendering PE导出与D3DHost PE导入并跨程序集调用。符号导出只表示实现闭包，不新增私有C# API或扩大运行覆盖结论。

D088的generator/config/owned-storage.json仅为源码/头哈希、完整字段、已安装复制/析构符号及实测traits吻合的自有字符串声明递归独立存储；不普遍放宽原始指针。tools/Test-OwnedStringEvidence.py验证真实ShaderVariable、OCCT两种字符串和借用指针负例。p40索引上的类型准入测量是策略分类，不替代完整生成、编译或消费验证。

## 具体模板 API 的显式入口（D093）

`concrete_template_types` 显式选择已审查内联标量存储合同中的具体身份。当前入口已完成支持类别的原生链接、跨程序集与运行资格，桌面/GLES生产配置已选入九类型并启用D095/D098视图；当前源码全量生产与GLES运行仍待做；不得把 D089/D090 的存储资格等同于公开模板 API。

索引入口逐项实际执行 `template class ...`，核对主模板与 specialization 的 Clang 身份、头哈希及完整存储形状。普通 `AstReader.walk()` 继续跳过使用点的 specialization。具体身份保持 `NCollection_Vec2<int>` 等真实名字，以内部 `OCCTConcrete_...` 原生 alias 供 SWIG 声明，依赖分析识别完整模板身份；它不是伪造的嵌套类型。

隐藏友元作为真实自由函数进入声明台账。已审查二元值运算符另以真实 ADL 调用实例化函数体，生成的 forwarder 使用不带全局限定的调用。默认参数只沿 Clang 的精确 `TemplateInstantiationPattern` 关联原声明，不能按名字或文本签名猜配；原生编译仍须验证省略参数的调用形式。生成前重新解析有哈希绑定的 AST，拒绝改写成员或遗漏友元的索引。精确批准的指针/可变引用由D095规则映射；其余函数模板、未审查指针/引用及未选实例继续列为待办。

D094历史三实例127/130与D095历史四实例201/206的原非模板类别均独立保存；D097当前另增加六个明确构造实例，合计218/223（含11/11辅助）通过，见下方D097。原[对象阶段](../reports/full-coverage/20261028-concrete-templates-01/status.json)与[实际运行](../reports/full-coverage/20261028-concrete-runtime-01/status.json)保留原范围，不改写历史结果。

固定小索引的诊断显式设置 `concrete_template_types=[]`，或执行该类别的真实实例化资格。诊断不继承生产的全量准入要求，也不修改生产分母；生产配置要求九种具体身份全部进入完整索引。

D094 对所有生成的 ostream 捕获设置 badbit/failbit 异常掩码，防止流缓冲区分配失败被吞成不完整 C# 字符串；真实故障仍要求 OutOfMemoryException，原生导出的既有异常转译负责跨 P/Invoke 的处理。

返回流引用的输出类别由 `stream_aliases.py` 补充：只选择一个可变输出流引用参数、同类流引用返回的原方法，从真实源码 AST 核对每个 return 的 `ParmVarDecl` 身份，并证明正常出口闭合。返回另一个流、局部对象或未经资格的转发调用继续待办；不凭参数名推断别名。`stream_alias_captures` 的 fresh 索引准备与重放资格使用同一规则。

此映射把输出参数收敛为独立 C# `byte[]`，保留其余参数、默认调用、原方法与虚分派；原调用只执行一次。返回后比较原生流对象与捕获流的地址，派生实现返回其他流时经现有异常通道报错，然后才复制原始字节。原生输出失败仍沿 badbit/failbit 异常路径处理，托管端先检查 pending，再复制字节并在 finally 释放长度包。

`BinTools` 等原方法会通过 write 写二进制，不能从流类型或 Dump/Print 一类方法名推断 UTF8；因此新返回流引用类别统一保留字节，包括 NUL 和无效 UTF8。文本调用方按实际编码解码；原有 void 文本捕获协议不变。这不是任意 `std::ostream` 类型的公开代理：调用方自有流、流状态/位置/格式控制、其他流返回、输入流与保留流引用的对象仍需独立映射。规则实现、实际 SWIG、两侧编译与运行证据分别记账，不由输入资格推断运行通过。

## 精确内联模板的保活视图（D095）

`inline-template-views.json` 按原始头哈希、声明/native symbol及已审查的独立标量数组存储批准具体accessor；形状相似不自动放行其他成员。`enable_inline_template_views` 仅处理实际具体模板元数据。四实例的 GetData/ChangeData 与两种指针转换分别返回只读/可变类型化buffer；转换名为 AsReadOnlyBuffer/AsMutableBuffer。可变标量引用用 xReference 等长度1视图保持原始别名，const x/y/z/r/g/b继续值返回。Int32BufferView/Float32BufferView与原Double/UInt64采用相同owner/token协议。

每次访问先验证root owner和token，再调用原accessor重取地址；显式父Dispose使视图立即失效。Share保留根CLR owner，不以独立视图保活已释放native。没有公开任意IntPtr入口。具体native alias必须在lifetime traits之前声明。实际Int32极值、Float32 IEEE特殊值/位模式、GC/Share/释放及15类故障实跑；这不是所有OCCT allocator的测试。首次漏默认Z形式的归因失败和修复重试均保存；四实例剩余4函数模板构造声明及其他类别继续待办。见[D095证据](../reports/full-coverage/20261028-inline-views-01/status.json)。

## 明确实例化的成员模板构造（D097）

`enable_concrete_template_conversions` 只对显式选定、同族/同头哈希/同field和extent的独立标量数组实例建立转换闭包。真实编译器调用每个原始构造，抽取FunctionTemplateDecl下已实例化的CXXConstructorDecl，逐项核对TemplateArgument、原TemplateInstantiationPattern、公开访问、函数体及native symbol。主模板保留原排除声明；具体实例另记`template_specialization`和来源，不把有限六个Vec2重载当作任意OtherElement_t已覆盖。qualify重新解析哈希绑定的真实AST，不能只信摘要或普通use-site实例。

构造生成调用原OCCT构造并采用原owning/Dispose规则，源先释放不影响副本。`BindingNumericConversions.hxx`在进入原构造前拒绝非有限/截断后超出整数范围的输入，以及有限浮点缩窄超出目标范围的输入；原生static_cast在其定义域内执行，错误由既有异常通道映射为ArgumentException。Int32截断边界、整数至float舍入、NaN/infinity、负零/subnormal和错误后恢复均实跑。具体模板诊断入口同时完整verify_tools并通过既有verify_native_input_lock核验SDK历史Python迁移，不信旧工具快照。

当前201/206原非模板槽、6/6明确构造实例、11/11辅助合计218/223通过四层归因；10,000次、61实测分配点/610真实失败、四个实际native来源、64finalizer和零存活通过。原111/112回归与281单元（279通过/2跳过）通过，成功后才启用桌面/GLES生产开关。四通用模板声明、其余向量族/元素与全量生产/包消费/Draw/GLES仍开放，p44早于此代码。[D097证据](../reports/full-coverage/20261028-template-conversions-01/status.json)。

## 九类型向量闭包与其余元素域（D098）

当前审查闭包为Vec2/Vec3/Vec4×int/float/double。新增五个存储合同与Vec4固定v[4]、x/y/z/w/r/g/b/a引用合同，原始头哈希、实际Clang存储/traits、默认参数与成员/友元身份继续严格检查。18个同族跨元素构造实例单列；624非模板槽、18实例及16诊断辅助合计658/673真实四层归因通过。Vec4 12个二维、24个xyz/xyw/xzw/yzw三维及6个rgb重排逐一检查原名字和结果，不捏造四维重排或native不存在的normalization/modulus/unit-vector。

九合同存储资格90/101保留全部原场景：历史Unreviewed{Vec3<double>}原结构不改，现因实测合同准入并增加10,000次独立复制/父释放正例；Borrowed仍拒绝，另加StillUnreviewed{Vec3<unsigned int>}验证未批准元素继续拒绝。主类别10,000次、22模式86点/860失败、四native来源、原64finalizer与5新类型proxy GC/Vec4 Share根保活通过。故障统计只针对Arm>0期间普通bridge new/delete，不代表所有正常循环分配或OCCT allocator。

两份生产选择及required_index_types仅在完整类别通过后同步，接入后279单元通过/2跳过。剩余9个接收者上的通用构造槽、其他数值元素/模板族/指针/回调/迭代器/Draw及全模块消费者/GLES继续开放，p44/p45早于本项。原std::abs导致unsigned整类实例化失败，但MSVC实跑其原构造/复制/ADL/min/max/指针成功，后续入口必须按真实可实例化成员处理，不能把整类失败变成全量豁免。bool/byte原警告和short实例化结果只是域探针，未自动准入。见[D098证据](../reports/full-coverage/20261028-vector-families-01/status.json)。

## 标量视图与转换上界（D099）

BufferViews.i现有double/UInt64/int/float外新增short、unsigned int、unsigned char、bool四个实例，均在Foundation唯一生成，精确buffer合同仍核对原指针身份/长度/权限。Test-BufferViewEvidence保留原gp_XYZ及所有旧生命周期场景，增加四宽度极值、复制、Share根保活/释放、24模式95点/950故障和诊断转换helpers；helpers不计为公开OCCT API。

BindingNumericConversions对bool保留原非零语义；普通浮点到整数使用截断值与[-2^digits,2^digits)或[0,2^digits)比较，不把舍入后的UInt64 max当包含上界。原生实际复现与修复对照、原构造NaN/infinity/零/边界及恢复均通过。完整九向量回归/全量生产单列当前状态，不从该定点结果推断全量通过。

## 逐成员显式原生body入口（D101）

concrete_template_member_types是concrete_template_types的显式唯一子集。只有该入口使用extern class显式声明及每个原public非模板成员的真实显式实例化；保留未定义/警告成员及完整原声明，不能普通use-site全放开。manifest逐一绑定source、诊断、命令、原AST哈希，qualify再解析并核对原台账和body资格，合并成功body后仍走普通traits/linkage/emit/SWIG。工具为Test-ConcreteMemberIndex.py --descriptor <冻结实际工具> --sdk-run <真实SDK生产run> --type 'NCollection_Vec2<unsigned int>' --output <新的工作缓存目录>；--generate增加实际SWIG，--build增加bridge/managed和PE/IL归因，均不执行runtime或NuGet验收。失败必须换新run保留原输出。

当前协议已对uint原40非模板成员证明39body，原abs歧义和通用构造未完成；实际SWIG43/44已生成，双侧编译/运行按报告更新，未启用生产成员模式。short已作为第十具体类型的待验收候选配置，完整循环和p47仍运行，不以独立边界预检查代替10000次最终归因。

D102补充：Test-ConcreteTemplateEvidence.py --unsigned-pair可在独立源码副本对D101已证明body的uint子集运行两程序集、原生来源、成员归因、10,000次、分配失败与GC/释放检查。实际43原成员/44形式+8辅助共51/52通过，52点/520失败、64finalizer和四来源通过；原abs/generic未实现且未生产接入。C4146仅按原Vec2:153完整消息/当前精确uint选择审核，保留诊断并实跑模回绕，不全局禁用。

## 无符号绝对值的明确等效映射（D104）

generator/config/unsigned-vector-abs.json以真实头哈希/完整原声明/存储身份规定等效操作，enable_unsigned_vector_abs只在已资格的具体原类型上启用。unsigned_vector_abs.qualify核对原body失败manifest与实际歧义诊断、完整拥有/析构traits；原声明不改为defined。Policy只对经该资格的精确槽允许semantic adapter；emit输出独立copy并用kind=semantic_adapter、original_native_body与semantic_adapter_contracts保留区别，其他native动作仍是原调用。无符号绝对值为恒等，源先释放不影响返回值；原std::abs函数体保持失败，非伪造原实现。

Test-ConcreteTemplateEvidence.py --unsigned-pair --unsigned-abs在独立源码副本验证此映射与全部旧uint场景，52/53四层归因、10,000次、58点/580故障及四来源通过。--unsigned-pair单独运行仍保留D102子集，不会隐式启用映射。每个隔离.NET入口显式DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0，当前实际验证独立比较持久用户/系统PATH前后摘要与注册表类型。


## 固定长度标量数组引用（D122）

`fixed_array_arguments`启用`generator/config/fixed-array-arguments.json`的精确声明/符号、owner、参数及原头/实现哈希合同。当前覆盖全部6个已识别的int[3]/bool[3]/double[2]参数引用声明，const输入和mutable输出分别适配；不是任意数组/指针的自动放行。原API经`.Elements()`传入真正C++数组引用，保持原生调用与写入顺序，MeshTool在原AddTriangle前核对非空Structure。其他数组、指针、返回数组和jmpbuf仍需独立协议。

Foundation唯一生成Int32Array3、BooleanArray3、DoubleArray2，支持`From(params T[])`精确长度构造、`ToArray()`、复制构造、Length/GetValue/SetValue和Dispose。原生存储自有且零初始化，副本独立；不公开Elements或地址，辅助代理不计OCCT原声明分母。用`tools/Test-FixedArrayInputs.py --descriptor <冻结工具描述> --base-inputs <前轮合格inputs> --output <新的工作缓存目录>`在New-LocalWorkspace创建的副本执行整类emit/定点SWIG/source归因，保留全部旧形式。该入口不调用Clang、native/managed编译、运行或打包；D122当前只有输入和生成证据，二进制/异常部分写入/GC/故障行为待生成阶段后集中验收。


## 内联实例字面量C-string（D123）

`instance_literal_cstring_returns`仅允许AstReader以独立开关记录的实例ASCII字面量返回，完整原native身份、原头/物理body范围及SHA均须匹配。原调用仍执行并保持虚分派，然后检查非空并复制到独立UTF8字符串；不以源字面量替换实际调用，不映射动态字段、分支/空返回或未知字节缓冲。原静态字面量协议继续保留。

`tools/Replay-InlineCStringAst.py --index <上轮index> --bindings <原生产bindings> --output <新的工作缓存目录>`按原TU和模块归属复用完整压缩AST，不调用Clang；`--reuse <原失败或成功replay>`严格核对相同base/原命令/AST/source/符号后复用完整批次。`tools/Test-InlineCStringInputs.py --descriptor <冻结描述> --base-inputs <上轮合格inputs> --replay <成功replay> --output <新的工作缓存目录>`只做累计输入和实际定点SWIG归因，并完整核对原索引除新origin外无变化。未实例化模板可以有同打印签名，审核不能用签名字典覆盖原声明。当前71项分类为49字面量/22动态；仅28槽具备owner支持并生成，另外21个owner缺口保持待办。二进制/运行/GC/故障/包仍集中后验。


## 实测容器别名唯一性（D125）

canonical_container_aliases要求真实冻结Clang语义观察。container_aliases.py用独立小型struct的三个字段测量全局uint8_t、std::uint8_t与unsigned char的canonical身份，绑定source、MSVC cstdint/stdint.h、完整flags、Clang/libclang文件和成功C API结果；漂移或手填映射拒绝。此辅助观察不增加OCCT分母，生产索引采集一次，后续重新资格复用。

containers.CanonicalKeys在实际容器存储中只保留一个原生身份，同时接受实测同义写法查询；递归数组/Map/Handle及snapshot依赖共用规则。原native API参数/返回拼写、声明和调用ID不改写；未知本地同名类型和嵌套cv/ref不混同。3组重复uint8容器统一为unsigned char规范实例，696→693，没有删除原API或压制SWIG诊断。Test-ContainerAliasInputs.py在独立工作缓存目录测量/复用一次alias证据、核对全部旧ID、累计emit并对受影响容器和实际调用方做定点SWIG；--alias-evidence可重资格精确旧观察，不重复解析。当前11成员12形式及31实际C#源码通过，不代表新累计、双侧编译或运行通过。

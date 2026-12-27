# 本机工作目录与清理记录

更新日期：2026-10-24。全量目标 preview.2 正在开发。p31/p33 已失败终止，p32 未启动且已被取代；ocw133 的当前 SDK/失败证据、ocw135/136 静态类别及 ocw137/138 真实 Draw 调用与提前退出证据仍为必要输入，不清理。p33 的原失败目录为 `G:\proCache\OCCT.CSharp.Wrapper\p33`；D064 的新迁移资格保存在 `G:\proCache\ocwtools01\migration-02`，旧资格与原工具锁保留。p34 已在 `G:\proCache\OCCT.CSharp.Wrapper\p34` 新快照实际启动、重建 SDK/AST；它是活动工作目录，不清理，也不修改以上历史输入。

**本轮路径存在性复核**：project-state 原记录的 178 条唯一绝对路径中有 127 条目前不存在，包括历史 p14 候选及部分旧 SDK/AST 祖先；原因/操作者未证实。以下历史“保留目录”表与历史通过只描述当时观察，不能据此断言文件今天仍在或允许当前复用。详见 `G:\proCache\ocw136\evidence-availability-01.json` 与 [p31 终态](../reports/full-coverage/20261024-static-facades-01/p31-result.json)。本轮没有执行目录删除。

此前有限范围生产为 `8.0.1-preview.1 / win-x64 / p14`，曾完成本机生成、编译、包消费、示例和自动 UI。已有历史清理记录为 **100 个目录**：66 个被替代的 G 盘工作目录和 34 个作者目录旧产物目录；不把本轮缺失的其他路径推断为这些已记录清理的一部分。

实际删除和归档映射见 [cleanup-20261024.json](../reports/cleanup-20261024.json)，当前逐目录状态见 [local-workspaces.json](../reports/local-workspaces.json)。历史清理前清单保存在本轮 `before-ui-and-cleanup-finalization` 快照。

| 保留目录 | 用途 |
|---|---|
| `G:\proCache\ocw79` | preview.2 / p15 IGES 索引首次失败；原始 AST 与错误证据 |
| `G:\proCache\ocw80` | 当前普通枚举引用真实 SWIG/native/managed/运行类别验证 |
| `G:\proCache\ocw81` | 147 项生成器回归、74 个 IGES 实际 Clang 修复检查、50 Toolkit 清单 |
| `G:\proCache\ocw82` | p16 首次 traits 失败；成功 OCCT 安装与完整索引/AST 仍为必要输入 |
| `G:\proCache\ocwdeps01` | VTK 原始源码、冻结 RapidJSON 安装和首次依赖失败 |
| `G:\proCache\ocwdeps02` | 第二次 Tcl 编译失败；日志归档回读核验完成，但自动审批策略拒绝删除，目录仍存在 |
| `G:\proCache\ocwdeps03` | Tcl/Tk/FreeType 成功编译安装及 smoke 原始/重试证据 |
| `G:\proCache\ocwvtk01` | 成功 VTK 依赖构建及原始证据；p17 已冻结其安装输入 |
| `G:\proCache\ocw83`、`ocw84` | EXE/共享后端发现、实际 PE、编译上下文回归与 73 目标发现 |
| `G:\proCache\ocw85` | 活动 73 目标 p17；154 项回归、4 Toolkit 代表头实际检查 |
| `G:\proCache\ocwdeps04` | 带全部许可的冻结第三方安装；p17 活动输入，不得删除 |
| `G:\proCache\ocwvcpkg01` | 固定微软 registry 与 ANGLE 构建尝试，首次失败均保留 |
| `G:\proCache\ocw86` | 命名运算符真实 SWIG/native/managed/运行类别验证；159 项回归 |
| `G:\proCache\ocw87` | GLES 首次清单快照/失败输入与 161 项通过回归，未启动生产 |
| `G:\proCache\ocw88` | p18 GLES 首次编译失败；163 项通过回归和原始 EGL 路径错误不可变证据 |
| `G:\proCache\ocw89` | 宽枚举首次回归失败（旧 int32 专属预期），原始日志保留 |
| `G:\proCache\ocw90` | 宽枚举/运算符 29/30 真实类别验证、128 接收者 traits 修复、首次导入审计 |
| `G:\proCache\ocw91` | 168 项通过回归；当前第三方输入配合 p17 SDK 的 130 二进制/2,045 导入静态闭包 |
| `G:\proCache\ocwgles01`、`ocwgles02` | 两次精确 Tcl/zlib/GLES3/WARP 资格验证，初版/当前选择分别保留 |
| `G:\proCache\ocwdeps06`、`ocwdeps07` | 冻结 ANGLE 与新构建 zlib 安装、源码/工具/CRT/许可/旧输入审计 |
| `G:\proCache\OCCT.CSharp.Wrapper\full-coverage-20261024`、`third-party` | 全量清单、证据与剩余模块依赖的冻结官方下载 |
| `G:\proCache\ocw09` | 成功 OCCT 安装和原始完整 AST |
| `G:\proCache\OCCT.CSharp.Wrapper\p13` | AST 重放祖先 p07；后续输入依赖 |
| `G:\proCache\ocw19` | p09 完整索引；p14 重放依赖 |
| `G:\proCache\ocw72` | 当前完整 p14、11 包、不可变候选、示例、UI 及资格报告 |
| `G:\proCache\ocw73` | p14 独立重生成逐字节比较 |
| `G:\proCache\ocw75` | 资产来源验证、ASAN、历史重试及 UI 大 STEP 输入 |
| `G:\proCache\ocw78` | 完成审计补充：当前 43 项消费者检查及覆盖报告 |
| `G:\proCache\ocw77` | p14 最终消费者矩阵和托管元数据变体验证 |
| `G:\proCache\OCCT.CSharp.Wrapper\checks`、`tasks` | 验证工具、日志和仍被引用的独立输入 |
| `G:\proCache\OCCT.CSharp.Wrapper\history-20261024` | 经 SHA-256 回读核验的历史归档与删除记录 |

`checks/20261023-infrastructure-02/wrong-architecture/OCCT.WrongArchitectureProbe.dll` 是消费者负例使用的实际 x86 DLL，继续保留。上游和 AST 复用链为 `ocw09 → OCCT.CSharp.Wrapper/p13 → ocw19 → p14`，未删除链中的输入。

66 个 G 盘目录的逻辑文件大小约 266.66 GiB；该次删除操作观察到 G 盘可用空间增加 177.81 GiB。差异主要受文件系统压缩等因素影响，不能以逻辑大小声称实际腾空量。随后完整归档作者目录旧产物（归档约 0.67 GiB），删除 34 个目录，该操作观察到 C 盘可用空间增加 1.32 GiB。空间记录是各操作时的观察值，不是排除其他磁盘活动后的净归因。

作者目录已删除 `.vs`、旧 `generated`、旧 `bin/obj/__pycache__` 以及 `artifacts` 内的旧消费、生成、工具构建和 Bootstrap 产物目录。`artifacts/local-tools` 的实际工具描述、`external` 的冻结源码/工具及 `reports` 的必要证据继续保留。

旧工作目录的源码、日志和哈希清单保存在对应 ZIP；每个 ZIP 的 `ARCHIVE-INDEX.json` 明确列出保留项和未归档的可重生成大产物。原始路径通过清理 JSON 映射到 ZIP 内路径。旧二进制/AST/XML 的省略项已删除，不承诺恢复；首次失败日志不因后续通过而改写。作者旧产物 ZIP 则完整保留所有文件，包含历史 Bootstrap 包和离线验收材料。

后续生成、编译和测试仍通过 `tools/New-LocalWorkspace.py` 在新的 G 盘隔离副本执行；不要复制旧 bin/obj/generated，不复用失败输出冒充成功。再次删除前核对准确绝对路径、进程占用、归档和当前输入依赖。

`G:\proCache\ocw92` 保留 169 项通过回归与原 p18 失败单元的真实 MSVC 修复检查。

`ocw93` 保留首次共享 GLES target 选择失败；`ocw94` 保留修复中间输入；`ocw95` 保留 171 项回归、桌面/GLES 头修复检查及正在运行的 p19，不能删除。`ocw96` 保留嵌套枚举首次失败；`ocw97` 保留首轮 33/34 成功；`ocw98` 保留加入名称冲突/模板上下文检查后的 174 项通过回归及 33/34 类别验证。所有源码副本和失败不可变，当前全量未完成。

`ocw99` 是嵌套枚举中间完整快照，未启动生产；`ocw100` 保留短名解析修复及实际 Clang 检查；`ocw101` 保留 p20 桌面上游成功/traits 失败证据；`ocw102/103` 保留 bool AST 和默认枚举值首次失败；`ocw104` 保留 36/37 扩展类别成功；`ocw105` 保留 47 类型 traits 修复与初次枚举测量失败；`ocw106` 是增加枚举测量后的完整快照，尚未启动；`ocw107` 保留 177 项回归、572 枚举 Clang 测量及实际 MSVC 的 4,356 常量静态断言。p19/p20 均已终止并失败，不存在后台活动生产；新源码需新 run。

`ocw108`（p21 桌面）、`ocw109`（p22 GLES）来自同一当前源码指纹 `6C8D638ED74B5CAA9EDF3AFA68316F73C51724EB707D367D9E2AA46FF707B783`，两轮现已启动完整 Pack；旧段落中的“当前无活动生产”是启动前快照。它们分别请求核验复用 p20/p19 的成功 SDK 和匹配原始 AST，Wrapper 不复用。保留全部活动输入与唯一失败证据。

p21/p22 已在工具预检因 Python SDK 内容变化而失败，未执行配置、SDK/AST 复用或生成。`ocw108` 另保留完整工具差异与 3,953 个 Python 文件差异；`ocw109` 保留独立失败。此前“现已启动/活动”的段落为启动时快照。`ocwtools01` 用于固定本次实际 Python 内容，pin 成功也不代表迁移、构建或 SDK 复用验证通过。

`ocwtools01/capture-02` 在实际 G 盘生产上下文完成当前工具采集；`migration-01` 保留显式 Python 迁移和实际桌面/GLES 原生输入身份检查。`ocw110` 保留新迁移实现的 185 项测试（183 通过/2 跳过）和 36/37 类别运行；`ocw111` 保留完整工具预检仍严格的新负例，186 项测试（184 通过/2 跳过）。旧锁、旧 SDK、旧 AST 与所有失败继续保留；当前只完成迁移资格，完整生产待新 run。

`ocw112`（p23 桌面）与 `ocw113`（p24 GLES）是迁移后相同输入的完整源码快照，指纹 `4A13205965684D918F7731AB2D71DD52BB06B21FA33C91084DF6AA9355FC46C8`；当前两轮 Pack 活动，不能删除或修改。当前 Wrapper 从头生成，旧 SDK/AST 只在原规则及迁移 receipt 核验后沿用。

`ocw114` 保留类型转换类别首次真实 SDK 链接失败（缺 TKGeomBase）；`ocw115` 保留 45/46 初次成功；`ocw116` 保留 186 项通过/2 跳过、实际 Clang ref-qualifier 检查及 46/47 类别运行，包含真实 OCCT 平移转换。新类别代码晚于 p23/p24，不将这两轮作为其验收。

`ocw117` 保留转换类别 46/47 和实际五个 OCCT Toolkit 的加载路径/哈希对照；`ocw118` 保留 188 项通过/2 跳过、两后端原复制体/控制修复与真实 Win32 共享读锁导致的原子替换失败/重试验证。p23/p24 均已终止并失败；p23 原始部分 JSON 和 WinError 5、p24 完整复制体失败记录继续保留。

`ocw119`（p25 桌面）与 `ocw120`（p26 GLES）是当前相同输入的完整活动生产副本，指纹 `A158F4474B29AB1A9DD3880D8ECE4B8AC1CB4EC203A1A0A805AA99BEB83E50D6`。沿用 SDK 的真实构建源是 p20/p19，原始 AST 的直接源为 p23/p24；完整来源链继续保留，Wrapper 生成物不复用。

`ocw121` 保留 D057 运算符类别的独立源码快照、189 项通过/2 跳过、真实 Clang 的 11 形式检查及 59/60 SWIG/native/managed/IL/运行归因，另核验五个实际 OCCT Toolkit 的加载来源。此快照晚于 p25/p26，不能把两轮生产用于本类别验收；不能删除仍被证据引用的目录。

`ocw122` 保留 p25/p26 中 CSLib 枚举引用重载丢失的类别重现和真实归因失败；`ocw123` 与其源码唯一差异为 EnumReferences.i 的类型比较修复，保留 189 项通过/2 跳过、实际 Clang 检查及 70/71 类别运行和五个 Toolkit 的加载来源。详细报告绑定两个源码快照哈希；这不代表完整生产，p25/p26 不含修复。

`ocw124`（p27 桌面）和 `ocw125`（p28 GLES）为包含 D057/D058 的新完整快照，输入指纹 `8643F2D3A04AB012FFBAC08AA651434A8CDE1AECFBE7EB7F8264682E1B6113F5`；p27 已启动，p28 已准备但未启动。旧 p25/p26 仍需保留终态、原始警告和归因失败，不能删除。旧运行已完成模块的独立严格归因位于 ocw123/completed-production-generation-01，各只有已知的 CSLib 缺失；该诊断只覆盖已完成模块。

`ocw126` 为 D059 函数调用运算符类别快照，保留 190 项通过/2 跳过、真实 Clang 的 5 形式核对及 76/77 真实 SWIG/native/managed/IL/运行归因，含实际 gp_Mat 的 const 标量复制调用和五个 Toolkit 来源验证。晚于 p27/p28；后续完整生产另验，不改写活动快照。

最新观察确认 p25/p26/p27 进程均消失且无完成收据；旧“活动”段落为启动时快照。p25/p26 有 23/22 项 SWIG exit 0，p27 尚未完成索引，不能作为完整生产通过；原始报告和部分输出保留。p28 从未启动并已被最新输入取代；ocw125 的全部 35,685 个工作副本文件与保留 ocw124 核对，独有准备证据归档在 history-20261024/obsolete-ocw125-01。自动审批以 blocked by policy 拒绝整目录删除，目录未删除，不能重试绕过。

`ocw127` 保留 D060 的有界 SWIG 并行资格：192 项通过/2 跳过、同入口串行/并行 43 个 C#/C++ 文件逐字节一致、并行生成输出的 76/77 native/managed/IL/运行及 Toolkit 来源验证。第一轮不同包含路径的注释差异失败和 diagnosis.json 保留，第二轮没有归一化输出。该目录为诊断快照，后续完整生产需新工作副本。

`ocw128`（p29 桌面，已启动）/`ocw129`（p30 GLES，已准备未启动）包含 D057-D060 全部已实现改动，指纹 `96621A794E8D97FDA62C4A480D067DF5BE897AF15015636D12F7D0EC4DEF04AD`。SWIG 每轮两项工作，错开后端避免峰值内存叠加；每阶段仍需本轮证据。ocw126/backend-contract-comparison-02.json 保留旧两后端 22 个已完成公共模块、6,257 个 C# 文件及准入成员相同的完整哈希清单，不替代最终包/运行资格。

`ocw130` 保留提前发现的 Foundation 五条 C2440 及已有 SDK 的语义类型探针；`ocw131` 保留 D061 的真实 canonical index、194 项通过/2 跳过及 76/77 类别运行；`ocw132` 保留原四个 MathLin 语义声明应用到旧 p25 索引后的定点重生成/双侧编译及 IL 归因（Foundation 5,132 成员/5,413 形式，C# 2 个原生小写名称警告保留）。这些是定点证据，不是新全量索引或包消费通过。p29 早于 D061、继续观察实际结果；p30 从未启动且已被修复取代，不能用旧副本验收新代码。

p29 已终止于 native 构建失败，原五条 C2440 保留；之前完成全 25 模块/104,991 成员/111,779 形式的严格生成归因，仍非编译/包/运行通过。其完整原始 AST 和成功 SDK 沿用链可按常规来源规则用于下一轮重新读取，Wrapper 输出不可复用。

`ocw133`（p31 桌面，已启动）/`ocw134`（p32 GLES，已准备未启动）包含 D061 完整源码，指纹 `675A791D31B0F97B097D14FFA73543243A7C1235DC8B28FAE60DDCA57654050E`。每轮最多两个 SWIG 进程，后端峰值错开。桌面原始 AST 直接来源为终态 p29，成功 SDK 源仍为 p20；GLES 为 p24/p19。正常 SDK/AST 来源、当前 semantic types/traits 和全部包装阶段都必须实际通过。官方当日重新查询见 upstream-release-03.json，仍为 8.0.1。


p34 已于 2026-10-24 11:05:39Z 终止并失败于 IVtk native 编译；成功 SDK 和直接原始 AST 是后续严格资格复用的来源，Wrapper 输出不得沿用。此前活动描述只表示当时观察。ocw141/143/145 保留字段/匿名枚举失败，ocw146 保留 206 通过/2 跳过及 111/112 类别验证，另含真实 IVtk/依赖闭包定点编译；ocw147 保留真实 IVtk 运行、54 个加载库的路径/哈希及两次准备失败。上述唯一证据目录保留；当前完整生产和其余 API/包/运行 Gate 仍未完成。


D069 使用 G:\proCache\OCCT.CSharp.Wrapper\nested-01 至 nested-05 独立源码副本；nested-05 是最新仓库入口的通过证据，不能删除。前四个中间副本的全部文件（含源码、首次失败、重试、实际二进制及旧 111/112 回归）已完整归档到 history-20261024/nested-intermediates-01，各 ZIP 含 ARCHIVE-INDEX.json，逐个解压文件 SHA-256 与重新采集的源清单一致，没有省略文件。自动审批以 blocked by policy 拒绝了原生 PowerShell 整目录删除，未删除任何目标，也不通过其他方式重试；拒绝记录为 deletion-rejected.json。p35、p34 可复用输入及最终 nested-05 保持可用。


D070–D072 使用 arrays-01 至 arrays-04：arrays-01 保留真实 const-array C2280，arrays-02 保留首次通过及旧索引路径预检失败；arrays-03 保留实际新测量、77/78 编译与 73/74 运行、标准 111/112 回归；arrays-04 保留 223 项单元及资格刷新脚本。native-input-requalification-20261024-01 保留新的实际迁移资格、完整工具观测绑定及严格验证。以上唯一证据仍需保留。旧 ocw143/ocw136 路径当前不存在，原因未证实；不重建原日志。p35 已受控终止，源早于上述规则且资格路径缺失，旧生成输出不复用；p34 SDK/直接原始 AST 仍可按新严格收据资格核验。


p36 是冻结 D069–D072 的最新完整活动工作副本，源码指纹 F2BB5454996DF609918B46E62EBE6ACBDC135C82E678F0C304F63DD7F198C062；只请求经严格资格核验复用 p34 SDK/直接原始 AST。当前工具锁为 457D6709...，所有 Wrapper 输出从头产生。此前 p35 的终态及中断原因已保留，不能重启旧快照或把 p36 启动视为通过。

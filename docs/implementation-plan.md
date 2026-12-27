# AI 实施任务

## 当前全量目标

2026-10-24 用户要求 OCCT 全部模块都通过 SWIG 封装为 C# 并全部覆盖。新增以下任务，不重编号原 P0/P1，不将原 30 项有限范围实现作为全量完成依据。开发版本递增为 8.0.1-preview.2，旧 p14 候选及证据不变。

| ID | 必须完成的工作 | 完成证据 |
|---|---|---|
| FULL-01 | 联合 adm/MODULES、源码 Toolkit/package 清单建立全量分母，包含共享后端、可执行入口及未列出的 Toolkit | 可重跑清单、遗漏与重复负例；选择、生成、编译、运行状态分别保留 |
| FULL-02 | 接入全部 Toolkit 的 SWIG 输入、依赖、工程和唯一包归属；补齐 OpenGL/ES、VTK、Draw、全部交换格式及依赖 | 各上游目标的真实生成、native/managed 编译、包内容；可执行程序采用真实入口形态 |
| FULL-03 | 实现此前排除的公开 API 类别：嵌套类型、宽枚举、运算符、容器、回调、指针和借用生命周期等 | 完整声明台账、逐项实现/等效 C# API 关联、类型规则及安全回归；不支持项不得计为完成 |
| FULL-04 | 为全部模块和新增 API 类别补齐本机包消费与实际行为测试，保留全部原用例 | 每模块运行证据、声明归因、析构/异常/所有权、真实格式往返和渲染/Draw 调用 |
| FULL-05 | 复核全量来源、类型和依赖唯一性、重生成、文档与当前包；确认废弃目录归档校验后列入手动删除清单，由用户删除 | 全量矩阵不存在未实现/未验证项；历史失败和旧候选独立保留；清单不等于已执行删除 |

依赖：FULL-01 → FULL-02；FULL-03 与 FULL-02 交替推进；FULL-04 随模块实现增量验证；FULL-05 需前项真实通过。暂时仅接入一批模块是中间状态，不能缩小上述完成条件。CI、干净系统和公共发布权限保持原边界。

本文件把规格的 P0/P1 拆成可执行任务，以下定义任务要求和预期产物，不代表每项都已通过。用户已启动实施；已落地文件、验证和未运行项见 [进度](progress.md)及[结构化状态](project-state.json)。用户明确禁止 Windows Sandbox，该限制不自动豁免干净系统 Gate。技术要求与后续阶段见[规格书](../.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)。

### FULL-05 已登记的复核项

FULL-04 中查出、但不影响“能不能调用”的问题，留到 FULL-05 处理。处理后在此注明决策编号，不删除。以下 7 项已于 2026-12-25 在 **`8.0.1-preview.24`** 中全部完成实现与三平台本机验证（**D193**，详见 `reports/full05-20261224/`）。

1. **返回可修改引用的成员没有写回（已处理：D193）。** C++ 的 `T & Change…()` 在 C# 中返回值副本或另一个 Handle，改动它不影响原对象。D193 新增 `handle_reference_setters`（283 个 `Set*` 写回）与 `mutable_reference_views`（桌面 2,499 / GLES 2,497 / Linux 2,534 个非拥有 `View*` 借用视图，覆盖 `BRepGraph_MutGuard<…>::ViewInternal()`、`FEmTool_Curve::ViewKnots()`、`BVH_ObjectSet<…>::ViewObjectsMutable()`、`ChFiDS_Stripe::SetChangeSpine` / `SetChangeSetOfSurfData`、`BRepMesh_Context::ViewChangeParameters()` 等），三平台消费矩阵与 `Full05Cases.cs` 通过。
2. **隐藏友元运算符的排除理由不准确（已处理：D193）。** `NCollection_ForwardRangeIterator<…>` 与 `…Sentinel` 之间的 `==`、`!=`、`NCollection_DynamicArray<…>` 的 `+`、BRepGraph 编号类的运算符在排除清单中已修正为专门类别 `hidden_friend_operator`。
3. **`BVH_Transform<float, 4>`、`<double, 4>` 没有生成（已处理：D193）。** 已通过三个生产配置的 `explicit_template_instances` 显式索引并生成，解除 `BVH_Properties` 与 `SetProperties` 缺口（对应 2 条 `wrapper_gap` 规则已在三平台矩阵后退役）。
4. **指向对象数组的指针参数（已处理：D193）。** 全量核查出的 3 处对象数组指针（Linux `::ChFi3d_EdgeState`、`BRepGraph_LayerDeferred::RegisterDeferredRepresentations[Direct]`）已由 `object_array_pointers` 改为 `OCCTBinding::NativeAddress`，消除单对象代理越界风险。
5. **没有 C# 形式的成员模板（已处理：D193）。** 通过 `reviewed-member-templates.json`（按 OCCT 8.0.1 头文件 SHA-256 审核）生成 `StdObjMgt_ReadData::CreatePersistentObject(int, const opencascade::handle<StdObjMgt_Persistent>&)` 并经 `Full05Cases.cs` 验证。
6. **OCCT 保存的裸指针与 C# 对象的寿命（已处理：D193）。** `OpenGl_GlFunctions::load` 已通过 `kept-references.json` 的 `argument_shares` 让图形上下文保持函数表代理寿命。
7. **返回不透明 `NativeObject` 的成员（已处理：D193）。** 逐项核查并补全 `VrmlData_Group.hxx` 前置头与迭代器实例后，`VrmlData_WorldInfo::InfoIterator`、`VrmlData_Group::NodeIterator`、`VrmlData_Scene::GetIterator` 已恢复为有类型代理，桌面不透明 `NativeObject` 返回由 49 降至 31。

## 任务依赖

| ID | 任务 | 前置任务 |
|---|---|---|
| P0-01 | 环境与仓库盘点 | 无 |
| P0-02 | 官方来源核实与版本冻结 | P0-01 |
| P0-03 | 构建骨架与失败传播 | P0-02 |
| P0-04 | 最小 OCCT 安装与依赖清单 | P0-03 |
| P0-05 | net10.0 原生加载探针 | P0-04 |
| P1-01 | Foundation 最小 SWIG 接口 | P0-05 |
| P1-02 | 生成与双侧编译 | P1-01 |
| P1-03 | 基础所有权与异常检查 | P1-02 |
| P1-04 | 第二程序集类型互用探针 | P1-03 |
| P1-05 | 本地 NuGet 与唯一归属检查 | P1-04 |
| P1-06 | 干净包消费者运行 | P1-05 |
| P1-07 | 重生成、证据汇总与 Gate 判定 | P1-06 |

任务按依赖执行；待验证的候选技术可以在所属任务内做最小探针。依赖失败不妨碍整理独立文档，但不能跳过失败进入后续 Gate。

## P0 建立可追溯工具链

### P0-01 环境与仓库盘点

输入：当前目录、用户范围、版本查询基线和原始规格。

动作：记录 OS、进程/系统架构、磁盘空间、Git 状态、现有改动；查找 dotnet、MSVC、Windows SDK、CMake、构建工具、Python、SWIG，读取真实版本和路径。MSVC 可能只在开发者环境可见，应通过 VS Installer/vswhere 或现有开发者 shell 检查，不能仅凭普通 PATH 断言缺失。

预期产物：`reports/environment.json`、本轮环境检测日志。报告中区分 available、missing、not_checked；未检查不写 missing。此任务在盘点完整后可以 passed，即使记录了缺项；后续依赖所需工具仍必须实际可用。

完成条件：所有必需工具均有真实检测结果或具体未能检测原因，版本和路径可追溯。若尚未完整盘点，任务未通过。

### P0-02 官方来源核实与版本冻结

输入：P0-01、官方 release 和 SWIG 下载信息、`.doc/references/upstream-baseline.json`。

动作：核实最新正式 OCCT、SWIG 的来源和 tag/commit；如基线过时，先统一更新文档和决定，再冻结。下载官方固定源码/工具，校验来源、归档哈希或 Git commit，记录 SWIG 程序及 library 配对。选择实际安装的 .NET 10 SDK、CMake、编译器及 Windows SDK 完整版本。

预期产物：`versions/toolchain.lock.json`、`global.json`、来源与校验日志；下载放 `external/` 或明确的工具缓存，不把大二进制混入源文件。锁文件与后续 build-manifest 使用一致字段，至少涵盖 commit、来源、校验、工具版本、RID 和配置。

完成条件：真实输入可定位并校验，必需工具可执行，无浮动依赖和伪造哈希。官方下载失败时保留 URL、错误和尝试；完成不依赖下载的配置，但此任务不能伪标 passed。

### P0-03 构建骨架与失败传播

输入：P0-02 的锁文件和实际工具路径。

动作：建立最少必需的 Solution、CMake、MSBuild、忽略规则和 `build.ps1`。固定 `net10.0`；build.ps1 规划接口为 `-Configuration Release -Rid win-x64 -Modules Foundation`。选择兼容的 Solution 格式并与文档名称保持一致。不提前建上千类或全部空模块。

预期产物：构建入口、CMake presets、统一项目属性和最小托管测试工程。`.gitignore` 排除源码下载、生成物和大产物，同时保证报告摘要和需要保留的证据可追溯。

完成条件：入口使用明确路径，检查外部进程退出码，失败时返回非零且停止下游；配置、版本与 RID 输出隔离。可用受控失败输入验证此行为，不能只静态阅读后声称生效。

### P0-04 最小 OCCT 安装与依赖清单

输入：P0-03、冻结 OCCT 源码。

动作：从当前源码确认实际 CMake 选项；以统一 x64、Release、C++17 和 CRT 策略构建 Foundation 所需最小 OCCT。保存 configure/build/install 日志。扫描 Toolkit 元数据、安装库、资源与实际二进制依赖，生成候选拥有者映射。

预期产物：隔离的 OCCT install、`reports/build-manifest.json`、`reports/native-manifest.json`、`generator/config/toolkit-owners.json` 的已核实部分。未知范围明确标记，不虚构完整清单。

完成条件：实际安装文件、导出 include/lib/bin 位置和传递依赖可追溯；依赖库未混版本/架构/配置。不能以只编译 OCCT、不执行 install 冒充所有消费输入已齐。

### P0-05 net10.0 原生加载探针

输入：P0-04、最小 C# 工程。

动作：构建普通 C++ bridge，以一个确定性小调用检查 .NET → P/Invoke → bridge → 已冻结 OCCT。记录加载路径、架构和实际返回值；探针不是最终 Foundation API。

预期产物：可重复运行的探针源码与构建入口、运行日志、实际模块路径或等价依赖证据。

完成条件：真实 net10.0 / win-x64 调用成功，不使用 `/clr`，失败信息可诊断。P0-01 至 P0-05 全部 passed 后 P0 Gate 才通过；手写探针不得算入 SWIG API 覆盖率。

## P1 关闭最小 SWIG 与 NuGet 链路

### P1-01 Foundation 最小接口

输入：P0 Gate 通过、安装头文件及 SWIG library。

动作：创建精选 `gp_Pnt`、`gp_Vec` 和其最少前置声明；建立 common typemap、明确的 type owner、生成命令和排除清单。根据 8.0.1 实际声明处理宏与依赖，不凭旧版经验假定头文件可直接 include。

预期产物：`generator/interfaces/Foundation.i`、common 规则、最小模块和类型配置、可重复生成入口。

完成条件：目标构造、坐标读取和一个可确定预期结果的运算能生成，诊断和排除理由清晰；所选接口不以不透明占位代替可调用类型。

### P1-02 生成与双侧编译

输入：P1-01。

动作：生成 C++/C#，编译 `OCCT.Wrapper.Foundation.Native` 与 `OCCT.Wrapper.Foundation`，以最小消费者真实调用。P/Invoke 使用 bridge 逻辑名，输出与依赖位置明确。

预期产物：生成输入清单、生成日志、native 与 managed 编译日志、基础运行日志、产物哈希。

完成条件：`gp_Pnt(1,2,3)` 三坐标与选定运算结果正确；生成、两侧编译和运行四个状态分别有证据。不能手改生成代码后宣布通过。

### P1-03 基础所有权与异常检查

输入：P1-02；规格第 5 章。

动作：为本阶段公开的 gp 代理实现幂等 Dispose、释放后实例调用和参数传入检查；以受控 native 异常验证转译及后续正常调用；执行至少 10,000 次创建释放与 GC 场景，记录观测范围。

预期产物：生成规则中的修复、适用测试、运行日志和基础所有权说明。异常探针可使用最小 adapter，但要标注它是错误通道测试，不冒充新的 OCCT API 覆盖。

完成条件：受测已释放代理不进入悬空 native 调用；异常可诊断且不污染下一次调用；循环完成。明确该结果只覆盖本阶段公开接口，Handle、Shape 和更广泛泄漏验证留到 P2，不得宣称全部生命周期通过。

### P1-04 第二程序集类型互用探针

输入：P1-03。

动作：建立仅用于验证的第二 SWIG 模块/托管程序集，通过 `%import` 使用 Foundation 类型作为参数和返回值；检查 internal 构造、getCPtr、辅助类和继承路径。先用受控 friend/typemap，不向公众开放任意指针构造器。

预期产物：第二模块接口及 adapter、两个真实程序集、跨模块测试日志、类型唯一性和程序集依赖图。探针放测试范围，不伪装成已完成 Geometry 产品模块；后续包验证可产生测试专用包。

完成条件：确实跨两个程序集传值和返回，只有一个 Foundation C# 类型定义，释放行为正确、依赖无环；不能把两个模块编入一个程序集后称为通过。

### P1-05 本地 NuGet 与唯一归属

输入：P1-04、安装和依赖清单。

动作：打包 Foundation，必要时为第二模块创建测试包验证传递依赖。使用标准 RID native 资产，确定必需 Toolkit、第三方依赖和许可证的唯一拥有者；检查项目依赖与包精确版本范围。

预期产物：隔离本地 feed、`.nupkg`、`reports/package-contents.json`、更新的原生/包依赖图。

完成条件：包路径、哈希、依赖闭包和唯一归属经实际检查；没有重复 DLL、缺失必要资源或不同版本同名文件。不上传公共 feed。

### P1-06 干净包消费者运行

输入：P1-05 的实际 nupkg 和本地 feed。

动作：在独立目录创建 net10.0 消费者，显式 win-x64，仅引用本地包；记录 restore/build/run 与已解析资产。通过测试上层包验证传递依赖，从不同工作目录运行。至少使用一个未安装 OCCT SDK、未设置其路径的实际干净环境。

预期产物：消费者源码、包源/restore 配置、命令及退出码、解析版本、运行输出、加载模块和干净环境说明。

完成条件：gp 坐标、运算、释放和跨模块测试通过，成功来自本轮 nupkg，不来自 ProjectReference、外部源码或旧缓存。不具备干净环境时保留本地隔离验证证据，任务标记 blocked 或 in_progress，不能当作真正干净环境通过。P4 的完整 publish 矩阵和 STEP 路径验收仍独立完成。

### P1-07 重生成与 Gate 判定

输入：P1-01 至 P1-06 的同一冻结版本组及日志。

动作：在第二个干净生成目录重建，比较路径归一化后的代码差异；确认缓存未掩盖缺失依赖。汇总所有通过、失败和未运行项，记录所用输入指纹。

预期产物：重生成比较报告、`reports/dependency-graph.json`、`reports/coverage.json`、构建和包摘要、progress 与结构化状态更新。

完成条件：P0/P1 必需工作项全部 passed，各验证层有真实证据；两个目录生成内容相同或仅存在已解释、可复现消除的非语义差异。覆盖统计区分生成/编译/运行，不把探针或未运行方法算为已测试 API。

## 后续阶段

P2 至 P7 遵循规格第 8 章。P1 未通过前不大规模展开接口；进入后续阶段时先按同样格式细化任务，再实现。新增阶段必须保持已通过回归，不能把未做的 Handle/Shape、STEP、publish、CI 或平台验证挪进“已完成”。

### 当前执行覆盖

全部开发授权允许开发跨越延期的验证 Gate。2026-10-23 用户已明确允许本机验证，适用生成/编译/测试/包消费现在执行，编译与测试使用 G:\proCache\OCCT.CSharp.Wrapper 独立副本；干净系统、CI、签名和公共发布保持独立。未执行项仍为 not_run，不自动标记 passed。既有 P0/P1 ID 保留。

| ID | 开发任务及必须交付的源码 | 开发依赖 | 后续验证 |
|---|---|---|---|
| P2-01 | Foundation 坐标系/变换/边界/字符串，值返回复制、UTF-8 规则 | P1 实现 | 编码、宽度、释放与异常 |
| P2-02 | Geometry Handle、共享/空值/复制/继承/DownCast 生命周期 | P2-01 | 父对象先释放、转换失败、GC |
| P2-03 | TopoDS 值包装/派生类型、TopLoc、TopExp、BRep Builder | P2-01 | TShape 共享、值复制、转换释放 |
| P3-01 | 实体生成、变换、布尔、倒角/修复，保留操作状态与结果 | P2-02/03 | Box 6000、相交/分离/失败 |
| P3-02 | 形状有效性、几何量、边界、持久化状态 | P3-01 | 体积、边界和几何容差 |
| P3-03 | STEP reader/writer、返回状态、Unicode 路径和必需资源 | P3-01/02 | Unicode STEP 往返、无效输入 |
| P4-01 | 多程序集/bridge、精确包依赖、唯一 Toolkit/资源归属和 DAG | P3 实现 | 无环、PE/ELF/Mach-O 与实际闭包 |
| P4-02 | ABI 清单、资源初始化、模块包/All 元包、加载诊断 | P4-01 | 混装版本、缺文件/错误架构 |
| P4-03 | nupkg 消费和完整 publish 矩阵脚本、负例源码 | P4-02 | FDD/SCD/Unicode/不同目录/干净机器 |
| P5-01 | Geometry 曲线/曲面与基础几何构造、受控容器实例 | P2-02 | 每类行为与生命周期 |
| P5-02 | OCAF 文档/标签/属性/事务/持久化 | P4-01 | undo/redo、保存/重开、父释放 |
| P5-03 | XDE 装配/名称/颜色、STEPCAF IO，避免 Toolkit 环 | P3-03/P5-02 | 装配和语义往返 |
| P5-04 | BRepMesh/Poly、三角形和节点、复制/变换 | P3 实现 | 索引、方向、误差、生命周期 |
| P5-05 | 声明索引入口、类型拥有者、排除清单及覆盖统计 | P5 模块 | 真实索引分母；未运行不填百分比 |
| P6-01 | 可手动触发 CI、输入/产物追溯、复现和候选包整理 | P4/5 实现 | CI 实跑、重复生成、许可检查 |
| P6-02 | 发布/兼容矩阵/许可/源码获取/版本策略文档 | P6-01 | 所有者许可选择、签名和公共发布独立 |
| P7-01 | 跨平台构建/依赖扫描入口，RID/工具链配置 | P4 实现 | 每个平台分别构建和运行 |
| P7-02 | 查看器示例的宿主/网格接入源码及操作文档 | P5-04 | UI、设备、各平台分别验收 |

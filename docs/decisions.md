# 决策记录

本文件保留三类决策的全文：D001–D011 的基础决策；仍是执行规则来源的 D023（版本对齐、本机验证与独立工作副本）、D103（不得持久修改 PATH）、D106（按类别规则批量生成）、D109（废弃目录只记台账）；以及 2026-11-16 以来的决策。其余决策的原文在 [decisions-archive.md](decisions-archive.md)，2026-11-19 原样移入，未作改写；归档只追加。下表列出全部编号及其位置，编号 D025 从未使用。新决策继续写在本文件末尾。

## 决策索引

| 编号 | 日期 | 标题 | 位置 |
|---|---|---|---|
| D001 | — | 框架和平台 | 本文件 |
| D002 | — | 版本冻结 | 本文件 |
| D003 | — | 模块与分发 | 本文件 |
| D004 | — | 先验证跨程序集与生命周期 | 本文件 |
| D005 | — | 运行和包消费 | 本文件 |
| D006 | — | 初始文档准备 | 本文件 |
| D007 | 2026-10-22 | 启动 P0 和 P1 | 本文件 |
| D008 | 2026-10-22 | 禁止 Windows Sandbox | 本文件 |
| D009 | — | 本轮范围与干净系统验收延期 | 本文件 |
| D010 | — | 本轮包与生成证据 | 本文件 |
| D011 | — | 全部开发先行，验证暂缓 | 本文件 |
| D012 | 2026-10-22 | 批量容器与原生所有者保留 | 归档 |
| D013 | 2026-10-22 | 业务工作流留在消费者，查看器使用复制网格 | 归档 |
| D014 | 2026-10-22 | 生产交付使用独立工具身份与不可覆盖候选 | 归档 |
| D015 | 2026-10-22 | native long 采用稳定托管宽度 | 归档 |
| D016 | 2026-10-22 | HArray/HSequence 按类别生成 Handle | 归档 |
| D017 | 2026-10-22 | Map 实例保留原生键和 hasher 身份 | 归档 |
| D018 | 2026-10-22 | 包消费必须追溯实际解析和发布文件 | 归档 |
| D019 | 2026-10-22 | Unix 消费复用包规则，模块来源读取 OS 加载器 | 归档 |
| D020 | 2026-10-22 | 跨 RID 共享托管资产前比较实际元数据与精确源码 | 归档 |
| D021 | 2026-10-22 | 多 RID 合包保留独立 ABI，并重新消费 | 归档 |
| D022 | 2026-10-22 | 最低能力检查不代替自动生成或可用覆盖率 | 归档 |
| D023 | 2026-10-23 | OCCT 对齐版本、本机验证与独立工作副本 | 本文件 |
| D024 | 2026-10-23 | 实际执行的成员归因与有界 AST 索引 | 归档 |
| D026 | — | AST 模板作用域与 alias 重声明 | 归档 |
| D027 | — | 真实声明身份、普通 delete 与 STEP 样式边界 | 归档 |
| D028 | — | 托管名称、复制函数体与实际原生链接资格 | 归档 |
| D029 | — | 显式释放与终结器的 native 异常处理 | 归档 |
| D030 | — | 匿名命名空间是内部声明，不提升为公开 API | 归档 |
| D031 | — | 容器代理名称长度与 Handle 身份辅助方法 | 归档 |
| D032 | — | 完整原生类型与构建辅助头文件 | 归档 |
| D033 | — | 导出动作归因与窄字符/枚举引用 | 归档 |
| D034 | 2026-10-23 | 实际虚表链接与不可用内联入口 | 归档 |
| D035 | 2026-10-23 | 抽象继承视图、分配器与托管 GetType | 归档 |
| D036 | 2026-10-24 | 可见内联体的私有依赖与 PE 数据导出 | 归档 |
| D037 | 2026-10-24 | 原生异常与 STEPCAF 样式往返 | 归档 |
| D038 | 2026-10-24 | 真实 Windows 与 NuGet 资产来源 | 归档 |
| D039 | 2026-10-24 | 隔离消费入口与产物身份 | 归档 |
| D040 | 2026-10-24 | 本机 UI 验收与目录清理 | 归档 |
| D041 | 2026-10-24 | 当前包直接 gp 验收与开发目标关闭 | 归档 |
| D042 | 2026-10-24 | 用户全量范围与不可变候选分离 | 归档 |
| D043 | 2026-10-24 | 普通方法枚举引用准入 | 归档 |
| D044 | 2026-10-24 | 依赖内容身份、显式特性与 IGES 头上下文 | 归档 |
| D045 | 2026-10-24 | 真实 Toolkit 上下文和上游可执行目标 | 归档 |
| D046 | 2026-10-24 | 命名运算符和独立引用返回 | 归档 |
| D047 | 2026-10-24 | GLES 隔离验证与实际依赖 | 归档 |
| D048 | 2026-10-24 | 固定枚举的存储和引用 ABI | 归档 |
| D049 | 2026-10-24 | Tcl 随附预编译 zlib 的来源修正 | 归档 |
| D050 | 2026-10-24 | 后端头适用性和实际对象 target | 归档 |
| D051 | 2026-10-24 | 嵌套枚举的原生身份和 C# 唯一名称 | 归档 |
| D052 | 2026-10-24 | 枚举的实际存储、转换后常量和新生产失败 | 归档 |
| D053 | 2026-10-24 | Python SDK 漂移须显式迁移，不放宽旧锁 | 归档 |
| D054 | 2026-10-24 | 有界的 Python 迁移和原生输入沿用 | 归档 |
| D055 | 2026-10-24 | 原生 conversion 的显式 C# 方法和 ref 限定 | 归档 |
| D056 | 2026-10-24 | 复制体头控制和 Windows JSON 原子发布 | 归档 |
| D057 | 2026-10-24 | 赋值、位运算和前后置增减保留原生调用 | 归档 |
| D058 | 2026-10-24 | 枚举引用重载按类型身份比较，标量 ABI 不变 | 归档 |
| D059 | 2026-10-24 | 函数调用运算符使用显式方法及既有复制规则 | 归档 |
| D060 | 2026-10-24 | SWIG 按模块有界并行，发布仍须完整归因 | 归档 |
| D061 | 2026-10-24 | 保留编译器的返回类型身份，禁止事后词法重绑 | 归档 |
| D062 | 2026-10-24 | 实例所有权限制不连带删除独立静态入口 | 归档 |
| D063 | 2026-10-24 | 来源目录缺失时停止复用，不能补造历史证据 | 归档 |
| D064 | 2026-10-24 | 迁移资格证据缺失时用真实新运行重新资格 | 归档 |
| D065 | 2026-10-24 | 真实 Draw 静态入口与提前退出分别验收 | 归档 |
| D066 | 2026-10-24 | 维护实际可重跑的完整类别验证入口 | 归档 |
| D067 | 2026-10-24 | 公开字段按真实表达式和独立拥有者映射 | 归档 |
| D068 | 2026-10-24 | 匿名枚举 typedef 保留原生别名，不引入 enum tag | 归档 |
| D069 | 2026-10-24 | 公开嵌套 record 的命名、存储与原生类型身份 | 归档 |
| D070 | 2026-10-24 | 固定数组字段映射到有边界的元素访问 | 归档 |
| D071 | 2026-10-24 | 可复制构造但不可赋值的值返回 | 归档 |
| D072 | 2026-10-24 | 原资格路径再次缺失时严格刷新证据元数据 | 归档 |
| D073 | 2026-10-25 | 值封送本身也必须转译异常并避免多余构造 | 归档 |
| D074 | 2026-10-25 | 缺失依赖从固定源码重建，完成的单项严格复用 | 归档 |
| D075 | 2026-10-25 | 带所有权登记的值复制及输出获取使用统一异常转译 | 归档 |
| D076 | 2026-10-25 | 动作结束时完成所有权刷新，再发布返回值 | 归档 |
| D077 | 2026-10-25 | 未导出的真实原生实现单元由唯一 bridge 编译 | 归档 |
| D078 | 2026-10-25 | 下标运算符保留 const/mutable 入口及安全结果策略 | 归档 |
| D079 | 2026-10-25 | 真实 registry 分配器失败须同时检验回滚和 C# 异常 | 归档 |
| D080 | 2026-10-25 | UTF-8 使用显式字节长度，错误消息与失败清理同样需要实跑 | 归档 |
| D081 | 2026-10-26 | 公开内联入口所需的私有实现使用冻结原始源码范围 | 归档 |
| D082 | 2026-10-26 | 宏定义匹配原始头，其他上游警告逐项保留 | 归档 |
| D083 | 2026-10-26 | 可变 std::string 引用使用唯一拥有的原生字符串对象 | 归档 |
| D084 | 2026-10-26 | 审核过的标量指针使用生命周期受控的原生 view | 归档 |
| D085 | 2026-10-26 | 不可访问嵌套析构的真实源码闭包与公开类型分离 | 归档 |
| D086 | 2026-10-27 | 审核过的 counted UTF-8 argv 在调用期间借用 | 归档 |
| D087 | 2026-10-27 | 跨模块私有析构闭包由唯一 bridge 导出 | 归档 |
| D088 | 2026-10-27 | 精确审查的自有字符串可作为独立嵌套值子对象 | 归档 |
| D089 | 2026-10-27 | 精确内联标量模板存储资格 | 归档 |
| D090 | 2026-10-28 | 精确二维内联标量存储与真实嵌套记录资格 | 归档 |
| D091 | 2026-10-28 | 同版本官方SDK隔离恢复，新工具候选尚未晋升 | 归档 |
| D092 | 2026-10-28 | 剩余依赖以当前工具重新构建，运行和完整生产独立验收 | 归档 |
| D093 | 2026-10-28 | 具体模板实例的真实声明、隐藏友元与默认参数 | 归档 |
| D094 | 2026-10-28 | 流捕获分配故障与具体模板的运行、生产选择 | 归档 |
| D095 | 2026-10-28 | 具体内联向量的指针和标量引用以保活视图映射 | 归档 |
| D096 | 2026-10-28 | 新增Python缓存使用显式完整输入迁移 | 归档 |
| D097 | 2026-10-28 | 成员模板构造按真实实例与原声明分别记账 | 归档 |
| D098 | 2026-10-28 | Vec2/3/4同族闭包与真实元素域逐项推进 | 归档 |
| D099 | 2026-10-29 | 补齐标量视图与可定义转换域 | 归档 |
| D100 | 2026-10-29 | 真实Vec2<short>候选与未完成的长循环 | 归档 |
| D101 | 2026-10-29 | 完整声明与逐成员原生body资格 | 归档 |
| D102 | 2026-10-29 | uint原成员子集的两程序集与实际运行资格 | 归档 |
| D103 | 2026-10-29 | 隔离 .NET CLI 不得持久修改主机 PATH | 本文件 |
| D104 | 2026-10-29 | 原unsigned abs失败与明确等效API分账 | 归档 |
| D105 | 2026-10-29 | 保留十类型用例并验证十一类型转换闭包 | 归档 |
| D106 | 2026-10-29 | 参考成熟 SDK，以类别规则驱动 SWIG 批量生成 | 本文件 |
| D107 | 2026-10-29 | 手动清理掉的依赖按冻结来源恢复，保留的安装严格资格 | 归档 |
| D108 | 2026-10-29 | bool、byte 与 UInt64 精确标量域继续批量资格 | 归档 |
| D109 | 2026-10-29 | 废弃目录只记台账，由用户手动删除 | 本文件 |
| D110 | 2026-10-29 | 无符号标量向量的维度闭包与原始abs诊断分账 | 归档 |
| D111 | 2026-10-29 | 分配运算符采用受控原生字节存储，优先完成生成层 | 归档 |
| D112 | 2026-10-30 | 分配宏家族批量接入SWIG，生成之后集中验证 | 归档 |
| D113 | 2026-10-30 | 原生Handle结果与静态ASCII字面量采用类别合同批量映射 | 归档 |
| D114 | 2026-10-30 | 自持有Handle迭代器采用精确存储合同与无副作用所有权收集 | 归档 |
| D115 | 2026-10-30 | 原生引用计数/删除采用独占转交的手动生命周期 | 归档 |
| D116 | 2026-10-31 | 数学动态向量采用独立存储合同，默认参数从编译器类型读取 | 归档 |
| D117 | 2026-10-31 | NCollection allocator分配宏采用受控Handle转交与持有存储 | 归档 |
| D118 | 2026-10-31 | 直接allocator指针API映射为独立存储，并保留原虚调用 | 归档 |
| D119 | 2026-10-31 | 真实标准异常继承基类与共享消息存储采用单独支持身份和递归锁 | 归档 |
| D120 | 2026-10-31 | 整个异常C-string类别按原实现与真实虚方法AST复制为独立UTF-8结果 | 归档 |
| D121 | 2026-10-31 | C#签名冲突使用每调用形式的确定性别名，保留全部原生入口 | 归档 |
| D122 | 2026-11-01 | 固定长度数组引用使用唯一拥有的标量数组代理，按整类生成、集中编译 | 归档 |
| D123 | 2026-11-01 | 内联实例C-string字面量使用真实原调用复制，复用原AST整类分类 | 归档 |
| D124 | 2026-11-01 | 先测量持久化模板实际继承/私有实现与别名身份，观察不计准入 | 归档 |
| D125 | 2026-11-01 | 外部标量别名由编译器测量，只归并容器身份并保留原API调用 | 归档 |
| D126 | 2026-11-01 | 隐藏属性共享identity登记与递归owner核心 | 归档 |
| D127 | 2026-11-02 | 完整leaf分类与native只读reader整类生成 | 归档 |
| D128 | 2026-11-02 | 原生注册工厂与Handle载荷的精确动态类型闭包 | 归档 |
| D129 | 2026-11-02 | 持久化输入资格、OCAF根分派接入与实际SWIG | 归档 |
| D130 | 2026-11-02 | 保存AST中的可见header定义与构造上下文 | 归档 |
| D131 | 2026-11-02 | 自有集合/标量迭代器的完整源合同与类别SWIG | 归档 |
| D132 | 2026-11-02 | 原AST自有CString快照与可空UTF8输出 | 归档 |
| D133 | 2026-11-02 | 显式进程寿命UTF8符号替代保留型临时串输入 | 归档 |
| D134 | 2026-11-02 | 保留型CString值成员和构造类别的显式符号迁移 | 归档 |
| D135 | 2026-11-02 | 独立OCCT源码副本、CMake唯一替换及SDK修补身份 | 归档 |
| D136 | 2026-11-02 | 带长度的稳定串输入、追加准备与迭代链 | 归档 |
| D137 | 2026-11-02 | 静态字面量/null完整控制流的CString批量映射 | 归档 |
| D138 | 2026-11-02 | 输出流引用原别名与原始字节捕获 | 归档 |
| D139 | 2026-11-02 | 自有内存流和调用期引用的批量映射 | 归档 |
| D140 | 2026-11-03 | 真实调用目标与无假定的流转发求解 | 归档 |
| D141 | 2026-11-03 | 自持有网格迭代器、样式属性identity pin与独立root游标复制 | 归档 |
| D142 | 2026-11-03 | TDF原生游标、移除属性尾链与按类别集中原生验证 | 归档 |
| D143 | 2026-11-03 | 沿用已有命名空间Functions类，避免重复实现转换 | 归档 |
| D144 | 2026-11-03 | 原生标量引用同次调用赋值，不返回持久ref | 归档 |
| D145 | 2026-11-03 | 按真实虚函数与调用期所有权设计回调，保留应用跨距契约 | 归档 |
| D146 | 2026-11-03 | 使用原C++默认省略形式，保留选定面pcurve表示 | 归档 |
| D147 | 2026-11-12 | 调用期原生虚派发与 protected 状态输入 | 归档 |
| D148 | 2026-11-12 | 保留原 .NET 类的 OCCT 异常来源 | 归档 |
| D149 | 2026-11-12 | 原生直接子形状游标的外部图保活 | 归档 |
| D150 | 2026-11-12 | ShapeSet原Read与受控virtual流调用图 | 归档 |
| D151 | 2026-11-12 | 写入期定长输出捕获形式 | 归档 |
| D152 | 2026-11-12 | owning列表/对象引用的同次赋值 | 归档 |
| D153 | 2026-11-12 | 原生feature builder的受控protected状态快照 | 归档 |
| D154 | 2026-11-12 | 调用期const transient引用的局部Handle保活 | 归档 |
| D155 | 2026-11-12 | 原生transient复制构造的owning Handle工厂 | 归档 |
| D156 | 2026-11-12 | 精确C++动态类型查询方案 | 归档 |
| D157 | 2026-11-12 | 原生Surface Handle特化别名的拥有型parser view | 归档 |
| D158 | 2026-11-16 | 真实typeid谓词与同步采样adaptor参数 | 本文件 |
| D159 | 2026-11-16 | 原生版本使用OCCT自身完整字符串导出 | 本文件 |
| D160 | 2026-11-16 | XDE已有生成合同与持久化扩展通道缺口 | 本文件 |
| D161 | 2026-11-16 | 原STEP读取保留路径的调用期内存流映射 | 本文件 |
| D162 | 2026-11-16 | 原生持久化虚派发与帧内参数访问 | 本文件 |
| D163 | 2026-11-16 | 原descriptor分配块拥有的Name字符串 | 本文件 |
| D164 | 2026-11-19 | 中间层依赖型元包 Essentials | 本文件 |
| D165 | 2026-11-19 | NuGet 包按产品边界分组，模块保持不变 | 本文件 |
| D166 | 2026-11-19 | MSVC 就地更新后的工具锁迁移与依赖全量重建 | 本文件 |
| D167 | 2026-11-19 | 语义诊断审查按路径占位符匹配 | 本文件 |
| D168 | 2026-11-19 | 全量重建暴露的生产流水线缺口（p50–p56） | 本文件 |
| D169 | 2026-11-19 | 系统 SDK targeting pack 残缺时使用签名核验的私有 pack 根 | 本文件 |
| D170 | 2026-11-19 | 修复系统 .NET SDK 并以 dotnet_sdk_repair 迁移重新冻结工具锁 | 本文件 |
| D171 | 2026-11-19 | 九包布局下的消费矩阵：按包复制 feed、接受 SDK 修剪的无资产元包 | 本文件 |
| D172 | 2026-11-19 | GLES 生产配置补齐桌面已有的 27 个特性类别 | 本文件 |
| D173 | 2026-11-19 | GLES 语义诊断审核使用独立清单 | 本文件 |
| D174 | 2026-11-19 | Cadoryx 报告的 p60 缺口 W1/W2/W4/W5/W6 | 本文件 |
| D175 | 2026-11-20 | 按用户要求删除已替代的工作副本，先保留报告与日志 | 本文件 |
| D176 | 2026-11-20 | linux-x64 首期构建：WSL2 Ubuntu 24.04、Clang/LLD 与独立 sysroot | 本文件 |
| D177 | 2026-11-21 | Linux 改动后的 Windows 回归（p67、cp67-01）与复用链修复 | 本文件 |
| D178 | 2026-11-21 | 版本升为 8.0.1-preview.3；ABI 指纹变化必须递增预览编号（p68、lp17、g63 及消费矩阵） | 本文件 |
| D179 | 2026-11-22 | 全部覆盖的放行标准改为“自动检测 + 调用期保活”；模板成员按实例计入，C++ 不可调用的声明单列 | 本文件 |
| D180 | 2026-12-04 | 代理析构先摘下登记与调用帧再释放内存（跨线程释放后使用，Cadoryx 发现）；p96 打包 8.0.1-preview.17 | 本文件 |
| D181 | 2026-12-08 | NCollection_Handle 由对象构造时接管参数的独立副本（修复重复释放）；preview.18 p97/g76/lp32 打包，cp97-01、c76-01、lc32-01 本机通过；开发版本升为 preview.19 | 本文件 |
| D182 | 2026-12-11 | OCCT 保存地址的字符串参数补齐显式 Utf8Symbol（13 个原成员漏登记，存在释放后读取）；源码完成，随 preview.19 构建与验证 | 本文件 |
| D183 | 2026-12-11 | Linux 待办归零：流引用分析接受不返回流的函数中的 goto（`LDOM_XmlReader::ReadRecord`）；首尾指针对改为审核过的后缀文本（`getInteger`）；源码完成，随 preview.19 构建 | 本文件 |
| D184 | 2026-12-11 | C# 委托可充当 OCCT 的四个抽象求值函数类（`AdvApprox`、`AdvApp2Var`、`BSplCLib`、`BSplSLib`）；第十九批不再用 preview.18 重跑，剩余运行并入 preview.19 | 本文件 |
| D185 | 2026-12-11 | Visual Studio 更新改动了系统 .NET 与少量辅助文件；新增 vs_servicing_update 迁移并重新冻结 win-x64 工具锁，native 输入继续复用 | 本文件 |
| D186 | 2026-12-11 | 保存地址的参数、副本与返回值按审核规则登记依赖，未核对即生成失败；终结器也先释放依赖者；修复 D184 第 7 点的两处缺陷；preview.19 被 preview.20 取代 | 本文件 |
| D187 | 2026-12-12 | 补类型缺口与构造：成员别名与部分成员不可实例化的模板实例、七个 math 抽象函数类的委托版本、DrawFairCurve 的 void * 构造按审核类型接收；ABI 变化，升为 preview.21 | 本文件 |
| D188 | 2026-12-14 | 扫描第 13 步按固定工作流造出视图、存储、造型与 STEP 交换对象作为接收者和参数（schema 16，只改消费者，ABI 不变）；新增工具按原因分类没有执行完的成员；第二批（schema 17）加 STEP 写出、IGES、模型实体、FSD 分段读取与 AppDef；首轮矩阵被主机睡眠与会话注销中断，重跑（cp102-05、c80-05 通过）；第三批（schema 18）加 GeomInt/BRepApprox 近似、按成员选面的曲面适配器、IVtk 选择对象、草图规律、Expr 函数、扫掠与转换类，cp102-06、c80-06、lc36-05 通过（lc36-04 因 WSL 崩溃转储超时）；第四、五批（schema 19）按成员选接收者与参数，冒烟新追踪到约 5000 个，矩阵用 preview.22 | 本文件 |
| D189 | 2026-12-16 | 返回的引用计数对象按实际归属包装（容器元素、接收者自己分配的对象）并登记给接收者，共享的逐个审核；HLR 等的 void * 参数与指向单个数值类对象的指针按代理类型接收，保存指针地址的用固定位置；二进制输出流返回 byte[]；ABI 变化，升为 preview.22 | 本文件 |
| D190 | 2026-12-16 | 容器与引用计数类的其他基类以视图取得（`As<基类>()`），`NCollection_TListIterator` 的构造收它能读的列表；再给五个抽象类提供可从 C# 得到对象的版本（AppCont_Function、Poly_MakeLoops 的两个 Helper、BVH_BuildTool、RWObj_IShapeReceiver）；ABI 变化，留给 preview.23 | 本文件 |
| D191 | 2026-12-16 | 在所有者的分配器内存中构造的对象（BRepMeshData 的面、边、线框、曲线）：每个代理（含 Share、转换）都接过第一个代理所保持的所有者；行为变化，随 preview.23 | 本文件 |
| D192 | 2026-12-16 | 只有个别成员不能实例化的隐式模板实例：逐个成员判断，其余成员照常生成（IntPolyh_Array 的三个实例，39 个成员）；随 preview.23 | 本文件 |
| D193 | 2026-12-25 | FULL-05 七项技术复核与安全修复（可修改引用视图/Handle 写回、隐藏友元排除原因、BVH_Transform、对象数组指针、审核成员模板、OpenGl_GlFunctions 寿命、VrmlData 迭代器）；8.0.1-preview.24 三平台本机候选、示例、自动 UI、契约比对与 REGEN-01 实测 | 本文件 |
| D194 | 2026-12-25 | 所有者确立 Wrapper 采用 MIT 许可证、完善 LGPL 2.1/第三方合规与 `Interface_ParamSet` 对应源码披露、确立按 RID 独立分发，并修复 `modules.cmake` 绝对路径以通过严格 REGEN-01（升为 `8.0.1-preview.25`） | 本文件 |
| D195 | 2026-12-27 | 整理中日英三语 README，去除硬编码 `G:\proCache`，本地工作副本/缓存目录改为可配置并默认位于当前仓库根目录 `.work/` | 本文件 |
| D196 | 2026-12-29 | 双目标框架基线 `net6.0;netstandard2.0`（支持 `.NET 6–11`、`.NET Standard 2.0/2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`），修复 Win32 `LoadLibrary` 含点 DLL 名规则并完成 `8.0.1-preview.27` `win-x64` 桌面打包与全框架本地消费矩阵 | 本文件 |
| D197 | 2026-12-30 | 统一 `occt/native/` 原生子目录部署（`native/<rid>/` 打包、每模块 `[ModuleInitializer]` `DllImportResolver` + Windows `AddDllDirectory`/`SetDllDirectoryW`、exe 根目录零原生库泄漏）与 `8.0.1-preview.28` 三平台打包及桌面/GLES 全量本机验证 | 本文件 |
| D198 | 2026-12-31 | 手动 CI 实跑通过（Run `52941140174`，`8.0.1-preview.29`）、NuGet 签名流水线与自签名本地演练、多平台双轨公开分发（GitHub Prerelease `v8.0.1-preview.28` + 按 profile 区分包 ID `OCCT.Wrapper.{GLES,Linux}.*`） | 本文件 |

## D011 全部开发先行，验证暂缓

状态：用户最新明确决定，覆盖 D009 中“暂不进入 P2”的范围约束。

用户要求“去将开发任务全部做完、先不验证”。继续完成规格中的生命周期、建模/STEP、多模块打包、Geometry/OCAF/XDE/Mesh、发布工程及未来平台开发入口；不运行编译、测试、验收、CI，不执行公共发布。可读取冻结的 OCCT 源码并编写测试以备后续运行。Windows Sandbox 仍禁止。

实现状态使用独立 development_status，验证仍使用原 status/Gate；新源码不能复用旧候选的通过结论。规格中的验收标准不删除，暂缓验证不等于通过。P7 的实际平台支持和图形宿主仍须独立验收，未运行不宣称支持。

## D009 本轮范围与干净系统验收延期

状态：用户明确决定。用户先答复“继续补齐 P1，暂不进入 P2”，随后针对独立干净系统验收答复“不用验证先”。

继续完善 P1 工程和本地开发回归；干净系统验收暂不执行，也不使用 Windows Sandbox。CONSUME-02 保持 not_run，另记 deferred_by_user；P1 严格 Gate 不通过，P2 不开始。离线包只准备，实际执行状态单列，不自动启动或安装环境。

## D010 本轮包与生成证据

状态：实施规则。每轮打包到独立 feed，历史包不覆盖；最新便利 feed 在本轮成功后更新。固定消费者所有恢复（包括 publish 的隐式恢复）的缓存及配置，逐一核对包、运行文件和模块来源；run 内保存摘要快照。生成器以完整暂存树替换输出，失败保留现有输出及诊断，避免旧文件或部分生成误导后续编译。

## D001 框架和平台

状态：已确定；**2026-12-29 由 D196 更新目标框架范围**。来源：用户要求和[规格第 1、7 章](../.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)。

原基线使用 SWIG，目标仅 `net10.0`、不支持 `.NET Framework`。2026-12-28–29 按用户明确要求（D196）扩展为双基线多目标 **`net6.0;netstandard2.0`**，覆盖 `.NET 6–11`、`.NET Standard 2.0/2.1` 与 64 位 `.NET Framework 4.6.2–4.8.1`，同时保持冻结的 `.NET SDK 10.0.402` 构建链、纯 C++ bridge（无 C++/CLI）及平台中立共享托管库，Windows UI 仍另建宿主项目。首期只验收 `win-x64`，结构预留其他 RID；不为未来平台预先宣称通过。

## D002 版本冻结

状态：当前版本组已冻结，精选 P1 接口已通过本地兼容性验证；全量 API 未验证。

2026-10-22 的官方版本坐标保存在[上游基线](../.doc/references/upstream-baseline.json)，本轮已复核并在 versions/toolchain.lock.json 冻结实际来源、工具和归档哈希。任何升级统一更新输入并重跑受影响 Gate。

MSVC v143、C++17、Release 动态 CRT 是首轮设计基线；完整工具版本与当前实际可用配置在 P0 锁定。VS 的原生工具链与 .NET SDK 是不同检查项，不能假定一个 IDE 版本自动证明 net10.0 可构建。

## D003 模块与分发

状态：设计约束已确定，Foundation 的 TKernel/TKMath 已经源码元数据、安装文件、PE 和 nupkg 验证，其他模块边界待扫描。

每产品模块一个托管程序集和对应 bridge，原生文件和资源唯一归属，不建集中全部 DLL 的 native 大包。类型图、Toolkit 图与 NuGet 图分别检查；发现环先调整边界，不通过重复打包掩盖。

## D004 先验证跨程序集与生命周期

状态：gp 基础所有权与 internal/friend 跨程序集方案已验证；Handle、Shape 和继承扩展仍待 P2。

P1 用真实第二程序集证明 `%import` 和 C# 辅助成员可访问；优先实测最小 friend/typemap，不把它写成已经验证的方案。P1 关闭 gp 基础所有权；Handle 和 Shape 的完整策略在 P2 验证。不能把默认 SWIG Dispose 视为符合所有要求。

## D005 运行和包消费

状态：当前包使用标准 RID 资产，未增加自定义 resolver；本地消费者通过，干净系统仍待验证。

优先标准 RID 资产和 SDK 行为，bridge 与其传递依赖分别检查。只有标准布局存在真实缺口时才增加最小 resolver/加载策略。干净 nupkg 消费、发布模式、CI 和各平台运行分别报告。

## D006 初始文档准备

状态：历史范围，已由 D007 的实施授权更新。来源：此前用户要求。

增加自动发现的 AGENTS、任务和恢复状态，不因文档出现可执行清单就开始构建。工程首次实施限于 P0/P1，后续按 Gate 扩展。公共上传和发布不包含在当前文档工作中。

## D007 启动 P0 和 P1

状态：已实施本地工程，严格验收按进度分别记录。日期：2026-10-22。

用户已要求建立解决方案和项目并按文档实施。实际使用 SWIG 官方源码构建替代返回 HTML 的 Windows 预编译下载；PCRE 关闭。MSVC 开发者环境缺少 SDK 路径，安装目录还缺少 gdi32.lib，因此在进程内补足路径并从固定官方 NuGet SDK 包取 import library，不修改系统 SDK。

实际冻结工具为 .NET 10.0.402、MSVC 19.44.35229.0、CMake 4.4.2、Ninja 1.13.2。OCCT 和 bridge 使用动态 CRT；曾发现失败缓存留下空 Release flags，现已显式锁定 /O2 与 /MD 并重新构建。异常消息使用 OCCT 8 的 what()，不压制已弃用 GetMessageString 警告。

跨程序集采用 internal 代理成员与限定的 InternalsVisibleTo，两个程序集和独立包消费者均已运行。探针包通过 nuspec 明确生成精确 Foundation 依赖，不把普通最低版本当作锁定。

## D008 禁止 Windows Sandbox

状态：用户明确约束。日期：2026-10-22。

用户要求“不要用 Windows Sandbox”。正在进行的实例已停止，仓库启动脚本已删除，统一构建不调用它。保留早期运行失败和中止日志；不将这些历史尝试当作最终候选的验收。

继续使用本机隔离目录、独立 NuGet 缓存、清理 PATH、不同工作目录及实际 self-contained 输出验证。它们不能替代真正干净系统证据，CONSUME-02 保持 not_run，严格 P1 保持未通过。不得通过删除 Gate 或自动延期将阶段标成通过。

## 待验证事项

| 问题 | 所属任务 | 当前结论 |
|---|---|---|
| 本机工具与 SDK 是否齐全 | P0-01、P0-02 | 已检测并修复本地 SDK 路径与 import library 缺项 |
| 当前最新正式 OCCT 是否仍为文档版本 | P0-02 | 本轮复核仍为 8.0.1，已冻结 |
| OCCT/SWIG 声明和宏是否兼容 | P1-01、P1-02 | 精选接口通过，全量未扫描 |
| interop 类型与最小 internal 访问策略 | P1-04 | 两个程序集和包消费已验证 friend 方案 |
| 实际 Toolkit/第三方依赖与归属 | P0-04、P1-05 | 当前 Foundation 清单与 PE/nupkg 已核验 |
| 是否需要额外 native 加载策略 | P0-05、P1-06 | 当前标准布局通过本机验证，无自定义 resolver |
| 最终候选干净系统验收 | P1-06 | 按用户“不用验证先”延期且未运行；禁止 Windows Sandbox |
| Wrapper 自身许可与公共发布目标 | P6 | 待产品决定，不阻碍 P0/P1 本地验证 |

## 新决策格式

追加稳定 ID、日期、状态、背景、考虑的选项、决定、影响和证据路径。实测失败可推翻候选方案；用户需求变更时保留原决策历史并说明被哪项新决策替代。

## D023 OCCT 对齐版本、本机验证与独立工作副本

日期：2026-10-23。用户明确版本号跟随 OCCT 并追加 preview 编号，允许本机验证，并指定编译/测试可放 G:\proCache。当前生产版本为 8.0.1-preview.1，配置校验要求与冻结 OCCT 正式版本相同；历史 Bootstrap 不回写。继续全部开发与适用本机检查，干净系统延期、Windows Sandbox 禁止，CI/签名/公共发布仍独立。

生成成员归因采用原生签名稳定 ID 和参数变体 ID，由实际 SWIG 输出、native 导出、托管特性与 IL 调用链提供证据；不由生成文件数或测试场景总数推算覆盖率。本机已验证 6 成员/7 参数形式的 SWIG 与托管 fixture，生产数量仍未知，运行时成员归因尚需实现。

后续用 tools/New-LocalWorkspace.py 在 G:\proCache\OCCT.CSharp.Wrapper 创建不可覆盖的源码副本，仅复制作者文件、固定 OCCT 源码和归档。作者源与副本逐文件核对，编译产物/生成物/包缓存/详细日志留在副本，项目只保留必要摘要与路径。修复在作者目录进行，再建立新副本；不删除旧失败记录。
# D025：完整生产索引的头文件上下文与证据复用

2026-10-23 的完整 OCCT 构建在短 G 盘路径完成。首轮 Clang 全量索引显示部分 8.0.1 头文件依赖包含方提供的声明；MathLin 的两个头文件还存在 include 顺序相关的同名类型查找。采用 `header_prerequisites` / `package_prerequisites` 补足真实包含上下文，统一用于 AST、traits 和生成 bridge 的 include 顺序，不改上游源码、不删减 5,045 个头文件。分组失败时保留原始失败并逐头文件重试；任一独立失败仍使索引失败。

Clang JSON 会跨 spelling/expansion/range 省略重复文件名；读取器先完整还原位置流，再提取声明。跳过模板实例产生的内部声明，保留主模板及其排除规则；复制能力由实际 traits 决定，不以随 TU 使用而变化的 `needsOverloadResolution` 推断。

为避免生成器修复导致不必要的上游重编译，允许显式 `--reuse-occt-run`，必须比较工具/源码锁、配置选项、成功命令记录和安装树完整哈希。`--replay-ast-run` 验证相同工具/SDK、全部头文件、命令选项、原始输入及 AST 哈希后，由当前读取器重新解释保存的无损 AST；修改 include 上下文或原 Clang 失败时执行新的 Clang 命令。旧声明 JSON、旧 Wrapper bridge、旧托管程序集与包不作为新编译结果。输入、失败和复用出处均保留，相关目录在完成归档前不可清理。


## D103：隔离 .NET CLI 不得持久修改主机 PATH（2026-10-29）

本机用户 PATH 累计 334 条已不存在的临时 `.dotnet/tools`，长达 30,619 字符；调查进程的 32,631 字符 PATH 导致现有系统 mi.dll 加载和 cmd.exe 创建均返回 Win32 错误 8，仅在进程内移除临时项后成功，恢复长 PATH 后再次失败。证据与此前资源不足/DLL 找不到的记录一致；没有将 Visual Studio 更新的时间关联当作直接因果，也没有把每个历史崩溃归为同一原因。

用户已授权清理并要求以后不得再写入 PATH。先保存原始用户/系统 PATH 和注册表值类型，再仅移除已确认的 334 条临时工具项，保留其他原项；用户 PATH 现为 626 字符，系统 PATH 未改。用户级 DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0 保护普通 .NET 使用；生成器 tool_environment、PowerShell 公共入口和 Windows/Unix 隔离消费者显式设置同一开关，父环境允许追加时也覆盖为 0。工具/SDK 搜索目录仅存在于构建子进程，不持久写入。旧 DOTNET_SKIP_FIRST_TIME_EXPERIENCE 不能作为此保护。

新 G 盘源码副本运行 287 项单元，285 通过/2 平台跳过；真实 .NET 新 CLI home 两次及实际 PowerShell 消费者命令函数一次均创建 net10.0 Console 模板成功（--no-restore），运行前后用户/系统 PATH 字节和类型一致。cmd、mi.dll 和新 PowerShell CIM 调用成功。首次使用系统 SDK 因缺少 10.0.402/dotnet.runtimeconfig.json 失败，原日志/脚本未改；重试使用已有 G 盘独立 SDK。系统 SDK 修复、完整生产、包消费、GUI、CI 和发布未运行；没有改写历史冻结副本或把这些定点检查算作完整 Wrapper 资格。证据：G:/proCache/OCCT.CSharp.Wrapper/path-safety-20261029-01/status.json；备份：G:/proCache/SystemDiagnostics/20261029-PATH-cleanup-191730/environment-before.json。技术规格不变。

## D106：参考成熟 SDK，以类别规则驱动 SWIG 批量生成（2026-10-29）

用户要求参考ODA等成熟SDK。当天官方FAQ明确现代Drawings.NET是SWIG生成C#并P/Invoke调用C++，Classic才是手工managed C++且覆盖较少；GDAL同样使用SWIG/PInvoke/IDisposable，SimpleITK以directors及引用跟踪支持C#回调。采用其自动生成、原生语义、模块部署和确定性生命周期思路，具体OCCT合同仍依据本仓库冻结源码与实际资格，不推断或复制未公开实现。

规则集中于生成器、公共typemap及声明合同，批量应用到匹配接口；模板选择、指针长度/保留关系和回调生命周期需语义适配，不逐类手写代理。当前不全局开启directors、不降低全部覆盖要求，也不采用持久PATH部署。参考、实现入口和剩余资格逐项列在[成熟SDK参考设计](sdk-reference-design.md)。本项是设计采用，不能当作新增API或生产通过；下一仍FULL-03并推进FULL-02/04。技术规格未改变。

同日用户提供E:/1.Program/.Net/ODA/27.9本机SDK；只读索引十ZIP、哈希六.NET归档，选择性解压十个示例到G盘。确认MemoryManager/MemoryTransaction的分层释放用法、finally后关闭服务、C#派生reactor的注册/注销，以及native bridge与Mgd/Net5托管模块分别分发。未发现.i/.swg或MemoryManager内部源码；Net10 AssemblyInfo不等于已交付Net10 DLL。采用明确释放范围、回调注销先于上下文释放、模块闭包的设计；不把内存作用域当OCAF事务、不引入全局自动销毁、不照搬隐藏Dispose或未经资格的directors。没有运行/激活ODA，没有把示例源码或二进制纳入产品。来源哈希和行号见reports/full-coverage/20261029-sdk-reference-01/status.json及参考设计。

## D109：废弃目录只记台账，由用户手动删除（2026-10-29）

用户最新明确“要删除的都记录下来、我可以自己删除”。后续清理改为维护完整路径、归档位置/哈希、删除条件和保留输入，AI不执行删除。此执行方式覆盖此前自动清理废弃整目录的要求；不改变全量开发或验证标准。

核对历史拒绝记录和当前存在性，5个精确子目录已完整归档并逐文件校验，共3126文件/617068629逻辑字节；两处Tcl沿原归档重新核验，两份旧源码准备与short原生失败构建另建完整ZIP。原retired-preparations仅有元数据，原short删除拒绝也未产生归档，不能当作已保存源码；本轮补齐且不改写原记录。当前作者/活动p49锁及descriptor无对子树引用、检查时无匹配活动进程。5项仅ready_for_user_deletion，deleted=false。

另记8个须先归档独有证据的候选、7个本轮已不存在的历史候选（操作者未知），并明确p49/p42、当前native工具/依赖、build-01的RapidJSON与全部归档继续保留。AI没有执行删除或换机制重试历史拒绝。见docs/manual-cleanup.md、reports/cleanup-20261029-manual.json及G盘manual-cleanup-20261029-01。技术规格未变，Word不重生成。


## D158 真实typeid谓词与同步采样adaptor参数（2026-11-16）

D156通用精确类型方案已实施，所有已准入Handle类使用编译期目标类型与根Handle输入，真实typeid比较前局部pin及空值保护。嵌套/持久化/具体模板native alias采用既有lowering，资格检查同时确认using原类型右侧身份。s142首轮资格失败保留，s143最终通过。

UniformAbscissa16原槽/32形式复用调用期Handle参数规则，原存储与同步GCPnts/CPnts局部求解链按29份源码冻结。16个原声明增加覆盖分子，2683个typeid辅助动作另计，D157别名23动作保持。全部源码输入完成后集中SWIG/编译/行为/包消费，当前仅源码/输入通过。技术规格未变，Word阅读版沿用。


## D159 原生版本使用OCCT自身完整字符串导出（2026-11-16）

Foundation辅助方法OcctVersion调用原OCCT_Version_String_Complete一次。原Standard_VersionInfo.cxx从自身Standard_Version.hxx返回OCC_VERSION_COMPLETE，因此读取实际加载TKernel的原编译字符串。结果复制到独立string，原裸const char*规则仍单列，辅助动作增加1，原声明覆盖计数保持。s145源码/累计输入通过，SWIG/编译/运行与包消费待集中资格。技术规格未变，Word阅读版沿用。


## D160 XDE已有生成合同与持久化扩展通道缺口（2026-11-16）

**2026-11-16 D160，XDE持久化/映射/材质已有合同核对与缺口登记完成。** 私有TDocStd_Application.Create/DefineFormat、四个XCAF文档driver及其AttributeDrivers、TDF_Tool.Label/Entry、CloneShapeLabel、XCAFPrs.CollectStyleSettings和PBR/Common字段均有实际s113 C#输出。纹理为Visualization唯一拥有的Handle_Image_Texture，字段使用GetField_X/SetField_X。[准确签名/生命周期/缺口](xde-native-contracts.md)、[D160核对报告](../reports/full-coverage/20261116-xde-contract-audit-01/status.json)。

原AttributeDrivers factory返回表与读写时缓存的myDrivers生命周期已核对，应用侧driver替换需要真实虚调用链。持久化driver的托管override/typed native扩展factory、三类relocation table模板继承，以及CloneMetaData的可空材质map指针映射仍缺，单列XDE-PERSIST-VIRTUAL、XDE-RELOCATION-TYPES、XDE-CLONE-METADATA。旧兼容payload/Note/color逻辑保留在应用，未将普通C#方法视作virtual override。

本轮仅读取17份实际生成C#及44份原源码并封存SHA，产品生成器/累计输入未改。当前仍D159/s145，159253/172082=92.54%，剩12829，168782形式。SWIG/编译/测试/运行均未执行，下一 **FULL-03** 继续真实通用缺口及其余源码类别。

本项为只读合同核对及待办，未实施回调或CloneMetaData映射，不提高输入覆盖。


## D161 原STEP读取保留路径的调用期内存流映射（2026-11-16）

**2026-11-16 D161，STEPControl_Reader两个ReadStream原重载的NativeMemoryStream输入完成。** 包含ReadStream(string,DESTEP_Parameters,NativeMemoryStream)，原theName与流Input引用直接传入原调用。原方法成功后SetModel→SetLoadedFile(theName)→InitTransferReader(4)，原返回状态/内部catch与失败顺序沿用。原StepFile局部scanner/parser同步消费流。18份声明/实现/实际parser源码及两个原调用/异常trace完成输入核对。[准确合同与准入范围](step-reader-stream.md)、[D161报告](../reports/full-coverage/20261116-step-reader-stream-01/status.json)。

入口保活并检查真实STEPControl_Reader与非空StepSelect_WorkLibrary，空library继续原RetVoid。未知native派生reader/work library的保留流合同单列待办。关系规范化和原路径选择留在应用。新增2槽/2形式，**当前输入159255/172082=92.55%，剩12827，168784形式**，原168782形式全部保留；D159版本、D158类型/采样及D157曲面性质合同保持。

最终s147 rs01输入及源码核对通过，s146首轮在参数const规范化后比较原声明失败，已将精确原声明资格前移，首次失败保留。当前Clang/SWIG/编译/单元/行为/GC/包未运行，最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块，修补SDK仍需重建。下一 **FULL-03** 继续D160通用持久化driver回调/typed native扩展及剩余类别，应用全部源码迁移后集中验证。s146/s147及证据保留，新增可立即手动删除0，终态项目工具0，本轮未启动native作业。

原非保留流合同按真实reader/工作库类型准入，参数theName、DESTEP_Parameters与Input引用不改写。wrapper仅实现通用流映射，应用保留关系兼容。技术规格未变。


## D162 原生持久化虚派发与帧内参数访问（2026-11-16）

持久化工厂只生成原类的native派生/transport与受控原参数访问。原table、persistent和DOM存储语义由OCCT及应用回调使用，codec留在应用。共享scope注册/Handle Share/原异常协议沿用，25工厂与42 override单列，原公开槽计数保持。XML采用原LDOM_Node owning值复制并叠加帧校验，relocation原引用仅存在于native当前调用。独立relocation代理、TDF属性虚函数和legacy兼容验证继续待办。技术规格未变，当前仅源码/输入通过。


## D163 原descriptor分配块拥有的Name字符串（2026-11-16）

**2026-11-16 D163，Handle_Standard_Type.Name原名称的独立字符串输入完成。** 原Standard_Type::Register将名称深复制到descriptor同一分配块尾部，Name返回myName；Handle保活期间调用原Name一次并用既有CopyNonNullCString复制为独立string。原声明/native symbol、storage与声明/实现源完成资格。[准确合同](native-type-name.md)、[D163报告](../reports/full-coverage/20261116-descriptor-name-01/status.json)。

最终s151 dn01输入及源码核对通过，新增1个原槽/1形式，**当前输入159256/172082=92.55%，剩12826，168785形式**，原168784形式全保留，D162持久化callback及所有前序合同保持。当前Clang/SWIG/编译/测试/运行/GC/包未运行，修补SDK仍需重建，最近实际生成仍D142/s117受影响11模块、D141/s113完整25模块。

下一 **FULL-03** 继续最新明确要求的SafeReferences属性NewEmpty/Restore/Paste、driver.NewEmpty及XML写前AddNamespace，随后处理STEP可回写引用/flags pair/Print、ShapeCustom NewSurface与文档内存流；所有原业务编排留在应用。s151及证据保留，新增可立即手动删除0，本轮未启动native作业。

使用独立源合同准入descriptor-tail分配存储，原一般裸指针结果规则保持。技术规格未变。

## D164 中间层依赖型元包 Essentials（2026-11-19）

用户核对当前 25 模块 + All 的包结构后要求“加中间元包”。All 同时带入 Draw（Tcl/Tk、DRAWEXE 与全部测试 Toolkit）和 IVtk（VTK 的 57 个 native），对普通应用过重；主链 Foundation→…→XDE 由 OCCT 8.0.1 的 Toolkit 依赖决定（TKDESTEP→TKXCAF→TKVCAF/TKV3d/TKService），不调整模块边界。

新增 `OCCT.Wrapper.Essentials`，依赖除 Draw、IVtk 外的全部产品模块；All 改为 Essentials + IVtk + Draw。选择“All 依赖 Essentials”而不是两份平行清单：子集关系由图本身保证，新增模块时不会漂移；只引用 All 的现有消费者仍解析出完整包组，consumer_assets 的精确包组检查无需放宽。未采用从 All 移除 Draw/IVtk，因为 All 的含义是全部模块。

配置以 `meta_package` 标记元包，生成器不再按名称 All 写死；元包不得拥有 Toolkit、源码 package 或任何部署资产，仍需存在 All。元包工程不授予 InternalsVisibleTo，被依赖的模块工程按既有规则把 Essentials 列为友元。名称 Essentials 是本轮选定，首次打包前改名只需改配置条目并重新运行 `occtwrap projects`。

技术规格未变（规格 3.1 的模块表本就只列首期模块族）。当前仅源码、单元测试和 MSBuild 求值；Pack、feed 检查、包消费均未运行，Essentials-only 消费者的闭包核对尚未实现。[D164报告](../reports/full-coverage/20261119-essentials-metapackage-01/status.json)。

## D165 NuGet 包按产品边界分组，模块保持不变（2026-11-19）

用户在核对包数量后确认“合并成 7 个包”。25 个模块各发一个包时，主链 Foundation→…→XDE 由 OCCT 自身依赖决定、总是一起出现，全部包又用精确版本锁定，细拆不带来独立升级，只增加打包、检查、消费验证和未来多 RID 的单元数。

决定把“模块”和“包”分开：模块仍是 SWIG 生成、类型归属、程序集和 bridge 的单位；NuGet 包是分发单位，可包含多个模块。当前分组为 Modeling、Visualization、Rendering、OCAF、DataExchange、IVtk、Draw 七个产品包，加 Essentials、All 两个元包。渲染后端单独成包，因为桌面 OpenGL 与 GLES 二选一；IVtk 和 Draw 体积大且多数应用不需要。

没有选择合并 SWIG 模块或程序集：那会改动类型归属和 bridge，并可能触及单个 DLL 的导出数量上限，而且对使用者没有额外好处（命名空间本来就是统一的 OCCT）。分组以模块条目的 `nuget_package` 声明，包名必须是其中一个成员模块的名字（由该模块的工程打包）；包间依赖从模块依赖推导，不单独维护，成环即拒绝。每模块的部署清单、native 唯一拥有者和运行时初始化不变。

代价是失去按格式单独引用的粒度：只需要 STEP 的应用也会得到 IGES、glTF 等格式的程序集和 Toolkit。此前候选（preview.1 的 11 个包）不受影响；preview.2 尚未打过包，没有包名兼容问题。D164 的 Essentials/All 关系保留，Essentials 现在依赖五个产品包。技术规格 3、3.1、6.1 已同步，Word 阅读版已重新生成。当前仅源码与单元测试，Pack 和包消费未运行。[D165报告](../reports/full-coverage/20261119-package-groups-01/status.json)。

## D166 MSVC 就地更新后的工具锁迁移与依赖全量重建（2026-11-19）

`G:\proCache\OCCT.CSharp.Wrapper` 下原有的 SDK、第三方安装、ANGLE prepared-source 审计和隔离 .NET 均已不可定位，同时本机 VS 把 cl/link 从 19.44.35229 就地更新到 35230，系统 dotnet 宿主也不同，冻结工具锁无法通过。旧 MSVC 已不存在，不能回退。

决定：用 descriptor-03（系统 dotnet，global.json 仍选 SDK 10.0.402）重新采集并冻结 win-x64 工具锁，不授予任何历史 native 输入复用资格（native_input_migrations 为空），所有依赖、OCCT、AST、SWIG 和 wrapper 全部重建。采集必须在 G 盘工作副本里做：cl.exe 会把 `/?` 当通配符对当前盘根目录展开，C 盘存在 `C:\C` 时输出多一条 D9007 警告，C 盘作者目录里的首次采集因此作废并保留在 history。

七个官方源码归档按锁内 URL 重新下载，SHA-256 全部一致。Rebuild-LocalDependencies 新增 `--defer-retained`，VTK/zlib/ANGLE 不再复用已不存在的安装，改由 Rebuild-RemainingDependencies 全新构建（新增 `--group zlib`）；原安装缺失时，许可证从全新安装或经哈希核对的原始源码取得，必须与冻结清单哈希相等。

ANGLE 原审计丢失，新增 tools/Prepare-AngleSource.py，按 vcpkg 74e6536 的 angle port 在 vcpkg 之外重放准备步骤：官方 ANGLE 归档（锁内 SHA-256 与 port SHA-512）、port 文件（GitHub tree 的 git blob SHA-1）、WebKit gni-to-cmake.py 与 include/CMakeLists.txt（port SHA-512）、Chromium third_party/zlib 精确 commit（`git -c core.autocrlf=false archive`，与 vcpkg_from_git 一致）、ply 3.11 wheel（PyPI SHA-256，zip 导入，不安装进冻结解释器）以及 Khronos OpenGL/EGL registry 归档（port SHA-512）。它没有与丢失的原审计逐字节比较；替代证据是 51 个保留的许可证与 registry 头全部等于冻结清单哈希。首次因 autocrlf 产生 CRLF 的 zlib LICENSE 不匹配，失败保留。

桌面运行资格（57 部署/41 实际加载）与 GLES 资格（ANGLE ES 3.0、D3D11 WARP、100 次、4 个加载来源）通过后，两套严格输入核验通过，才逐字节晋升第三方锁；旧锁在 history。libclang 补充锁仅重新绑定新的工具链指纹，libclang.dll 与 clang++.exe 哈希未变。迁移收据：versions/production/migrations/20261119-msvc35230-toolchain.json。Mesa/物理 GPU 与 OCCT GLES wrapper 运行不在此资格内。

## D167 语义诊断审查按路径占位符匹配（2026-11-19）

`RWGltf_GltfJsonParser` 的已审查诊断（RapidJSON 在 Clang 下的 MSVC 数字 warning pragma）原先按完整命令指纹和诊断文件字节匹配。命令和诊断都含工作副本、run 产物目录和依赖安装的绝对路径，因此任何全新的生产 run 都不可能匹配；最后一次完整 Pack p41 早于这条审查，问题此前未暴露。

决定：审查行可另记 `command_template_fingerprint`、`diagnostics_template_fingerprint` 和 `template_sources`。匹配前只把位置前缀换成占位符（`<run>`、`<dep:id>`、`<clang>`、`<workspace>`），编译选项、文件名、行列号和每条警告原文仍必须完全一致，不得出现 error，compiler/源码/来源头文件仍按内容哈希核对。原精确行继续有效且优先。新增单测覆盖跨工作副本匹配，以及选项、警告、行号、来源头和源码变化时的拒绝。模板行只能在实际观察到新 run 的诊断、确认警告列表与原审查完全相同后写入，不预先猜测。

## D168 全量重建暴露的生产流水线缺口（p50–p56）（2026-11-19）

D166 之后的首轮全量生产运行（不复用任何旧 wrapper 产物）依次在不同阶段失败。每次只修根因，首次失败与日志保留，用新的短名工作副本和 run ID 重跑。各项修复如下：

- MAX_PATH：p50/g50 的 OCCT C1083 实为 261 字符的对象路径。工作副本与 run ID 改用短名（w5x/g5x、pN）；win-* 在 OCCT 配置前做对象路径长度预检，超过 260 直接失败。每个 run 另设私有 TEMP/TMP/TMPDIR（artifact/temp）。最初误判为共享 TEMP 竞争，这层隔离仍然保留。
- 延迟模板解析：p51 有 322 条 AST 冲突。Clang 的 MSVC 兼容模式下，同一 `operator new/delete` 在部分 TU 中没有函数体。合并时只在两条记录除 allocation_origin 的 body/end/has_body 外完全相同时，保留带函数体的视图，其他差异仍报冲突。
- GLES 头归属：`OpenGl_GraduatedTrihedron` 的 native 定义配方允许备用 Toolkit `TKOpenGles`。GLES profile 中该头归 TKOpenGles，配方本身不变。
- 工具锁副本：run 内的 production-toolchain.lock.json 改为逐字节复制并核对 SHA。原先经 write_json 重写成 LF，与 CRLF 的冻结锁哈希不同，导致 OCCT 复用核验失败（p53/g53）。
- 第三方宏中的字面量：VTK `vtkTypeMacro` 在 vtkSetGet.h 中展开出的静态 C 字符串返回，不来自已发现的 OCCT 头。这类方法不再建立不可变字符串契约，保持未映射；已发现头的哈希漂移仍然失败（g54）。
- 曲面性质快照：surface-properties.json 中 6 个类内分配运算符的 `static` 刷新为 true。它们按 C++ 标准隐式为 static，快照早于分配器规则（p55）。扫描全部配置没有发现其他同类过时项。
- raw allocation 头：raw allocation 契约分布在 25 个模块（4761 个）。`%import Foundation` 不输出 Foundation 的 `%{ #include %}`，其他模块 bridge 看不到 `OCCTBinding::RawStorage`（p56 native 编译 C2039）。现在凡是有 raw allocation 或 allocator 操作的模块，都在本模块 native 块中直接 include BindingRawStorage.hxx，实现仍只编进 Foundation.Native 并导出。
- AST replay 收据：replay 写出的 TU command.json 原先只记 originating_command，没有 `command`。后续读取它的 stream_calls、owned_cstrings、filtered_methods 等探针因此 KeyError（p57）；inline_cstrings 只接受 `indexed`，也会把 replay 的 TU 漏掉。现在 replay 收据写入当前工作副本的等价命令与 cwd，该命令已按规范化 flags 与原始命令核验一致；`command_semantics` 注明未执行；来源链改为按 `originating_record` 回溯到真正运行 Clang 的记录。inline_cstrings 同时接受 `replayed_ast`。

各项都有对应单测。p57/g57 起通过 `--replay-ast-run` 复用 p56/g54 的 Clang AST 证据：输入核验一致后，用当前读取器重新解析，不复用旧声明 JSON。GLES 配置没有启用 stream 调用探针，g57 不受 replay 收据问题影响，继续运行；桌面在 w58/p58 重跑。g55 被我误停，它当时已经越过 p55 的失败点；g56 在确认缺同一 include 后停止。

## D169 系统 SDK targeting pack 残缺时使用签名核验的私有 pack 根（2026-11-19）

g57 的 native 编译已通过，managed 编译在 ResolveTargetingPackAssets 失败：找不到 `C:\Program Files\dotnet\packs\Microsoft.NETCore.App.Ref\10.0.13\data\FrameworkList.xml`。核查后确认，冻结 SDK 10.0.402 绑定的所有 10.0.13 pack 都只剩部分文件：Ref 238/354，`ref/net10.0` 为空；WindowsDesktop.App.Ref 120/281；Host 5/13。此外 10.0.13 运行时已不在 `--list-runtimes` 中，`sdk/10.0.403` 是 11-13 留下的空目录。这符合当天一次 SDK 更新中途失败、旧版本被卸掉一半的情况。因此这台机器上的 SDK 10.0.402 无法编译任何 net10.0 项目，最小探针在同样的环境下也复现了这个失败。冻结工具锁是今天采集的，已经把这个残缺状态清点在内。

不采用的方案：
- 修复系统安装：需要管理员权限，且属于系统改动，由用户决定。修复后 dotnet 指纹会变，需要重新冻结工具锁，并按迁移规则处理依赖、OCCT 和 AST 的复用资格。
- 换用隔离 SDK：同样要改工具锁。
- 把 NetCoreTargetingPackRoot 指向空目录、让 SDK 自动从 NuGet 下载：SDK 要从 pack 根读取 `data/PackageOverrides.txt` 作为 prune 数据，空目录会触发 NETSDK1226。设置 AllowMissingPrunePackageData 会改变还原语义，也不采用。

决定：新增 tools/Prepare-TargetingPack.py。
- pack 名和版本取自冻结 SDK 的 BundledVersions.props。
- 从 nuget.org 官方 flat container 下载 Microsoft.NETCore.App.Ref 与 Microsoft.WindowsDesktop.App.Ref 10.0.13，用冻结 SDK 的 `dotnet nuget verify --all` 核验 Microsoft Corporation 作者签名和仓库签名，并记录 SHA-512。
- 去掉 OPC 和签名部件后解包到新的私有 packs 根。
- 系统里残留的 238 和 120 个文件必须与包内文件逐字节一致；实测全部一致。

生产驱动、示例脚本和 PowerShell 消费矩阵新增显式参数 `--targeting-pack-receipt` / `-TargetingPackReceipt`：
- 使用前逐项复核：收据状态、SDK 版本、BundledVersions 哈希、包哈希、pack 根布局（不允许收据之外的 pack 或版本）以及完整文件清单。
- 复核通过后，只在当前进程环境设置 MSBuild 属性 NetCoreTargetingPackRoot，并写入 run 记录。
- apphost、运行时等其他 pack 仍由 SDK 从 nuget.org 还原到 run 私有缓存。
- 不传这个参数时，行为与之前相同。

系统安装、冻结工具锁、SDK 宿主和 PATH 都不改动。探针 targeting-pack-probe-20261119-01：系统 pack 下编译失败；改用私有根后编译成功，并在 .NET 10.0.15 上运行。首次只含 Ref 的物化 targeting-pack-20261119-01 保留；当前使用 -02。修复系统 .NET 仍是建议事项，由用户执行；修复后需要重新冻结工具锁。

## D170 修复系统 .NET SDK 并以 dotnet_sdk_repair 迁移重新冻结工具锁（2026-11-19）

用户要求修复系统 .NET。修复所用安装包：
- 来源：builds.dotnet.microsoft.com 官方的 dotnet-sdk-10.0.402-win-x64.exe（215,626,112 字节）。
- 校验：SHA-512 与官方 release metadata 一致，Authenticode 签名有效（CN=.NET, O=Microsoft Corporation）。
- 执行：`/repair /passive /norestart /log`，用户确认 UAC 后退出码为 0。

修复后：
- 10.0.13 的 runtime、targeting、apphost pack 都已补齐。
- Microsoft.NETCore.App.Ref 和 WindowsDesktop.App.Ref 的安装文件与 D169 里签名核验过的官方 NuGet 包逐字节一致（348/348、277/277）。
- 最小探针改用系统 packs 后编译成功，没有下载任何 NuGet pack，并能运行。
- `sdk/10.0.403` 空目录仍在，它不影响 `--list-sdks`，也不在任何锁清单里，所以没有处理。

capture-03 在 G 盘工作副本 cap-20261119-03 中采集，与旧锁的差异：
- dotnet 根目录以外的全部身份（编译器、Windows SDK、Python、dotnet 宿主与版本、环境）以及 OCCT 源码清单完全相同。
- dotnet 根目录补回 640 个文件，没有删除任何文件。
- 唯一变化的已冻结文件是根目录的 `dnx.cmd`：安装包换回了它自带的版本（580→404 字节）。这是 `dotnet dnx` 工具执行用的启动脚本，wrapper 的生成、构建、打包和测试都不调用它。

决定：toolchain_migration 新增 `dotnet_sdk_repair` 迁移，核验条件如下：
- 除 dotnet 根目录外，身份和源码清单逐项相等。
- 旧锁 dotnet 清单中的每个文件都仍然存在。
- 发生变化的文件只能是 `dnx.cmd`/`dnx.ps1`，并且必须在收据中逐个列出前后哈希。
- 新增文件数与收据一致。
- 资格证据（安装包哈希与官方哈希、全部修复日志、探针编译与运行日志）没有被改动，并且探针用的是冻结 SDK 自己的 packs。

通过核验后，只授权复用 native 输入（三方构建、OCCT 安装、Clang AST 证据）；SWIG、C#、bridge 和 managed 输出都不复用，当前读取器与 traits 也必须重新运行。

产物与记录：
- 旧锁在 history/win-x64-before-dotnet-repair-20261119.lock.json，新锁 SHA 84DDB5CF…。
- 收据：versions/production/migrations/20261119-dotnet-sdk-repair.json。
- 资格证据：G:\proCache\OCCT.CSharp.Wrapper\dotnet-repair-20261119-01\dotnet-repair-qualification.json，作者目录 reports/toolchains/20261119-dotnet-repair-capture-03 中有副本。
- libclang 补充锁只重新绑定工具链指纹，libclang.dll 与 clang++ 身份不变。

p59/g58 仍按旧锁加 D169 私有 pack 根运行，被新锁取代后在生成阶段停止；p60/g59 在新锁下运行，不使用私有 pack 根。D169 的参数保留为可选的应急路径。

## D171 九包布局下的消费矩阵：按包复制 feed、接受 SDK 修剪的无资产元包（2026-11-19）

p60 是 D165 九包布局第一次真正打出的包，PowerShell 消费矩阵在这个布局下首次执行，依次暴露三处问题：

- c60-01 之前：`Test-ProductionConsumers.ps1` 仍按 25 个模块逐个寻找 `OCCT.Wrapper.<模块>.nupkg`。现在按模块的 `nuget_package`（缺省为模块名）推导出包集合，按包复制，并拒绝 feed 中配置以外的 nupkg。Python 版 unix_consumers 早已按 package-inspection 行复制，不受影响。
- c60-01：资产溯源报 “Published deps wrapper package group differs”。.NET SDK 10 默认 `TrimDepsJsonLibrariesWithoutAssets=true`（Microsoft.NET.Sdk.targets），会把不是直接引用、又没有 runtime/native 资产的传递库（这里是 Essentials 元包）连同指向它的依赖边一起从 deps.json 删除；直接引用的 All 保留。决定：consumer_assets 只允许这一精确集合缺席。直接引用按已校验的锁文件 `type: Direct` 判断，有资产的包与直接引用必须全部保留；其余依赖边去掉被修剪的包后仍须精确相等，不接受重新指向。报告新增 `deps_trimmed_without_assets`。未修剪的 deps（关闭修剪）不是默认消费输出，同样拒绝。新增单测覆盖修剪通过、未修剪拒绝、丢弃有资产包或直接元包拒绝、依赖边重新指向拒绝。示例只引用具体产品包，所以没有遇到这个问题。
- c60-02：51 个运行用例中 50 个通过，`document-child-cursor-copy-and-parent-dispose` 期望耗尽游标 `Next()` 抛 InvalidOperationException。生成的守卫是 `GuardNoMoreObject`，属于 Standard_DomainError 族，既有异常通道把它映射为 ArgumentException，与 MeshIterator、Container 等已通过的用例一致。这条期望是 D142 写成后从未在 managed 侧运行过的测试错误，产品映射不变，只改正测试期望并加注释。

第一次启动时 `env -i` 清空环境后 `bash` 解析到了 System32 的 WSL bash，没有产生任何矩阵输出，日志保留为 c60-01.launch-attempt1-wsl-bash.log；之后改为由 `env -i` 直接启动 pwsh。c60-01、c60-02 的失败目录全部保留，c60-03 在修正后通过：两种部署各 51/51 运行用例，七个负例（含实际 x86 DLL 的错误架构）全部按预期失败，状态为 passed_local_matrix_only。

## D172 GLES 生产配置补齐桌面已有的 27 个特性类别（2026-11-19）

g59（GLES，旧配置）打包与 feed 检查通过，但同一份 Production.Consumer 对它的 restore/publish 在编译时失败（c59-01）：GLES 包里没有 TDF_ChildIterator、RWMesh_*Iterator、XCAFPrs_DocumentNode 的 ChildIter 字段访问等类型和成员。核对两份生产配置：D093–D098 时期新类别会同时写入桌面和 GLES 配置，之后新增的 27 个类别只写进了 production.json。这 27 个类别是：字符串返回/输入、文档/拓扑/网格游标、标量与值引用 setter、BRepFeat 状态快照、调用期借用参数、曲面性质、精确类型、原生版本、STEP/ShapeSet/原生内存流及其探针、持久化与作用域回调、默认标量指针省略、语义诊断审查和 occt_source_overrides。结果是同一版本、同一命名空间下 GLES 包的 API 面明显小于桌面包（g59 发射 155958 个成员，p60 为 156835 个），换后端的消费者无法编译。这是配置遗漏，不是有意的后端差异。

决定：GLES 配置按桌面配置的键顺序补齐这 27 项，取值与桌面相同。两者只允许在 `modules`、`occt_build` 上不同，GLES 独有 `backend_profile`。新增 test_production_config_parity.py 固定这条规则，以后新类别漏写任何一份配置都会被单测拒绝。occt_source_overrides 的两个补丁都在 TKXSBase（DataExchange），与渲染后端无关；带上它会改变 OCCT 构建，所以 GLES 不能复用 g54 的 OCCT 安装，也不能重放 g54 的 AST。g60 在新工作副本里全新构建 OCCT、全新做 Clang 索引后再生成、编译和打包。

g59 及其 feed、c59-01 的编译失败都保留，作为旧配置的证据；g59 不作为当前 GLES 候选。

## D173 GLES 语义诊断审核使用独立清单（2026-11-19）

g60（GLES，补齐 D172 配置后全新构建）的 OCCT 配置、编译、安装都成功，Clang 索引在 literal-cstrings 探针失败：RWGltf_GltfJsonParser 的原始源码 AST 带 9 条诊断，没有找到唯一的审核记录（`G:\proCache\OCCT.CSharp.Wrapper\g60\workspace\artifacts\production\win-x64\g60\bindings\literal-cstrings\checks.json`）。这 9 条是 rapidjson 在 Clang 下把 MSVC 数字警告号写进 GCC diagnostic pragma 产生的 unknown-warning-group，与 D167 审核过的桌面诊断逐条相同；按 D167 的位置占位规则规范化后，诊断模板指纹也相同（43128D67…）。不同的只有 Clang 命令：GLES 用 `-DHAVE_GLES2_EXT`，没有 `-DHAVE_D3D`、`-DHAVE_OPENGL_EXT`，并多了 ANGLE 的两个 include 路径，命令模板指纹是 93D23C81…，桌面是 3AD06A20…。审核记录绑定命令，所以被正确拒绝。

决定：GLES 配置的 `semantic_diagnostic_reviews` 指向新文件 generator/config/semantic-diagnostics-gles.json。其中一行 GLES 模板审核绑定 GLES 命令模板，警告文本、诊断模板、Clang/源文件哈希和 7 个 rapidjson 来源头哈希都与桌面模板行相同。桌面清单 semantic-diagnostics.json 一个字节都不改，因为 AST 重放收据记录了清单的 SHA-256，改了会让 w56 的桌面重放失效。用 g60 的实际输出核对过：新清单接受这 9 条诊断，桌面清单仍拒绝 GLES 命令。不加任何警告抑制。test_production_config_parity.py 允许 `semantic_diagnostic_reviews` 随后端不同，同时要求 GLES 审核行逐项镜像桌面模板行，只能改命令绑定和来源说明。

g60 的失败日志和输出原样保留。修复后的源码在新工作副本 g61 中运行，复用 g60 已成功安装并已盘点的 OCCT（`--reuse-occt-run`），并重放 g60 已完成的 AST（`--replay-ast-run`）。

## D174 Cadoryx 报告的 p60 缺口 W1/W2/W4/W5/W6（2026-11-19）

Cadoryx 迁移到 p60 后报告了 5 处缺口，经 p60 excluded-apis.json 和 OCCT 源码逐条核实。用户要求先修 W6，再修其余。

**W6，结果对象复制丢状态。** IntRes2d_Intersection.lxx 的复制构造函数写的是 `done = reverse = false`，只复制交点和线段序列；头文件里的复制赋值是 `= default`，会保留 done。15 个派生算法都没有声明自己的复制操作，所以它们的隐式复制构造会清掉 IsDone()，隐式复制赋值则不会。wrapper 把 `Geom2dAPI_InterCurveCurve::Intersector()` 这类借用引用返回做成独立副本时，走的是复制构造（helper 按值返回、SwigValueWrapper、out typemap 各复制一次），副本因此永远未完成。

决定：新增类别 `assignment_copy_returns`，审核清单 generator/config/assignment-copy-returns.json 固定基类、两份源文件的哈希、基类存储字段和完整的 15 个派生类型。对这些类型的复制返回，helper 改为返回 `OCCTBinding::AssignedCopy<T>`，即 `new T()` 后 `*copy = original`。out typemap 的发布方式与该记录原来的值 out typemap 一致：未跟踪的值只注册为 view root，retained-owner 值再按模块 owner policy 跟踪。C# 签名不变。托管端的复制构造函数仍保持 OCCT 原生语义，即复制后 IsDone() 为假。

MSVC 在没有 /Zc:__cplusplus 时报告 `__cplusplus` 为 199711L，SwigValueWrapper 会走复制赋值分支，所以载体的“复制”实际转移唯一所有权。小探针在 199711 与 201703 两种模式下都编译通过（/W4 无警告），运行结果 done=1、数据保留且是独立对象。

**W1，窗口句柄。** `WNT_Window(Aspect_Handle, Quantity_NameOfColor)` 的句柄参数在 Windows 上是 `void*`。WNT_Window.cxx 对这个构造设置 myIsForeign(true)，析构时不销毁外来窗口。

决定：只对审核清单 generator/config/reviewed-inputs.json 中这一个签名开放 `theHandle`，C# 类型为 `nint`。原生 in typemap 先调用 `IsWindow`，句柄为空或已失效时抛 Standard_DomainError，托管端得到 ArgumentException。wrapper 不解引用该值，也不开放任意 IntPtr 构造器。同名的其它裸指针（如 SetCursor）仍被排除。

**W2，SetWindow 的上下文指针。** `V3d_View::SetWindow(window, Aspect_RenderingContext = nullptr)`。

决定：沿用 D146 省略原 C++ 默认参数的规则，经审核后允许省略这个末尾的默认不透明指针。只生成 `SetWindow(window)`，由 OCCT 自建图形上下文；显式指针形式仍未映射，记为待办。

**W5，ShapeProcess::OperationsFlags。** 它是 `std::bitset<Operation::Last + 1>`，当前为 18 位。

决定：以 `const ShapeProcess::OperationsFlags &` 传入的参数在 C# 映射为 `ulong`，第 i 位对应 `ShapeProcess.Operation` 值 i，超出位宽的位抛 ArgumentException。ShapeProcess 类内的无限定别名 `const OperationsFlags &` 改写为同一个限定类型。Get*Flags 返回 `std::pair<bitset,bool>`，仍排除。

**W4，填充外观的复制构造。** Graphic3d_AspectFillArea3d 和 Graphic3d_Aspects 都没有声明复制操作，Clang 声明列表里没有复制构造，所以 D155 的复制工厂接不上。

决定：在 D155 的配方文件里加入 implicit_copy_constructor 配方，核对以下各项：
- 继承链；
- 链上各类都没有自行声明复制操作；
- 实测复制和析构特征；
- 两层存储字段完全一致，且没有裸指针或引用成员；
- Standard_Transient 的复制构造为 public（它会把新对象的引用计数置 0）；
- 5 份源文件的哈希。

Handle 端生成静态 `Create(Handle other)`，先 pin 源 Handle、拒绝空值，再按原生隐式复制构造 new 出新对象。值成员被复制，Handle 成员被共享，与原生 C++ 复制一致。覆盖率口径本来就把隐式复制构造排除在成员分母外，这里沿用同一口径。

**单测与运行用例。** 新增 test_assignment_copies.py 5 项、test_reviewed_inputs.py 6 项，生成器单测共 587 项，2 项平台跳过。消费者新增 IntersectionCases（W6）和 ReviewedInputCases（W1 隐藏窗口、W2 OpenGl 视图绑定、W5 掩码、W4 复制）。生成、编译、打包和运行在 w61/p61 集中验证；GLES 包随后重建。

**p61 首次失败与修正。** p61（w61）在生成阶段失败（generation.log 最后一行："Window handle reviewed parameter changed"）。原因是 emit 先调用 normalize_index_types：它去掉按值指针的顶层 const（`void *const` 变为 `void *`），并把 `OperationsFlags` 别名展开为 `std::bitset<18>`。新审核按原始写法比较，所以失败。修正如下：
- 窗口句柄和默认指针按规范化后的类型比较，typemap 绑定 `void *theHandle`；
- 操作掩码只在两个条件都满足时映射：规范化类型是 `const std::bitset<18> &`，且声明签名里该位置写的是已审核的 `OperationsFlags` 别名。其它 18 位 bitset 仍排除。

另补单测，并用 p61 的真实规范化索引离线核对了绑定策略结果。p61 的失败证据保留，修正后的源码在 w62/p62 重跑。

**p62 native 编译失败与修正。** p62（w62）通过了生成，在 native 编译阶段失败。native-build.log 中 DataExchange、Visualization、Modeling 三个 wrap 翻译单元都只报同一错误：`BindingReviewedInputs.hxx(25): error C3861: 'IsWindow': identifier not found`。原因是 OCCT 的 `Standard_Macro.hxx` 在 Windows 上先定义 `NOUSER`（以及 NOMSG、NOGDI 等）。`windows.h` 有包含保护，此后再包含也拿不到 user32 的声明。三个单元其余部分（AssignedCopy、BitsetFromMask）没有其它错误。修正如下：
- `BindingReviewedInputs.hxx` 不再包含 `windows.h`，只声明 `IsExistingWin32Window`；
- 实现放在新的 `native/common/BindingWin32Window.cxx` 中。该文件不含 OCCT 头，单独包含 `windows.h`；
- projects.py 只给拥有审核窗口句柄输入的桥（Visualization）加这个源文件，并显式链接 `user32`。

验证情况：
- 本机探针先包含 Standard_Macro.hxx，再包含该头（/W4 /WX）。空句柄和不存在的句柄均抛 Standard_DomainError，掩码转换正确；
- 单测增至 588 项，2 项平台跳过；
- p62 的证据保留，在 w63/p63 重跑。

**p63 本机结果。** p63（w63）通过生成、native 编译、managed 编译，打包得到 9 个 nupkg（feed：`G:\proCache\OCCT.CSharp.Wrapper\w63\workspace\artifacts\production\win-x64\p63\feed`）。覆盖统计：
- 候选公开成员 170388；
- 生成成员 156854，比 p60 多 19；
- 排除成员 13534；
- native 与 managed 编译成员各 156854。

消费矩阵 cp63-01 的状态是 passed_local_matrix_only：
- framework-dependent 与 self-contained 两种部署方式都是 56/56；
- 新增 5 个运行用例（W6 交叉结果复制、W1 外部窗口句柄、W2 SetWindow、W5 操作掩码、W4 填充外观复制）在两种部署方式下都通过；
- 7 项负面场景都通过；
- 运行前后用户 PATH 与系统 PATH 的哈希不变。

干净系统和 CI 未运行。

**g62 GLES 结果。** g62 用同一源码重建，复用 g60 的 OCCT 安装与 AST 重放，打包得到 9 个 nupkg（feed：`G:\proCache\OCCT.CSharp.Wrapper\g62\workspace\artifacts\production\win-x64\g62\feed`）。覆盖统计：
- 候选公开成员 169975；
- 生成成员 156508，比 g61 多 19；
- 排除成员 13467；
- native 与 managed 编译成员各 156508。

消费矩阵 c62-01 的状态是 passed_local_matrix_only：
- 两种部署方式都是 56/56；
- 5 个新用例在两种部署方式下都通过；
- 7 项负面场景都通过；
- 用户 PATH 与系统 PATH 的哈希不变。

干净系统和 CI 未运行。D174 的本机验证到此完成。

## D175 按用户要求删除已替代的工作副本，先保留报告与日志（2026-11-20）

用户要求“去给我清理删除没用的”。D109 规定废弃目录只登记、由用户删除；这次是用户在对话中明确要求 AI 执行，并在确认中选择“留报告再删”和一并删除 w60、g61。这是一次性的授权，D109 对以后的目录仍然有效。

- 删除 22 个目录，共 1370085 个文件、约 330.4 GiB：台账中 20 个待归档目录，加上 w60（旧桌面 p60）和 g61（旧 GLES）。
- 删除前把每个目录的顶层文件、`workspace\reports` 和 artifacts 下的日志复制到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120`，逐文件 SHA-256 一致后才删除，共 39051 个文件、约 23873 MiB。
- 删除前核对过：没有进程引用这些目录；w63/g62 的输入不引用它们；w54、w56、g60 等复用来源保留。
- 状态文档中指向这些目录的旧证据路径，现在对应的报告在归档目录下同名子目录中。p60 feed 已不存在，Cadoryx 需要改用 p63 feed。
- 第二批：用户随后要求“留报告再删这 6 个”，删除 w52、g54、deps-20261119-01、targeting-pack-20261119-02、dotnet-repair-20261119-01、targeting-pack-probe-20261119-01，共 178107 个文件、约 38632 MiB，方式相同。`semantic-diagnostics.json` 中 observed_in 指向的 w52 审核来源已完整复制到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120\w52-audit-source\workspace\artifacts\production\win-x64\p52\bindings\literal-cstrings\RWGltf_GltfJsonParser`；配置文件本身未改。
- 仍保留：w54、w56、g60（p63/g62 的 OCCT 安装与 AST 重放来源，生成器复用时会回溯校验）、deps-20261119-02、third-party、tools、wrong-arch-probe-20261119-01、cap-20261119-03、w63、g62 和证据归档。

## D176 linux-x64 首期构建：WSL2 Ubuntu 24.04、Clang/LLD 与独立 sysroot（2026-11-20）

用户要求“开始做 Linux”，并选择以 Ubuntu 24.04 作为构建基线（glibc 2.39），不用本机已有的 Ubuntu 26.04（glibc 2.43）。

**构建主机。** 用 `wsl --install` 从微软官方源装了一个独立发行版 `OCCT-Ubuntu-24.04`，磁盘映像放在 `G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04`，不改用户原有的 Ubuntu。该发行版关闭了 Windows PATH 拼接（`/etc/wsl.conf` 的 `appendWindowsPath=false`），所有构建命令再以 `env -i` 只给 `/usr/bin:/bin`。工作副本、依赖和中间产物放在发行版内 `/opt/occtwrap`（物理上仍在 G 盘的映像里）；作者目录经 `/mnt/c` 只读复制。WSL2 只证明普通 Linux x64 用户态，不证明图形宿主或干净系统。

**工具锁 `versions/production/linux-x64.lock.json`。** 版本与 win-x64 一致：
- Python 3.12.14：python.org 源码编译，源码包哈希与 python.org 记录一致；
- LLVM/Clang 22.1.3：官方 Linux 发行包，与 Windows 是同一提交；
- SWIG 4.5.1：用冻结的源码包编译（WITH_PCRE=OFF，与 Windows 相同）；
- CMake 4.4.2：Kitware 官方 SHA-256 校验通过；Ninja 1.13.2；
- .NET SDK 10.0.402：官方 SHA-512 校验通过。

C/C++ 编译器用 Clang，链接用 LLD，归档用 llvm-ar。头文件和库来自 `/opt/occtwrap/sysroot/ubuntu-24.04-x86_64`：从该发行版复制的 `/usr/include`、`/usr/lib/x86_64-linux-gnu`、GCC 13.3 的 libstdc++ 与 crt 文件，内部链接都改成不出根的相对链接，所以能整体登记进锁（`platform_sdk`）。不用 `/usr/bin` 的 GCC，因为 `/usr` 下有指向 `/etc/alternatives` 的链接，工具锁的根目录规则不允许。

采集时发现：OCCT 源码清单与 win-x64 的文件和哈希完全相同，但指纹不同，原因是 Linux 路径排序区分大小写、Windows 不区分。SWIG 库只有构建生成的 `swigwarn.swg` 因换行符不同。跨 RID 比较源码时要按集合比较，这点留给合包工作。

**第三方依赖。** 新增 `tools/Rebuild-LinuxDependencies.py`，用与 Windows 相同的冻结源码包构建 rapidjson、FreeType、Tcl、Tk、VTK（VTK 模块选择与 Windows 相同）。第一次 deps-01 构建成功，但 Tcl/Tk 上游 makefile 不设 SONAME，打包文件为 0 个；脚本改为显式设 SONAME，并且没有 SONAME 时直接失败。deps-02 成功，候选锁升格为 `third-party-linux-x64.lock.json`，运行时验证未运行。zlib、X11、OpenGL/GLX、fontconfig 是系统前置库，不打包；Tcl 链接系统 libz。依赖的 glibc 符号版本最高 2.38。

**生产配置 `production-linux-x64.json`。** 与 `production.json` 共用全部包装类别，只有平台相关项不同：去掉 Windows 专有的 D3DHost 模块和 TKD3DHostTest；USE_D3D 关、USE_XLIB 开；第三方锁、libclang 锁、源码补丁清单（内容相同，只是 rid 不同）和诊断审核清单换成 linux-x64 版。`test_linux_profile.py` 锁定这些差异。

**生成器移植。**
- 原始分配、分配器、定长数组参数、异常字符串：两个 RID 的指针与 size_t 都是 64 位，放开为 `REVIEWED_64BIT_RIDS`。
- 容器别名与标准异常基类：Linux 没有 `-isystem` 列表，改为向冻结的编译器查询实际搜索顺序（`system_includes.py`）；libstdc++ 的 std::exception 在 `bits/exception.h`。
- 重载默认值：按 RID 分行，Linux 行绑定 Itanium 符号 `_ZNK11DDF_Browser11InformationEi`。
- 流调用目标：libclang 路径按平台查找。
- 打包：Linux 的 DRAWEXE 可执行文件；Linux 工具包只打包未带版本号的文件名（Draw 插件按此加载）和 SONAME 文件。
- 二进制检查：支持 ELF 可执行文件，系统前置库按精确名称登记。
- `BindingExceptionStorage.cxx` 在 Unix 上用静态初始化的 pthread 互斥锁。
- bridge 在 Linux 上以 `--no-undefined` 链接；生产脚本在 Unix 上保留 `clang++` 链接名，不解析成 `clang-22`，否则 C++ 运行库不会被链接。

**lp01 失败（OCCT 编译）。** OCCT 配置通过（Linux 依赖锁通过严格特性校验），编到 5871/5990 时 TKDEGLTF 的两个编译单元失败：RapidJSON 1.1.0 的 `GenericStringRef::operator=` 给 const 成员赋值，Clang 19 起直接报错。Windows 上 OCCT 由 MSVC 编译，从未检查这段代码。在失败的构建树上用 `ninja -k 0` 做了诊断续编，全 OCCT 只有这两个失败。修法：`native/third-party-patches/rapidjson-1.1.0-stringref-assign.json` 把该运算符改为 `= delete`（上游后来也改成只声明），按源文件与结果哈希精确应用；deps-03 重建后重新升格锁，lp02 重跑。lp01 的记录保留在 `/opt/occtwrap/work/lp01`。

**lp02 失败（OCCT 安装清单）。** OCCT 编译和安装都成功（约 6 分钟），但给安装目录做文件清单时失败：Linux 的 CMake 安装会生成 SONAME 链接（`libTKernel.so → .so.8.0 → .so.8.0.1`）和 `bin/DRAWEXE` 链接，而清单函数禁止链接。改为 `install_inventory`：Unix 上记录每个链接及其根内目标，复用时按链接复制；Windows 仍用原函数，已有 Windows 记录的指纹不变。

**lp03 失败（索引）。** OCCT 编译、安装、清单通过，Clang 命令行解析的 466 个编译单元中 462 个退出码为 0，但 465 个批次报失败，原因有两个：
- libclang 22 在 Linux 上找不到 Clang 内置头目录，第一个 `<stddef.h>` 就报错，命令行 clang 则没问题。现在 Unix 上 libclang 解析时显式传入库旁唯一的 `lib/clang/<N>` 目录（在已登记的 clang 根内），记录的生产参数不变。
- `OSD_WNT.hxx`、`WNT_Dword.hxx` 无条件包含 `<windows.h>`。新增 `header_platform_requirements`，这两个头只在 Windows 上启用，其他 RID 登记为不活动头，与按特性停用的 GLES 头同样处理。三份生产配置同步加了这一项。

lp04 复用 lp03 的 OCCT 安装并重放其 AST，在重放检查处失败：重放只允许新增头文件，而 Linux 头集合少了上述两个。重放只是加速，不为它放宽检查；lp05 只复用 OCCT 安装，Clang 索引全部重做。

**lp05 失败（具体模板存储审核），Linux 工作在此暂停。** lp05 复用 lp03 的 OCCT 安装，Clang 索引全部重做：464 个编译单元全部通过，收录 5937 个类，libclang 规范类型读取不再失败。剩余 2 条失败是同一原因：`NCollection_Vec2/3/4<bool, double, float, int, short, unsigned char, unsigned int, unsigned long long>` 等 20 个具体模板实例没有“已审核的存储方案”。这些方案在 `generator/config/inline-template-storage.json` 和 `dynamic-numeric-storage.json` 中按 RID 分行，目前只有 win-x64 行（Windows 上实测的布局）；linux-x64 需要用 Linux 实测布局补审核行，不能照抄 Windows 行。用户随后要求“跑完当前的要停下来先、晚点再做、要做好资料”，因此停在这里；恢复说明见 `reports/linux-x64-20261120/README.md`。

**2026-11-21 恢复：按 RID 分行的源码约定。** 用户说“继续”后接着做。lp05 卡住的根因比两个模板文件更广：共有 17 个配置文件按 RID 分行且只有 win-x64 行。新增 `tools/Translate-RidContracts.py`，分三类处理：
- 照抄 4 个：inline-template-storage、dynamic-numeric-storage、inline-template-views、unsigned-vector-abs。这些行只有 OCCT 源码约定和头文件哈希，实际布局每次运行都由当时的编译器用 static_assert 和 AST 重新验证。
- 换算修饰名 9 个：argument-vectors、buffer-views、collection-iterators、document-cursors、mesh-iterators、owned-iterators、owned-storage、retained-cstrings、style-values。每个 MSVC 修饰名先在 win-x64 p63 的真实索引里找到“类 + 签名”，再取 linux-x64 lp05 索引里同一声明的 Itanium 修饰名。24 处签名因 size_t 写法不同（LLP64 `unsigned long long` 对 LP64 `unsigned long`）按 LP64 换算，同一行的签名一起更新。对不上的不写文件；这次全部对上，报告在 `reports/linux-x64-20261120/rid-contracts-02.json`（-01 是第一次试跑，有 1 个未解析）。
- 平台语义 3 个，Linux 先留空：native-linkage 和 native-definitions 记录的是 Windows DLL 缺导出标注的问题；Linux 上 OCCT 没有 -fvisibility、Standard_EXPORT 为空，默认全部导出，若有缺口由 linux-x64 链接检查报出。vector-native-diagnostics 是 MSVC 警告编号。
lp06 复用 lp03 的 OCCT 安装和 lp05 的 AST，越过了具体模板阶段，在复制特性探针失败：`OpenGl_TextureSetPairIterator.hxx` 用到时 `OpenGl_Texture` 还不完整（非 MSVC 模式的 Clang 立即实例化句柄转换）；批次拆分后又暴露 `OpenGl_ShaderProgram.hxx` 在类声明前使用自身类型，原来依赖 `OpenGl_ShaderObject.hxx` 的友元声明（MSVC 模式下可见，标准 C++ 不可见）。三份生产配置的 `header_prerequisites` 各加两项：`OpenGl_ShaderProgram.hxx` 前置 `OpenGl_AspectsProgram.hxx`，`OpenGl_TextureSetPairIterator.hxx` 前置 `OpenGl_Texture.hxx`。Windows 上是等价的包含顺序修正，下次 Windows 重放时这些单元会重新调用 Clang。

**lp07 失败（AST 冲突，生成器缺陷）。** lp07 重放 lp05 的 AST；包含顺序变了的 OpenGl 单元按规则重新调用 Clang。合并时 148 个类声明冲突：重放单元的分配来源（`allocation_origin`）记录 lp05 安装目录的头文件路径，新解析单元记录 lp07 的路径。这是 AST 重放的缺陷：重放与新解析混合时，原始头路径没有映射到当前安装。Windows 上包含顺序从未变过，所以没触发。这里不为提速放宽比对，lp08 全量重建索引；随后已修：`AstReplay.relocate_origins` 在重放单元读出后把分配来源路径映射到当前安装（重放前已校验两边安装头文件逐字节相同，映射后再核头文件哈希），`test_ast_replay_relocation.py` 覆盖。

**lp08 失败（字段表达式探针）。** 全量索引、类型/复制特性、枚举存储都通过；字段探针 1 个批次失败：`MathUtils_Config.hxx` 只包含 `<limits>` 却使用全局 `size_t`（MSVC 的标准头会顺带提供，libstdc++ 不会）。三份配置的 `header_prerequisites` 加 `MathUtils_Config.hxx` → `Standard_TypeDef.hxx`。lp09 重放 lp08 的 AST，同时检验重放修复：冲突从 148 个降到 18 个，剩下的全部是 `immutable_cstring_origin`（不可变 C 字符串返回的来源）同样记录了原安装路径。修复推广到读取器产生的两个来源字段（`ORIGIN_FIELDS`），测试同步扩充；lp10 继续。

**lp10 失败（字段探针，同一问题）。** 重放合并通过（AST 冲突 0），各特性探针通过，字段探针仍卡在 `MathUtils_Config.hxx`：同批最前面的 `MathSys_NewtonTypes.hxx` 已间接包含它，头级前置来得太晚。共有 7 个包的 32 个头直接包含 `MathUtils_Config.hxx`，改为 `package_prerequisites` 给 ExtremaPC、MathInteg、MathLin、MathOpt、MathRoot、MathSys、MathUtils 加 `Standard_TypeDef.hxx`，去掉那条头级前置。

**lp11 失败（标准异常基类探针）。** 字段探针、原生链接检查（ELF 导出观察：70 个库，3862 个未导出、111 个实现缺失、34 个构造限制，由现有规则处理）、内联模板存储探针都通过；随后报 `'sha256'` 缺键：Linux 标准异常基类探针从 sysroot 清单建哈希表时没有跳过链接行（链接行只有 `link_target`）。已修。为避免“一轮只暴露一个问题”，把索引之后的 9 项探针从 `build_index` 原样抽成 `clang_index.post_index_probes`，诊断脚本 `reports/linux-x64-20261120/scripts/diag_post_index.py` 调用同一函数，用 lp11 已有的索引在 WSL 里直接重跑：第一次因诊断目录缺 `translation-units` 误报，链上原运行的目录后 9 项全部通过（诊断，不算生产证据）。lp12 继续。

**lp12：索引阶段首次全部通过；生成计划阶段的 Windows 写死值。** lp12 的 Clang 索引与全部索引后探针通过（index.json 0 个失败），随后在生成计划阶段失败：`descriptor-strings.json` 写着 MSVC 修饰名和 LLP64 的 `size_t`。为了不再一轮只暴露一个问题，加了诊断脚本 `wsl_diag_emit.sh`：用作者目录最新代码，对 lp12 已有的索引单独跑生成器的 `emit`（输出在 lp12 工作副本的 `artifacts/diagnostics/`，不算生产证据）。逐个修到 emit 通过：
- 14 个单平台配置文件（allocator-operations、allocator-storage、call-borrowed-transients、descriptor-strings、exception-cstrings、feature-form-state、fixed-array-arguments、persistence-callbacks、scoped-callbacks、shape-set-streams、step-streams、surface-properties、topology-cursors、value-references）和 reviewed-inputs.json 内含 Windows 修饰名或 LLP64 写法。新增 `model.platform_config`：win-x64 读原文件，其他 RID 读 `<文件名>.linux-x64.json` 变体，变体缺失直接报错。变体由 `tools/Translate-RidContracts.py --variants` 生成：凡是与 Windows 声明字段相等的字段（修饰名、签名、参数、结果、linkage_symbol 等）换成 Linux 同一声明的值；记录字段的 LLP64 写法按 Linux 记录实测字段核对；没有修饰名的声明按签名查找。报告 `reports/linux-x64-20261120/rid-variants-0N.json`。
- 翻译工具同时修正了之前按 RID 分行的 17 个文件里遗漏的参数类型（`operator new(size_t)` 的参数），Windows 行逐文件核对未变。
- reviewed-inputs：窗口句柄行只属于 Windows，变体里按 RID 过滤掉；`V3d_View::SetWindow` 换成 Itanium 修饰名。
- retained-cstrings 记录了 OCCT 源码补丁清单指纹；Linux 清单内容相同但 rid 与路径不同，指纹由 `source_overrides.identity` 分别算出后替换。
- `NCollection_WinHeapAllocator::myHeapH` 在源码里只在 `_WIN32` 下声明，Linux 记录没有它；作为显式审核项从 Linux 约定中去掉（要求 Windows 索引有、Linux 索引无）。
- 变体文件顶层的 `rid` 声明改为 linux-x64（`allocator_operations` 会检查它）。
- `raw_allocations.ROLES` 按 MSVC 写法匹配 `operator new(unsigned long long)`，Linux 上每个类的分配运算符都没认出来；改为按 RID 取 size_t 写法（`SIZE_T`）。
- `manual_lifetimes.RULES`、`transient_bridges.RULES` 写死 `Standard_Transient` 的 MSVC 修饰名；补了 Linux 索引实测的 Itanium 修饰名（`rid_rules`）。
修完后诊断 emit 的规模：候选公开成员 169897（Windows 170388），计划生成 156747（Windows 156854），排除 13150（Windows 13534）。剩余差异来自平台本身，例如 libstdc++ 的 `_Ios_Openmode`、Linux 可见定义更多。lp13 继续。

**lp13：Linux 首次完成 SWIG 生成，bridge 编译失败。** lp13 越过索引、生成计划，25 个模块的 SWIG 生成全部完成（运行状态 generated），在 bridge 原生编译时 Foundation 模块失败，原因三个：
- 手写 `native/common/BindingRawStorage.cxx` 访问 `NCollection_WinHeapAllocator::myHeapH`；该字段在 OCCT 头里只在 `_WIN32 || __WIN32__` 下声明。按同样条件包起来，非 Windows 上该分配器没有私有堆，不需要“堆创建失败”检查。
- `NCollection_PackedMap.hxx` 与 `NCollection_PackedMapAlgo.hxx` 互相包含；先包含后者时，前者末尾旧接口的实现引用了尚未声明的命名空间（MSVC 兼容模式推迟检查，标准 Clang 不会）。三份配置的 `header_prerequisites` 加 `NCollection_PackedMapAlgo.hxx` → `NCollection_PackedMap.hxx`（bridge 包含顺序同样遵循前置配置）。
- `generator/interfaces/common/Scalars.i` 给 SWIG 写死 `typedef unsigned long long size_t;`。作为模板参数时（`NCollection_Array1<size_t>`），SWIG 生成的转换写成 `NCollection_Array1<unsigned long long>`，在 LP64 上是另一个类型。现在非 Windows RID 的 SWIG 命令加 `-DOCCT_LP64`，`Scalars.i` 据此使用 `unsigned long`/`long`；托管类型仍由 NativeLong.i 保持 64 位。Windows 不加宏，输出不变。
其余 24 个模块因 ninja 在首个失败处停止而未编译；在 lp13 的 bridge 构建树上用 `ninja -k 0` 做诊断续编，一次列出全部模块的编译错误（`wsl_diag_native_k0.sh`）。
第一次诊断用 6 路并行，6 个 clang 进程合计约 15.7 GB 常驻内存，超过 WSL 的 15 GB，系统换页卡死，只能 `wsl --terminate` 停掉发行版（日志保留为 `lp13-native-k0-j6-oom.log`）；单个 bridge 编译单元最多约 4.1 GB。之后诊断用 3 路，正式运行的 `--jobs` 也降到 3，不修改用户的 WSL 全局内存设置。
3 路诊断续编完成：56 个目标中，除 Foundation 那两个已修的编译单元外，其余 24 个模块的全部编译单元都编过；其他 bridge 的链接依赖 Foundation 库，未能执行。lp14 带上全部修复，`--jobs 3`，复用 lp03 OCCT、重放 lp08 AST。

**lp14 失败（Visualization 链接）。** Foundation bridge 这次编译并链接通过；Visualization 链接时 `--no-undefined` 报 `typeinfo for Cocoa_Window` 未定义。Cocoa 源码是只在 macOS 编译的 `.mm` 文件，Linux 能看到头但库里没有实现；MSVC 的 RTTI 不需要链接期解析，Windows 上因此没出错（Windows 上这个类的成员也都已因无导出定义被排除）。`header_platform_requirements` 加 `Cocoa_Window.hxx`、`Cocoa_LocalPool.hxx` → `["win", "osx"]`：只在 Linux 停用，Windows 的历史 API 不变。停用头文件后 AST 重放不能用（只允许新增头），下一轮全量建索引。在 lp14 构建树上用 3 路 `ninja -k 0` 续编，一次找出其余模块的链接问题。
续编结果：只有 Visualization 这一处链接失败；Foundation、Geometry、Topology、Modeling、Mesh、Express 6 个 bridge 在 Linux 上链接成功，其余模块依赖 Visualization，未能链接。lp15 复用 lp03 OCCT，全量建索引。

**lp15：bridge 原生编译、托管编译、托管契约首次在 Linux 全部通过，打包准备失败。** 25 个 bridge（56 个编译目标）全部编译并以 `--no-undefined` 链接通过，托管编译 0 错误，托管契约检查通过。打包准备的依赖闭包检查报 `libTKService.so -> libexpat.so.1` 无归属：expat 是 fontconfig 的依赖、各桌面发行版必装，加入 `binary.LINUX_DESKTOP` 系统前置库清单。为避免一轮只暴露一个，`diag_needed.py` 一次列出全部待打包原生文件（291 个）的依赖，只有 expat 这一项不在清单里；`wsl_diag_package.sh` 用作者代码对 lp15 单独重跑打包准备，通过（9 个包的清单、nuspec、targets 全部生成；诊断，不算生产证据）。lp16 复用 lp03 OCCT、重放 lp15 AST。

**lp16：Linux 首次完成打包（packed）。** 复用 lp03 OCCT、重放 lp15 AST，生成、25 个 bridge 原生编译、托管编译、托管契约、打包准备、9 个 `dotnet pack`、包内容检查全部通过。覆盖：候选公开成员 169843（win-x64 p63 为 170388），SWIG 生成、native 编译、托管编译各 156701（p63 为 156854），排除 13142（p63 为 13534）。依赖闭包确认的 Linux 系统前置库：OpenGL（GLVND libGL/libGLX/libOpenGL）、X11、fontconfig、expat、zlib。feed：`/opt/occtwrap/work/lp16/workspace/artifacts/production/linux-x64/lp16/feed`。状态只到本机打包；消费矩阵 lc16-01 随后执行，干净系统、CI、合包未运行。

**消费矩阵 lc16-01 失败（测试程序编译）。** 依赖框架发布时消费者测试程序编不过：W1/W2 两个用例用 user32 创建隐藏窗口再交给 `Handle_WNT_Window`，而 linux-x64 包里没有 WNT_Window（其头需要 `<windows.h>`）。消费者工程在 RID 以 `win-` 开头时定义 `OCCT_WINDOWS`，这两个用例和 user32 的 P/Invoke 只在该常量下编译；Windows 目标行为不变。驱动程序从 `--workspace` 取测试源码、`--build-run` 可指向其他工作副本，因此新建只含作者源码的工作副本 lc16-02 去消费 lp16 的包，lp16 本身不改动（`wsl_consumers_ws.sh`）。
lc16-02 依赖框架发布通过，资产核对失败：还原结果同时有 `net10.0/linux-x64` 和 `net10.0/win-x64`。原因是 `dotnet restore -r` 设置的是复数的 `RuntimeIdentifiers`，单数 `RuntimeIdentifier` 仍为空，消费者工程“默认 win-x64”那行就也生效了；Windows 上两者相同，所以一直没暴露。改为只有两者都未指定时才默认 win-x64。lc16-03 继续。

**lc16-03：Linux 消费矩阵通过（passed_local_matrix_only）。** 用只含作者源码的工作副本 lc16-03 消费 lp16 的 9 个包：依赖框架部署 54/54、自包含部署 54/54（Windows 的 56 个用例里，W1/W2 两个 Win32 窗口用例只在 win-* 编译）；7 项负面场景全部通过，其中错误架构场景用真实 aarch64 库，运行时报“actual architecture Arm64; process requires X64”后拒绝加载。Windows 用户 PATH 与系统 PATH 的哈希与此前相同（构建都在 WSL 内以 `env -i` 运行）。

**到此为止的 linux-x64 状态。** 工具锁、第三方依赖、生成（索引、SWIG）、25 个 bridge 原生编译、托管编译、托管契约、打包、本机消费矩阵都已在 WSL2 Ubuntu 24.04 上通过；干净系统、CI、合包、Linux GLES、图形宿主均未运行。为 Linux 修改的共用源码（前置头配置、生成器、`Scalars.i`、消费者工程等）在 Windows 上设计为等价或不变，但 win-x64 的 p63 包对应修改前的源码，当前源码在 Windows 上尚未重跑验证。

**错误架构负例输入。** 用冻结的 LLVM 22.1.3（多目标）加 LLD 编出 `tests/WrongArchitectureProbe/probe.cxx` 的 aarch64 共享库 `/opt/occtwrap/wrong-arch-probe-linux-01/libOCCT.WrongArchitectureProbe.so`（ELF64、ET_DYN、AArch64，SHA-256 `5EECF410…`）。它不依赖头文件或 libc，命令与哈希存于同目录。消费矩阵只检查它会被拒绝，不加载、不调用。

**未做。** 合包（D3DHost 只在 Windows、Xw/WNT 公共 API 不同）、GLES 版 Linux、干净系统与 CI。

## D177 Linux 改动后的 Windows 回归与复用链修复（2026-11-21）

状态：本机验证完成（passed_local_matrix_only）；干净系统、CI 未运行。

用户在 linux-x64 通过后要求做 Windows 回归（“做”）。目标是确认为 Linux 修改的共用源码（前置头配置、生成器、`Scalars.i`、消费者工程等）不改变 win-x64 结果。回归在新工作副本 w64、w65 里进行，复用 p54 的 OCCT 安装，重放 p63 的 AST，参数与 p63 相同（descriptor-03、`--jobs 8 --swig-jobs 2`）。

**p64、p65：复用校验缺少资格证明。** 两次都在开头失败，`dotnet-repair-20261119-01\dotnet-repair-qualification.json` 不存在。p65 不复用 OCCT，仍然失败，因为 AST 重放和第三方依赖也走同一项校验。原因是 D175 第二批删除时，我把 `dotnet-repair-20261119-01` 和 `targeting-pack-probe-20261119-01` 判为“只剩证据用途”。实际上当前 win-x64 工具锁的 `native_input_migrations` 指向 `versions/production/migrations/20261119-dotnet-sdk-repair.json`，它要求这两个目录里的资格证明、31 个日志、官方安装包和探针日志在原路径且哈希不变。

处理：没有放宽校验。
- 从 `evidence-archive-20261120` 把两个目录的 48 个归档文件复制回原路径，逐个核对哈希，清单写在 `dotnet-repair-20261119-01\restored-20261121.json`。
- 经用户同意，从 `builds.dotnet.microsoft.com` 重新下载 `dotnet-sdk-10.0.402-win-x64.exe`，SHA-512 与资格证明记录一致（`3ef2fa5f…`）。只核对哈希，没有运行。
- 两个目录在清理台账里改为必须保留，并更正了 D175 的判断。

**p66：AST 合并冲突。** 复用校验通过，但 Clang 索引报 1 个冲突。`Graphic3d_TransformPers` 有一个匿名 union 字段，Clang 的类型拼写里含头文件绝对路径：重放单元里是 p56 的安装目录，新解析的单元里是 p66 的。这次的前置头修改改变了部分编译单元的 index.cxx，迫使它们重新调用 Clang，问题才出现。D176 的 `relocate_origins` 只处理来源字段。

修法：新增 `AstReplay.relocate_anonymous_types`，在重放单元的全部声明类别中，把 `(unnamed … at <路径>:行:列)` 和 `(anonymous … at …)` 里属于旧安装的路径换成当前安装路径。前提是新旧两份头文件逐字节相同，否则报错。补了 2 个单测，共 600 项，2 项平台跳过。

**p67：打包成功。** 新工作副本 w65，9 个包。覆盖与 p63 完全相同：
- 候选 170388；
- SWIG、native、托管各 156854；
- 排除 13534。

和 p63 的对比：
- `generated-surface.json` 与 `excluded-apis.json` 逐字节相同。
- native 和托管成员清单去掉路径、行号、哈希后相同。
- 生成成员清单只在证据日志的路径和对应哈希上不同（378 项）。
- `Foundation_wrap.cxx` 多了两条前置 include（`Standard_TypeDef.hxx`、`NCollection_PackedMap.hxx`），因此 ABI 指纹由 `CD37722E…` 变为 `42C03573…`。

feed：`G:\proCache\OCCT.CSharp.Wrapper\w65\workspace\artifacts\production\win-x64\p67\feed`。

**cp67-01：消费矩阵通过（passed_local_matrix_only）。** 依赖框架和自包含部署各 56/56，7 项负面场景通过，用户 PATH 与系统 PATH 的哈希前后不变。干净系统、CI 未运行。

**版本注意。** p67 与 p63 版本号都是 `8.0.1-preview.2`，但 ABI 指纹不同，运行时会拒绝两者混用。NuGet 全局缓存按包 ID 和版本号缓存，已经还原过 p63 的消费者（例如 Cadoryx）直接换到 p67 feed 时，可能拿到缓存里的 p63 包。是否给当前源码升为 `preview.3` 由用户决定；这次没有改版本号。（后续：用户同意，见 D178。）

**清理。** 用户要求“不需要的要删除掉”，并选择“留报告再删”，于是删除了 WSL 中已被替代的 18 个 Linux 工作目录：先核对依赖，再归档报告并逐文件核对 SHA-256，记录在 `docs/manual-cleanup.md`。ext4.vhdx 压缩需要管理员权限，没有执行。WSL 2.5.9 拒绝把映像设为稀疏磁盘（提示可能损坏数据），没有加 `--allow-unsafe` 强制。

## D178 版本升为 8.0.1-preview.3（2026-11-21）

**原因。** D177 的 p67 与 p63 都是 `8.0.1-preview.2`，ABI 指纹却不同（`CD37722E…` 与 `42C03573…`）。NuGet 全局缓存按“包 ID + 版本”复用，已经还原过 p63 的消费者换到 p67 feed 时可能仍拿到 p63 的二进制。用户回答“升吧”。

**规则。** 同一版本号只对应一个 ABI 指纹。已经产出本机包后 ABI 指纹发生变化，必须先递增预览编号再打包。写入 AGENTS.md、实施规格书（已同步 Word 阅读版）和 `docs/release-policy.md`。preview.1、preview.2 的旧包与报告不改写。

**改动。** 生产配置（`production.json`、`production-linux-x64.json`、`production-gles.json`）、`Directory.Build.props`、`managed/Module.props`、`Test-ProductionConsumers.ps1` 默认值、`Production.Consumer` 和 4 个示例工程、包与示例 README、状态文档。合成测试夹具里的版本号是独立输入，不改；`versions/production/migrations/20261025-dependency-rebuild.json` 是历史记录，不改。生成器单测 600 项，2 项平台跳过。

**p68：打包成功。** 新工作副本 w66；OCCT 复用 p54，AST 重放 p67。9 个包，版本 `8.0.1-preview.3`。覆盖与 p67 相同：候选 170388；SWIG、native、托管各 156854；排除 13534。`generated-surface.json`、`excluded-apis.json`、`required-surface.json` 与 p67 逐字节相同。ABI 指纹变为 `E105014C…`。feed：`G:\proCache\OCCT.CSharp.Wrapper\w66\workspace\artifacts\production\win-x64\p68\feed`。

**cp68-01：消费矩阵通过（passed_local_matrix_only）。** 依赖框架和自包含部署各 56/56，7 项负面场景通过，用户 PATH 与系统 PATH 的哈希前后不变。干净系统、CI 未运行。

**未覆盖。** Linux（lp16/lc16-03）与 GLES（g62/c62-01）的包仍是 preview.2，没有按 preview.3 重跑；示例工程未重新运行。Cadoryx 需改用 p68 feed 并把引用改为 `8.0.1-preview.3`，消息由用户转达。

**后续：Linux 与 GLES 按 preview.3 重跑（2026-11-22）。** 用户说“重跑 Linux 和 GLES”。两条线同时运行，都通过：

| 运行 | 复用 | 结果 |
|---|---|---|
| Linux lp17（WSL `/opt/occtwrap/work/lp17`） | OCCT lp03，AST lp16 | 打包 9 个包；SWIG/native/托管各 156701，排除 13142，与 lp16 相同；三份清单逐字节相同；ABI 指纹 `FF814E93…` |
| Linux lc17-01 | — | passed_local_matrix_only：依赖框架 54/54、自包含 54/54、负面 7/7 |
| GLES g63（`G:\proCache\OCCT.CSharp.Wrapper\g63`） | OCCT g60，AST g62 | 打包 9 个包；SWIG/native/托管各 156508，排除 13467，与 g62 相同；三份清单逐字节相同；ABI 指纹 `A796B87B…` |
| GLES c63-01 | — | passed_local_matrix_only：依赖框架 56/56、自包含 56/56、负面 7/7；用户 PATH 与系统 PATH 哈希不变 |

三条线（桌面 p68、Linux lp17、GLES g63）现在都是 preview.3。示例、干净系统、CI、合包未运行。

## D179 自动检测与调用期保活；全部覆盖的计数口径（2026-11-22）

**背景。** 用户要求“要全部做完”。p68 排除 13534 个成员。其中裸对象引用、std 流、裸指针、回调/数组/变参等大类卡在同一个问题：被调用的 C++ 代码可能保存传入地址。原标准是逐个方法从源码证明“不保存”，按以往速度要数月。

**用户选择（确认对话）。**
- 放行标准：“自动检测+调用期保活（推荐）”。
- 计数口径：“按实例计入（推荐）”。

**放行规则（生成器 `generator/occtwrap/auto_borrowed_transients.py`，配置开关写入三份生产配置）。**

1. `auto_call_borrowed_transients`：参数为 `T &` / `const T &`（T 是引用计数对象）时，C# 侧传 Handle。原生侧复制一份局部 Handle，判空后按原常量性传 `*local`，只调用一次。对象经 Handle 字段保存是安全的（侵入式引用计数）；危险的只有裸存储。所以要检查调用能写到的对象：接收方（非静态成员和构造函数）以及每个非 const 引用参数。这些对象的完整存储闭包里，如果有 `void *`/`Standard_Address`、指向引用计数对象或未知类型的指针/引用、或索引没有完整描述的存储，就不放行。这类记为“needs a receiver-held Handle”待办。已审核的 call-borrowed-transients.json 合同优先。
2. 同一开关下，返回 `T &` / `const T &`（引用计数对象）的非静态成员函数，结果包成共享 Handle。前提有两条：接收方存储闭包没有上述裸存储，也没有按值（或静态）内嵌的引用计数对象，否则包成 Handle 会删掉不归它管的存储。静态/全局返回保持待办。
3. `auto_cstring_return_snapshots`：`const char *` 结果在原调用返回后立即复制成独立的可空 UTF-8；null 与空串区分。非 const 的 `char *`（可能转移所有权）不在此规则内。
4. `auto_value_pointer_parameters`：`T *` / `const T *`（T 是已封装的非引用计数值类型）作为可空参数，C# 侧与 `T &` 使用同一代理，可传 null。条件有两条：同一方法里没有像元素个数的整数参数（否则可能是数组）；可写对象的存储闭包里没有任何指向类对象的指针/引用。
5. `auto_stream_arguments`：`std::ostream &` / `std::istream &` 参数映射为调用期的 `NativeMemoryStream`。已有的“单个输出流 + void 返回 → 返回文本”和已审核的流合同保持不变。返回流引用时必须恰好对应一个同类参数，bridge 在运行时核对地址，不符就报错。可写对象存储有裸存储时不放行，记为“needs a retained-stream protocol”。

**残留风险（写入文档，不宣称已证明）。** 不读取 .cxx 中的函数体，被调用方仍可能把地址存进全局/静态存储；派生类重写的虚函数可能存进自己的字段；值指针的“数组”判断只靠参数名启发式。调用方须串行化同一代理的调用与 Dispose。

**计数口径。** C++ 模板本身的成员（如 `NCollection_Sequence<TheItemType>::Append`，约 3150 个）由其具体实例的对应成员覆盖；缺少的实例继续补，不算完成。已删除的方法，以及没有实现、没有导出的声明（约 1200 个）单列为“C++ 不可调用”，不计为未完成。coverage.json 的统计尚未按这一口径实现，属于后续工作。

**测量（诊断，不是生产证据）。** 用作者生成器对 p68 的索引单独运行“生成计划”（w66 下的诊断目录 d05–d12）。生成成员数从 156854 增至 158239，多 1385 个：
- 裸对象引用参数 +547；
- 引用返回 +73；
- `const char *` 返回 +356；
- 值指针 +167；
- 流参数 +242。

这些还没有经过 SWIG、原生/托管编译、运行和包消费。第一批 math_VectorBase<double>/<int> 进入生产配置，p69（w67）已以全量解析启动；上述规则在下一轮生产构建中验证。生成器单测 615 项，2 项平台跳过。

**清理。** 同日按用户“没用的要删除掉”删除 w64、诊断目录 d01–d04 与 WSL 的 lc16-03，先归档报告，见 `docs/manual-cleanup.md`。

**p69（w67，2026-11-22）：打包成功。** 只含 math_VectorBase<double>/<int>，全量重新解析（不复用 AST），旧复用链从此断开。候选 170530（多 142 个 math 向量成员）；SWIG、native、托管各 157718，比 p68 多 864；排除 12812。ABI 指纹 `7F11DC47…`。

**版本规则被违反一次。** p69 仍是 `8.0.1-preview.3`，但 ABI 指纹和 p68 不同，违反 D178。p69 的包只作内部中间产物，不得分发，也没有跑消费矩阵。此后版本升为 `8.0.1-preview.4`（生产配置、项目、消费者、示例、规格书与 Word 阅读版同步），p70（w68，含全部 D179 规则，AST 复用 p69）以 preview.4 打包。

**D179 补充规则（2026-11-22，诊断测量，未经编译）。**
- 更正：第 4 条“可空值指针”实际不接受 null。SWIG 生成的 `getCPtr` 对 null 抛 `ArgumentNullException`，所以现在只是能安全传入非空对象；真正的 null 传入以后另做。
- `auto_pointer_free_iterators`：名字以 Iterator 结尾的类型，如果完整存储里没有任何指向类对象的指针或引用，就按普通值类型放行（+约 150）。
- `auto_nested_handle_storage`：嵌套类型里的 Handle 字段和顶层值类型一样处理，不再单独拒绝。
- `auto_borrowed_views`：其余迭代器，以及含裸指针/引用字段的嵌套视图（如 BRepGraph 的各种 View），作为“借用视图”放行。
  - 返回这类值的实例方法，生成代码把结果登记到接收方 C# 代理上。
  - 需要类类型引用参数的构造函数，改为静态工厂 `Create`，把结果登记到这些参数的代理上。
  - 托管侧新增 `OCCT.BorrowedDependents`（Foundation）：子代理强引用父代理，所以父代理不会先被回收；父代理显式 `Dispose` 时，先释放所有还活着的子代理，之后调用子代理在托管端抛 `ObjectDisposedException`。
  - 从静态方法或 Handle 接收方返回的视图没有可登记的代理，保持待办。
  - 登记是保守的：OSD_DirectoryIterator 这类类型内部存的是 `void *`，所以会登记到所有类类型参数上；释放这些参数（比如 OSD_Path）也会让迭代器失效。
- 新增托管/接口改动：`managed/OCCT.Wrapper.Foundation/BorrowedDependents.cs`；Safety.i 与 AutoSafety.i 的 Dispose 模板先调用 `InvalidateChildren`。

累计诊断测量（p68 索引）：生成成员 156854 → 159121。排除的 11267 个中，C++ 不可调用 816、模板本身成员 2940、待办 7511。p70（w68）只含前 7 条规则；迭代器、嵌套 Handle、借用视图在下一轮 p71 验证，消费矩阵将补上“父对象释放后视图失效”的运行用例。生成器单测 624 项，2 项平台跳过。

**D179 补充规则（续，2026-11-22，诊断测量，未经编译）。**
- `auto_string_views`：`std::string_view` 参数由 C# 字符串传入，只在一次调用内有效。可写对象里有 string_view 或 char 指针字段时不放行。返回的 string_view 立即复制成独立字符串。
- 计数口径补充：成员函数模板（`unapproved function template`）和类模板一样，归入“模板本身的成员”。
- `auto_container_bases`：容器实例登记之后再评估一次。基类全部是已有记录或已批准容器实例的非引用计数类型，取消“基类缺失”的排除（例如 XmlObjMgt_SRelocationTable）。
- `auto_pinned_member_returns`：返回的引用计数对象可能是接收方按值内嵌的成员时（内嵌类型等于返回类型或派生自它），原生侧多加一个引用计数，保证新 Handle 释放时不会删掉内嵌成员；托管侧把这个 Handle 作为借用视图登记到接收方代理（Handle 接收方在 `%extend` 前加 csout 模板）。返回类型不可能是内嵌成员时不加计数，避免堆对象泄漏。返回类型是内嵌成员的基类、而某次调用实际返回的是堆对象时，会多保留一个引用（残留泄漏风险，记录在案）。

累计诊断测量（p68 索引）：生成成员 156854 → 159374。排除的 11014 个中，C++ 不可调用 816、模板本身成员 3458、待办 6740。生成器单测 628 项，2 项平台跳过。

**p70（w68，preview.4）：打包成功，消费矩阵通过。** 含 math_VectorBase 与 D179 前 7 条规则，AST 复用 p69。候选 170530；SWIG、native、托管各 159228（比 p69 多 1510，比 p68 多 2374），排除 11302（C++ 不可调用 797、模板本身成员 2940、待办 7565）。ABI 指纹 `D4129F01…`。7 条规则第一次构建即通过 SWIG、原生与托管编译。cp70-01：passed_local_matrix_only，依赖框架 56/56、自包含 56/56、负面 7/7，PATH 不变。现有 56 个运行用例都是此前的 API；D179 新放行接口的专门运行用例尚未编写，计划在 p71 生成后按实际 C# 名称补上。p70 取代 p68 成为本机验证版本，feed：`G:\proCache\OCCT.CSharp.Wrapper\w68\workspace\artifacts\production\win-x64\p70\feed`。按用户“连 w66 也删”的选择，w66（p68）归档报告与 p68 feed 后已删除。

**p71（w69）：原生链接失败（证据保留）。** 含全部 D179 规则，AST 复用 p70。生成阶段通过：SWIG 生成 160241，排除 10289（C++ 不可调用 816、模板本身成员 3458、待办 6015）。原生编译只有一个错误：Topology bridge 链接时找不到 `BRepGraphInc_Reconstruct::Cache::TempScope::~TempScope()`（OCCT 未导出）。原因：借用视图放行绕过了“析构函数可链接/可正常删除”的检查。随后用 `ninja -k 0` 在 p71 的构建目录续编（诊断，`w69/diag-native-k0-p71.log`），所有编译单元没有其他错误；依赖 Topology 的模块因其链接失败未能链接，留待下一轮确认。

**修复。**
- 借用视图放行前同样检查析构函数可链接、类型可正常删除（补单测）。
- 借用视图的隐式复制改为登记在源视图上的静态工厂 `Create(other)`；否则复制出的迭代器在源容器释放后悬空。
- 消费测试新增 `CoverageRuleCases.cs` 5 个运行用例（按 p71 生成的实际 C# 名称）：math_Vector、`const char*` 返回值副本、UTF-16 参数与返回值往返、`string_view` 参数、OSD_DirectoryIterator 在路径对象释放后抛 `ObjectDisposedException`。

p72（w70）以上述修复启动，AST 复用 p71。生成器单测 629 项，2 项平台跳过。

**p72（w70）：原生链接失败（证据保留）。** Topology 的 TempScope 问题已消失；STEP bridge 链接时找不到 `step::parser::by_kind::kind()`，由内联的 `step::parser::context::token()` 引用。`context` 存着对解析器的引用，被借用视图规则放行；生成器只核对方法本身是否导出，看不到内联函数体内调用的符号。`ninja -k 0` 续编（`w70/diag-native-k0-p72.log`）确认所有编译单元仅此一个错误，依赖 STEP 的模块未能链接。

**修复。** 作为借用视图放行的嵌套类型，如果外层类没有任何已导出的方法，就保持排除（原因：内联辅助函数可能调用未导出的内部实现）。诊断测量（p72 索引）：生成成员 160241 → 160136，这条规则收回 105 个。补单测，共 630 项，2 项平台跳过。p73（w71）以此启动，AST 复用 p72。

**p73（w71）：打包成功，消费矩阵 cp73-01 失败 1 项（证据保留）。** SWIG/native/托管各 160136（比 p70 多 908），排除 10394（C++ 不可调用 813、模板本身成员 3458、待办 6123），ABI `3D78FF1B…`。p73 与已验证的 p70 同为 preview.4 但 ABI 不同，再次违反 D178，只作内部中间产物。cp73-01：依赖框架 60/61（原 56 项与 4 个新用例通过：math_Vector、`const char*` 返回副本、UTF-16 往返、`string_view` 参数）；`d179-borrowed-view-invalidated-with-owner` 失败——OSD_DirectoryIterator 在路径对象释放后仍可调用，消费矩阵因此停止，自包含部署与负面场景未跑。PATH 不变。

**原因。** 借用视图的登记 `csout` 模板写在值类型的类声明之后；`%extend` 方法并回前面的类声明，后写的模板匹配不上，所以工厂 `Create` 与返回视图的方法都没有登记（Handle 类的模板写在 `%template` 之前，正常生效）。用最小 SWIG 样例对照确认：模板在前两处都匹配，在后一处也不匹配。

**修复。** 三处登记模板（构造工厂、返回视图的方法、隐式复制工厂）移到类声明之前。版本升为 `8.0.1-preview.5`；`release-policy.md` 增加操作规则：候选通过消费矩阵后立即递增预览编号。p74（w72，preview.5）以此启动，AST 复用 p73。

**p75（w73，preview.5）：打包成功，消费矩阵通过。** 全量解析（不复用 AST），OCCT 复用 w54。源码与 p73 修复后一致（借用视图登记模板已移到类声明之前）。候选 170530；SWIG、native、托管各 160136；排除 10394（C++ 不可调用 813、模板本身成员 3458、待办 6123）。ABI `5E8CE47D…`。生成的 `OSD_DirectoryIterator.Create` 已含登记代码。cp75-01：passed_local_matrix_only，依赖框架 61/61、自包含 61/61（含 5 个 D179 运行用例，借用视图在路径对象释放后抛 `ObjectDisposedException`）、负面 7/7，PATH 不变。p75 取代 p70 成为本机验证版本，包复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.5-p75`（哈希一致）。p74 在 AST 复用中途按用户选择停止，改为 p75 全量解析以断开复用链。

GLES g64（g64 工作副本）与 Linux lp18（WSL）用与 p75 相同的代码（作者目录只多两份文档变更）按 preview.5 全量解析，正在运行；两者通过后版本升为 preview.6。

**GLES g64 与 Linux lp18（preview.5）：打包成功，消费矩阵通过。** 两者用与 p75 相同的代码全量解析，只复用 g60 / lp03 的 OCCT 安装。
- g64（win-x64 GLES）：候选 170117；SWIG、native、托管各 159781；排除 10336（C++ 不可调用 793、模板本身成员 3458、待办 6085）。ABI `2709E918…`。c64-01：passed_local_matrix_only，依赖框架 61/61、自包含 61/61（含 5 个 D179 用例）、负面 7/7，PATH 不变。包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.5-gles-g64`。
- lp18（linux-x64，WSL2）：候选 169985；SWIG、native、托管各 159997；排除 9988（527 / 3458 / 6003）。ABI `48379AC0…`。lc18-01：passed_local_matrix_only，两种部署各 59/59（lc17-01 的 54 项加 5 个 D179 用例）、负面 7/7。包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.5-linux-lp18`。
- 三个 RID 的成员差异来自平台条件编译与渲染后端，与之前各轮一致。干净系统、CI 未运行。

**preview.6。** 三者通过后开发版本升为 `8.0.1-preview.6`（19 个文件，规格书 Word 副本同步）。升级脚本本应先检查后写入，但检查逻辑未加上就直接写入；所有替换都恰好匹配一次，结果与预期一致，release-policy 中提前写出的 c64-01 结论已在矩阵完成前改为“运行中”，完成后改回通过。

**D179 第二批规则（2026-11-23，preview.6 开发）。** 依据 p75 待办 6123 项的原因统计，按类别批量补齐：
1. **`char16_t` / `char32_t` 标量。** `char16_t` 是一个 UTF-16 码元，对应 C# `char`（含孤立代理项，原样往返）；`char32_t` 不限定为 Unicode 标量，对应 C# `uint`。新 `NativeUnicodeChar.i`：P/Invoke 用定宽无符号整数，引用参数用局部副本并在作用域结束时写回，不把不同 C++ 类型互相别名。最小 SWIG 样例在 WSL 以 `-Wall -Werror` 编译并运行（`UCHAR-OK`：孤立代理项、0x1F600、引用写回、`const &`）。重载键：`char16_t`→`char`，`char32_t`→`uint`，与同名 C# 类型冲突时走既有重命名规则。
2. **模板实参中的定宽整数别名。** Clang 在模板实参里保留 typedef 写法，`Graphic3d_Vec4ub` 去糖后是 `NCollection_Vec4<uint8_t>`，而已审查的实例是 `NCollection_Vec4<unsigned char>`（同一 C++ 类型、两种拼写）。只在模板实参内把 8/16/32 位定宽别名统一为基本类型（所有支持的 ABI 上相同）；64 位别名在 LP64/LLP64 上不同，保持原拼写；顶层拼写不变。
3. **OCCT 公开别名命名的模板实例（`auto_alias_template_instances`）。** OCCT 很多具体类型只以别名形式公开（`BRepGraph_EdgeId = BRepGraph_NodeId::Typed<Kind::Edge>`、`Graphic3d_BndBox3d = BVH_Box<double, 3>`、`TColStd_PackedMapOfInteger`、`Extrema_ExtPC` 等）。对每个命名空间级别名指向的类模板特化：用冻结的生产编译器与参数单独编译一个探针翻译单元，显式实例化该目标，并再起一个探针别名；按探针别名的 `RecordType` 声明 ID（不按拼写）选出唯一特化读取声明。实例化出错或有警告则该类型保持待办。记录的头文件：模板头单独能实例化时用模板头，否则用别名头（它同时声明实参）。已审查配方族（`NCollection_Vec*`、`math_VectorBase`）、容器族、`std::`/Handle、已索引目标不进入此规则。之后每个实例与普通类一样经过特征、存储、链接、所有权与绑定策略；`qualify` 从记录的 AST 重新读取并比较声明。用 g60 索引离线试运行：175 个候选中 164 个可索引，11 个实例化失败（成员体依赖未包含的声明或实参不满足要求，例如 `IntPolyh_Array<IntPolyh_Edge>`、`OSD_StreamBuffer<std::basic_iostream<char>>`、`Prs3d_Point<…>`）。C# 名称：字母数字下划线以外的字符换成下划线，超过 100 字符截断并加 16 位哈希（与容器代理名相同的规则），原本合法的名称不变。
4. **`std::optional<T>`（容器族 `std::optional`）。** 元素为标量、枚举、可复制值类型或已批准容器时，作为拥有型值：默认构造（空）、按值构造、复制、`HasValue`、`Value`（空时抛 `GuardNullObject`，不读存储）、`SetValue`、`Reset`。
5. **默认参数省略导致的歧义调用。** 省略默认参数后若两个不同重载变成同一个原生调用（`IntPolyh_Array(int = 256)` 与 `(int, int = 256)` 都成为 `X(n)`），C++ 本身拒绝该调用；两种形式都不生成，计入 C++ 不可调用（`default-argument omission form is an ambiguous native call; not callable in C++`）。包装器显式写出默认表达式的形式（`Read(static_cast<int>(7))`）保持完整调用，不受影响。

**p76（w74，preview.6）：生成失败（证据保留）。** 全量解析（不复用 AST）；索引完成，别名实例探针正常运行。SWIG 失败：实例的 C# 名称含 `*`（`void *` 实参）且部分超过 Windows 路径长度（Extrema 泛型算法名约 200 字符），22 个模块失败。名称规则修复后，用 p76 索引做诊断生成 p76-d1：候选 173658、排除 10440（C++ 不可调用 871、模板本身成员 3458→3497、待办 6072），计划生成约 163218 个成员（比 p75 多约 3080）；25 个模块 SWIG 全部通过且无警告。待办只减少约 50：参数类型阻塞的成员减少约 370，但新实例自带成员又遇到裸指针（+107）与所属类型被排除（+128）等既有缺口。

**p77（w75，AST 复用 p76）：native 编译失败（证据保留）。** 生成与 SWIG 通过；`ninja -k 0` 全部错误只有 3 个，都是上述第 5 条的 `IntPolyh_Array<…>` 歧义构造。修复后单元测试 641 项通过（2 跳过）。

**p78（w76，AST 复用 p76）：打包成功，只作内部中间产物。** 候选 173658；SWIG、native、托管各 163025（比 p75 多 2889）；排除 10633（C++ 不可调用 1064、模板本身成员 3497、待办 6072）。ABI `AA78F147…`。检查发现第 5 条过宽：判断用了绑定后的参数类型，而 D179 右值复制规则把 `T&&` 映射成 `const T &`（调用时传 `T(name)`，仍选中右值重载），于是 202 个本可调用的形式（如 `SetArguments(NCollection_List&&)` 与 `const &`、`NCollection_LinearVector` 的移动/复制成员）被误判为歧义，p75 中它们都已生成。改为按原始 C++ 参数类型判断（新增单元测试，642 项通过），真正歧义的只剩 `IntPolyh_Array`。p78 不跑消费矩阵，由修复后的下一轮取代。

**第 5 条再收窄。** 用 p78 索引诊断生成复核：按原始参数类型判断后仍有 8 个误判，来自流捕获规则（`OSD_Timer::Show()` 与 `Show(Standard_OStream &)`、`LDOM_XmlWriter::Write`、`TDF_Tool::DeepDump`）——该规则把 `ostream&` 参数从 C# 形式中移走，原始参数前缀与绑定形式对不上。改为：只有绑定参数与方法原参数逐一相同（只做默认参数省略）时才判断歧义，被其他规则改写参数的形式各自独立。复核后只剩 `IntPolyh_Array` 的 6 个真正歧义形式（3 个实例 × 2 个构造）。单元测试 643 项通过（2 跳过）。

**p79（w77，AST 复用 p76）：打包成功，消费矩阵通过。** 候选 173658；SWIG、native、托管各 163218（比 p75 多 3082）；排除 10440（C++ 不可调用 871、模板本身成员 3497、待办 6072）。ABI `289B8DC3…`。cp79-01（从新的源码副本运行，含本批新增的 3 个运行用例）：passed_local_matrix_only，依赖框架 64/64、自包含 64/64（8 个 D179 用例：`char16_t` 码元与孤立代理项、`std::optional` 空值抛 `InvalidOperationException` 与 `Bnd_Range` 中心值、别名实例 `NCollection_PackedMap<int>` 与 `BRepGraph_EdgeId`）、负面 7/7，PATH 不变。p79 取代 p75 成为桌面本机验证版本，包复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.6-p79`（哈希一致）。GLES 与 Linux 用同一代码按 preview.6 全量解析（GLES 复用 g60、Linux 复用 lp03 的 OCCT 安装）。

**GLES g65 与 Linux lp19（preview.6）：打包成功，消费矩阵通过。** 与 p79 同一代码，全量解析，只复用 g60 / lp03 的 OCCT 安装。
- g65（win-x64 GLES）：候选 173217；SWIG、native、托管各 162853；排除 10364（C++ 不可调用 851、模板本身成员 3497、待办 6016）。ABI `E4E9121A…`。c65-01：passed_local_matrix_only，两种部署各 64/64（8 个 D179 用例）、负面 7/7，PATH 不变。包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.6-gles-g65`。
- lp19（linux-x64，WSL2）：候选 172998；SWIG、native、托管各 163003；排除 9995（583 / 3497 / 5915）。ABI `B27FB1F6…`。lc19-01：passed_local_matrix_only，两种部署各 62/62（8 个 D179 用例）、负面 7/7。包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.6-linux-lp19`。
- 干净系统、CI 未运行。p78 与 p79 同为 preview.6 但 ABI 不同；p78 未做消费验证、包只在 w76 工作副本中，记为不得分发的内部中间产物（各消费矩阵使用隔离的 NuGet 包缓存，未受影响）。

**preview.7。** 三者通过后开发版本升为 `8.0.1-preview.7`（19 个文件，规格书 Word 副本同步）。这次的升级脚本先检查全部 19 个文件的替换各恰好一次，再统一写入。

**D179 第三批规则（2026-11-24，preview.7 开发）。** 依据 p79 待办 6072 项的原因统计。用户选择“开始第三批”，并就函数指针表的写入回答“要吧、要全部做完吧”：
1. **作用域内的基类与注入类名。** Clang 按书写形式打印基类（`BRepGraphInc::EdgeDef : BaseDef`）；按最内层声明它的外层作用域补全。嵌套模板实例内的注入类名（`Typed<…>`）补全为 `BRepGraph_NodeId::Typed<…>`。
2. **`using namespace` 引入的基类。** `MathOpt::GlobalConfig : NDimConfig` 实际是 `MathUtils::NDimConfig`，AST 不给出限定名。对每个同名的命名空间级类编译一次 `static_assert(__is_base_of(…))`，恰有一个成立才替换，命令与诊断留在 `directive-bases/`。p81 索引上 7 个类得到证明。
3. **公开声明引用的模板实例（`auto_used_template_instances`）。** 非模板公开声明以基类、参数、返回值或字段类型写出的类模板特化，用与别名实例相同的探针逐个实例化，最多 4 轮。实例名按绑定规范化后的写法（别名参数已展开：`LinearVector<BRepGraph_EdgeId>` 与 `<BRepGraph_NodeId::Typed<…>>` 是同一实例）；并以 Clang 的规范模板实参去重，同一 C++ 类型只有一个代理。偏特化的实例（`BVH_BaseBox<T, 3, BVH_Box>`）追溯到偏特化自己的完整定义。
4. **函数指针字段读写（`auto_function_address_fields`）。** OpenGl_GlFunctions 的入口以 C# `nint` 读写地址；包装代码从不调用它，0 为空指针。残余风险：写入的地址若不是该字段确切签名与调用约定的函数，OCCT 之后调用它就是未定义行为（通常崩溃），与 C++ 相同。
5. **`size_t` / `ptrdiff_t` 64 位映射。** SWIG 自带映射把 `size_t` 变成 C# `uint`，`Size()`、`MaxSize()`、`TypeID()` 与 `NCollection_Array1<size_t>.Value` 会截断；改为 `ulong` / `long`（返回类型变化，属 preview.7 的接口变化）。这是此前各版本都有的缺陷。
6. **其他修正。** 句柄代理转换到间接基类时，把模板实例或嵌套的间接基类的头文件带入该桥接；实例里去糖的 `NCollection_Array1<unsigned long long>` 与普通声明的 `NCollection_Array1<size_t>` 归为一个容器（只限单元素容器族，映射键与 Vec 不变）。

**p80（w78）：主动停止，未产生结果。** 启动后不久停止，以并入第 4 条的写入规则；只留下工作副本与输入清单。

**p81（w79，AST 复用 p76）：生成失败（证据保留）。** SWIG 25 个模块均退出 0，但门禁发现 4 种不透明类型（分布在 3 个模块，`Handle_BOPTools_BoxSet_*`、`Handle_BRepExtrema_TriangleSet`、`Handle_IntPatch_PolyhedronBVH`、`Handle_OpenGl_TriangleSet`、`Handle_Graphic3d_BvhCStructureSet`、`Handle_SelectMgr_SensitiveEntitySet` 转换到间接基类 `BVH_Object<…>` / `BVH_PrimitiveSet<…>`），另有 50 条 SWIG 404 重复实例警告。后台任务的外层退出码为 0（来自 `echo`），真实退出码 1。逐项排查时又发现 9 对重复实例、7 个未解析的 `using namespace` 基类、偏特化实例和 `size_t` 截断，均按上述第 2、3、5、6 条修复。用 p81 的索引离线重新发射并运行 SWIG（诊断 dg82a，非生产证据）：25 个模块无警告、无不透明类型；25 个桥接源码 MSVC 语法检查均无错误。当时生成器单测 656 项，2 项平台跳过。

**p82（w80，AST 复用 p76）：原生链接失败（证据保留）。** 生成成功（发射 169515 个成员，SWIG 25/25），25 个桥接全部编译，Mesh 链接缺 `BRepMesh_Delaun::getEdgesByType`：新放行的 `Frontier` / `InternalEdges` / `FreeEdges` 是内联函数，调用未导出的私有成员，C++ 使用者同样无法链接；按已有规则记入 `native-linkage.json`（win-x64）。诊断试链接（`diag-link3`，Mesh 加 `/FORCE:UNRESOLVED`，非生产证据）中其余 19 个桥接链接成功；托管层诊断编译 0 错误。

用托管诊断 DLL 编译消费者源码时发现 p81、p82 丢失了 p79 已有的 25 个模板实例（`BRepGraph_NodeId/RefId/RepId::Typed<…>`，连同依赖它们的 12 个 `NCollection_Array1<…>`，共 37 个托管文件消失），覆盖总数增加掩盖了它。两处原因均已修复，离线探针确认这 25 个全部恢复，另有 5 个新实例（4 个 `BVH_Tree<…>`、`step::parser::basic_symbol<…>`）一并成立：
1. 注入类名的改写发生在按 Clang 原始签名查找成员之前；改为在全部查找之后执行。
2. 偏特化定义在另一个头文件（`BVH_Tree<T, N, BVH_BinaryTree>` 在 BVH_BinaryTree.hxx）时未被识别；改为以实例的 `TemplateInstantiationPattern` 指向的偏特化及其头文件为准。

另有 5 个类型（`BRepExtrema_TriangleSet`、`OpenGl_TriangleSet`、`Graphic3d_BvhCStructureSet`、`SelectMgr_SensitiveEntitySet`、`SelectMgr_TriangularFrustum`）因基类得到解析、被正确识别为 transient，由普通代理改为 `Handle_*` 代理，属 preview.7 的接口变化。今后每个候选与上一通过候选比较托管文件清单，减少项逐个解释。

**p83（w81，AST 复用 p76）：原生链接失败（证据保留）。** 候选 181339，发射 171465，排除 9874（C++ 不可调用 1287、模板模式 3741、未完成 4846）。25 个桥接全部编译，STEP 链接缺 5 个 `step::parser` 内部符号：新放行的 `step::parser::basic_symbol<step::parser::by_kind>` 的析构、`name()` 等调用解析器未导出的函数体，C++ 使用者同样无法链接。规则（`Policy._unexported_outer_instance`）：成员模板的实例，若外层类有缺失定义且没有任何导出、实例自身也有缺失定义，则整型排除；对 p83 索引只命中这一个类型。

p83 诊断（非生产证据）：STEP 加 `/FORCE:UNRESOLVED` 后 25 个桥接全部链接；托管文件与 p79 比只少上述 5 个改为 `Handle_*` 的类型；托管层、消费者、4 个示例（不含 Viewer.Wpf）编译 0 错误；在隔离目录拼装诊断 DLL（清单按实际文件重算哈希）运行消费者，68 个用例全部通过，含 4 个新用例。

**p84（w82，AST 复用 p76）：打包成功，消费矩阵通过。** 候选 181339；SWIG、native、托管各 171460（比 p79 多 8242）；排除 9879（C++ 不可调用 1281、模板本身成员 3741、待办 4857）。ABI `BA61C50A…`。托管文件与 p79 比只少 5 个（已说明的 `Handle_*` 变化），与 p83 比只少被排除的 `basic_symbol<by_kind>`。cp84-01（新的源码副本）：passed_local_matrix_only，依赖框架 68/68、自包含 68/68、负面 7/7，PATH 不变，运行归因成员 256。p84 取代 p79 成为桌面本机验证版本，包复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.7-p84`（哈希一致）。GLES g66 与 Linux lp20 用同一代码按 preview.7 全量解析：g66 已打包，c66-01 通过本机矩阵（框架依赖与自包含各 68/68，负向 7/7，PATH 不变，含 12 个 D179 用例）：候选 180898，SWIG、原生、托管各 171091，排除 9807（C++ 不可调用 1261、模板本身成员 3741、待办 4805），ABI 4CEE92E9…，feed `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.7-gles-g66`（哈希一致；同样含 `Bnd_OBB.GetVertex` 与 `Prs3d_BndBox.fillSegments` 的越界问题）；lp20 生成失败（证据保留）：`Standard_ReadBuffer.hxx` 在 Linux 上不自带 `<cstring>`，在复制探针里被单独编译时失败；已在三个配置加 `header_prerequisites`（`Standard_CString.hxx`），未重跑。`wsl_prod.sh` 失败时也返回 0，Linux 结果以 `production-build.json` 的状态为准。preview.7 不再补跑 Linux，改随 preview.8 验证。

**D179 第四批（preview.8，2026-11-24）。** 用户对“长度无法证明的裸指针也要放开吗”选择“放开，调用方负责”。规则：
1. `auto_raw_pointers`（`raw_pointers.py`、`RawPointers.i`）：单级数值指针参数为 C# 数组，只在一次调用内固定，长度由调用方保证；构造函数、对象或可写参数存有任何指针、返回值为指针时改为 `nint`；`void*`、无代理的类型、多级指针、函数指针参数为 `nint`；`T*&` 为 `ref nint`；指针返回值与指针字段为 `nint`，包装层不解引用、不接管、不生成代理。已批准引用计数类型的 `T*` 参数为可空 Handle。只由数值组成的值类型（点、向量等，`plain_value`）的指针一律为 `nint`：C++ 数组参数退化成指针后长度不可见，一个代理不等于一个数组；其余已批准值类型的指针保持原映射或待办。错误的地址、长度或寿命是未定义行为，由调用方负责。与规格书“不能开放任意 IntPtr 构造、制造悬空引用”的关系：仍没有从地址生成代理的构造函数，代理的所有权规则不变；`nint` 只作为原 C++ 指针参数、返回值和字段传递，这部分的悬空风险由用户明确接受，规格书正文未改。
2. `auto_retained_arguments`：接收者自身存储可能留存 Handle、流或值类型参数时不再待办：Handle 与流由接收者代理持有共享副本（`BorrowedDependents.Hold`）；值类型接收者的这类构造与复制改为工厂 `Create`，复制品以 `Depend` 保持原对象。接收者留存的值类型指针曾一度放开后撤回，仍待办（`Poly_MergeNodesTool::AddTriangle` 要 3 个元素，`OpenGl_Group::AddElement` 接管所有权）。残余风险：同一引用计数对象的其他代理不延长被持有的参数；按值返回的副本不继承持有关系；静态或全局留存、经 Handle 参数间接留存仍不检查。
3. 留存检查修正（影响 p75–p84）：原检查跳过引用计数类型的基类字段，并缓存该结果，致 137 个成员在检查不足时放行。现在基类计入接收者；同时按参数类型判断（指针类型与参数类型有继承关系、`void*`、未知类型才可能留存），容器按模板实参逐个判断。修正后 p84 已有成员全部保留，其中 15 个改为由接收者代理持有参数。
4. `const XPtr &`（指针 typedef）展开为 `X *const &`，不再误作 `const X *&`。新的指针形式与持有形式在重载命名中排在最后，不改已有 C# 名称。

5. 越界修正（影响 p75–p84）：`Bnd_OBB::GetVertex(gp_Pnt*)`（写 8 个点）与 `Prs3d_BndBox::fillSegments(…, const gp_Pnt*)`（读 8 个点）被误作单个代理传入，调用即越界；已改为 `nint`（C# 签名变化）。preview.6/preview.7 包内这两个成员不可调用。
6. 没有进入索引的嵌套类型（`Message_ProgressScope::NullString`）按修饰符号补全外层类名。

离线诊断 dg85f（p84 索引，非生产证据）：发射 173374（比 p84 多 1914），未完成 2943，没有丢失成员；25 个模块 SWIG 与 MSVC 语法检查均为 0 错误、0 个不透明类型（dg85e 首次有 1 处错误，Foundation 的 `NullString`，日志保留）。版本升为 8.0.1-preview.8（D178）。生成器单测 676 项，2 项平台跳过。新增 5 个消费用例（`d179-pinned-array-argument`、`d179-address-result`、`d179-address-reference`、`d179-nullable-transient-pointer`、`d179-receiver-holds-argument`），均在 cp86-01 两种部署中通过。

p85（w83，preview.8）：SWIG 与原生各 173374，托管编译失败（CS0111）：`TDF_AttributeIterator(nint, bool)` 与 SWIG 代理内部构造 `(IntPtr, bool)` 同签名；离线检查不编译 C#，未能提前发现。修正：值类型代理的 `(nint, bool)` 预留；C# 签名被占用的值类型构造改为静态工厂 `CreateOverload`（参数无需专用函数体者；Handle 与其余情况仍待办），同时放开 10 个此前同签名待办的构造。在 p85 索引上重发（dg86a）：173384，待办 2933，只有 Foundation、OCAF 输入变化，两模块 SWIG 与语法 0 错误；以修正后的 C# 编译全部托管项目与消费程序均 0 错误（诊断，非生产证据）。下一轮 p86（w84），仍为 preview.8。

与 p84 的 C# 公开 API 对比（15077 → 15085 个文件，无文件删除）：新增 2190 行，消失 34 行。其中 31 个是留存指针的值类型的复制构造，改为 `Create(other)` 工厂（副本保持原对象，全部已核对存在）；2 个是上述越界成员改为 `nint`；`STEPControl_Reader.ReadStream` 只是加了 `new`。这些是 preview.8 的不兼容变化。生成器单测 677 项，2 项平台跳过。

**p86（w84，preview.8，AST 复用 p76）：打包成功，消费矩阵通过。** 候选 181339；SWIG、native、托管各 173384（比 p84 多 1924）；排除 7955（C++ 不可调用 1281、模板本身成员 3741、待办 2933）。ABI `289E1A7C…`。公开 C# API 与 p84 的差异和上面 dg86a 的清单逐行相同。cp86-01：passed_local_matrix_only，依赖框架 73/73、自包含 73/73（含 5 个新用例）、负面 7/7，PATH 不变，运行归因成员 273。包复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.8-p86`（哈希一致），p86 取代 p84 成为桌面本机验证版本。矩阵脚本有一处环境变量错误：`TEMP`、`DOTNET_CLI_HOME` 落在 G: 根目录（`G:\temp`、`G:\dotnet-home`，均为本轮新建），包缓存仍由矩阵脚本隔离在运行目录内，结果不受影响；两个目录已移入 `cp86-01\stray-*`，脚本已修正。GLES g67（同一代码，preview.8，全量解析）打包成功：候选 180898，SWIG、native、托管各 172995，排除 7903（C++ 不可调用 1261、模板本身成员 3741、待办 2901），ABI `DE4D7972…`；c67-01 passed_local_matrix_only，两种部署各 73/73、负面 7/7、PATH 不变、运行归因成员 273；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.8-gles-g67`（哈希一致）；Linux lp21 原生编译失败（证据保留）：第三批起整数模板实例的右值参数写成 `unsigned int(x)`，标准 C++ 不允许，MSVC 接受，故桌面未发现；`emit.py` 改用 `static_cast<unsigned int>(x)`。作者目录已含第五批，preview.8 不再补跑 Linux，改随 preview.9；先在 lp21 的诊断副本上越过错误查完全部模块。

**D179 第五批（2026-11-25，将随 preview.9）。** 在 g67、lp21 的工作副本复制完成后才改作者目录。规则：
1. `auto_nested_container_storage`：嵌套类型存储里的深拷贝容器（`NCollection_List`/`Sequence`/`DynamicArray`/`LinearVector`/`Map`/`DataMap` 等、`std::optional`/`array`/`vector`/`pair`）按元素判断是否独立；未索引的容器迭代器只作为借用视图放行。
2. `auto_inline_outer_views`：外层类与视图自身都没有缺失定义时，外层没有导出也放行嵌套视图（主要是 `BRepGraph::TopoView::*Ops` 等）；`step::parser` 一类仍排除。
3. `auto_container_base_instances`：只作为基类出现的容器也成为实例（`BinObjMgt_RRelocationTable`、`XmlObjMgt_RRelocationTable` 及引用它们的约 117 个成员）。
4. `default_hash_key_types` 增加 38 个在自身头文件中特化了 `std::hash` 的类型。
5. 数组字段 `T[N]` 计入模板实例的使用处（`NCollection_DynamicArray<TopoDS_Shape>` 因此归 Topology，原归 Modeling，首次诊断报出 Modeling/Topology 依赖环）。
6. `auto_instance_member_types`：模板实例的成员别名（`iterator`、`allocator_type`、`TypeId`）按编译器给出的类类型替换，并为所用的类型（`NCollection_DynamicArray<T>::DynamicIterator<true>`、`NCollection_OccAllocator<T>`）建立实例。

离线诊断 dg87f（p86 索引，只含规则 1–4，非生产证据）：发射 173921（比 p86 多 537），未完成 2395，没有丢失成员；25 个模块 SWIG 与 MSVC 语法检查 0 错误、0 个不透明类型；全部托管项目编译 0 错误。10 个改动桥接（Topology、Modeling、OCAF、XDE、GLTF、Cascade、Draw、Mesh、Visualization、Foundation）以生产参数编译并链接 0 错误。

7. `auto_dereference_operators`：迭代器的一元 `*`（C# `OperatorDereference`，返回独立副本或 Handle）和 `->`（`OperatorArrow`，指针结果为地址）。对已到末尾或默认构造的迭代器解引用与 C++ 一样是未定义行为，由调用方负责。
8. 标准 C++ 不接受 `unsigned int(x)` 形式的转换，多词类型的右值副本改用 `static_cast`（Linux lp21 的失败原因）。

规则 5–7 需要重新索引：dg87g（脚本多进程问题）、dg87h（缺 MSVC 环境）失败，均为诊断脚本问题；dg87i 成功（新增 146 个模板实例，候选 184531，发射 175255，未完成 3689：`DynamicIterator` 自身成员里的类型名未补全外层）；修正后 dg87j 发射 176974，未完成 1970（C++ 不可调用 1362、模板本身成员 4225），没有丢失成员。dg87j 的 25 个模块 SWIG 与语法检查、全部托管项目编译均 0 错误。

9. 寿命漏检修正（影响 preview.6–preview.8 的包）：“迭代器不含对象指针”的判断对模板实例只看模板参数，不看自身存储，`BRepGraph_Iterator<…>`（preview.6 起）、`NCollection_TListIterator<…>`、`NCollection_ForwardRangeIterator<…>`、`NCollection_Iterator<…>`（preview.7 起）被当作独立值，容器释放后继续使用会访问已释放的内存。现在按自身存储判断，改为借用视图（约 79 处构造从 `new X(容器)` 改为 `X.Create(容器)`）。旧包中使用这些迭代器时，调用方须保证容器未释放。
10. 借用视图的接收者可以是引用计数对象（登记到该 Handle 代理）；借用视图工厂的指针参数由登记保活，不再待办；唯一的对象指针参数不再按“对象可能保存自己”拦截。
11. 声明了复制构造但没有可达实现的值类型不再视为可复制（Linux 的 `step::parser::basic_symbol<by_kind>`，Windows 上已整体排除）。
12. Linux 的 `va_list` 参数（`__va_list_tag *`）经 `__builtin_va_list` 转换。

最终离线计划 dg87m（非生产证据）：候选 184531，发射 177087（比 p86 多 3703），未完成 1857，没有丢失成员；25 个模块 SWIG 与语法检查 0 错误，全部托管项目 0 错误（12 个警告），消费程序连同 4 个新用例（`d179-container-base-instance`、`d179-default-hash-key`、`d179-member-template-iterator`、`d179-inline-outer-view`）编译 0 错误、0 警告（随后在 cp87-01 通过）；25 个桥接以生产参数编译并链接 0 错误。生产构建 p87（w85，preview.9，重放 p76 AST）打包成功：SWIG、原生、托管各 177087，排除 7444（C++ 不可调用 1362、模板本身成员 4225、待办 1857），ABI `F117DD40…`，与离线计划 dg87m 一致。cp87-01 passed_local_matrix_only：两种部署各 77/77、负面 7/7、PATH 不变、运行归因成员 288。与 p86 比较：公开签名删除 182、新增 4488；删除项是模板迭代器的公有构造（改为 `Create`）、`BRepSweep_Iterator` 的复制构造，以及 `NCollection_DynamicArray<TopoDS_Shape>` 从 Modeling 程序集移到 Topology 程序集。包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.9-p87`（哈希一致）。Linux lp21 的诊断副本（preview.8 代码，越过整数转换、`va_list`、STEP 复制构造三处错误）24 个桥接全部编译并链接，STEP 以放宽未解析符号方式链接；第五批未在 Linux 检查。开发版本升为 `8.0.1-preview.9`（D178；规格书不含预览编号，Word 副本不变）。GLES g68（同一代码，全量解析）打包成功：候选 184090，SWIG、native、托管各 176698，排除 7392（C++ 不可调用 1342、模板本身成员 4225、待办 1825），ABI `99D2905D…`；c68-01 passed_local_matrix_only，两种部署各 77/77、负面 7/7、PATH 不变；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.9-gles-g68`（哈希一致）。Linux lp22（同一代码的副本）原生编译失败：`NCollection_OccAllocator<T>::deallocate` 的指针在 Itanium 符号里被误判为嵌套类型（Foundation、Mesh、Modeling 共 5 处）；诊断副本越过后 STEP 链接缺 `basic_symbol<by_kind>` 的复制构造（`symbol_type` 的隐式复制）。两处都已在生成器修正，preview.9 不产出 Linux 包。生成器单测 691 项，2 项平台跳过。

**第六批（preview.10；以下全部是离线诊断，不是生产证据）**：
1. `auto_rvalue_constructors`：移动构造与移动赋值。可复制类型传临时副本（原有名称不变，移动形式为 `CreateOverload`）；只能移动的类型真正移动，`BorrowedDependents.MoveFrom` 使旧代理的视图失效，并把旧代理依赖的对象转给新代理。不可复制类型的赋值返回 void。
2. `auto_handle_bases`、`auto_shared_containers`：派生自 `opencascade::handle<T>` 的类是普通值（`AsHandle()`；原生 `Handle_X` 类的代理名为 `NativeHandle_X`）；`NCollection_Shared` 的元素用 `CopyContainer`/`AssignContainer` 整体复制或替换。
3. `auto_text_arguments`：const 字符串流、u16string_view（构造函数里含 string_view）参数用托管字符串传入；字符串视图和字符串流结果立即复制。
4. `auto_borrowed_references`：不可复制对象的引用返回不拥有对象的代理，登记到接收者；只能移动的按值结果直接构造在新代理里。
5. 容器族增加 `std::pair`、`std::array`、`std::complex`、`std::bitset`。
6. `auto_canonical_spellings`、`auto_instance_member_classes`（`canonical_spellings.py`）：派生探针类让编译器给出规范类型（`typename …::Type`、私有或继承的别名、`size_t` 模板参数），原始声明不改写；模板实例的公有成员类可索引；后置 `++` 的代理直接返回元素；模板参数内的指针不再被剥掉（此前 `NCollection_Map<const T *>` 被误作 `NCollection_Map<T>`）。
7. `auto_opaque_references`（用户“放开，调用方负责”的延伸）：有代理的对象指针为可空代理，接收者可能保存时登记依赖；没有代理的类型的引用、数组、函数指针引用为 `nint`；未索引目标的 Handle 以 `Standard_Transient` 返回；按引用返回的引用计数对象在计数为 0 时拒绝。`NCollection_OccAllocator::deallocate` 改收 `nint`（此前可传代理或托管数组，会误释放）。
8. `auto_retained_parent_values`：构造函数接收 `TDF_Label` 等依赖所有者的值时，新对象依赖该代理；引用计数的迭代器类放行。
9. `auto_external_bases`：vtk、std、rapidjson 等索引之外的基类只失去到该基类的转换；VTK 对象由 `New()` 创建、`Delete()` 释放；看不到完整存储的嵌套类型按借用视图处理。
10. 归类修正：类型被排除、且成员自身没有任何可用定义的，计为 C++ 不可调用（65 个左右）；构造需要未导出虚表定义的也计为 C++ 不可调用；流捕获不再丢掉其他参数的映射；只能移动类型的移动构造不再被当作“复制构造失败”。

诊断：dg88f 重新索引（重放 p76 AST），dg88l 候选 184685，发射 178794，未完成 194（C++ 不可调用 1410、模板本身成员 4287），没有丢失成员；改动的公开签名只有 `deallocate`、`Standard_Mutex::Sentry(Standard_Mutex *)`、`RWGltf_GltfMaterialMap` 的几个指针参数和一个迭代器。dg88i、dg88j 的 SWIG 25/25，dg88j 的语法错误只有 `Poly_MakeLoops` 的 `Link`，已修；dg88l 语法只有一处受保护嵌套类错误，已修；最终计划 dg88n（索引 dg88f）：候选 184685，发射 178792，未完成 196，25 个模块 SWIG 与语法检查 0 错误，托管项目 0 错误（14 个警告），消费程序连同 9 个新用例（`d179-move-constructor-of-copy`、`d179-move-only-object`、`d179-text-stream-argument`、`d179-string-view-constructor-and-result`、`d179-std-values`、`d179-shared-container`、`d179-postfix-increment-value`、`d179-non-owning-reference`、`d179-vtk-object`）编译 0 错误、0 警告，未运行；25 个桥接编译 0 错误，24 个链接成功，Foundation 缺 `TCollection_ExtendedString` 的私有 `allocate`/`reallocate`（它们不在 DLL 导出里，u16string_view 的构造、赋值、追加 4 个内联成员在 Windows 上任何 C++ 程序都无法链接，已记入 `native-linkage.json`，计为 C++ 不可调用；Linux 上可用）。复查 dg88o：发射 178788、未完成 196，Foundation 编译并链接成功，即 25 个桥接全部可链接。Linux lp23（preview.10，全量解析）打包成功：候选 184151，SWIG、native、托管各 178658，排除 5493（C++ 不可调用 1038、模板本身成员 4293、待办 162），ABI `4879F6F3…`，9 个包；lp23 是第六批的第一个生产构建；其后用户要求“现在的跑完就先停下”而暂停，说“继续”后恢复。lc23-01 passed_local_matrix_only：两种部署各 84/84（含 9 个新用例）、负面 7/7；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.10-linux-lp23`（哈希一致）。桌面 p88（w86，同一源码，重放 p76 AST）打包成功：候选 184685，SWIG、native、托管各 178788，排除 5897（C++ 不可调用 1414、模板本身成员 4287、待办 196），ABI `66A8CF94…`，与离线计划 dg88o 一致；cp88-01 passed_local_matrix_only：两种部署各 86/86、负面 7/7、PATH 不变、运行归因成员 309；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.10-p88`（哈希一致）。与 p87 比较：公开签名删除 105、新增 2432；删除项是 `deallocate` 的代理与数组参数、部分值类型复制构造（改为 `Create(other)`）、`NCollection_Shared` 与 TObj 迭代器的静态类型成员（原静态类并入 Handle 代理）、VTK 的 `nint New()` 等（改为代理）、误剥指针得到的 `NCollection_TListIterator<char>`，以及前述改动签名。GLES g69（同一源码，全量解析）打包成功：候选 184244，SWIG、native、托管各 178380，排除 5864（C++ 不可调用 1387、模板本身成员 4281、待办 196），ABI `D6C77887…`；c69-01 passed_local_matrix_only：两种部署各 86/86、负面 7/7、PATH 不变；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.10-gles-g69`（哈希一致）。三个平台的 preview.10 使用同一源码。 没有可达实现的复制构造现在沿基类和成员传递。开发版本升为 `8.0.1-preview.10`（D178）。生成器单测 717 项，2 项平台跳过。

**第七批（preview.11；以下全部是离线诊断，不是生产证据）**：
1. `auto_global_lifetimes`：类自带分配函数且没有普通 delete 的，用 `::new` 与显式析构加全局释放；没有可达析构的类和非公开析构的类是只读寿命的视图，代理从不析构（可构造的对象由调用方或 OCCT 自己释放）。自带分配函数的 Handle 类经派生类 `GloballyAllocated<T>` 构造，最后一个 Handle 正常释放。类自己的 `operator delete(void *)` 收地址。
2. `auto_opaque_values`（“放开，调用方负责”的延伸）：没有代理的按值参数为对象地址或枚举数值；按值结果为 `NativeObject`（持有该 C++ 值，共享流可直接读写，其余给出地址与目标地址），登记到接收者。不能复制的字段和引用字段以不拥有对象的代理或地址读取；类型不可见的字段按地址读写。
3. 保留流引用的构造函数由代理共享该内存流；`std::initializer_list<double>` 用 `NCollection_Array1<double>`；printf 类调用收已格式化文本（原调用固定为 `"%s"`）；`Standard_Dump` 的计数可变参数用数组，最多 32 个。
4. `base_replacements`：派生自无法命名的私有模板实例的 StdLPersistent/StdPersistent 类，挂到最近的已索引祖先 `StdObjMgt_Persistent`。
5. `step::parser` 的内部类：15 个探针程序逐个链接（`reports/native-linkage-20261126`），7 个成员登记到 `native-linkage.json`（所需内部函数未从 DLL 导出），6 个没有实例化定义，其余放行。
6. 修正：自由函数和静态门面没有转发参数与结果改写（第六批起）；逐行比较 p88 与 dg89e 的同名自由函数和静态门面，包装代码没有一行改变，桌面 preview.10 的包不受影响（GLES、Linux 未逐行比较）。Handle 工厂的 C# 同签名冲突一律改用具名工厂。

诊断：dg89b（p88 索引）待办 45；dg89c 索引失败（6 条不该有的链接例外，已删）；dg89d（重新索引）候选 185150，发射 179421，待办 0（C++ 不可调用 1428、模板本身成员 4301），没有丢失成员，形式改变的只有 `Poly_CoherentTriPtr::Iterator` 与 `TDF_AttributeIterator` 的一个构造；SWIG 25/25，语法 4 处错误（Foundation、IVtk、OCAF、Rendering）已修。dg89e 复查语法 0 错误，又发现 IVtk 的 `vtkSmartPointer` 结果需要完整类型（改经 `vtkSmartPointerBase` 取地址）、未映射类型的字段读取误作 `NativeObject`（已排除）。dg89f：托管 0 错误（14 个警告）、消费程序（含 9 个新用例）编译 0 错误，25 个桥接中 24 个链接成功，STEP 失败：`step::parser::symbol_type` 没有自己的析构，隐式构造和析构经基类 `basic_symbol<by_kind>` 用到未导出的内部函数。修正：没有自己析构函数的派生值类跟随不可析构的基类（不可复制、不可默认构造、代理从不析构），新增单测。dg89g（dg89d 索引）：语法、托管、消费程序编译 0 错误；与 dg89f 相比只有 STEP 的桥接代码改变，STEP 链接成功，25/25。生产 Linux lp24 生成失败（日志保留在 `/opt/occtwrap/work/lp24/workspace/reports/runs/lp24/generation.log`）：`BRepMeshData_Curve/Edge/Face/PCurve/Wire` 自己的 `operator delete(void *)` 生成了不透明的 `SWIGTYPE_p_void`（15 处），被生成面检查拒绝；dg89g 的桌面 C# 中同样存在，离线诊断链此前没有扫描不透明类型。桌面 p89（w87）在生成阶段主动停止。修正：该参数改为 `NativeAddress`，C++ 内以 `reinterpret_cast<void *>` 传入，新增单测。dg89h：全部 C# 中不透明类型 0，语法、托管、消费程序编译 0 错误，Mesh 链接成功。重跑桌面 p90（w88）、Linux lp25，GLES g70 用修正后的源码重新准备（此前未运行）。离线诊断链此后同时扫描 `SWIGTYPE_`。桌面 p90（w88，重放 p76 AST）打包成功：候选 185150，SWIG、native、托管各 179421，排除 5729（C++ 不可调用 1428、模板本身成员 4301、待办 0），ABI `95E5EF5E…`，与离线计划 dg89h 一致。cp90-01 failed：93/95，`d179-shared-file-stream` 与 `d179-opaque-iterator-value` 预期 `InvalidOperationException`，实际按既有统一规则（`std::logic_error` → `ApplicationException`）抛出；包无误，改的是这两个用例的预期。cp90-02 passed_local_matrix_only：两种部署各 95/95（含 39 个 D179 用例）、负面 7/7、PATH 不变、运行归因成员 342；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.11-p90`（哈希一致）。与 p88 比较：公开签名删除 9、新增 898；删除项为 `BinTools_OStream`、`VrmlData_InBuffer` 等不可复制类的复制构造签名与 `Poly_CoherentTriPtr::Remove` 的指针形式（改为地址或保留流的形式）。Linux lp25 原生编译失败（Foundation 28 处 `FromAddress<_Ios_Openmode>`：libstdc++ 把 `std::ios_base::openmode` 记为不带命名空间的实现枚举）；已改为补上 `std::` 限定并新增单测，lp25 的诊断副本（`wsl_diag_native.sh`，同一替换）以 `-k 0` 检查全部桥接：0 错误，24 个桥接全部编译并链接（Linux 无 D3DHost）。Linux lp26（含该修正）打包成功：候选 184616，SWIG、native、托管各 179268，排除 5348（C++ 不可调用 1039、模板本身成员 4307、待办 2），ABI `6F7EAE1C…`；lc26-01 passed_local_matrix_only：两种部署各 93/93、负面 7/7；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.11-linux-lp26`（哈希一致）。Linux 待办 2 个（桌面为 0）：`BRepMesh_MeshTool::EraseTriangles`（参数判为裸 `Standard_Transient` 对象）与 `LDOM_XmlReader::ReadRecord`（流可能被 `LDOM_OSStream` 留存），留待下一批。修正后的源码用 p88 索引重新发射桌面计划（dg89i），与修正前的 dg89h 比较：除路径外接口文件与计划逐字节相同，因此 p90 与修正后的源码给出相同的桌面输出（GLES 同为 MSVC，未单独比较）。GLES g70（与 p90 同一源码，全量解析）打包成功：候选 184709，SWIG、native、托管各 179013，排除 5696（C++ 不可调用 1401、模板本身成员 4295、待办 0），ABI `1AD3B14D…`。c70-01 主动停止（矩阵脚本用了 g70 工作副本里修正预期之前的消费用例）；c70-02（作者目录的消费源码，与 cp90-02 相同）passed_local_matrix_only：两种部署各 95/95、负面 7/7、PATH 不变、运行归因成员 342；包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.11-gles-g70`（哈希一致）。三个平台的 preview.11 均通过本机矩阵；开发版本升为 `8.0.1-preview.12`（D178）。

**第八批（FULL-04 运行证据，preview.12）**：cp90-02 的运行归因按模块统计后，Cascade、D3DHost、Draw、Express（表达式库 Expr/ExprIntrp）、GLTF、IGES、MeshVS、OBJ、PLY、STL、TObj 共 11 个模块没有任何运行成员。新增 `ModuleRuntimeCases.cs`（11 个用例，只改消费程序，直接以 preview.11 的包验证）：STL、IGES、OBJ、GLTF 写出后读回并核对拓扑与尺寸，PLY 只写（OCCT 无 PLY 读取），Cascade 用 BRep 提供者往返，TObj、MeshVS、表达式、Draw、D3DHost（只在包含该程序集的桌面包中）调用真实对象。cp90-03 failed：消费程序编译错误（可空引用警告视为错误）。cp90-04 failed：101/104，其中 OBJ 读回尺寸为 1000 倍（OCCT 的 OBJ 提供者以毫米写出、按米读入，文件没有单位）、TObj 稀疏数组的值须 ≥1（用例写了 -7），以及 Draw 用例使进程直接结束：`~Draw_Interpretor` 调用 `Tcl_Exit(0)`，代理在 Dispose 时运行析构即终止进程；`Draw::GetInterpretor()` 的结果也是一份拥有的副本，释放时同样终止进程。preview.11 及更早的包中，任何 `Draw_Interpretor` 代理都不可释放或被回收。修正（preview.12，配置 `process_terminating_destructors`）：此类代理从不运行析构、不可复制（引用结果因此为不拥有对象的视图），构造出的解释器在进程内保留，新增单测。消费用例改为：OBJ 接受单位换算（尺寸比例不变）、TObj 用正值、Draw 改用 `Draw_Number` 与 `DBRep_DrawableShape`（解释器用例待 preview.12 的包）。OCCT 源码中其余结束进程的调用都在显式的退出类命令里，不在析构中。生成器单测 734 项。以修正后的用例验证 preview.11 的现有包（均 passed_local_matrix_only，负面 7/7）：桌面 cp90-05 两种部署各 106/106、PATH 不变、运行归因成员 393（原 342）；GLES c70-03 两种部署各 106/106、运行归因成员 391；Linux lc26-02 两种部署各 103/103（无 D3DHost 用例）。按模块统计，桌面 25 个、GLES 与 Linux 各 24 个模块都有运行证据（GLES、Linux 无 D3DHost）。这只是每模块至少有运行证据，各模块被调用的成员仍是少数（例如 IGES 6/21818），FULL-04 未完成。Linux 的 2 个待办在 Windows 上计为 C++ 不可调用（未从 DLL 导出），在 Linux 上默认导出因而可调用，暴露出容器别名引用与流留存判定的缺口，需在 Linux 生成流程中诊断。Linux 诊断（ldg-a/ldg-b，作者生成器加日志重跑 lp26 的 emit）：`EraseTriangles` 的参数规范拼写为 `const NCollection_Shared<NCollection_PackedMap<int>> &`，借用规则的引用目标不接受模板实例名；修正为借用规则另用 `_instance_reference_target`（其余用到 `_reference_target` 的判定不变），ldg-b 中该成员放行，Linux 待办 1。`ReadRecord` 的输出流参数 `LDOM_OSStream` 持有按值的 `LDOM_SBuffer`，后者有两个指向未索引私有结构 `LDOM_StringElem` 的指针，无法证明不留存输入流，保持待办；曾尝试“只有标准流基类可存流即放行”的规则，因上述指针仍不适用，且桌面计划无任何变化，已撤回。另：不可析构类的引用结果改为不拥有对象的代理（`Draw.GetInterpretor()`、`DDF::ReturnLabel` 等不再只返回地址），按值结果仍拒绝。桌面诊断 dg90a（p90 索引加新配置）：成员计入无变化，Draw.i 中 `Draw_Interpretor` 的析构为空、登记为不可析构、原按值复制的引用结果不再复制。dg90b（完整诊断链：SWIG、语法、托管、消费程序编译、链接）因用户要求重启电脑而主动停止，未得出结果；重启后以 dg90c 重跑：候选 185150，发射 179421，待办 0，计入无变化，SWIG 与语法 0 错误，托管 0 错误（14 个警告），无不透明类型，`Draw.GetInterpretor()` 返回不拥有对象的代理；消费程序首次编译 1 处错误（用例方法名 `Draw` 遮蔽 `Draw` 类，已改名）后 0 错误；25 个桥接全部链接成功。生产构建 preview.12（同一源码）：桌面 p91（w89，重放 p76 AST）候选 185150，SWIG、native、托管各 179421，待办 0，ABI `236FE8E9…`；GLES g71（复用 g60）候选 184709，各 179013，待办 0，ABI `E4D1DECE…`；Linux lp27（复用 lp03）候选 184616，各 179269，待办 1（`LDOM_XmlReader::ReadRecord`），ABI `E62C71DD…`。与 p90 比较公开签名删除 2、新增 1：`Draw_Interpretor` 的复制构造去掉，`step_parser_context.lookahead()` 由地址改为不拥有对象的代理。矩阵均 passed_local_matrix_only、负面 7/7：cp91-01 两种部署各 107/107、PATH 不变、运行归因成员 399；c71-01 两种部署各 107/107、PATH 不变、运行归因成员 397；lc27-01 两种部署各 104/104。`full04-draw-tcl-interpreter-is-never-destroyed` 在三个平台通过（释放后后续用例照常运行）。三个平台每个模块都有运行证据。包在 `feeds\8.0.1-preview.12-p91`、`-gles-g71`、`-linux-lp27`（哈希一致）。开发版本升为 `8.0.1-preview.13`（D178）。

**第九批（FULL-04 运行覆盖，preview.13）**：用户确认“按类别做，不追求逐个成员 100%”，分三步。
1. 构造—释放扫描（`SweepCases.cs`）：反射枚举全部托管程序集中可无参构造的代理（值类型无参构造、Handle 的无参 `Create()`），每个类型构造后释放两次（检查幂等），再构造一个交给终结器释放；在子进程中运行，崩溃、退出或 90 秒无进展时记下该类型并从下一个继续；托管异常记录但不算失败；子进程的成员追踪合入该用例的运行归因。在 preview.12 的桌面包上（cp91-02 起）扫描 4669 个类型；运行归因成员从 399 增至 3488。cp91-04 的自包含部署、cp91-05 起的框架依赖部署都发现 `Handle_XBRepMesh_Factory.Create()` 使进程以堆损坏（0xC0000374）结束：OCCT 的构造函数把 `this` 经临时 Handle 交给 `RegisterFactory`，同名工厂（TKXMesh 加载时已注册）存在时临时 Handle 释放最后一个引用，对象在自己的构造函数中被删除，任何调用都是未定义行为。新增配置 `defective_members`（按签名登记 OCCT 自身缺陷，原因前缀 `OCCT 8.0.1 defect:`，计为 C++ 不可调用）并登记该构造；`BRepMesh_IncrementalMeshFactory` 同样注册 `this` 但为优先注册、表中保留 Handle，不受影响。新增单测，生成器单测 738 项。
2. 按策略的运行用例（`RuleRuntimeCases.cs`，14 个）：按生成计划中成员的策略键统计 cp91-04 的运行证据，补上没有证据的类别：类自带分配函数（原始存储、放置）、手动引用计数（`BeginManualLifetime` 转移唯一 Handle）、`This()`、返回自身的驱动、同一输出流结果与值引用结果、缓冲视图（只读、写入、随所有者失效）、分配器存储、模板特化转换构造与语义适配器、异常类型文本、留存的 UTF-8 符号、数组字段元素、动态数组 `Resize`、`TDF_DataSet::Roots` 与显式默认实参、参数向量。首次失败均为用例的预期写错（异常类型、Handle 转移语义），已改。
3. 模块工作流（`WorkflowCases.cs`，5 个）：Draw 全局解释器加载 DBRep 与 BRepTest 命令后执行 `box`、`nbshapes`（DBRep 的命令依赖全局解释器，自建解释器会报 “No call for Draw_Interpretor::Init()”）、VRML 写出读回、布尔差运算体积、OCAF XML 保存读回、表达式求导求值。
验证（preview.12 的桌面包，只改消费程序）：cp91-02 至 cp91-08 逐次修正；cp91-08 的框架依赖部署 126/127，唯一失败为上述 `XBRepMesh_Factory` 扫描项（修正在 preview.13）。preview.13 生产构建（同一源码）：桌面 p92（w90）各 179420、待办 0，ABI `FC7CBD02…`；GLES g72 各 179012、待办 0，ABI `C9570BB6…`；Linux lp28 各 179268、待办 1，ABI `A4EFF3C9…`（各比 preview.12 少 1 个成员，即登记的构造）。Linux lc28-01 passed_local_matrix_only：两种部署各 124/124、负面 7/7，扫描 4693 个类型、1 个托管异常（无显示服务器时 `Aspect_DisplayConnection` 连接失败）、无崩溃，追踪成员 3906。桌面 cp92-03、GLES c72-03 failed：两种部署中扫描仍在 `Handle_XBRepMesh_Factory.Create()` 处堆损坏。原因：登记的缺陷只排除显式构造，生成器在“无已放行的无参构造”时为隐式默认构造补 `Create()` 的兜底又把它生成出来。修正：登记的缺陷若为无参构造，同时把该类标为不可默认构造（值类型与 Handle 的兜底都不再生成），新增单测（739 项）；离线 dg92a（p92 索引）中只有 Mesh.i 改变、成员计入无变化。Linux 的 glibc 堆没有察觉同一缺陷造成的损坏。另有两次无效尝试：生成矩阵脚本时路径替换失败，cp92-01 与 c72-01 实际测的是 p91（preview.12），cp92-02 发现后主动停止；改用参数化的 `run_cpx.sh` 并打印所测构建。ABI 因修正改变，开发版本升为 `8.0.1-preview.14`（D178），三个平台重新构建。preview.14（同一源码）：桌面 p93（w91）各 179420、待办 0，ABI `10EF0F29…`；GLES g73 各 179012、待办 0，ABI `296B1054…`；Linux lp29 各 179268、待办 1，ABI `5B5AB487…`。与 p91 比较公开签名只删除 `Handle_XBRepMesh_Factory.Create()`。矩阵均 passed_local_matrix_only、负面 7/7：cp93-01 两种部署各 127/127、PATH 不变、扫描 4668 个类型无崩溃无异常、运行归因成员 3546；c73-01 两种部署各 127/127、PATH 不变、扫描 4660 个类型、运行归因成员 3540；lc29-01 两种部署各 124/124、扫描 4692 个类型（1 个无显示服务器的托管异常）、追踪成员 3906。三个平台每个模块都有运行证据。包在 `feeds\8.0.1-preview.14-p93`、`-gles-g73`、`-linux-lp29`（哈希一致）。开发版本升为 `8.0.1-preview.15`（D178）。FULL-04 仍未完成：扫描只覆盖可无参创建的类型，需要实参才能构造的类型与多数成员还没有运行证据。

**第十批（FULL-04 扩展扫描与全量分母，2026-11-30）**：
1. 扫描第 2 步：凡参数都能合成的构造与 Handle `Create(...)` 都调用并释放（整数 1、浮点 1.0、布尔 true、字符串 "occt"、枚举的第一个值；形状类参数取一个盒子的 Shape/Solid/Shell/Face/Wire/Edge/Vertex，`TDF_Label` 取新数据框架中的标签；其余代理取默认实例）。首次尝试 cp93-02 也在默认对象上调用全部无参方法，结果 600 秒的矩阵时限内只跑到第 15935 个目标，336 次进程结束几乎都是 OCCT 前提条件（空容器的 `First()`、末端迭代器解引用等，OCCT 发布版不检查）；该步因此移出扫描，矩阵时限默认改为 3600 秒（`Test-ProductionConsumers.ps1`、`unix_consumers.py`）。默认实例作参数时的进程结束计为 OCCT 前提条件（空形状、空标签、未初始化的适配器）；参数全部有效时的进程结束要逐条复查。cp93-03：参数全部有效的 2082 个目标中只有 `IntPatch_PrmPrmIntersection_T3Bits(1)` 结束进程：OCCT 要求 size³ ≥ 32，size 为 1 时构造函数分配 `int[0]` 后 do-while 写入 `p[-1]`，登记为已复查的 OCCT 前提条件。
2. 结果（preview.14 的包，只改消费程序与矩阵驱动；均 passed_local_matrix_only、负面 7/7）：cp93-04 两种部署各 127/127、PATH 不变，扫描 12169 个目标（创建 4668 无故障；带参 7501，其中前提条件 147、已复查 1），运行归因成员 5979（原 3546）；c73-02 两种部署各 127/127、扫描 12157 个、运行归因成员 5838；lc29-02 两种部署各 124/124、扫描 12220 个、前提条件 153、已复查 1。
3. 全量分母（`reports/full-denominator-20261130`）：`adm/MODULES` 74 个 toolkit 与 `PACKAGES.cmake` 75 个（多 `TKHelix`）的并集为 75 个 toolkit、410 个包；三份配置均无重复认领、无不存在的 toolkit；各配置未认领的只有另一渲染后端或 Windows 专用部分（桌面：OpenGL ES 两个；GLES：桌面 OpenGL、D3DHost、`TKIVtkDraw`；Linux：D3DHost、OpenGL ES），三份配置合起来 75 个 toolkit 全部认领。认领 toolkit 的包中，公开头文件除 `.lxx`（由 `.hxx` 包含）与 4 个按规则排除的基础设施头外全部进入索引：桌面只缺 GLES 专用的 `OpenGl_GLESExtensions.hxx`，GLES 不缺，Linux 缺 5 个平台专用头（`OSD_WNT`、`WNT_Dword`、`Cocoa_*`、`OpenGl_GLESExtensions`）。FULL-04 仍未完成：大部分成员（如需要特定上下文的算法与查询）没有运行证据。消费程序新增 `full04-draw-tcl-interpreter-is-never-destroyed`（只适用于 preview.12：在 preview.11 的包上会使进程结束，因此不再用当前源码重跑 preview.11 的矩阵）。

**第十一批（FULL-04 扫描第 3 步与析构别名，preview.15，2026-11-30）**：
1. 扫描第 3 步：每个类型用第一个参数全部有效的构造（第 1、2 步已成功者）建立对象，依次调用其全部无参实例方法（`Dispose`、`Finalize` 等生命周期方法除外），每个调用一个目标，进程结束时与前两步同样续跑。cp93-05（preview.14 的桌面包，只改消费程序）：24695 个目标，方法 12526 个，其中通过 11647、托管异常 505、对象构造失败 116、进程结束 258。258 个逐条阅读 OCCT 源码，除下条外都是 OCCT 发布版不检查的状态前提：空容器的 `First/Last`、未设几何与参数时的曲线曲面性质、未 Init 或越过末端的遍历器、算法未运行或数据未设时取结果、对象尚无绘制属性或交互上下文时读写呈现属性、对象缺少所需内容（无会话、模型、已知单位、当前路径、命名形状、准则、脊线边、曲线或面）。这些按类别登记为已复查（`SweepCases.cs` 的 `ReviewedStates`，以“方法|类型|成员”键的正则匹配）；未匹配的进程结束使用例失败。
2. 唯一的真实问题：OCCT 8.0.1 中 32 个类的 `Destroy()` 是析构函数的别名（析构函数调用 `Destroy()`，或 `Destroy()` 就是析构的全部实现；`reports/destructor-aliases-20261130` 逐个列出源码位置）。托管端调用后 `Dispose()` 再运行一次，`HLRBRep_Data` 与 Windows 上的 `OSD_SharedLibrary` 因此重复释放。新增配置 `destructor_aliases`（三份生产配置相同，32 个签名），原因前缀 `OCCT 8.0.1 destructor alias:`，计为 C++ 不可调用：释放由 `Dispose()` 进行一次。新增单测，生成器单测 740 项，2 项平台跳过。
3. ABI 因此改变，版本为 `8.0.1-preview.15`（D178）。三平台重新构建：桌面 p94（w92）、GLES g74、Linux lp30 均成功打包。与 p93 比较公开 C# API：只删除 36 个 `Destroy()`（32 个登记签名，另 4 个是派生 Handle 代理继承的转发：IGES、STEP 的模型与读取数据类继承 `Interface_InterfaceModel`、`Interface_FileReaderData` 的 `Destroy()`），无新增。
4. 首轮矩阵：cp94-01（p94）与 c74-01（g74）passed_local_matrix_only，两种部署各 127/127、负面 7/7、PATH 不变；扫描分别为 24682、24670 个目标，方法第 3 步的进程结束（桌面 256 个）全部属于已复查类别，没有 `Destroy()`；运行归因成员分别为 9582、9584，每个模块都有证据。lc30-01 的两种部署各 123/124：扫描发现一个未复查的进程结束 `OSD_SharedLibrary.DlClose()`（以 "occt" 构造但未打开，退出码 139）。OCCT 的 POSIX 分支直接 `dlclose(myHandle)`，句柄为空时 glibc 解引用空指针（Windows 分支为 `FreeLibrary(NULL)`，只返回错误），OCCT 注释也说明未打开时结果未定义；登记为已复查的状态前提。
5. 矩阵驱动缺陷：lc30-01 的用例失败，矩阵却记为 passed_local_matrix_only。消费程序返回 1 之后，进程退出时 Draw 全局解释器的析构函数调用 `Tcl_Exit(0)`（`Draw_Interpretor.cxx` 501–525 行），把退出码改为 0，驱动只看退出码。自第九批的 Draw 全局解释器用例起，两个驱动都可能如此。修正：`unix_consumers.py` 与 `Test-ProductionConsumers.ps1` 在部署运行后读取 results.json，任何用例不是 passed（或没有用例）即失败，并列出失败用例。lc28-01、lc29-01、lc29-02 及之后的 Windows 矩阵都是按 results.json 的用例数报告的（全部通过），没有被掩盖的失败。lc30-01 记为 failed（按用例）。以同一批包重跑（新驱动、新复查类别）：cp94-02、c74-02 两种部署各 127/127，lc30-02 各 124/124，负面均 7/7，Windows PATH 不变；扫描 24682、24670、24780 个目标，参数有效的进程结束全部已复查。p94 179384、g74 178976、lp30 179232 个成员（各比 preview.14 少 36），待办 0/0/1，ABI `44030AE8…`、`6DE210A4…`、`56E1FF2F…`。包在 `feeds\8.0.1-preview.15-p94`、`-gles-g74`、`-linux-lp30`（哈希一致）。开发版本升为 `8.0.1-preview.16`（D178）。FULL-04 仍未完成：大部分成员没有运行证据。

**第十二批（FULL-04 扫描第 4 步与作用域绑定类型，preview.16，2026-12-01）**：用户说“Do step 4”。
1. 扫描第 4 步：在第 3 步的同一批对象上（每个类型第一个参数全部有效的构造），调用该类型声明的、参数都能按第 2 步合成的每个公开实例方法，每次调用用一个新对象、计一个目标。参数全部有效（基本类型、字符串、枚举、盒子的子形状与 `TDF_Label` 夹具）时，进程结束要逐条复查；含默认代理参数时计为 OCCT 前提条件。子进程的标准输入关闭（读控制台的成员读到输入结束），工作目录在扫描目录内，以 "occt" 命名的文件不会写到别处。桌面新增约 1.2 万个目标，共 36764 个。
2. 分诊 cp94-03（preview.15 的桌面包，只改消费程序）：failed。第 4 步 12084 个调用中通过 9336、托管异常 1832、进程结束 785、对象构造失败 131；参数有效的进程结束 674 个，逐条读 OCCT 源码（`SweepCases.cs` 的 `ReviewedStates` 按类别登记原因与源码位置）：空 `NCollection_DynamicArray` 以索引 1 取值（`Value`、`operator()` 为 noexcept 且不检查，528 个，含以其为存储的 `Interface_ParamList`、`BRepExtrema`、`BRepMeshData_Model`）；空 `NCollection_LinearVector` 的 `operator()`/`[]`；未加入任何轮廓就按序号查询倒角与圆角；算法未运行就取结果（填充误差、`ConstrainedFilling`、`BiTgte_Blend`、`HLR`、`SplitSurfaceAngle`）；对象缺少所需内容（`ChFiDS_*Spine`、`CorrectedFrenet`、`LProps` 未设曲线曲面等）；`Units_Measurement` 的未知单位；`BRepCheck_Edge/Face.Init` 以其他类型的子形状调用（`Minimum()` 不经检查把 TShape 转成 `BRep_TEdge`/`BRep_TFace`）；`TObj_Partition.Clone` 的标签不在 `TDocStd_Document` 中。其中 3 组是 OCCT 自身缺陷，已核对源码：`AIS_*`/`PrsDim_*`/`StdSelect_Shape.PolygonOffsets` 的 `HasPolygonOffsets` 判断取反（`PrsMgr_PresentableObject.cxx` 751–762 行）；`Interface_BitMap` 的 `FlagName`/`RemoveFlag`/`SetFlagName` 在范围检查中读取空的 `thenames`（157 行）；`XSControl_Reader.PrintStatsTransfer` 先调用 `TP->Messenger()` 再判 `TP.IsNull()`（`XSControl_TransferReader.cxx` 1488 行）。`Units_Measurement` 一组的空记号是推断，未经词法分析器逐步追踪。
3. 静默内存损坏：分诊时 `NCollection_PackedMap.Contains`（参数无效的目标）处的堆损坏单独运行不复现。对子进程的目标区间二分（`count` 参数只跑指定个数），定位到更早的 `NCollection_LinearVector` 越界写：容量 1 的空向量以索引 1 写入不结束进程，损坏在后续目标中出现，故障被记到别的成员上。机制：进程结束的目标在新子进程中单独重跑（最多 3 次，应对不是每次都结束进程的未定义行为），单独复现记为 `reproduced`，子进程的第一个目标记为 `first_in_child`（无需重跑），单独 3 次都不复现记为 `not_reproduced`，一律使用例失败；已复查会越界的成员（`RunAlone`）从一开始就在自己的子进程中运行，子进程在其前后让出。sweep.json 版本 4 记录每个故障的 `alone` 与 `child_start`。
4. cp94-04（同一批包，新机制）：failed，目标 36766、子进程 2538。单独不复现 3 个，逐个定位：`Standard_ErrorHandler` 的复制构造（见第 5 条，真实的包装层问题）；`BRepCheck_Edge.Init(TopoDS_Shape)`（同一未定义行为在区间内 2/3、单独 3/3 结束进程，单独只试一次时偶然未复现，因此改为最多 3 次）；`LinearVector` 的 `OperatorCallMutable` 是子进程的第一个目标（改为 `first_in_child`，不重跑）。`BRepCheck_Edge/Face.Init` 加入复查类别。
5. 包装层问题：`Standard_ErrorHandler` 的构造函数把对象压入 thread_local 的处理器链，析构函数把它摘下（`Standard_ErrorHandler.cxx`）；C# 代理可在任意顺序或终结器线程释放，留下悬空的链表头，复制出的对象从未入链却会摘除其上的所有处理器。新增配置 `scope_bound_types`（三份生产配置相同，现仅此一类）：该类不再生成任何构造（原因前缀 `OCCT 8.0.1 scope-bound type:`，计为 C++ 不可调用），同时标为不可默认构造、不可复制，静态成员（如 `IsInTryBlock`）保留。新增单测，生成器单测 741 项，2 项平台跳过。
6. ABI 因此改变，版本为 `8.0.1-preview.16`（D178）。三平台重新构建：桌面 p95（w93，复用 w54 的 OCCT、重放 p76 的 AST）、GLES g75（复用 g60）、Linux lp31（复用 lp03）均成功打包：成员 179383、178975、179231（各比 preview.15 少 1，即显式无参构造；复制构造为隐式，不在分母中），待办 0/0/1，ABI `BC4CAEFC…`、`82B92AD9…`、`E7993353…`。与 p94 比较托管成员只删除 `Standard_ErrorHandler` 的构造，无新增；生成的 C# 中两个构造都已消失。
7. 矩阵：cp95-01、c75-01 passed_local_matrix_only，两种部署各 127/127、负面 7/7、PATH 不变；扫描 36764、36752 个目标，参数有效的进程结束全部已复查，没有 `not_reproduced`（桌面单独复现 421、子进程首个 767）；运行归因成员 13584、13583（preview.15 为 9582），每个模块都有证据。
8. Linux：lc31-01（lp31 的包）failed：目标 36952、子进程 1833，第 4 步调用通过 9407、托管异常 1832、进程结束 805、对象构造失败 130；单独不复现 1 个，即 `ViewerTest_CmdParser.GetOptionNameByKey`（只在 Linux 导出）：解析器只含键 0 的帮助选项，合成的键 1 越过其存储，`ViewerTest_CmdParser.cxx` 182 行不检查地索引 `std::vector` 并复制该处的字符串；在扫描子进程中结束进程，单独运行时抛出 `bad_alloc` 或 `length_error`，结果取决于先前目标在该内存中留下的内容。登记为已复查并加入 `RunAlone`，用同一批包重跑 lc31-02：passed_local_matrix_only，两种部署各 124/124、负面 7/7；扫描 36952 个目标、子进程 1831，参数有效的进程结束全部已复查，没有 `not_reproduced`（框架依赖部署单独复现 444、子进程首个 776）。包在 `feeds\8.0.1-preview.16-p95`、`-gles-g75`、`-linux-lp31`（哈希一致）。开发版本升为 `8.0.1-preview.17`（D178）。FULL-04 仍未完成：静态方法、参数需要特定上下文的成员与算法的有效输入尚无运行证据。

**第十三批（FULL-04 扫描第 5 步：静态方法，preview.16，2026-12-01）**：用户对“要继续做 FULL-04 的静态方法部分吗？”答“Continue”。
1. 扫描第 5 步：OCCT 类（含静态函数类）的每个公开静态方法，参数都能按第 2 步合成时调用一次；不含第 1、2 步已用的 `Create` 形式与包装层自身的分配、引用计数和运行时成员（`*Allocation`、`*MemoryOperations`、`*ReferenceOperations`、`OcctRuntime`、`OcctWrapper*`）。分类同第 4 步。第 5 步排在最后，第 1–4 步的序号保持可比。桌面新增 18845 个目标，共 55609。
2. 分诊 cp95-02（p95 的包，只改消费程序）：failed。第 5 步通过 17597、托管异常 941、进程结束 303、超时 4；288 个是默认代理参数的前提条件，17 个参数有效的故障逐条读 OCCT 源码登记（`SweepCases.cs` 的 `ReviewedStates`）：XSDRAW 会话函数在 `LoadSession` 之前（会话 pilot 为空，`GetList()` 读 std::cin 到结束后无限递归，XSDRAW.cxx 58、225–227、351–372 行）；`OSD_OpenFile` 的无效 fopen 模式触发 MSVC 无效参数处理（OSD_OpenFile.cxx 89 行）；`ViewerTest.PickShape(s)` 在已开窗口时于事件循环中等待拾取；`ViewerTest.ViewerInit` 需要已登记的驱动工厂或 Draw 全局解释器；`UnitsAPI.AnyFromLS` 未知单位的空量纲、`BOPTools_AlgoTools.IsHole` 类型不符的未检查转换、`TNaming.SubstituteSShape` 未检查的 `FindAttribute` 结果。OCCT 缺陷：`Units.DictionaryOfUnits(true)` 在已建过字典的进程中重建不结束（单独 1 秒通过，未逐步追踪）。`PickShape(s)`、`ViewerInit`、`DictionaryOfUnits(Boolean)` 单独运行。
3. 退出时析构：cp95-03、cp95-04 failed，子进程在让出位置之后以 0xC000041D 结束（目标之外）。对子进程区间二分，定位到在 `ViewerTest.GetCollectorFromContext()` 等 Draw 查看器静态成员之后进程退出时的析构；这些目标单独运行均正常。修正：扫描子进程跑完后不执行 native 退出时析构（Windows `TerminateProcess`，Linux/macOS `_exit`），退出时析构不在扫描范围内；消费程序的主进程仍正常退出。
4. 超时与内存：lc31-03 failed，消费程序 3600 秒超时（与 Windows 矩阵并行，仍在第 4 步）；两个驱动的默认超时改为 10800 秒（上限 14400）。lc31-04 failed：`BRepGraph_Tool_Shell/Wire.IsClosed`（空图与默认代理参数）的子进程占用内存约 15 GiB，被 WSL 内核 OOM 结束，矩阵中断（内核日志已归档）；之后 WSL 服务报 `Wsl/Service/E_UNEXPECTED`，lc31-05、lc31-06 在开始阶段中断（非测试结果），`wsl --shutdown` 重启 WSL VM 后恢复。修正：扫描父进程每秒检查子进程工作集，超过 4 GiB 即结束并记为 `memory_limit`（与超时一样不单独重跑），sweep.json 版本 6。Windows 上这两个目标原记为超时，现记为 `memory_limit`。
5. Linux 特有（lc31-07 failed，逐条读源码）：`PLib`、`BSplCLib`、`BSplSLib` 中以 `double&` 传平面数组首元素的成员，扫描只给一个 double，OCCT 越界读写（`PLib.RationalDerivative` 在其他目标之后以退出码 1 结束、单独不复现，即静默损坏；PLib.cxx 274–325 行）。这三类中含 `double&` 的静态成员全部单独运行；已复查的登记只覆盖每个带 `double&` 的重载都取数组的成员，`BSplCLib.Eval`、`Resolution`、`LocateParameter` 等真正的标量输出不在内。`ChFi3d_InPeriod`/`ChFiKPart_InPeriod`（只在 Linux 导出）在周期为 0 时无限循环；`Draw_Window.DefineColor/Flush` 在 Draw 打开显示前解引用空的 X Display；`Init_Appli()` 无 X 显示时调用 `exit(1)`，退出码经 Draw 全局解释器析构的 `Tcl_Exit(0)` 变为 0。C# 调用方可以用 `ref array[0]` 传数组，不是包装层缺陷。
6. 结果（同一批 preview.16 包，消费程序最终源码）：cp95-07、c75-03、lc31-08 passed_local_matrix_only，两种部署各 127/127、127/127、124/124，负面 7/7，Windows PATH 不变。扫描目标 55609、55560、55885，子进程 2266、2265、2381；第 5 步（框架依赖部署）通过 17596、17561、17622，托管异常 939、938、967，进程结束 308、307、340，超时 0、0、2，内存上限 2、2、2；参数有效的进程结束全部已复查，没有 `not_reproduced`。运行归因成员 20631、20618（cp95-01 为 13584），每个模块都有证据；Linux 不做成员归因。cp95-05、c75-02（无内存上限）与 cp95-06（无 Linux 复查）也通过，但不是最终源码，不作为本批证据。生成器单测 741 项（2 项平台跳过）。包与 ABI 未变，开发版本仍为 `8.0.1-preview.17`。
7. FULL-04 仍未完成：需要特定上下文或有效算法输入的成员、`*Allocation`/`*Operations` 成员（只有 RuleRuntimeCases 的成对测试）没有扫描证据；Linux 待办 1（`LDOM_XmlReader::ReadRecord`）。

**第十四批（FULL-04 扫描第 6 步：需要上下文的成员，preview.16，2026-12-01 至 12-03）**：用户对“FULL-04 下一步做哪部分？”答“需要上下文的成员”。
1. 新增夹具与第 6 步：合成参数增加 5 个有效夹具：数据框架标签上的整数属性（`Handle_TDF_Attribute`）、圆（`Handle_Geom_Curve`）、二维圆（`Handle_Geom2d_Curve`）、球面（`Handle_Geom_Surface`）、`Standard_Transient` 的类型描述符（`Handle_Standard_Type`），这些类型之前没有可用参数（类型描述符一项阻塞约 6 千个成员）。第 6 步：没有第 3 步有效对象但可以无参创建的类型，对其声明的每个参数可合成的公开方法，在新建的默认对象上调用一次。故障记为默认状态的 OCCT 前提条件（`occt_precondition_default_receiver`，如空容器的 `First()`、没有曲线的适配器），不逐条复查，但进程结束仍须单独复现。sweep.json 版本 7。桌面目标 134898（第 6 步 76623；新夹具在第 2–5 步增加 2666）。消费程序默认超时 28800 秒（上限 43200）。
2. cp95-08 failed：新曲线夹具引出 2 个参数有效故障，读源码登记：`GeomFill_SweepSectionGenerator.GetShape` 读取只有 `Perform` 才建立的首截面（GeomFill_SweepSectionGenerator.cxx 298–317、389–394 行）；`TopOpeBRepTool_CurveTool.MakeCurves` 把曲线未检查地下转型为 B 样条，夹具是圆。lc31-09 failed 于同样 2 项（源码早于登记）。
3. cp95-09 failed：已复查的 `Handle_BRepCheck_Edge.Init(TopoDS_Shape)`（把实体当作边读取，未定义行为）在其他目标之后结束进程，单独 3 次都通过。`BRepCheck_Edge/Face.Init` 改为一开始就单独运行。
4. c75-04 failed（两种部署的用例 127/127 均通过，失败在成员归因）：运行记录中有 `a_09e2…`，计划中是 `b_09e2…`（`TopExp_Explorer.Current`）。原因是 `IntTools_Context.SurfaceAdaptor` 在默认对象上第一次单独重跑时“通过”，但把子进程已记录的绑定 ID 首字节减 1，第二次才结束进程。归因检查拒绝未知 ID 是正确的；修正：单独重跑的子进程不记录成员 trace（该目标已结束过扫描子进程，所到之处不作为成员证据）。cp95-10 通过但早于此修正，不作为证据。
5. lc31-10 failed：`OpenGl_FrameBuffer.DepthStencilTexture()` 在默认对象上 abort（134），单独不复现。源头是前一个目标 `ColorTexture(1)`：默认对象只有 1 个颜色纹理（`NCollection_DynamicArray`，从 0 开始，`Value` 为 noexcept 不检查），越过末尾复制并释放一个句柄，glibc 到下一个目标才 abort（OpenGl_FrameBuffer.hxx 241–244、385、403 行，.cxx 86–89 行）。`ColorTexture` 改为单独运行；当时运行中的 cp95-11 因源码变更停止。
6. 超时：lc31-11 的依赖框架部署 124/124 通过，自包含部署扫描到 129057/135808 时达到 28800 秒（与 Windows 矩阵同时运行）。lc31-12 单独运行、超时 43200 秒：两种部署分别用 8.2 与 8.3 小时。Linux 驱动 `unix_consumers.py` 默认超时改为 43200 秒（上限 86400），`wsl_consumers_ws.sh` 增加可选的超时参数；Windows 每种部署约 2.5 小时，`Test-ProductionConsumers.ps1` 保持 28800 秒。生成器单测 741 项（2 项平台跳过）。
7. 结果（同一批 preview.16 包，消费程序最终源码）：cp95-12、c75-06、lc31-12 passed_local_matrix_only，两种部署各 127/127、127/127、124/124，负面 7/7，Windows PATH 不变。扫描目标 134898、134674、135808，子进程 7320、7305、7498；第 6 步（依赖框架部署）通过 68550、68392、69106，托管异常 4894、4887、4881，进程结束 3169、3159、3190，超时 1、1、25，内存上限 9、9、10。参数有效的故障（桌面 947）全部已复查，没有 `not_reproduced`。运行归因成员 41521（桌面，第十三批 20631）、41335（GLES），每个模块都有证据；Linux 不做成员归因。包与 ABI 未变，开发版本仍为 `8.0.1-preview.17`。
8. FULL-04 仍未完成：从未构造出对象的类型（AIS/V3d 查看器上下文、B 样条几何、PrsDim 关系、IGES 实体等）、数组参数（`NCollection_Array1`、`math_Vector`）、`*Allocation`/`*Operations` 成员没有扫描证据；Linux 待办 1（`LDOM_XmlReader::ReadRecord`）。

**第十五批（FULL-04 扫描第 7 步：从未构造的类型，2026-12-04 至 12-05）**：用户对“FULL-04 下一步做哪部分？”答“从未构造的类型”。
1. 构造出的句柄与第 7 步：没有默认创建、也不是夹具的 `Handle_` 类型，用参数全部有效的 `Create` 形式构造，或由夹具、已构造的句柄或默认对象经 `As*()` 向上转换得到（`SweepCases.cs` 的 `Sources`，迭代到不再增加）。这些句柄也作为第 2–6 步的参数来源；第 7 步（`source`）对它们声明的、参数可合成的每个公开方法调用一次，来源有效时按参数有效分类。新增 10 个有效夹具：`Aspect_DisplayConnection`、`Geom_Axis2Placement`、`Geom_Line`、`Geom_Circle`、三维与二维的 Bezier 曲线和 B 样条曲线、Bezier 曲面与双线性 B 样条曲面。桌面目标 154955（第十四批 134898），第 7 步涉及 180 个类型。
2. 诊断方法：诊断副本 `diag15-01`（不在作者源码中）加入向量化异常处理器，在第一个原生访问冲突处用 `RtlVirtualUnwind` 展开故障上下文，以 dbghelp 和导出表解析为 `模块!符号+偏移`；每组故障单独重跑一个读原生栈，再读 OCCT 源码登记。
3. 复查登记（cp95-14、cp95-15、lc31-14，原因与源码行号在 `SweepCases.cs`）：`AIS_Plane` 的轴位构造是 OCCT 缺陷（构造中 `ComputeFields` 读取自身新绘制器的基准面外观，未连到上下文的默认绘制器前为空，AIS_Plane.cxx 105–117、529–547 行）；`AIS_Axis` 以合成的 `AIS_TOAX_Unknown` 构造得到无效对象（不作为接收者或来源，`InvalidObjects`）。按类别：交互上下文在没有检测或选中对象时读取；光源与视图迭代器在 `Init*` 之前读取；没有窗口的视图（`Dump`、`Place`、`SwitchViewsinWindow` 等）；从未显示的对象的外观属性（含 IVtk 的 `Material`、`PolygonOffsets`）；只有优先级的 `StdSelect_BRepOwner`；未加载形状的隐藏线数据；`ShapeAlgo::Init` 之前的 IGES 曲线逼近；`SelectMgr_BVHThreadPool_Sentry.Lock` 再次锁定构造时已锁的互斥量（未定义行为：MSVC 抛 `resource_deadlock_would_occur`，glibc 挂起）。
4. 向上转换等价：第 7 步在派生对象向上转换得到的句柄上调用的成员，与派生类型第 3/4 步的目标是同一对象上的同一虚成员；复查与单独运行规则按换算后的键查找。
5. 单独运行新增：`TNaming_TranslateTool.UpdateVertex`、`BOPTools_AlgoTools.IsHole`（cp95-14，在其他目标之后结束进程、单独通过）、`D3DHost_FrameBuffer.ColorTexture`（cp95-17，与 OpenGl 相同的越界复制）、`ViewerTest.InitViewName`（c75-08：合成视图登记在 ViewerTest 的全局视图表中，视图只以裸指针保存查看器，同一子进程中后续按名移除视图时使用已释放的查看器）。
6. 逐目标保存成员记录：此前每 250 个目标保存一次，子进程在中途结束时丢失其前的记录（cp95-16 的 8220 个子进程中只有 318 个留下记录），运行归因成员因此少算；改为每个目标后追加新 ID。
7. 释放顺序（c75-09）：第 6 步默认序列的 `Prepend(Handle_Graphic3d_Group)` 在子进程中以 0xC0000005 结束，单独 3 次不复现，同一区间重跑 3 次中 1 次结束。构造出的组（`OpenGl_Group`，由合成的结构构造）只以裸指针保存其结构（Graphic3d_Group.hxx 323 行），析构时读取（Graphic3d_Group.cxx 43–90 行）；扫描按创建逆序释放，结构先于持有该组的序列释放。修正 `Run`：先释放结果，再释放接收者，然后按逆序释放参数及接收者的来源。修正后用 c75-10 的程序重跑同一区间 8 次均通过。
8. 被取代的运行：cp95-13 failed（`BuildSources` 处理短于 `Handle_` 的返回类型名越界）；cp95-14、cp95-15 failed（上述复查）；cp95-16 passed 但成员记录少算；cp95-17 failed（D3DHost）；cp95-18 在 p95 通过，桌面最终证据改在 p96（D180）；cp95-19 因此停止；c75-07、lc31-13 因逐目标保存的修改停止；c75-08 failed（InitViewName）；lc31-14 failed（IVtk、Sentry）；cp96-02 与 lc31-15 通过、c75-09 failed，三者早于释放顺序修正。
9. 结果（消费程序最终源码）：cp96-03（桌面 p96，`8.0.1-preview.17`）、c75-10（GLES g75）、lc31-16（Linux lp31，均为 preview.16）passed_local_matrix_only，两种部署各 127/127、127/127、124/124，负面 7/7，Windows PATH 不变。扫描目标 154955、154721、155916，子进程 8223、8209、8187；第 7 步（依赖框架部署）通过 5791、5790、5633，托管异常 529、529、527，进程结束 208、209、209，接收者异常 46、46、220，Linux 超时 8。参数有效的故障（桌面 1055）全部已复查，没有 `not_reproduced`。运行归因成员 99706（桌面，第十四批 41521，增加部分含第 6 条补回的少算）、99569（GLES），每个模块都有证据；Linux 不做成员归因。
10. 仍从未构造的类型（cp96-03，未观察成员按类型归类，不含分配器成员）：1044 个类型、12918 个成员；没有构造也没有向上转换来源 478 个类型（5870 成员，如 `PrsDim_EllipseRadiusDimension`、`Graphic3d_CView`、`CDM_Document`）；构造参数受阻 306 个（4539，阻塞最多的参数是 `IntPtr`、`NCollection_Array1_double`、`math_Vector`、`Graphic3d_StructureManager`、`NCollection_Array1_gp_Pnt`）；参数可合成但构造失败 98 个（1452）；可由默认对象或有效对象向上转换但成员未观察到 142 个；静态函数类 20 个。
11. FULL-04 仍未完成：上述类型、数组参数、`*Allocation`/`*Operations` 成员没有扫描证据；Linux 待办 1（`LDOM_XmlReader::ReadRecord`）。包与 ABI 未变，开发版本仍为 `8.0.1-preview.18`。

**第十六批（FULL-04 扫描第 8 步：数组参数，2026-12-05 至 12-07）**：用户对 FULL-04 下一步答“数组参数”。
1. 定长数组的合成：`NCollection_Array1/Array2`、其句柄 `NCollection_HArray1/HArray2`、`math_VectorBase` 与 `math_Matrix` 没有无参形式，此前不可合成，参数含这些类型的成员和只能由它们构造的类型都没有扫描证据。现在以界 1..3（二维 3×3）构造并逐个设置元素：数值为 1、2、3（正且递增，满足节点与权重的要求；二维对角为 2、其余为 1，矩阵非奇异）；`gp_Pnt` 等值类型用其 double 构造函数，取 i、i²、i³（二维 i、j、i·j）；其他元素按第 2 步的参数合成（`SweepCases.cs` 的 `SizedForm`、`Sized`）。数组尺寸不随其他参数，所以不算有效参数：只因数组而不有效的故障分类为 `occt_precondition_array_argument`。
2. 第 8 步（`made`）：仍没有对象的类型，若第一个参数可合成的构造形式含定长数组，就用它构造对象，并对该类型声明的、参数可合成的每个公开方法各调用一次（每个目标一个新对象）；故障分类为 `occt_precondition_array_receiver`。扫描定义 schema 9。桌面目标 159086（第十五批 154955，新增 4131 个，没有减少）：成员参数含定长数组的目标 3039 个（新增 2958 个；cp96-09 依赖框架部署 通过 2350、托管异常 394、进程结束 263、接收者异常 27、超时 4、内存上限 1）；第 8 步 78 个类型、1286 个目标，其中 11 个类型的数组形式构造即抛出（如 `Law_BSpline` 的节点与重数不匹配、`GeomEval_AHTBezierSurface` 的极点维数不匹配）。
3. 分诊（区间重跑与二分 `diag16-01`，单独重跑、cdb 与内存峰值 `diag16-02`；原因与源码行号在 `SweepCases.cs`）：
   - `Geom2dAPI_PointsToBSpline` 由 Y 值构造与 `Init`（默认最低次数 3）：3 个值不够 3 次，逼近改为插值，参数从 X0/(X0+长度)=1/3 开始而不是 0；把这些节点插入 [0,1] 的直线时超出 `Knots(1, nk)`，`BSplCLib::InsertKnots` 先经未检查的视图越界写，之后带检查的访问才抛出（Geom2dAPI_PointsToBSpline.cxx 193–196、233、267；BSplCLib.cxx 2146）。单独 30 次中 9 次以 0xC0000374（堆损坏）结束、21 次抛出；在子进程中使之后的目标结束（cp96-04）。改为单独运行。
   - `PLib`、`BSplCLib`、`BSplSLib` 带数组参数的静态成员：输出数组须由调用者按次数、节点与维数确定尺寸，OCCT 经裸指针写入数组存储，与已有的 double 引用形式一样单独运行。`BSplSLib::BuildCache` 把 (d1+1)(d2+1)·4 个系数写进 3×3 缓存的平坦存储（BSplSLib.cxx 2618–2640），子进程的下一个目标结束（cp96-06：这一对重跑 12 次中 1 次，单独从不）。
   - 返回后结束的归属（cp96-05）：单独运行的目标已返回、子进程尚未让出时进程结束，此前记为“目标之外”，整个用例失败。`BSplCLib::BuildBoor` 从单个合成的 double 引用起每隔一个 double 写极点（poles += 2 * Dimension），越过装箱的 double 写到下一个托管对象，在之后的垃圾回收时出错。该子进程只运行了这一个目标，故障归属该目标。
   - `NCollection_Handle` 由对象构造：接管指针并随句柄删除（NCollection_Handle.hxx 46–50、79–82），而参数的代理也拥有并删除它；DynamicArray 形式单独 12 次中 11 次结束进程，扫描中通过的一次也破坏了堆，使之后的目标结束（cp96-06）。这是包装器的所有权缺陷，待在生成输入中对该参数放弃所有权（DISOWN）；生成面与 ABI 随之改变，须新的预览版本（D178）。本批先单独运行。
   - `GeomAPI_PointsToBSpline`、`Geom2dAPI_PointsToBSpline`、`GeomAPI_PointsToBSplineSurface` 的光顺形式（点与三个准则权重，由 `AppDef_Variational` 逼近，GeomAPI_PointsToBSplineSurface.cxx 486–620）：同样参数多次运行结果不同。曲面 `Init`（C0、Tol3D 1）作为子进程的第一个目标结束进程；单独 113 次中 1 次工作集在 14 秒内涨到 11.9 GB 后访问冲突，其余约 0.2 GB、1.2 秒。不带 Tol3D 的同一形式在 70 个目标之后结束一个子进程，单独 124 次、该子进程区间 11 次都通过（cp96-07）。`AppDef_Variational` 内部原因未定位；三个类的构造与 `Init` 光顺形式（24 个目标）改为单独运行，故障归属目标自身。
   - `BSplSLib_Cache` 由不带权重的形式构造时每个系数只留 3 个 double（BSplSLib_Cache.cxx 232–248）；带权重的 `BuildCache` 让 `BSplSLib::BuildCache` 每个系数写 4 个（BSplSLib.cxx 2595–2640），越过缓存存储。c75-11 自包含部署中同一子进程的后续目标 `MathOpt_PSOSeedParticle.GetField_Value` 以 0xC0000005 结束、单独不复现；该子进程区间重跑 10 次中 2 次在之后的 `BSplSLib_Cache` 目标以 0xC0000374 结束（`diag16-03`）。改为单独运行。
   - 向上转换得到的接收者的释放（c75-11）：第 7 步在 `OpenGl_Structure` 经 `AsGraphic3d_CStructure()` 得到的句柄上调用 `NewGroup(Graphic3d_Structure)`，参数全部有效，在子进程中以 0xC0000005 结束、单独 3 次不复现；区间重跑 10 次中 1 次在同一目标结束。新组由 `OpenGl_Structure` 持有，只以裸指针保存参数结构（Graphic3d_Group.hxx 323），析构时经 `IsDeleted()` 读取（Graphic3d_Group.cxx 43–76）。接收者句柄释放后，转换前的句柄仍持有同一对象，参数结构先被释放，对象之后析构时读取已释放的内存。原生栈（`diag16-03\cdb-old-sc-hd`，c75-11 自包含程序，cdb 关闭调试堆，第 6 次；开启调试堆的 25 次与依赖框架程序的 30 次都不出现）：`TKService!Graphic3d_Group::~Graphic3d_Group+0x2a` 执行 `cmp qword ptr [rax+18h],0`（`IsDeleted()` 读取结构的 `myCStructure`），所读页面已不可访问，托管调用为 `SweepCases.Run` 中的 `Handle_OpenGl_Structure.Dispose`。这是扫描自身的释放顺序问题：`Run` 现在把向上转换得到的接收者与它转换自的句柄（同一对象）一起先释放（`UpcastFrom`），与非转换的接收者一致。
4. 被取代的运行（失败者均为 `full04-construct-dispose-sweep` 126/127）：cp96-04 failed（PointsToBSpline 由 Y 值）、cp96-05 failed（BuildBoor 返回后结束）、cp96-06 failed（BuildCache、NCollection_Handle）、cp96-07 failed（光顺形式单独不复现）；cp96-08 passed，早于上述两项修正；c75-11 failed（自包含部署：`BSplSLib_Cache`、`NewGroup` 释放顺序；依赖框架部署 127/127）；lc31-17 因修正停止（依赖框架部署进行到第 108826 个目标）。
5. 结果（消费程序最终源码）：cp96-09（桌面 p96，`8.0.1-preview.17`）、c75-12（GLES g75，preview.16）passed_local_matrix_only，两种部署各 127/127、127/127，负面 7/7，Windows PATH 不变。扫描目标 159086、158852，子进程 8962、8947；第 8 步（依赖框架部署）通过 502、502，接收者异常 422、422，进程结束 251、251，托管异常 111、111。数组相关故障：接收者 251、251，参数 22、23。参数有效的故障（桌面 1057）全部已复查，没有 `not_reproduced`。运行归因成员 101511（桌面，第十五批 99706）、101373（GLES，第十五批 99569），每个模块都有证据。Linux lc31-18（lp31，preview.16）passed_local_matrix_only：两种部署各 124/124，负面 7/7；扫描目标 160069，子进程 8924；第 8 步（依赖框架部署）通过 513，接收者异常 422，进程结束 251，托管异常 112；数组相关故障接收者 251、参数 21；参数有效的故障 1045 个全部已复查，没有 `not_reproduced`。
6. 仍从未构造的类型（cp96-09，与第十五批同一方法，定长数组按可合成计）：1000 个类型（第十五批 1044，44 个类型不再从未构造，没有新增）、12270 个成员（12918）；没有构造也没有向上转换来源 478 个（5870）；构造参数受阻 229 个（3324，阻塞最多的参数是 `IntPtr`、`Graphic3d_StructureManager`、`NCollection_BaseAllocator`、`Plate_D1`、`OpenGl_GraphicDriver`）；参数可合成但构造失败 134 个（2089，含上述数组形式构造即抛出的类型）；可由默认对象或有效对象向上转换但成员未观察到 142 个；静态函数类 17 个。
7. FULL-04 仍未完成：上述类型、`IntPtr` 阻塞、`*Allocation`/`*Operations` 成员没有扫描证据；`NCollection_Handle` 由对象构造的所有权修复（生成输入，须新预览版本）；Linux 待办 1（`LDOM_XmlReader::ReadRecord`）。包与 ABI 未变，开发版本仍为 `8.0.1-preview.18`。

**第十七批（FULL-04 扫描第 9 步：包装层自有成员与有效默认值，2026-12-09 至 12-10）**：用户说“继续 FULL-04”。
1. 缺口（cp97-01）：179383 个成员中运行观察到 101514；包装层自有的 `*Allocation` 29630、`*ReferenceOperations` 8154、`*MemoryOperations` 18 几乎全未运行；其余未观察的 40077 个中 24473 个属于扫描里没有任何对象的 1698 个类型。
2. 第 9 步（schema 10，只改 `tests/Production.Consumer/SweepCases.cs`）：每个 `*Allocation` 类分配/释放 64 字节、在其中放置 16 字节、数组 32 字节，有分配器形式的再用 IncAllocator 租约分配 48 字节；每个 `*ReferenceOperations` 类把本类型或派生类型的对象移入手动生命周期后递增、递减并删除；`*MemoryOperations` 从分配器租约分配并释放 48 字节。
3. 有效默认值：默认构造即确定值的 22 个值类型（`gp_Pnt`、`gp_Ax2`、`gp_Trsf`、`gp_Pln`、`TopLoc_Location` 等，逐个核对 OCCT 头文件的默认构造说明）计为有效参数；不定的 `gp_Circ` 等与奇异的 `gp_Mat` 不算。此前已有效的构造形式、接收者与构造句柄仍优先，已有目标的键不变。
4. 复查：cp97-02 failed（127/128，140 个未审查的有效参数故障，全部为访问冲突）。逐组读 OCCT 源码，都不是包装层缺陷：由有效默认值构造但缺后续调用的对象（`GeomFill_LocationDraft`、`GeomFill_ConstantBiNormal` 没设曲线，`ProjLib_ProjectOnPlane` 没 Load，`AIS_Manipulator` 没附着），以及既有接收者的成员因 gp 参数变为有效而重新归类。新增 `NotArguments`（这类构造只作接收者，不作有效参数或构造句柄），其余 73 个以读过源码的原因补入已审查状态。lc32-02 用旧源码如预期失败（136 个，全部在桌面 140 个之内，没有 Linux 特有故障）。
5. 结果（最终源码 SHA-256 `7a9c3d9a…`，preview.18 包）：cp97-03（桌面 p97）、c76-02（GLES g76）、lc32-03（Linux lp32）passed_local_matrix_only，两种部署各 128/128、128/128、125/125，负面 7/7，Windows PATH 不变。扫描目标 180731、180468、181706，子进程 8870、8855、8836；未审查的有效参数故障均为 0。
6. 覆盖：运行观察到的成员桌面 101514 → 141574（共 179383，78.9%），GLES 101377 → 141373（共 178975，79.0%）；`*Allocation`、`*MemoryOperations` 全部观察到，`*ReferenceOperations` 7575/8154（其余接收对象不是唯一引用或动态类型不精确）；扫描里没有任何对象的类型 1698 → 1532。45 个成员不再观察到（29 个是 `gp_Parab`：新选的第 3 步接收形式用默认值时抛出），由第十八批处理。Linux 没有统计运行观察成员。
7. FULL-04 仍未完成：第十八批（两阶段扫描）与第十九批（构造参数）进行中；`IntPtr` 与原始数组阻塞、没有对象的类型；Linux 待办 1（`LDOM_XmlReader::ReadRecord`）。包与 ABI 未变，开发版本 `8.0.1-preview.19`。

**第十八批（FULL-04 扫描分两阶段，2026-12-10 至 12-11）**：接着“继续 FULL-04”，只改 `tests/Production.Consumer/SweepCases.cs`（schema 11）。
1. 规则：先单独运行第 1、2 步，把没通过的形式写入 `failed-forms.txt`，再列出第 3–9 步；第 3、4 步的接收者与第 8 步的形式只用通过的形式；第 8 步扩展为“首个通过的可合成形式”。第 7 步的构造句柄不过滤（`Graphic3d_TextureRoot::TexturesFolder` 只在进程内首次调用时抛出）。第 1、2 步的下标与失败表无关，父进程核对两阶段一致。
2. 结果（源码 SHA-256 `33ce9b8f…`，preview.18 包）：cp97-04（桌面 p97）、c76-03（GLES g76）、lc32-04（Linux lp32）passed_local_matrix_only，两种部署各 128/128、128/128、125/125，负面 7/7。扫描目标 190090、189827、190854，未审查的有效参数故障均为 0。
3. 覆盖：运行观察到的成员桌面 141574 → 149012（共 179383，83.1%），GLES 141373 → 148811（共 178975，83.1%）；Linux 没有统计运行归因。7 个（桌面）与 6 个（GLES）成员不再观察到，原因见 progress。
4. 发现 OCCT 缺陷：`gce_MakeCirc` 三点重合时不给 `TheError` 赋值就返回（`gce_MakeCirc.cxx:48-54`）。包与 ABI 未变。

（p84 轮）生成器单测 659 项，2 项平台跳过。新增 4 个消费用例（`d179-using-directive-base`、`d179-used-template-instance`、`d179-size-result-is-64-bit`、`d179-function-address-field`）均在 cp84-01 两种部署中通过。

## D198 手动 CI 实跑、NuGet 签名流水线与多平台双轨公开分发（2026-12-31）

状态：已完成实现、861 项单测（859 通过、2 项平台跳过、0 失败）、GitHub Prerelease `v8.0.1-preview.28` 发布、本地自签名端到端演练（`sign-smoke-20261231-02`，`nuget_org_eligible=false`）及手动自托管 CI 完整通过（Run [`52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174)，`ci-52941140174-1`，`8.0.1-preview.29`）；证据归档于 `reports/signing-smoke-20261231/` 与 `reports/ci-20261231/`，持久 Windows `PATH` 全程不变。公网受信任 CA 代码签名（需所有者提供公开 CA 证书 / Microsoft Artifact Signing / SignPath.io）、`8.0.1-preview.28` Linux 全量补跑 `lc43-02`、`8.0.1-preview.29` GLES/Linux 构建、干净机 `CONSUME-02` 与人工 UI 仍独立跟踪。

1. **多平台双轨公开分发（[docs/distribution.md](distribution.md)）。**
   - **轨道一（`8.0.1-preview.28` 已上线）**：确认 `win-x64` 桌面版 9 包已在 NuGet.org 全部上线索引；基于精确提交 `56176c2` 发布 GitHub Prerelease [`v8.0.1-preview.28`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.28)，附带 `win-x64-desktop.zip`、`win-x64-gles.zip`、`linux-x64.tar.gz`、逐包 `SHA256SUMS.txt`、完整 LGPL 2.1 对应源码（`occt-8.0.1.tar.gz` + `OCCT.CSharp.Wrapper-8.0.1-preview.28-source.tar.gz`）及总 `SHA256SUMS.txt`。
   - **轨道二（`8.0.1-preview.29+`）**：鉴于 `linux-x64` `Modeling` 单包 105.26 MiB 超过 GitHub Git 100 MB 限制（但远低于 NuGet.org 250 MiB 上限）且 GitHub Packages NuGet 对公开仓库强制 PAT 鉴权与单一命名空间冲突，在生成器（`packages.py`/`packaging.py`/`delivery.py`/`consumer_assets.py`/`multi_rid.py`/`unix_consumers.py`）与全部消费者/示例工程实现 `package_id_prefix`（桌面 `OCCT.Wrapper`、GLES `OCCT.Wrapper.GLES`、Linux `OCCT.Wrapper.Linux`），自动同步 `.nuspec` `<id>`/依赖与 `build/`+`buildTransitive/<PackageId>.targets`，保持程序集名与 `OCCT` 命名空间完全不变；按 D178 递增开发版本至 `8.0.1-preview.29`。默认前缀 `OCCT.Wrapper` 保持 `inspect_feed` 历史 schema 100% 兼容。
2. **NuGet 代码签名与校验流水线（[tools/Sign-Packages.py](../tools/Sign-Packages.py)、[docs/signing.md](signing.md)）。**
   - 实现非原地改写的 `generator/occtwrap/signing.py`，支持 `pfx`（密码仅读环境变量并日志脱敏 `<REDACTED>`）、`store`（Windows 证书存储 SHA-256+ 指纹或主题名）与 `trusted-signing`（Microsoft Artifact Signing CLI），默认强制 RFC 3161 时间戳与公开受信任 CA 验证；本地自签名演练必须显式传 `--allow-untrusted-root` 并强制记 `nuget_org_eligible: false`。
   - 在 `feeds/8.0.1-preview.28-p113` 隔离副本上使用本机自签名证书 `CN=yoiri` + DigiCert RFC 3161 时间戳实测：首跑 `sign-smoke-20261231-01` 暴露 `dotnet nuget verify --all` 简版输出在 `NU3018` 下省略 `Timestamp:` 行（保留失败报告）；补加 `-v detailed` 后重跑 `sign-smoke-20261231-02` 9/9 通过（均含 `.signature.p7s`、DigiCert SHA-256 RSA4096 时间戳、`NU3018` 准确识别、签后 `delivery.inspect_feed` 返回 `package_contents_checked`、原 feed 与持久 `PATH` 均不变）。
3. **手动 CI 实跑（[production-candidate.yml](../.github/workflows/production-candidate.yml)）与两处真实 CI 缺陷修复。**
   - 修正 `WRAPPER_RUN_ID` 为紧凑 `ci-<run_id>-<attempt>`（避开 Windows MSVC 260 字符 `MAX_PATH` 限制），在 `build.ps1`/`Build-Production.ps1`/workflow 新增 `jobs`、`swig_jobs`、`no_sweep`、`use_verified_cache`、`sign_mode` 并排除消费临时大目录上传。
   - 在 `G:\ar`（`--work w --ephemeral`，零持久 PATH 改动）注册临时自托管 runner 并触发 `workflow_dispatch`，前两轮暴露并修复两处仅在洁净 Git 检出下复现的真实 CI 缺陷（均保留失败证据于 `reports/ci-20261231/`）：
     - Run `52938946654`（`ae5484e`）：`.gitignore` 排除 `versions/production/history/` 导致迁移锁历史文件缺失 → 新增只读外置目录环境变量 `OCCTWRAP_LOCK_HISTORY_DIR`（仍强制精确 SHA-256 与迁移收据校验）并透传至 `generation` 子环境（`4672d0b`）。
     - Run `52940389361`（`4672d0b`）：`.gitattributes` 未锁定 `native/occt-patches/*` 与迁移 JSON 换行符，Windows `actions/checkout` 自动转 CRLF 导致 `prepare_source_overrides` 哈希失败 → 在 `.gitattributes` 按原锁精确固定各文件 `eol=lf`/`eol=crlf`（`3d31c13`）。
   - 第三轮 **Run [`52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174)**（`ci-52941140174-1`，`headSha: 3d31c13`，耗时 2h31m51s）**全部通过（`conclusion: success`）**：完成官方源码归档下载与 SHA-256 校验、工具链锁与 OCCT 复用校验、AST 重放与 SWIG 25 模块生成、原生/双框架托管编译（三侧各 **179,602 成员 / 193,161 变体**，`pending: 0`）、9 包打包（`8.0.1-preview.29`，116.08 MiB，ABI `F680678C…`，`package_contents_checked`）、不可变候选整理、快速消费者矩阵（`passed_local_tfm_matrix_no_sweep`：持续 GC 168/168、FDD 168/168、SCD 168/168、7/7 负向部署含真实 x86 DLL）与 CI artifact 上传（`production-ci-52941140174-1`，906.28 MiB）；临时 runner 已自动注销（当前仓库注册 runner 数为 0），持久 `PATH` 前后逐字节一致。

## D197 统一 `occt/native/` 原生子目录部署与 `8.0.1-preview.28` 三平台打包验证（2026-12-30–31）

状态：已完成实现、单测（852 项：850 通过、2 项平台跳过、0 失败）、三平台对齐同一 934 份冻结源码的 MIT 打包与不可变候选（桌面 `p113`、GLES `g87`、Linux `lp43`）、桌面全量本地验收（`cp113-01`、严格 `REGEN-01` `p113` vs `r112`、`mtfm113-01`、`s113-01`、`ui113-03` 9/9）、GLES 全量本地验收（`c87-02`、`c87-netfx-01`）与跨 RID 契约比对（`p113` vs `lp43`），证据归档 `reports/preview28-20261230/`（89 文件 + `SHA256SUMS`）；Linux 全量扫描 `lc43-01` 在 12h 超时线处完成约 89%（`collecting` 165/165 及 164 项功能与 `occt/native/` 校验已通过，按用户选择先推送 `main` 并上传 `win-x64` 桌面 9 包至 NuGet.org，随后补跑 `lc43-02` `--timeout-seconds 86400`）；干净机 `CONSUME-02`、人工 UI、CI、签名与 GLES/Linux 公开分发仍独立未执行或未授权。

1. **用户需求与 NuGet 打包方案。** 2026-12-29 用户明确要求避免全部 OCCT/第三方原生 DLL 散落在消费应用 `exe` 根目录，希望统一收纳进单独子目录（按 D178 升为 **`8.0.1-preview.28`**，维持 7 产品包 + `Essentials`/`All` 共 9 包结构不变）。实测冻结 `.NET SDK 10.0.402` 验证：标准 `runtimes/<rid>/native/` 在 `dotnet publish -r <rid>` 下始终展平到 exe 根目录，而 `contentFiles/` 放置二进制触发 `NU5100`；改用 NuGet **`native/<rid>/`** 目录配合每包 `build/` + `buildTransitive/` `.targets`（对全部非 `.NETStandard` 宿主以 `<Visible>false</Visible>` 复制至 `occt/native/`，并由 `CheckOCCTSingleRid` 在编译期拦截不匹配 RID），7 个产品包 **`dotnet pack` 均 0 告警（0 `NU5100`）**，输出根目录彻底保持零原生二进制泄漏。
2. **原生加载解析机制（跨现代 `.NET`、`.NET Framework` 与 Linux）。**
   - **现代 `.NET`（`.NET 6–11`）**：新增 [managed/Common/OcctNativeResolver.cs](../managed/Common/OcctNativeResolver.cs)，通过 `#if !NETSTANDARD2_0` 下的 `file static class OcctModuleNativeResolver` + `[ModuleInitializer]`（`#pragma warning disable CA2255`，0 `CS0436`/0 `CA2255`）在全部 25 个模块程序集注册 `NativeLibrary.SetDllImportResolver(..., OcctRuntime.ResolveNativeLibrary)`，将 `OCCT.Wrapper.<Mod>.Native` 精确解析至 `occt/native/`；Linux 依赖 `lib*.so` 的 `DT_RUNPATH=$ORIGIN` 直接从 `occt/native/` 解析全部传递库与 `OSD_SharedLibrary::DlOpen`，无需 `LD_LIBRARY_PATH`。
   - **Windows 传递依赖与 `.NET Framework 4.6.2–4.8.1`**：`OcctRuntime.Initialize()` 在完成全部清单、SHA-256、架构与环境变量核验后记录 `OcctRuntime.NativeDirectory`，并调用 `AddDllDirectory(nativeDirectory)` 与（宿主未占用时）`SetDllDirectoryW(nativeDirectory)`（既服务 `.NET Framework` 延迟 P/Invoke，也使 OCCT `OSD_SharedLibrary::DlOpen` 可加载 `occt/native/` 中的插件 DLL）；若宿主已占用 `SetDllDirectoryW`，`netstandard2.0` 分支通过 `LoadLibraryExW(..., LOAD_WITH_ALTERED_SEARCH_PATH)` 预加载已校验桥接库。
   - **强校验与防泄漏**：`delivery.inspect_feed` 与 `consumer_assets.inspect_consumption` 禁止包内残留 `runtimes/` 路径，强校验全部 `bridge`/`toolkit`/`third_party`/`executable` 资产的 `runtime_path` 为 `occt/native/<file>`，并在消费端 `DeploymentCases.cs` 与 `NetFramework.Consumer` 中断言 100% 已加载模块均来自 `occt/native/` 且应用根目录 0 个原生二进制泄漏（新增单测 `test_native_binary_leaked_into_publish_root_is_rejected`，单测总数 852）。
3. **中间失败记录与修复（完整保留）。**
   - **`p112` vs `r112`（`regen-compare-p112-r112`）**：`p112` 完成后修改了 1 行 `tools/Test-MultiTfmConsumers.py`（兼容 `CheckOCCTSingleRid` 更早拦截 `win-x86` 的报错文本），导致 `r112` 源码指纹变为 `589B8CBC…`（`p112` 为 `33293515…`），比对显示 15,554 个 `.cs`/`.props`/`modules.cmake` 零差异、25 个 `_wrap.cxx` 仅唯一一行 `OcctWrapperAbiFingerprint()` 不同（非 ABI 差异 0）。遂冻结源码重建对齐的 `p113`，随后 `p113` vs `r112` 达成 **15,579 / 15,579 零差异通过**；被取代的 `p112` 系列与已校验 `r112` 于清理第 53 轮归档校验后删除（净释放 128.007 GiB）。
   - **`ui113-01` / `ui113-02`**：夜间熄屏态导致 DWM 白屏捕获失败（`ui113-01` 亦误指构建中间目录 exe），均保留失败记录；亮屏桌面复测 `ui113-03` **9/9 通过**。
   - **`c87-01`（GLES 首跑失败，168/169 通过）**：全量扫描 `part-059243` 复现上游 OCCT 堆破坏（`Interface_MSG::TDate` `Interface_MSG.cxx:514` 与 `Interface_FloatWriter::Convert` `Interface_FloatWriter.cxx:125` 声明 `const char* const text` 却强转 `(char*)text` 向 5 字节托管 UTF-8 缓冲 `"occt\0"` 执行 `Sprintf`，10/10 复现 GC 时 `0xC0000005`）。参照 D193 `GeomFill_LocFunction::DN` 先例在三平台打包完成后于 `tests/Production.Consumer/SweepCases.cs` `RunAlone` 隔离这两处上游签名，重跑 `c87-02` 一次通过（10/10）。
   - **`lp42`**：因诊断 `c87-01` 时临时在仓库根目录落下 1 个 103 字节未跟踪 `occt` 文件而偏离 934 份源码，删除该文件后重跑干净的 `lp43`（与 `p113`/`g87` 核对 934/934 源码逐字节一致）；`lp42` 已归档删除。
   - **`lc43-01`（Linux WSLg `:0`）**：`framework-dependent.collecting`（165/165）与 164 项功能/`occt/native/`/资产溯源全过，全量扫描推进至第 582 分片（约 89%，前 11 步崩溃统计与 `lc41-01` 逐类一致、零回归）时触及默认 12h 超时线（WSL `/wsl-capture-crash` 管道致每次崩溃多耗 ~3.3s）；保留记录，按用户确认先发布桌面版后以 `--timeout-seconds 86400` 补跑 `lc43-02`。
4. **最终本机验证汇总（持久 `PATH` 全程不变，证据归档 `reports/preview28-20261230/`，发布暂存 `release-staging-8.0.1-preview.28/`）。**
   - 桌面 **`p113`**：25 模块、179,602 成员三侧归因，9 包 116.08 MiB，ABI `E40526D5…`；`cp113-01` 10/10（FDD **177,015 / 179,602**、SCD 162,962、未观测 2,708 已归类）；严格 `REGEN-01` `p113` vs `r112` **15,579 / 15,579 零差异**；`mtfm113-01`（`.NET 6.0–11.0` + 6× `Viewer.Wpf` + `netstandard2.0` 双宿主 + `.NET Framework 4.6.2–4.8.1` 全过）；`s113-01` 5/5；`ui113-03` 9/9。
   - GLES **`g87`**：24 模块、179,194 成员三侧归因，9 包 117.96 MiB，ABI `AA6B0626…`；`c87-02` 10/10（FDD **176,644 / 179,194**、SCD 162,605、未观测 2,671 已归类）；`c87-netfx-01`（`netstandard2.0` + `.NET Framework 4.6.2–4.8.1`）全过。
   - Linux **`lp43`**：24 模块、179,451 成员三侧归因，9 包 276.38 MiB，ABI `031CD975…`；跨 RID 契约比对 `contract-compare-p113-lp43` 确认 `status=different`（0 `framework` 差异）；`lc43-01` 部分通过待补 `lc43-02`。

## D196 双目标框架基线 `net6.0;netstandard2.0`：支持 `.NET 6–11`、`.NET Standard 2.0/2.1` 与 `.NET Framework 4.6.2–4.8.1`（2026-12-29）

状态：已完成（`8.0.1-preview.27` `win-x64` 桌面版 `p111` 打包、不可变候选、全量多目标框架本地消费矩阵 `mtfm111-03` + `mtfm111-netfx-01` 及 5/5 生产示例 `s111-01` 全部通过，生成器单测 851 项全部通过，证据归档 `reports/preview27-20261229/`）；`preview.27` 的 GLES、Linux、严格 `REGEN-01`、自动/人工 UI、干净机 `CONSUME-02`、CI、签名与公共发布仍独立未执行或未授权。

1. **用户需求与架构选择。** 2026-12-28–29 用户依次明确要求支持 `.NET 6 / 7 / 8 / 9 / 11`、`.NET Framework` 及 `.NET Standard`。最终采用双基线多目标 **`net6.0;netstandard2.0`**（不新增 Windows 专属 `net472` TFM，也不放弃跨平台能力）：
   - **`lib/net6.0/`**：覆盖 `.NET 6 / 7 / 8 / 9 / 10 / 11+`（含 `*-windows` 变体），零外部 NuGet 依赖，P/Invoke 库名保持无扩展名裸名（`"OCCT.Wrapper.<Mod>.Native"`），确保 Windows / Linux / macOS CoreCLR 原生解析一致。
   - **`lib/netstandard2.0/`**：同时覆盖 **`.NET Standard 2.0 / 2.1`** 类库与 **64 位 `.NET Framework 4.6.2 / 4.7 / 4.7.1 / 4.7.2 / 4.8 / 4.8.1`**。唯一外部 NuGet 依赖是 `OCCT.Wrapper.Modeling`（`Foundation` 所在包）在 `netstandard2.0` 下的 `System.Memory 4.5.5`（用于公开的 `Span<double>`/`ReadOnlySpan<double>` 求值回调签名）；运行期清单解析改为内部零依赖 `MinimalJsonDocument`（`managed/OCCT.Wrapper.Foundation/NetStandardPolyfills.cs`），不引入 `System.Text.Json`。
   - **构建链锁不变**：继续使用已冻结的 `.NET SDK 10.0.402` 构建全部 25 模块双目标程序集与 9 个 NuGet 包（`versions/production/win-x64.lock.json` 与 `linux-x64.lock.json` 无需变更）。
2. **SWIG 生成、UTF-8/异常封送与 Win32 `LoadLibraryExW` 规则修复。**
   - 移除生成代码及模板中的 `.NET 7+` / `.NET Core` 专属 API：`ArgumentNullException.ThrowIfNull` 改为显式 null 检查；`Array.MaxLength` 改为 `Utf8Interop.MaxArrayLength`；`Utf8.i` 的 `const char *` 封送由不支持 .NET Framework 的 `[MarshalAs(LPUTF8Str)] string` 改为 `[In, MarshalAs(LPArray, ArraySubType=U1)] byte[]` + `Utf8Interop.EncodeNullTerminated`；`ExceptionCallbacks.i` 改为 `IntPtr` + `[UnmanagedFunctionPointer(CallingConvention.Winapi)]` + `Utf8Interop.PtrToStringUtf8`。
   - **关键根因（首次失败 `p109` / `netfx109-01`）**：首轮双基线包 `p109` 在 `.NET Framework 4.8` 实跑时抛出 `DllNotFoundException (0x8007007E)`——Win32 `LoadLibraryExW` 遇到含点号 `.` 的库名（如 `OCCT.Wrapper.Modeling.Native`）时**不会**自动补 `.dll` 后缀；而 WSL Linux CoreCLR 实测证明 `[DllImport("...Native.dll")]` 亦**不会**剥离 `.dll`（会去查 `lib...Native.dll.so`）。
   - **统一修复**：`generator/occtwrap/__main__.py`（`apply_netstandard_dllimport`）与 `generator/templates/ScopedCallbacks.cs` 为所有 25 个 `OCCT<Mod>PINVOKE.cs` 及作用域回调注入条件编译 `NativeLibraryName` 常量（`#if NETSTANDARD2_0` 使用 `"OCCT.Wrapper.<Mod>.Native.dll"`，`#else` 使用 `"OCCT.Wrapper.<Mod>.Native"`），并由 `member_evidence.py` 强制校验 `.NETStandard,Version=v2.0` 与 `.NETCoreApp,Version=v6.0` 元数据的精确 P/Invoke 目标名；`OcctRuntime.Initialize()` 同步支持按运行期目标框架过滤部署清单中的 `managed` 条目。
3. **NuGet 资源与 `.NET Framework` 自动部署。**
   - 资源路径由 `contentFiles/any/net10.0/occt/` 改为所有 TFM 共享的 `contentFiles/any/any/occt/`，并在每个包同时输出内容一致的 `build/OCCT.Wrapper.<Pkg>.targets` 与 `buildTransitive/OCCT.Wrapper.<Pkg>.targets`：全框架复制 `occt/**/*`，在 `.NETFramework` 未指定 `RuntimeIdentifier` 时自动将 `runtimes/win-x64/native/**/*` 复制到输出目录，且通过 `CheckOCCTNetFrameworkArchitecture` 拦截 `PlatformTarget=x86`（报错）与提示 `Prefer32Bit=true`（警告）。
   - `managed/Module.props` 与 `production.py` 采用 `+` 分隔符与 `[MSBuild]::Unescape(...)` 规避 MSBuild CLI 对 `;`/`,` 参数分割与转义问题；`tools/ManagedContract` 扩展校验 `netstandard2.0` 元数据；`consumer_assets.py` 扩展支持 `.NET 6–11`、`netstandard2.0/2.1` 及 `.NET Framework 4.6.2–4.8.1`（无 RID 与显式 `-r win-x64`）。
4. **失败记录与修复重试（保留全部证据于 `reports/preview27-20261229/` 与 `evidence-archive-20261229-round51`）。**
   - `p109` / `netfx109-01`（失败，已取代）：暴露 `.NET Framework` `LoadLibraryExW` 含点 DLL 名规则，修复后重跑并升级为 `p111`。
   - `p110`（`w110`，中断）：在生成阶段耗时 2h01m31s 时因宿主机服务重启终止（退出码 `0x40010004`），已清理并完整重跑 `w111`/`p111`。
   - `mtfm111-01`（消费测试编译失败）：`tests/Production.Consumer` 自身在 `net6.0` 下使用了 6 处 `.NET 7+` API（`nint.Size`、`Stream.ReadExactly`、`ProcessModule.FileName` 可空标注），仅修正测试消费端（不改动包装包）。
   - `mtfm111-02`（宿主机包目录残缺失败）：本机 `C:\Program Files\dotnet\packs\Microsoft.{NETCore,WindowsDesktop}.App.Ref\{8.0.32,9.0.21}` 存在系统更新残留缺 `data\FrameworkList.xml`，在 [Test-MultiTfmConsumers.py](../tools/Test-MultiTfmConsumers.py) 中自动检测残缺目录并通过进程内 `NetCoreTargetingPackRoot` 指向隔离空目录，使 SDK 从官方 NuGet 源还原完整签名 pack 至隔离缓存（不改动系统目录与持久 PATH）。
5. **最终本地全量验证结果（`8.0.1-preview.27`，`win-x64` 桌面，持久 `PATH` 全程不变）。**
   - **生成器单测**：**851 项**（849 通过、2 项平台跳过、0 失败，含新增 `test_frameworks.py` 与更新的包/消费/成员契约单测）。
   - **生产打包 `p111`**（`w111`，耗时 2h25m58s，复用 `w54/p54` OCCT + `w74/p76` AST）：`status=packed`，`package_contents_checked`，9 个 MIT `.nupkg` 共 **116.07 MiB**（`feeds\8.0.1-preview.27-p111`，`SHA256SUMS` 校验通过，不可变候选 `w111\workspace\artifacts\candidates\8.0.1-preview.27-p111`），ABI `A343E93A64B6…`，候选公开成员 185,393，原生 / `net6.0` / `netstandard2.0` 三组 25 模块成员归因均达 **179,602 成员 / 193,161 变体**（`pending: 0`，原生警告 853，双 TFM 托管警告合计 40，包警告 0）。
   - **现代 `.NET` 全版本矩阵 `mtfm111-03`**（`c112`）：**6/6 版本全部通过**——`net6.0`（`.NET 6.0.36`）、`net7.0`（`.NET 7.0.20`）、`net8.0`（`.NET 8.0.34`/`8.0.32`）、`net9.0`（`.NET 9.0.23`/`9.0.21`）、`net10.0`（`.NET 10.0.16`/`10.0.13`）均由冻结 SDK `10.0.402` 构建，`net11.0`（`.NET 11.0.1`）由 SDK `11.0.101` 构建；每版 FDD `168/168`、SCD `168/168`、连续 GC `168/168`、负向部署 `7/7`（含真实 x86 DLL）与 `Inspect-ConsumerAssets.py` 溯源全部通过，全部 6 版 `Viewer.Wpf`（`net6.0-windows`–`net11.0-windows`）构建与溯源通过。
   - **`.NET Standard 2.0` 与 `.NET Framework` 矩阵 `mtfm111-netfx-01`**（`c113`，SDK `10.0.402`）：`tests/NetStandard.Consumer`（`netstandard2.0`）构建、溯源并在 `net48`（`.NET Framework 4.8.9363.0`）与 `net10.0`（`.NET 10.0.16`）双宿主实跑通过（`volume=6000.0;min=5.000000;evals=2;step=15416`，`netstandard20-汉字.step` 350 实体）；`tests/NetFramework.Consumer` 在 **`net462`、`net472`、`net48`、`net481`** 四版本无 RID `PlatformTarget=x64` 下自动部署并全部通过 `10/10` 运行用例（25/25 原生桥接 ABI、98 个已加载 OCCT 模块、B-Rep/Mesh、ScopedCallbacks、UTF-8 + `const char*`、STEP Unicode 往返、`Span<double>` BFGS 回调、`Standard_ConstructionError` UTF-8 异常元数据、Dispose 守卫）与资产溯源；`net48` 另通过显式 `-r win-x64`（`10/10`）、`7/7` 负向部署（含真实 x86 DLL）与 `PlatformTarget=x86` MSBuild 拦截。
   - **生产示例 `s111-01`**：5/5 示例（`ModelingStep`、`XdeAssembly`、`MeshExport` 含 STEP 导入、`EssentialsSuite`、`Viewer.Wpf`）构建与资产溯源通过，4/4 控制台示例运行通过。
6. **未执行边界**：`8.0.1-preview.27` 的 `win-x64` GLES 与 `linux-x64` 构建/矩阵、严格 `REGEN-01`、`Viewer.Wpf` 自动与人工 UI、干净机 `CONSUME-02`、CI、签名与公开 NuGet/GitHub 发布均未执行或未授权，仍如实单列。

## D195 中日英三语 README 与可配置的本地工作副本目录（2026-12-27）

状态：已实现并通过生成器单测（841 项：839 通过、2 项平台跳过、0 失败）与默认 `.work/` 隔离工作副本实测；本轮仅涉及工具路径配置与文档/README，不改动生成绑定与包 ABI（最新三平台已验证 MIT 候选仍为 D194 的 `8.0.1-preview.25`；后续若重新打包须按 D178 递增为 `8.0.1-preview.26`）。

1. **用户要求。** 2026-12-27 用户明确要求整理 README 并提供中、日、英三语版本，同时取消硬编码的 `G:\proCache`，将本地工作副本/缓存目录改为可配置，且默认落在当前仓库所在文件夹。
2. **可配置工作副本与缓存根目录。** 新增 [generator/config/workspace.json](../generator/config/workspace.json)（默认 `"cache_root": ".work"`，相对仓库根目录解析，已加入 `.gitignore` 且不进入 `source_inventory`）与 [generator/occtwrap/workspace_config.py](../generator/occtwrap/workspace_config.py)。解析优先级从高到低为：① 命令行 `--cache-root`（或显式 `--output`）；② 环境变量 `OCCTWRAP_CACHE_ROOT`；③ 隔离副本 `workspace.json` 记录的 `cache_root`；④ 本地覆盖配置文件（`OCCTWRAP_WORKSPACE_CONFIG` 或 git 忽略且不入 `source_inventory` 的 `artifacts/local-workspace.json`）；⑤ 仓库默认 `generator/config/workspace.json`；⑥ 兜底 `<repo>/.work`。创建仓库内默认 `.work/` 时自动写入中性 `<Project />` `Directory.Build.props`/`Directory.Build.targets`，隔离独立消费输出免受仓库根目录 MSBuild 属性污染，同时继续禁止输出落入 `SOURCE_DIRECTORIES`、`external/`、`.git/`、`generated/`、`reports/` 或仓库祖先目录。
3. **脚本迁移。** 更新 [tools/New-LocalWorkspace.py](../tools/New-LocalWorkspace.py)（新增 `--cache-root` 与 `--run-id`，`--output` 变为可选并在 `workspace.json` 写入 `cache_root`），并将 `tools/` 下其余 87 个脚本中的硬编码 `Path('G:/proCache/OCCT.CSharp.Wrapper')` / `Path('G:/proCache')` / `G-drive` 全部替换为 `occtwrap.workspace_config` 辅助函数；全部 `tools/*.py` 与 `generator/occtwrap/*.py` 编译检查 0 错误，剩余 `proCache`/`G-drive` 引用 0 处。历史锁文件与历史审计证据元数据保持原样不改写。
4. **中日英三语 README 与文档同步。** 整理 [README.md](../README.md)（English）、[README.zh-CN.md](../README.zh-CN.md)（简体中文）与 [README.ja.md](../README.ja.md)（日本語），顶部互链切换，消除旧版 preview.1/p14 冲突叙述，统一基于 D194 `8.0.1-preview.25`（MIT）与 D195 `.work/` 可配置工作目录说明（三语各 42 条相对链接全数校验有效）。同步更新 `AGENTS.md`、`docs/ai-start-here.md`、`samples/README.md`、`docs/generator.md`、`docs/delivery.md`、`docs/development-deliverables.md`。
5. **验证。** 新增 [tests/Generator.Tests/test_workspace_config.py](../tests/Generator.Tests/test_workspace_config.py)（7 项单测），全套生成器单测 **841 项**（839 通过、2 项平台跳过、0 失败）；实跑 `tools/New-LocalWorkspace.py --run-id d195-smoke --source-only` 确认默认在 `<repo>/.work/d195-smoke/workspace` 准备 924 文件、写入 MSBuild 隔离文件、不被 `git status` 跟踪、隔离检查通过且持久 PATH 不变（随后清理临时 `.work/`）。未执行新的 OCCT/SWIG 生产打包或消费矩阵，不冒充新包验证。

## D194 MIT 许可证确立、LGPL/第三方合规完善与严格 REGEN-01 修复（2026-12-25 至 2026-12-26）

状态：已完成（本机三平台 `8.0.1-preview.25` 全部通过：`p106`/`cp106-01` + `s106-01` + `ui106-01` + 严格 `REGEN-01` 15,579/15,579 零差异、`g85`/`c85-01`、`lp40`/`lc40-01`、跨 RID 契约比对 `p106` vs `lp40`，三平台 MIT 不可变候选均已生成并归档于 `reports/d194-20261225/`）；干净系统、人工 UI、CI、签名与公共发布仍独立待办。

1. **Wrapper 许可证决策（MIT）。** 项目所有者于 2026-12-25 明确选定 **MIT License** 作为 `OCCT.CSharp.Wrapper` 自身许可证。新增根目录 [LICENSE](../LICENSE) 与随包 [packages/licenses/LICENSE_MIT.txt](../packages/licenses/LICENSE_MIT.txt)（逐字节一致，由 `packaging.py` 强制比对防漂移）；每个 `.nuspec` 显式声明 `<license type="file">licenses/LICENSE_MIT.txt</license>`；`delivery.inspect_feed` 强制检查 `.nuspec` 许可声明及 `licenses/LICENSE_MIT.txt` 存在性；`packaging.py`、`delivery.py`、`multi_rid.py` 的 `wrapper_license` 统一更新为 `"MIT"`。
2. **LGPL 2.1 + OCCT Exception 对应源码与第三方合规。** 更新 [THIRD-PARTY-NOTICES.md](../packages/licenses/THIRD-PARTY-NOTICES.md)、[packages/README.md](../packages/README.md) 与 [release-policy.md](release-policy.md)：明确 MIT 仅适用于本包装层源码，不替代 OCCT（LGPL 2.1 + OCCT exception）及第三方原生库许可；如实披露构建期 `native/occt-patches/interface-paramset.json` 源码覆盖及保留的 OCCT 原始 LGPL 头；明确完整对应源码交付方案（上游 OCCT 8.0.1 源码归档 + 本仓库/候选 `source/` 完整快照 + 动态库重建替换路径）；补全 7 个冻结第三方依赖（FreeType 2.13.3、Tcl/Tk 8.6.16、VTK 9.3.0-paraview-5.12.0、RapidJSON 1.1.0、zlib 1.3.1、ANGLE chromium_7258）的精确 commit、归档地址与 SHA-256。
3. **严格 `REGEN-01`（`modules.cmake` 路径无关化）。** D193 实测 `p105` vs `r105` 时 15,578/15,579 个文件逐字节一致，仅 `modules.cmake` 中 25 个模块嵌入 50 处每轮运行目录绝对包含路径导致 `compare-generation` 失败。修改 `CMakeLists.txt`、`generator/occtwrap/production.py`、`generator/occtwrap/projects.py` 与 `__main__.py`：`native-configure` 显式传入 `-DWRAPPER_OCCT_INSTALL_ROOT` 与 `-DWRAPPER_OCCT_BUILD_ROOT`，`emit_native_plan` 将落入运行目录 `occt-install`、`occt-build` 与 `workspace` 的包含路径重写为 `${WRAPPER_OCCT_INSTALL_ROOT}/...`、`${WRAPPER_OCCT_BUILD_ROOT}/...`、`${CMAKE_SOURCE_DIR}/...` 并对格式化后的条目确定性排序。
4. **版本递增（`8.0.1-preview.25`）与发布手册。** 按 D178，许可文件、`.nuspec` 元数据及 `modules.cmake` 生成逻辑变化均改变 `source_fingerprint`/`abi_fingerprint` 与包内容，`preview.24` 保持不可变，版本递增为 `8.0.1-preview.25`；新增 [release-checklist.md](release-checklist.md) 汇总干净机器（`CONSUME-02`）、人工 UI、CI、LGPL 对应源码、按 RID 独立分发与签名的完整执行步骤，并为 `.github/workflows/production-candidate.yml` 补充 `PYTHONDONTWRITEBYTECODE=1` 与 `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=0` 保护。
5. **三平台实机验证与证据归档（2026-12-25 至 2026-12-26，本机，三平台同源冻结快照，持久 PATH 全程不变）。**
   - 生成器单测 **834 项**（832 通过、2 项平台跳过、0 失败）。
   - **三平台打包与 MIT 不可变候选**（27/27 `.nupkg` 均经校验含 `licenses/LICENSE_MIT.txt`、`.nuspec` `<license>` 声明与 `THIRD-PARTY-NOTICES.md`，0 许可告警，三平台生成 `.cs` 较 `preview.24` 均 0 差异）：
     - 桌面 **`p106`**（`w106`，复用 `w54/p54` OCCT + `w74/p76` AST）：185,393 / **179,602**（`pending: 0`），原生警告 853 / 托管警告 24，ABI `7FE8A915E2D1…`，`feeds\8.0.1-preview.25-p106`，候选 `8.0.1-preview.25-p106`（`wrapper_license=MIT`）。
     - GLES **`g85`**（`g85`，复用 `g60` OCCT + `g81` AST）：184,952 / **179,194**（`pending: 0`），原生警告 847 / 托管警告 24，ABI `1799C1D17329…`，`feeds\8.0.1-preview.25-gles-g85`，候选 `8.0.1-preview.25-gles-g85`（`wrapper_license=MIT`）。
     - Linux **`lp40`**（WSL，复用 `lp03` OCCT、全新 Clang 解析）：184,859 / **179,451**（`pending: 0`），原生警告 3,335 / 托管警告 24，ABI `A193BA63DB10…`，`feeds\8.0.1-preview.25-linux-lp40`，候选 `8.0.1-preview.25-linux-lp40`（`wrapper_license=MIT`）。
   - **三平台全量消费矩阵（全部一次通过 `passed_local_matrix_only`，94 条审核规则三平台联合零未使用）**：
     - 桌面 **`cp106-01`**：GC 168/168、FDD/SCD 各 169/169、负面 7/7；FDD 运行归因 **177,027 / 179,602（98.57%）**（SCD 162,971），未观测 2,695，`wrapper_gap` 6，`open` 39。
     - GLES **`c85-01`**：GC 168/168、FDD/SCD 各 169/169、负面 7/7；FDD 运行归因 **176,652 / 179,194（98.58%）**（SCD 162,609），未观测 2,662，`wrapper_gap` 6，`open` 36。
     - Linux **`lc40-01`**（WSLg `:0`）：GC 164/164、FDD/SCD 各 165/165、负面 7/7；FDD 运行归因 **177,210 / 179,451（98.75%）**（SCD 163,309），未观测 2,382，`wrapper_gap` 7，`open` 81。
   - **严格 `REGEN-01`、`s106-01`、`ui106-01` 与跨 RID 契约比对**：`regen-compare-p106-r106` 返回 **`exit 0`、`status=passed`**（15,579/15,579 文件含 `modules.cmake` `791EA48EE369…` 逐字节一致，差异 0）；`s106-01` 5/5 示例通过；`ui106-01` `Viewer.Wpf` 自动 UI **9/9** 通过；`contract-compare-p106-lp40-02`（WSL 内运行；此前 Windows 侧 UNC `MAX_PATH` 失败 `contract-compare-p106-lp40` 保留）核验两份不可变候选并确认 `status=different`。
   - 全部 72 个证据文件与 `SHA256SUMS` 归档于 `reports/d194-20261225/`；临时 `r106` 于清理第 48 轮校验归档后删除（释放 24.22 GiB）。后续若需改代码/ABI 重新打包，须按 D178 先升版至 `8.0.1-preview.26`。

## D193 FULL-05 七项技术复核与 8.0.1-preview.24 三平台本机验收（2026-12-25）

状态：全部 7 项复核与安全修复已完成实现、单测（832 项：830 通过、2 项平台跳过、0 失败）及三平台 `8.0.1-preview.24` 本机打包、不可变候选、消费矩阵、示例与自动 UI 验证；严格 REGEN-01 暴露 `modules.cmake` 绝对路径差异（如实记录为 `failed`）；干净系统、人工 UI、CI、许可决策、签名与公共发布仍独立未执行。

1. **七项 FULL-05 源码修复（ABI 变化，按 D178 升为 `8.0.1-preview.24`）。**
   - **可修改引用写回与借用视图**（`mutable_references.py`、`scalar_references.py`、`emit.py`）：新增 `handle_reference_setters`（三平台各 283 个 `Set*` 写回方法，含 `ChFiDS_Stripe::SetChangeSpine` / `SetChangeSetOfSurfData`）与 `mutable_reference_views`（桌面 2,499 / GLES 2,497 / Linux 2,534 个非拥有 `View*` 视图并登记 `BorrowedDependents`，含 `FEmTool_Curve::ViewKnots`、`BVH_ObjectSet::ViewObjectsMutable`、`BRepGraph_MutGuard::ViewInternal`、`BRepMesh_Context::ViewChangeParameters`）。
   - **隐藏友元运算符排除理由**（`policy.py`）：对只能经 ADL 调用的隐藏友元区分记录 `hidden_friend_operator`，不再误写为“无可见定义/导出”。
   - **`BVH_Transform<float, 4>` / `<double, 4>`**（`explicit_template_instances`、`alias_instances.py`）：显式纳入三个生产配置，真实 Clang 探测 `status=indexed`，解除 `BVH_Properties` 与 `SetProperties` 缺口。
   - **指向对象数组的指针参数**（`raw_pointers.py`、`object_array_pointers`）：将核查出的全部 3 处对象数组指针（Linux `::ChFi3d_EdgeState`、`BRepGraph_LayerDeferred::RegisterDeferredRepresentations[Direct]`）改为 `OCCTBinding::NativeAddress`，防止 C# 传入单个代理时原生越界读取。
   - **审核成员模板**（`reviewed_member_templates.py`、`generator/config/reviewed-member-templates.json`）：按 OCCT 8.0.1 头文件 SHA-256 审核并生成 `StdObjMgt_ReadData::CreatePersistentObject(int, const opencascade::handle<StdObjMgt_Persistent>&)`。
   - **图形上下文保持函数表寿命**（`kept_references.py`、`generator/config/kept-references.json`）：通过 `argument_shares` 让 `OpenGl_GlFunctions::load` 保持函数表代理，防止上下文在表释放后访问悬空指针。
   - **VrmlData 迭代器与不透明返回核查**（`header_prerequisites` 为 `VrmlData_Group.hxx` 补充 `TopoDS_Shape.hxx`、`alias_instances.py`）：`VrmlData_WorldInfo::InfoIterator`、`VrmlData_Group::NodeIterator`、`VrmlData_Scene::GetIterator` 恢复为有类型代理，桌面不透明 `NativeObject` 返回由 49 降至 31。
2. **三平台打包与不可变候选（9 nupkg/平台，`status=packed`，`package_contents_checked`，持久 PATH 不变）。**
   - 桌面 `p105`（`feeds\8.0.1-preview.24-p105`，候选 `8.0.1-preview.24-p105`，ABI `58AB8324…`）：SWIG/原生/托管各 **179,602**。
   - GLES `g84`（`feeds\8.0.1-preview.24-gles-g84`，候选 `8.0.1-preview.24-gles-g84`，ABI `1C4CFF3B…`）：SWIG/原生/托管各 **179,194**。
   - Linux `lp39`（`feeds\8.0.1-preview.24-linux-lp39`，候选 `8.0.1-preview.24-linux-lp39`，ABI `A6C6CFF8…`）：SWIG/原生/托管各 **179,451**。
3. **三平台消费矩阵、示例与自动 UI（仅本机，持久 PATH 不变）。** 新增 `tests/Production.Consumer/Full05Cases.cs`（7 项专项用例覆盖全部 7 项修复）。
   - 桌面 `cp105-02`：GC 压力 168/168、FDD/SCD 各 169/169、负面 7/7 通过；FDD 运行归因 **177,008 / 179,602（98.56%）**，SCD 162,746；未观测 2,715，`wrapper_gap` 降至 **6**，`open` 59。（首轮 `cp105-01` 因 `SweepCases.cs` 未含新增 `View*` 已知前提正则失败 225 项，0 创建/0 非独立崩溃，保留证据并补正正则后 `cp105-02` 通过。）
   - GLES `c84-01`：一次通过，GC 压力 168/168、FDD/SCD 各 169/169、负面 7/7；FDD 运行归因 **176,654 / 179,194（98.58%）**，SCD 162,604；未观测 2,660，`wrapper_gap` **6**，`open` 34。
   - Linux `lc39-07`（WSLg `:0`）：GC 压力 164/164、FDD/SCD 各 165/165、负面 7/7；FDD 运行归因 **177,209 / 179,451（98.75%）**，SCD 163,312；未观测 2,383，`wrapper_gap` **7**，`open` 82。中间轮次保留证据并根治 4 处测试/扫描缺陷：`lc39-01`（`CoverageRuleCases.cs` 适配已类型化的 `VrmlData_Scene.GetIterator`）、`lc39-02`（`View*` 已知前提正则）、`lc39-03`（`GeomFill_LocFunction::DN` 写 12 个 `double` 越界破坏反射装箱堆，纳入 `RunAlone`）、`lc39-04`（非工作流 `V3d_View` 未 `Remove()` 且 `BorrowedDependents.Hold` 持有 `viewer.Share()` 至 GC 导致 Xwayland `MaxClients` 耗尽，补 `Remove()` 与显示终结）、`lc39-06`（`Handle_BVH_BuildThread.Run()` 后台 `pthread` 未 `Wait()` 即释放，补 `Wait()`）。
   - 审核规则表 `tools/uncompleted-bindings-reviewed.json` 从 100 条精简为 **94 条**（退役三平台均已打通的 6 条旧规则，含 4 条 FULL-05 `wrapper_gap` 规则），三平台联合零未使用规则。
   - 生产示例 `s105-01`（5/5 示例，含中文路径与 `TreatWarningsAsErrors=true`）与 `Viewer.Wpf` 自动 UI `ui105-01`（9/9 场景）通过。
4. **跨 RID 契约比对与 REGEN-01 复现生成比对。**
   - `Compare-ManagedContracts.py`（`p105` vs `lp39`，`contract-compare-p105-lp39-02`）：先修复 `managed_contracts.py` 跨操作系统路径排序校验；完整核验两份不可变候选，确认 `status=different`（Windows 专属 `D3DHost`、`WNT_*`/`Xw_*`、导出与枚举底层宽度差异），维持按 RID 独立分发。
   - `delivery.py compare-generation`（REGEN-01，`p105` vs `r105`，`regen-compare-p105-r105`；前一次 `w105-regen` 因目录名多 6 字符导致 SWIG 最长输出达 264 字符触及 Windows `MAX_PATH` 而失败，改用 4 字符 `r105` 成功生成）：`source_fingerprint` 与 `abi_fingerprint` 完全一致，全部 **15,578 / 15,579 个文件**（15,520 `.cs`、31 `.cxx`、27 `.props`）**逐字节一致**；唯一差异为 `modules.cmake` 中 25 个模块共 50 处 `occt-build`/`occt-install` 绝对包含路径（归一化 `<RUN_ROOT>` 后逐字节一致），导致严格比较返回 `exit=1`（`status=failed`）。严格 REGEN-01 如实记为未通过，`modules.cmake` 路径相对化留作后续改进。
5. **证据归档。** 汇总与逐文件哈希存档于 `reports/full05-20261224/`（含 `cp105-02`、`c84-01`、`lc39-07`、`s105-01`、`ui105-01`、`candidates`、`contract-compare-p105-lp39-02`、`regen-compare-p105-r105`）。

## D192 隐式模板实例中可用的成员（2026-12-16）

状态：源码实现，单测通过；随 `8.0.1-preview.23` 构建（桌面 p104 构建中），消费者用例尚未运行。

1. **缺陷（preview.21、preview.22）。** D187 让 `IntPolyh_Array<IntPolyh_Edge>`、`<IntPolyh_PointNormal>`、`<IntPolyh_Triangle>` 进入索引：它们的 `Dump` 调用元素类型没有的 `Dump(int)`，不能实例化，记为 C++ 中不可调用。但其余成员也一起丢了，C# 中只剩空的类与复制构造。原因是隐式实例不带成员的函数体，整个类又不能显式实例化，索引因此把这些成员当作没有定义。
2. **规则（`generator/occtwrap/alias_instances.py`）。** 有不可实例化成员的类，探测源文件为其余每个公开成员各写一条显式实例化，Clang 因此给出它们的定义。能显式实例化的类不受影响。
3. **检查。** 单测 1 项；用 p103 的探测参数对这三个类真实运行 Clang：每个类 13 个成员都有定义，只有 `Dump` 没有。消费者用例 `polyhedron-arrays-without-their-dump`。

## D191 在所有者的分配器内存中构造的对象（2026-12-16）

状态：源码实现，单测通过；随 `8.0.1-preview.23` 构建（桌面 p104 构建中），消费者用例尚未在 preview.23 上运行。

1. **缺陷（preview.22 及以前）。** `BRepMeshData_Model`、`_Face`、`_Edge` 用 `new (myAllocator)` 在自己的 `NCollection_IncAllocator` 中构造面、边、线框和曲线。C# 中先释放模型、再释放它的面或边，会以 0xC0000005 结束进程：最后一个 Handle 释放对象时，析构函数仍要读这块内存，而它随模型一起释放了。D186 已让 `GetFace`、`GetEdge` 等的返回代理保持所有者，但由这个代理再得到的代理（`Share`、`As…`、`DownCast`）不保持。
2. **重现。** 新用例 `kept-mesh-parts-in-the-memory-of-their-model` 的内容在 preview.22（p103）的包上单独运行：释放模型后再释放边的另一类型代理，进程以 0xC0000005 结束（`reports/d191-arena-objects-20261216/`）。
3. **规则（`kept_references.py`、`emit.py`、`generator/config/kept-references.json` 的 `arena_objects`）。** 审核清单按名列出这类对象（`IMeshData_*`、`BRepMeshData_*`）。它们的 `Share`、每个 `As<基类>()` 和每个 `DownCast` 的结果都经 `BorrowedDependents.Inherit` 接过来源所保持的对象，所以模型活到最后一个部件的代理结束为止。清单中没有用到的条目使生成失败。
4. **只改托管代码的行为，签名不变。** 用例另外按相反的顺序释放，并让 20 个模型由终结器回收。

## D190 基类视图；五个抽象类的可用版本（2026-12-16）

状态：源码实现，单测通过（807 项，805 通过、2 项平台跳过），离线试生成通过：25 个模块的 SWIG、桥接的语法检查、C# 编译都没有错误；委托一侧的 C++ 类单独编译并实跑通过。**没有生成目标代码、没有链接、没有打包，C# 用例只编译、没有运行**；版本留给 `8.0.1-preview.23`（第 8 点）。

1. **来源。** D188 两批工作流之后，没有执行完的成员里有一类是“C# 中取不到对象或参数”，原因在封装器而不在 OCCT：
   - C# 只有单继承。`NCollection_List` 等容器的非模板基类（`NCollection_BaseList`、`NCollection_BaseSequence`、`NCollection_BaseMap`）和引用计数类的其他基类（`Media_IFrameQueue`、`IMeshData_StatusOwner`、`BVH_Set`）的成员已经生成，但没有任何途径得到对象。
   - `NCollection_TListIterator<T>` 的构造参数在 OCCT 中写作 `const NCollection_BaseList &`，C# 中因此没有可传的对象，各种列表迭代器都不能用。
   - 抽象类作为参数、又没有 OCCT 的实现类：`AppCont_Function`、`Poly_MakeLoops2D::Helper`、`Poly_MakeLoops3D::Helper`、`BVH_BuildTool`、`RWObj_IShapeReceiver`。
2. **规则：视图（`generator/occtwrap/base_views.py`，三份生产配置的 `auto_base_views`）。** 容器与引用计数类增加 `As<基类>()`：返回原对象本身的非拥有代理，登记为依赖原对象（原对象 `Dispose` 后失效）。引用计数类只给“直接的、非引用计数的公开基类”，更上层的逐级转换。`NCollection_BaseList` 的副本与原列表共用节点，登记为依赖来源。试生成中容器视图 323 个，引用计数类 13 个；清单在绑定计划的 `base_view_contracts`。用法见 [基类视图](base-views.md)。
3. **规则：列表迭代器。** 构造参数改为它能读的 `NCollection_List<T>`；签名与成员编号不变。试生成中有 8 个；`const char *` 没有列表代理，保持原样。
4. **规则：抽象类（`evaluator_callbacks.py`、`Evaluators.i`、`native/common/*Callbacks.hxx`）。**
   - `AppContEvaluator`、`PolyLoops2DHelper`、`PolyLoops3DHelper`、`BVHBuildTool` 用委托，沿用 D184 的表与异常约定。
   - `BVH_BuildTool::Perform` 在 OCCT 自己的线程上执行，异常离开该线程会结束进程，所以在原生一侧截住，第一次失败的文本由 `FirstFailure()` 给出，不静默丢弃。
   - `RWObjShapeReceiver` 不需要委托：原生一侧按读取顺序保存形状、名称、材质与是否为根，读完后按编号取。
   - 每个基类所在头文件的 SHA-256 有审核记录，上游声明变化时生成失败。用法见 [求值函数回调](evaluator-callbacks.md)。
5. **没有纳入的。** 作为参数仍没有 C# 来源的抽象类：`TObj_Model`（5 个使用者）、`IGESData_FileRecognizer`、`StepData_FileRecognizer`、`BVH_Properties`、`VrmlData_TextureTransform`（因 OCCT 缺陷而抽象）。它们需要在 C# 中派生，属于“从 C# 继承 OCCT 类”（SWIG director），从未决定过，不在本决策内。没有导出构造函数的类（`FilletPoint`、`Interval`、`BRepExtrema_OverlapTool`、`Storage_BucketIterator` 等）不改 OCCT 无法构造。
6. **残余风险。** `NCollection_TListIterator_*` 从基类继承的 `Init`、`Initialize` 仍收 `NCollection_BaseList`，与 C++ 相同，不检查元素类型；现在可以取得任意列表的视图，传错会读错内存，由调用方负责。
7. **检查。**
   - 单测：新增 `test_base_views.py`（7 项）与求值函数的 2 项（两种语言的声明逐项一致）。
   - C++ 实跑（MSVC，p103 的头文件与库，不是封装器产物）：带对角线的正方形，二维与三维 Helper 都得到 2 个各 3 条边的环、没有悬空边；`Approx_FitAndDivide` 拟合 `AppContEvaluator` 得到 1 条曲线、7 个极点；`BVHBuildTool` 在队列线程上处理 7 个节点（编号之和 28），第 5 个节点的失败文本保留，其余继续；OBJ 文本读出 8 个形状，其中 2 个是根，编号 0 被拒绝。键都已释放。
   - 离线试生成（p103 的 AST 与探测结果，只重做 emit，不是构建证据）：179,506 个成员，比 preview.22 不多不少，排除项不变；保存参数规则未用 0、未审核 0、未绑定类型 0。
   - 试生成的后续步骤（桌面配置）：25 个模块的 SWIG 退出码 0、没有警告，成员归属零缺失；桥接用 p103 的编译参数做 MSVC 语法检查（`cl /Zs`，不生成目标代码），零错误，`*_wrap.cxx` 的警告与 p103 逐条相同；C# 全部编译，零错误，警告从 20 条减为 12 条。草拟的消费者用例与第六批工作流按试生成的程序集编译通过，没有运行。
   - GLES 配置只重做了 emit（用 g81 的 AST，成员 179098，新增 0、减少 0），没有做 SWIG 与编译；Linux 配置没有做试生成。记录在 `reports/d190-base-views-20261216/`。
8. **版本。** 桥接与托管代码都变化，按 D178 需要新版本 `8.0.1-preview.23`。preview.22 的 Linux 矩阵还要复制作者目录，在那之前不改版本号、消费者项目与用例。消费者用例（基类视图 4 个、求值函数 4 个）与第六批工作流已写好草稿，随 preview.23 加入。

## D189 返回的引用计数对象与裸指针参数：归属、登记与类型（2026-12-16）

状态：源码实现，单测通过（798 项，796 通过、2 项平台跳过），离线试生成通过；`8.0.1-preview.22` 的桌面 p103、GLES g81 与 Linux lp37 已打包（第 9 点）。桌面 cp103-01、GLES c81-01 与 Linux lc37-01 通过（`passed_local_matrix_only`，D188 第 17 点）；干净系统、CI、公共发布未执行。

1. **来源。** D188 第四批工作流冒烟（wf-smoke-08）中，`Geom2dHatch_Hatcher::ElementCurve`、`HatchingCurve` 以 0xC0000374（堆损坏）结束进程。输入正确（加了元素与剖面线、已求交），在 C++ 中可以正常调用，是封装器的缺陷，preview.21 及以前都有。首次失败的记录在 `reports/full04-workflows-20261214/smoke-08/`。查同一类规则时又找到第 2 点中的其他缺陷，其中只有第一项在运行中崩溃过，其余来自源码核对。
2. **缺陷（preview.21 及以前）。** 返回 `const T &`、而 `T` 是引用计数类型时，包装层把地址放进 Handle。D179 的规则只对“接收者按值存放的成员”先多加一个引用，其余直接包装，假定对象由 Handle 管理：
   - 对象在容器的元素里：`Geom2dHatch_Hatcher` 的 `NCollection_DataMap` 的每个元素按值存曲线；规则只看模板实参本身是不是引用计数类型，没有看元素的成员。Handle 释放时删除不属于它的内存。
   - 对象由接收者用 `new` 分配、以裸指针保存、析构时自己 `delete`：`BRepClass3d_SolidExplorer::Intersector`（`BRepClass3d_SolidExplorer.cxx:541、890、912`）。封装器释放一次，OCCT 再删一次。D179 把它记为残余风险；扫描中因找不到键先抛异常，没有暴露。
   - 对象在接收者的分配器内存中：`IntTools_Context::SurfaceAdaptor`，`~IntTools_Context` 自己析构，Handle 会再删一次。
   - 15 个绑定（`BRepMesh_SelectorOfDataStructureOfDelaun::Nodes`、`BRepMesh_DataStructureOfDelaun::ElementsOfDomain` 等共享容器）在运行时被拒绝（“Returned object is not managed by a Handle”），在 C# 中不可用。
   - `Extrema_GFuncExtPC`、`Extrema_GenLocateExtPC` 的 `void *` 实例保存的是指针参数本身的地址（`const TheCurve &` 中 `TheCurve` 为 `void *`）。封装器传的是栈上的临时变量，调用返回后悬空。
   - HLR 一族的 `void *` 参数（`HLRBRep_CurvePtr`、`HLRBRep_SurfacePtr` 等）在 C# 中是 `nint`，而代理不公开地址，所以这些成员没有可用的输入；直接受影响的没有执行完的成员约 70 个。
   - 指向“只含数值的类”的单个对象的指针（`HLRAlgo_Projector *`、`TopOpeBRepBuild_GTopo *`、`OpenGl_StateCounter *`、`BRepGraphInc::*Def/*Ref *`）被当成数组地址，同样是 `nint`。
3. **规则：包装（`RawPointers.i`、`auto_borrowed_transients.py`）。** 包装一律经过 `OCCTBinding::HandleOfMember`：计数为 0 说明没有 Handle 管理它，先加一个永不释放的引用；计数大于 0 的不加。以前对“按值成员”不论计数都加，Handle 管理的对象若走到这条路径会多留一个引用，现在不会。空指针仍得到空 Handle。
4. **规则：登记（`kept_references.py`、`generator/config/kept-references.json`）。**
   - 接收者的存储（含容器元素的成员，不含 Handle 之后的对象）按值存有该类型，或有裸指针、`void *` 能指向该类型时，返回的代理登记为依赖接收者：接收者 `Dispose` 后它也失效。
   - 裸指针存储只说明“可能”，不少对象其实由别人管理（`PrsMgr_PresentableObject::Parent`、`Graphic3d_CView::Parent` 等）。新增 `shared_results` 一节，22 行逐个审核为共享，不登记；没有审核的一律登记，没有用到的行报错。
   - 保存参数（D179/D186）与借用返回值现在可以同时用在一个成员上（`BRepMeshData_Edge::GetPCurves(IFacePtr)`）。
5. **规则：指针参数的类型（`raw_pointers.py`，三份生产配置）。**
   - `typed_void_pointers` 可以按签名或类名写，扩到 21 个键：`DrawFairCurve`、`ApproxInt_SvSurfaces`、HLR 一族，以及 `Extrema_GCurveLocator`、`Extrema_GFuncExtPC`、`Extrema_GenLocateExtPC`、`GeomLProp_SLPropsBase` 的 `void *` 实例。参数在 C# 中成为对应的代理类型；OCCT 保存它时由接收者代理持有。
   - 保存“指针参数本身的地址”的成员，经 `OCCTBinding::PointerSlot` 传入：每个指针值一个固定的存储位置，进程内不释放（每个不同的地址一个指针大小）。
   - 新增 `single_object_types`（`HLRAlgo_Projector`、`TopOpeBRepBuild_GTopo`、`OpenGl_StateCounter`、`BRepGraphInc::*Def`、`BRepGraphInc::*Ref`）：这些只含数值的类，OCCT 的指针参数指向单个对象，按代理类型接收；其他只含数值的类仍是调用方自己的数组内存。
6. **规则：二进制输出流（`generator/occtwrap/policy.py`、`emit.py`，三份生产配置的 `binary_stream_captures`）。** 写二进制内容的 `std::ostream &` 参数（`BinTools_ShapeWriter::Write`、`FSD_BinaryFile::Write…` 等 30 个成员）以前按文本捕获，返回 `string`；内容经 UTF-8 转换后损坏，`BinTools_ShapeReader` 读不回来。现在返回 `byte[]`，仍有长度上限的重载；绑定计划中标为 `binary_output_stream_byte_capture_D189`。
7. **残余风险。** 从容器中删除元素后，已返回的代理仍指向旧地址，与 C++ 的引用相同。`PointerSlot` 的位置不回收。
8. **单测与离线试生成。** 新增与更新的单测覆盖容器元素的按值成员、`void *` 能指向的对象、审核为共享的返回、保存参数加借用返回、指针槽、按名的单个对象。离线试生成（用 p102 的 AST 与探测结果，只重做 emit，不是构建证据）：
   - 第一轮丢掉 `BRepMeshData_Edge::GetPCurves`，并把共享对象也登记给接收者；第 4 点是对它的修正。
   - 第 1–5 点的最后一轮：179,506 个成员，比 preview.21 不多不少；保存参数规则未用 0、未审核 0、未绑定类型 0；返回引用计数对象的规则改变 106 个，其中 22 个新登记给接收者；指针参数改变 119 个，保存参数改变 78 个；ABI 指纹变化。记录在 `reports/d189-returned-objects-20261216/`。
   - 加入第 6 点后再跑一轮：成员仍为 179,506 个，保存参数的审核结果不变，30 个成员改为字节捕获。
9. **版本与构建。** 桥接与托管代码都变化，按 D178 升为 `8.0.1-preview.22`。桌面 p103（w103）、GLES g81 先于 2026-12-16 03:13、03:15 开始，约 10 分钟后停止并删除，以便加入第 6 点；03:33 重新开始，08:34 与 08:45 打包完成（约 5 小时），PATH 前后一致。
   - p103：179,506 个成员（排除 5,830），9 个包；原生编译警告 845 个，与 p102 按文件和编号逐项相同；绑定计划与离线试生成只差工作区路径和第 6 点的标签。包备份在 `feeds\8.0.1-preview.22-p103`。
   - g81：179,098 个成员，与 g80 相同；警告 839 个，逐项相同。包备份在 `feeds\8.0.1-preview.22-gles-g81`。
   - Linux lp37 于 08:34 开始（单编译进程），14:18 打包完成：179,355 个成员，9 个包。包备份在 `feeds\8.0.1-preview.22-linux-lp37`。
   - 扫描 schema 19（D188 第四、五批）的矩阵直接用 preview.22 的包运行。

## D188 扫描第 13 步：工作流对象；没有执行完的成员按原因分类（2026-12-14）

状态：源码实现（只改消费者与工具，不改 ABI，用 preview.21 的包验证）；冒烟 wf-smoke-01–06 都不是证据。首轮矩阵 cp102-04、c80-04、lc36-03 中断（第 8 点）；schema 17 的重跑 cp102-05（桌面 p102）与 c80-05（GLES g80）通过（`passed_local_matrix_only`，第 10 点），lc36-04（Linux lp36）超时失败（第 13 点）；第三批（schema 18，第 11 点）的 cp102-06、c80-06、lc36-05 通过（`passed_local_matrix_only`，第 12、13 点）；第四、五批（schema 19，第 14、15 点）用 preview.22 的包运行，桌面 cp103-01、GLES c81-01 与 Linux lc37-01 通过（`passed_local_matrix_only`，第 17 点）。干净系统、CI、公共发布未执行。

1. **来源。** 用户在 FULL-04 中选择“没执行完的成员”。桌面 cp102-03 依赖框架那一遍有 12465 个绑定没有运行证据（`runtime-members.json` 中为 `not_observed`，共 179506 个成员）。先给每个绑定找出没跑完的原因，再补能补的那部分。
2. **原因分类（`tools/Classify-UncompletedBindings.py`）。** 输入：矩阵的 `runtime-members.json`、扫描的 `bindings-not-completed.tsv`、`sweep.jsonl` 中的异常、`sweep.json` 的 `types_without_object`、绑定计划，以及 OCCT 源码中的 throw 消息。每个绑定按顺序取第一个适用的原因。工具不改变任何运行计数，输出中写明 `evidence: none`；`.NET` 附加的 `(Parameter '…')` 后缀先去掉，空消息不对照 OCCT 类。cp102-03 的结果（`reports/full04-workflows-20261214/disposition-cp102-03.json.gz`）：

   | 原因 | 绑定 | 含义 |
   |---|---|---|
   | `occt_exception` | 4696 | 最好的结果是 OCCT 抛出异常：Standard_OutOfRange 1183、NoSuchObject 745、DomainError 374、ConstructionError 299、TypeMismatch 221 等，多为扫描对象的状态不满足前置条件 |
   | `process_ended` | 3712 | 调用结束了子进程（访问冲突等） |
   | `no_object` | 2367 | 类型没有对象（`types_without_object`） |
   | `occt_not_implemented` | 693 | OCCT 无条件抛 `Standard_NotImplemented` 或“not implemented / should be redefined”（`Draw_Drawable3D::Save`、`SelectMgr_SelectableObject::HilightOwnerWithColor/HilightSelected`、`BiTgte_CurveOnEdge/Vertex`、`GeomEval_*::Transform` 等，已对照源码），C++ 中同样不能成功调用 |
   | `not_targeted` | 655 | 扫描没有目标：手动管理生命周期的独占 transient 397、native 129、共享句柄转发 122 等 |
   | `occt_assert` | 112 | OCCT 断言 |
   | `platform_window_system` | 91 | 本平台不存在的窗口系统（Windows 上为 Cocoa_、Xw_） |
   | `wrapper_refused_input` | 75 | 封装层拒绝了扫描给的输入 |
   | `receiver_not_made` | 43 | 接收者没有造出来 |
   | `memory_limit`、`hung` | 13、8 | 内存上限、挂起 |

3. **第 13 步：工作流对象（`tests/Production.Consumer/SweepWorkflows.cs`，扫描 schema 16）。** 前 12 步造出的对象多数是空的或刚构造的，很多成员需要算法跑过之后的对象。第 13 步按固定的工作流造出这些对象，作为接收者与参数：
   - 选择：只在依赖框架那一遍、第 12 步之后进行；成员没有停止、参数都能合成、绑定还没有出现在追踪记录中，并且是工作流类型声明的实例方法、接收工作流类型的静态成员或构造形式。所选目标写入 `workflows.txt`；重新列出目标后，前 12 步的目标键必须不变，否则失败（“The earlier targets differ before step 13.”）。
   - 视图（只在 Windows，`OCCT_WINDOWS`）：隐藏的虚拟 `WNT_Window`、`OpenGl_GraphicDriver`、`V3d_Viewer` 与 `V3d_View`、显示一个 `AIS_Shape` 盒子并 `FitAll`/`Redraw`；`ViewerTest_V3dView`、`Graphic3d_CView`/`OpenGl_View`、`OpenGl_Context`、`OpenGl_PBREnvironment`；`MoveTo` 与 `SelectDetected` 之后的交互上下文、主选择器及其选择体（`BaseFrustum`、`Frustum<4>`、`RectangularFrustum`、多边形拾取的 `TriangularFrustumSet`）。
   - 存储：`FSD_BinaryFile`、`FSD_CmpFile`、`FSD_File` 驱动按写打开；名称含 Read、ShiftRight 或以 Get 开头的成员，先用 `StdStorage.Write` 写出一个空的 `StdStorage_Data` 再按读打开；`StdObjMgt_WriteData`/`ReadData`。
   - 造型：`ChFi3d_FilBuilder`/`ChBuilder` 在盒子的一条边上 `Compute`，取 Spine、FilSpine、ChamfSpine；`HLRBRep_Algo` 投影后的 `HLRBRep_Data`、曲线与曲面；两个重叠盒子的 `TopOpeBRep_DSFiller`、`TopOpeBRepBuild_HBuilder`、两个相交平面的 `TopOpeBRep_FacesIntersector`（线与顶点）；`BOPAlgo_PaveFiller` 的 DS 与 Context；`ProjLib_ProjectedCurve`、`ProjLib_CompProjectedCurve`。
   - 交换：`STEPControl_Writer` 写出盒子，`STEPControl_Reader` 读回并 `TransferRoots`，取 WorkSession、模型、TransferReader、TransientProcess、ActorWrite；`StepAP209_Construct`；`TDataXtd_Triangulation`。
   - 合成参数时，工作流类型与盒子的子形状（实体到顶点）直接取工作流对象。每个目标的工作流对象只造一次，目标结束后按相反顺序清理。
   - 故障：第 13 步的故障归为 `occt_precondition_workflow`，不单独重跑（`workflow_not_rerun`），与第 12 步相同；创建失败和对有效参数的未审核故障仍使用例失败。自包含那一遍不运行第 13 步（`workflows` 为“left to the framework-dependent deployment”）。`sweep.json` 新增 `workflows`、`workflow_targets`，`retry_targets` 改为第 12 步本身的目标数。
4. **冒烟（`G:\proCache\OCCT.CSharp.Wrapper\wf-smoke-01`，不是证据）。** 作者目录的消费者加只用于冒烟的 `SmokePick.cs`，按 `feeds\8.0.1-preview.21-p102` 隔离编译（警告视为错误）通过。复制 cp102-03 的前几步记录后，第 13 步之前的目标数为 245769，与 cp102-03 相同；选出 1285 个工作流目标。82 个子进程：912 通过、254 异常、38 接收者异常、81 进程结束，没有挂起，也没有在目标之外结束的子进程。新追踪到 908 个 cp102-03 中没有证据的绑定（此前 481 个结束进程、379 个异常、48 个没有目标）：按模块 Modeling 260、Visualization 199、Foundation 192、OCAF 80、Rendering 50、DataExchange 44、Draw 41、STEP 37、Geometry 5；按工作流为视图 290、造型 276、存储 261、STEP 81。持久 PATH 前后一致。记录与脚本在 `reports/full04-workflows-20261214/`。
5. **冒烟中仍失败的，记为剩余：**
   - `ChFiDS_Spine::ElSpine(1)` 在这个场景中返回空句柄，需要 ElSpine 的 24 个目标以接收者异常结束。
   - `STEPControl_ActorWrite` 的 17 个目标结束进程（0xC0000005）；`HLRBRep_Data`、`AIS_InteractiveContext`、`V3d_Viewer`、`OpenGl_View` 等也有调用结束进程。
   - `FSD_CmpFile`、`FSD_File` 各 23 个目标抛出消息为空的异常。
   - `occt_not_implemented` 的 693 个在 OCCT 中无条件抛出，任何输入都不能完成；`platform_window_system` 的 91 个在本平台不存在。它们仍计为没有运行证据，不从分母中去掉。
6. **版本与矩阵。** 只改 `tests/Production.Consumer/` 与 `tools/`，ABI 不变，不需要新包；按 preview.21 的三套包运行：桌面 `run_cpx.sh cp102-04 w101 p102`、GLES `run_cpx.sh c80-04 g80 g80`、Linux `lc36-03`（WSL），每个矩阵只有一个大的编译进程。三个工作副本中的 `SweepWorkflows.cs` 与作者目录相同，`schema_version` 为 16。通过与否以矩阵结果为准，结果出来后补记在本节。
7. **第二批工作流（扫描 schema 17，只在作者目录，尚未编译、未冒烟，不在 cp102-04、c80-04、lc36-03 中）。** 按冒烟与分类结果补：
   - `ChFiDS_ElSpine`：盒子棱上等半径圆角在平面之间走 OCCT 的已知解析路径，不生成 ElSpine（`ChFi3d_Builder_2.cxx` 只在非已知段 `AppendElSpine`），改用半径沿棱由 1 变到 2 的圆角。
   - STEP 写出：`STEPControl_ActorWrite::Transfer` 直接用 `FP->Model()`，冒烟给的 FinderProcess 没有模型而访问冲突；新增写出器、其 TransferWriter 与 FinderProcess（`XSControl_Controller::TransferFinder` 已设好 STEP 模型）、盒子的 `TransferBRep_ShapeMapper` 作为 Finder，以及 `STEPCAFControl_ActorWrite`。
   - 交换形状改为盒子、圆柱、球、圆锥、圆环的复合体；新增 IGES 的 BRep 与面两种模式的写出与读回；STEP、IGES 实体包（`StepGeom`、`StepShape`、`IGESGeom`、`IGESSolid` 等）的句柄类型，接收者与参数都取读回模型中第一个同类（`IsKind`）实体。cp102-03 中 STEP、IGES 没有运行证据的绑定共 1079 个，多数是对默认空实体按索引取值而结束进程。
   - FSD 驱动自身的读成员：驱动按段写出一个类型、根、引用和一个对象（数据为若干整数 1），读者先进入该成员所读的段（`BeginRead…Section`；取值类成员再进入第一个对象的数据）。冒烟中三个驱动与基类共 61 个读成员因不在对应段而抛出空消息异常。
   - AppDef 近似一族：抛物线上 10 个点的 `AppDef_MultiLine`，Bezier 与 B 样条近似、变分近似，以及最小二乘、函数与梯度类（4 个极点、无约束、均匀参数，B 样条节点 0 与 1、重数 4）。cp102-03 中这些类型大多没有对象。
   这一批改变第 13 步的目标集合。原计划在本批矩阵通过后再编译、冒烟；本批矩阵中断（第 8 点）后改为先编译、冒烟（第 9 点），再与第一批一起用新的矩阵验证。
8. **cp102-04、c80-04、lc36-03 中断（2026-12-14 19:43–19:44，失败，不是封装器原因）。** 19:43:12 有用户态程序调用 `SetSuspendState`，主机 19:43:18 睡眠、19:43:27 唤醒；19:44:34 用户会话注销后重新登录，会话中的进程全部结束，主机没有重启。两个 Windows 矩阵的自包含那一遍在 19:44:23/24 以非零退出码结束（stdout 截断、stderr 为空，扫描仍为 `running`）；WSL 中的 lc36-03 同时停止，依赖框架那一遍的扫描写到约第 105k 个目标。三个矩阵的持久 PATH 前后一致。证据见 `reports/full04-workflows-20261214/interrupted-20261214/`（65 个文件，SHA256SUMS 逐个核对；含系统事件摘录）。
   - 中断前依赖框架那一遍已完成（148/148），只作参考，不是矩阵证据：桌面 247061 个扫描目标、21090 个子进程，第 13 步 1285 个目标，故障中 `occt_precondition_workflow` 81 个；运行归因成员 168819/179506（cp102-03 为 168037）。GLES 246527 个目标，第 13 步 1282 个，运行归因成员 168468/179098（c80-03 为 167687）。
   - 分类工具对这两次依赖框架那一遍的结果：桌面没有运行证据的 11564 个（OCCT 异常 4482、结束进程 3174、没有对象 2318、OCCT 未实现 688、没有目标 655 等），GLES 11507 个。
   - Linux 与两个 Windows 矩阵同时跑时慢得多（lc36-02 单独 5 小时 20 分完成；lc36-03 7.5 小时只到第二阶段）。
9. **第二批的编译与冒烟（不是证据）。** 按 `feeds\8.0.1-preview.21-p102` 隔离编译，警告视为错误。复制 cp102-04 依赖框架那一遍的前几步记录，用它的追踪记录选目标，所以第一批已追踪到的不再选入。
   - wf-smoke-02：第一次编译失败。`Entity` 中 switch 表达式的元组里有方法组，C# 无法推断类型（CS8131/CS8506），日志保留；加显式委托类型后通过。
     - 第 13 步之前的目标数 245776，与 cp102-04 相同；选出 993 个工作流目标。
     - 84 个子进程：428 通过、272 异常、209 接收者异常、84 结束进程，没有挂起。
     - 新追踪到 432 个 cp102-04 中没有追踪记录的绑定，其中 431 个在 cp102-04 没有运行证据的清单中。新增最多的是 AppDef 一族（约 260 个），其次是 FSD 文本驱动的读成员（各 23 个）、`StepToGeom` 17 个、两个 ActorWrite 共 31 个。
     - 变半径圆角的 ElSpine 能造出：接收者异常从 24 个变为 0；其成员多数抛出 OCCT 的 Not Implemented 或越界。
     - `STEPControl_ActorWrite` 34 个目标中 31 个通过（第一批全部结束进程）。
   - 冒烟发现三处，已在作者目录修正：
     - IGES 包中的模块、协议与工具类（如 `IGESBasic_GeneralModule`）被当作实体，现在只取 `IGESData_IGESEntity` 及其派生类。
     - 读回的模型中没有 B 样条实体，交换复合体加入一个转为 NURBS 的圆柱。
     - `FSD_BinaryFile` 只在 `BeginReadInfoSection` 中读入各段偏移，直接进入其他段时返回 `Storage_VSSectionNotFound`，现在先读 info 段。
   - 仍记为剩余：
     - 56 种 STEP/IGES 实体在交换模型中不存在（186 个目标为接收者异常）。
     - 视图、`HLRBRep_Data`、`TopOpeBRep_FacesFiller` 等调用仍结束进程。
     - AppDef 的函数类对合成的向量参数抛出 `NCollection_Array1::CopyValues`。
   - wf-smoke-03（修正后，隔离编译通过；冒烟的源码与作者目录只差头注释）：
     - 第 13 步之前的目标数 245776；选出 962 个工作流目标。
     - 84 个子进程：456 通过、277 异常、145 接收者异常、84 结束进程，没有挂起。
     - 新追踪到 460 个 cp102-04 中没有追踪记录的绑定，其中 459 个在 cp102-04 没有运行证据的清单中：AppDef 270、STEP/IGES 控制与转换类 70、STEP/IGES 实体 58（`StepToGeom` 23、`IGESGeom_BSplineSurface` 8 等）、FSD 与存储驱动 58（二进制驱动与基类各 6）。
     - 不再有 FSD 的接收者异常；交换模型中不存在的实体从 56 种 186 个目标降到 43 种 134 个；其余接收者异常是 `TopOpeBRepBuild_Builder` 的 11 个（形状类型不符）。
     - PATH 前后一致。冒烟只是试跑，不是证据。
10. **重跑三平台矩阵（2026-12-15 01:49 开始；桌面与 GLES 通过，Linux 超时，见第 13 点）。** 用 preview.21 的三套包（p102、g80、lp36）与作者目录的消费者（扫描 schema 17，含第一、二批）：桌面 `run_cpx.sh cp102-05 w101 p102`、GLES `run_cpx.sh c80-05 g80 g80`、Linux `run_lc.sh lc36-04`（WSL），每个矩阵只有一个大的编译进程。中断的 cp102-04、c80-04、lc36-03 与冒烟目录在证据归档后删除（manual-cleanup.md 第三十六轮）。
    - cp102-05（桌面，08:41 通过，`passed_local_matrix_only`）：GC 压力 147/147，依赖框架与自包含各 148/148，7 个负面场景通过，PATH 前后一致。运行归因成员 169175/179506（cp102-03 为 168037），自包含 162557；25 个模块都有运行证据。依赖框架那一遍 247635 个扫描目标、21083 个子进程；第 13 步 1874 个目标：1360 通过、277 异常、152 接收者异常、84 结束进程、1 超出内存，故障中 `occt_precondition_workflow` 85 个。
    - c80-05（GLES，08:28 通过）：GC 压力 147/147，依赖框架与自包含各 148/148，负面 7/7，PATH 前后一致。运行归因成员 168817/179098（c80-03 为 167687），自包含 162200；24 个模块都有运行证据；第 13 步 1871 个目标，1356 通过。
    - 分类工具：cp102-05 没有运行证据的 11105 个（OCCT 异常 4436、结束进程 2841、没有对象 2114、OCCT 未实现 688、没有目标 655、接收者没造出 168、本平台不存在的窗口系统 91、封装层拒绝输入 47、断言 43、内存上限 13、挂起 9）；c80-05 11055 个。与中断的 cp102-04 相比新增有证据的 483 个（AppDef 一族最多），失去 24 个；c80-05 比 c80-04 新增 481、失去 29 个。
    - 失去的原因：BRepGraph 的静态工具调用与 NCollection 迭代器在两次运行中都结束进程，只是返回对象那一轮的先后不同（运行间差异）；`StepAP209_Construct` 5 个、`StepToTopoDS_TranslateCompositeCurve` 2 个是 schema 17 的回退：第二批把实体参数改为只取读回模型中的实体，模型中没有的类型（`StepFEA_…`、`StepGeom_…`）不再合成，接收者没造出（第 11 点已修正）；其余是 OCCT 异常。
    - 证据归档在 `reports/full04-workflows-20261214/cp102-05/`、`c80-05/`（`scripts/archive_matrix.py`，各自的 SHA256SUMS）。
11. **第三批工作流（schema 18，只改消费者，ABI 不变）。** 按 cp102-05 / c80-05 的分类结果，取剩下“没有对象”和接收者没造出的几大类，用 OCCT 自己的做法造出：
    - 交线近似：同一组 10 个点在两个曲面上的 `IntSurf_LineOn2S`，由它得到 `IntPatch_WLine` 与 `BRepApprox_ApproxLine`，再得到不带曲面的多线、`GeomInt_WLApprox` / `BRepApprox_Approx`，以及 GeomInt 与 BRepApprox 由 AppDef 泛型代码实例化出的计算、最小二乘、函数与梯度类（参数同第二批的 AppDef）。
    - 曲面适配器：箱体第一个面的 `BRepAdaptor_Surface`；只对某种曲面有意义的成员（`Cone`、`Torus`、`BSpline`、`NbUKnots`、`BasisSurface`、`AxeOfRevolution`、`UPeriod` 等）改用该种曲面在 [0, 1] × [0, 1] 上的面；隐藏线的 `HLRBRep_Surface` 同样处理。
    - IVtk 选择：IVtk 形状、形状拾取算法，以及拾取算法为箱体做出的选择对象（生成器因 TKIVtk 不导出其虚表需要的定义而略去它的构造函数）。
    - 草图规律（箱体线框沿 +Z，同 `BRepFill_Draft`）、`Expr` 的一元函数 f(2)（f(x) = x·x）与二元函数 g(2, 3)（g(x, y) = x·y）。
    - 扫掠与转换：沿四分之一圆的修正 Frenet 位置规律（同 `BRepFill_PipeShell`）、其上的截面放置与扫掠、两条平行线之间的圆弧过渡函数、工作阶数 10 且 C1 约束的 Jacobi 与 Hermite-Jacobi 多项式及两单元的 `FEmTool_Curve`、一个双线性多项式网格转极点；两个只有受保护构造函数的转换基类用派生转换器（圆转 2D B 样条、球面转 B 样条曲面）作为接收者。
    - 修正第 10 点的回退（`SceneArgument`）：模型中没有的实体种类作为参数时恢复为合成（如 schema 16）；作为接收者仍是接收者异常。
    冒烟（不是证据；按 cp102-05 依赖框架那一遍的追踪记录选目标，第 13 步之前 245761 个目标，按 `feeds\8.0.1-preview.21-p102` 隔离编译，警告视为错误，三次 PATH 前后都一致，记录在 `reports/full04-workflows-20261214/smoke-04/`–`smoke-06/`）：
    - wf-smoke-04（不含 IVtk、草图规律与 Expr）：927 个目标、101 个子进程，295 通过、398 异常、133 接收者异常、101 结束进程；新追踪到 cp102-05 没有运行证据的 301 个（GeomInt 144、BRepApprox 140，以及恢复的 `StepAP209_Construct` 5 个、`StepToTopoDS_TranslateCompositeCurve` 2 个）。适配器的成员在平面上抛出 `GeomAdaptor_Surface` 的类型错误，因而改为按成员选面。
    - wf-smoke-05：1147 个目标、105 个子进程，550 通过；新追踪到 559 个（比 wf-smoke-04 多 258 个、没有丢失）：IVtk 选择对象 126、`Expr` 二元/一元函数 30/28、草图规律 29、`BRepAdaptor_Surface` 17、`HLRBRep_BSurfaceTool` 17、`BRepApprox_SurfaceTool` 11。`HLRBRep_SurfaceTool` 仍用平面，因而 `HLRBRep_Surface` 也按成员选面。
    - wf-smoke-06（源码与作者目录逐字节相同）：1306 个目标、108 个子进程，717 通过、347 异常、134 接收者异常、108 结束进程，没有挂起；新追踪到 730 个（比 wf-smoke-05 多 171 个、没有丢失）：圆弧过渡 25、`FEmTool_Curve` 23、扫掠 20、曲面转换基类 20、曲线转换基类 14、截面放置 14、多项式网格 13、`HLRBRep_SurfaceTool` 13、`HLRBRep_Surface` 12、两种多项式 14。
    - 仍记为剩余：没有视图时 IVtk 拾取与选择对象的 `Material`、`PolygonOffsets` 结束进程；草图规律的 `D0` 等抛出 OCCT 异常；`IVtkOCC_ViewerSelector` 没有任何取得途径（OCCT 在 Windows 没有导出它需要的符号，不改 OCCT 源码无法提供，见第 16 点）；`TObj_Model` 等抽象类与私有构造的选择视锥仍没有对象。
12. **schema 18 的三平台矩阵（2026-12-15 09:03 开始；三平台通过，Linux 见第 13 点）。** 桌面 `run_cpx.sh cp102-06 w101 p102`、GLES `run_cpx.sh c80-06 g80 g80`，仍用 preview.21 的包，每个矩阵一个编译进程，两个副本中的扫描源码与作者目录逐字节相同。
    - cp102-06（桌面，18:05 通过，`passed_local_matrix_only`）：GC 压力 147/147，依赖框架与自包含各 148/148，7 个负面场景通过，PATH 前后一致。运行归因成员 169836/179506（cp102-05 为 169175），自包含 162554；25 个模块都有运行证据。依赖框架那一遍 248427 个扫描目标、21088 个子进程；第 13 步 2670 个目标：2077 通过、350 异常、134 接收者异常、109 结束进程（`occt_precondition_workflow` 109）。
    - c80-06（GLES，17:54 通过，`passed_local_matrix_only`）：GC 压力 147/147，依赖框架与自包含各 148/148，负面 7/7，PATH 前后一致。运行归因成员 169480/179098（c80-05 为 168817），自包含 162195；24 个模块都有运行证据；第 13 步 2667 个目标：2072 通过、351 异常、134 接收者异常、110 结束进程。
    - 分类工具：cp102-06 没有运行证据的 10373 个（OCCT 异常 4363、结束进程 2782、没有对象 1530、OCCT 未实现 691、没有目标 655、接收者没造出 150、本平台不存在的窗口系统 91、封装层拒绝输入 47、断言 43、内存上限 13、挂起 8）；c80-06 10321 个。
    - 与 cp102-05 相比新增有证据的 752 个（BRepApprox 151、GeomInt 144、IVtk 选择对象 126、GeomFill 61、`Expr` 58、Convert 47、HLRBRep 42、草图规律 29、FEmTool 23、BRepGraph 19、BRepAdaptor 17、PLib 14，schema 17 的回退 StepAP209 5 与 StepToTopoDS 2 已恢复），失去 20 个；c80-06 新增 753、失去 19 个。桌面失去的全部、GLES 失去的 17 个是目标结束进程（多为 BRepGraph 的静态工具与 NCollection 迭代器，同第 10 点的运行间差异），GLES 另 2 个是 `Graphic3d_ArrayOfPrimitives::BoundColor` 下标越界异常。
    - 证据归档在 `reports/full04-workflows-20261214/cp102-06/`、`c80-06/`（各自的 SHA256SUMS，逐文件核对）。cp102-05、c80-05、wf-smoke-06 归档后删除（manual-cleanup.md 第三十八轮）。
13. **Linux lc36-04 超时；WSL 崩溃转储（2026-12-15/16）。** lc36-04（schema 17）于 2026-12-15 17:50 达到驱动的 57600 秒上限被结束：失败，没有测试失败；GC 压力 143/143 通过，依赖框架那一遍扫描到约第 219400 个目标。PATH 前后一致。
    - 主要原因：WSL 的 `core_pattern` 把每次崩溃交给 `wsl-capture-crash`，它不理会 `ulimit -c 0`，把约 460 MB 的转储写到 Windows 的 `%TEMP%\wsl-crashes`（只留最近 10 个），并发时逐个写。实测 450 MB 的进程崩溃一次 4.0–4.3 秒，五个同时 15.7 秒；把 core 上限设为 1 字节（内核对管道转储的特殊值，直接跳过）后是 0.2 秒与 0.26 秒。lc36-04 的扫描有 9328 个结束进程的目标，单独重跑又崩溃 3124 次，估计约 12 小时花在转储上；同时运行的两个 Windows 矩阵使它更慢。以前的 Linux 矩阵也有这项开销。
    - 修正：`reports/linux-x64-20261120/scripts/wsl_consumers_ws.sh` 用 `prlimit --core=1:1` 启动驱动，只影响该进程树，不改系统或 WSL 设置；崩溃的退出码不变。
    - lc36-04 的证据归档在 `reports/full04-workflows-20261214/lc36-04-timeout/`。lc36-05（schema 18）于 2026-12-16 01:47 开始，07:58 通过（`passed_local_matrix_only`，6 小时 11 分，没有新的转储）：GC 压力 143/143，依赖框架与自包含各 144/144，7 个负面场景通过，PATH 前后一致。运行归因成员 167115/179355（lc36-02 为 165713），自包含 160129；依赖框架那一遍 256482 个扫描目标、21034 个子进程，第 13 步 2166 个目标。归档在 `reports/full04-workflows-20261214/lc36-05/`。
    - 分类工具：没有运行证据的绑定中，1992 个是接收者没造出，其中 1843 个只有一个原因，即无头环境没有 X 显示，视图造不出来；挂起的 56 个中 48 个是应用类（未查）。让 WSL 使用 WSLg 的显示可以补上视图，但窗口可能出现在用户桌面上，需用户决定，没有启用（2026-12-16 用户同意，见第 18 点）。
14. **第四批工作流（schema 19 的前半，只改消费者；2026-12-16 编译并冒烟，不是证据）。** 按 cp102-06 没有运行证据的 10373 个选成员，接收者与参数按成员选择（`SweepReceivers.cs`、`SweepFamilies.cs`，做法写在文件头）：BRepGraph 一族（由两个盒子的复合体填充的图，其余类从图、标识或视图取得）、按成员选曲线或曲面种类的适配器、图元数组、BVH、向量与矩阵、B 样条、线性容器、扫掠与过渡近似、圆角过渡函数、IGES 工具类等。
    - wf-smoke-07 是准备中的试跑，中途停止，没有结果。wf-smoke-08（`feeds\8.0.1-preview.21-p102`，隔离编译，警告视为错误）共四轮：2902、687、462、12 个目标，通过 2215、225、46、9 个，没有挂起；新追踪到 2494 个。`Geom2dHatch_Hatcher` 两个成员的堆损坏在这里发现，查出 D189。
    - 记录在 `reports/full04-workflows-20261214/smoke-07/`、`smoke-08/`。
15. **第五批工作流（schema 19 的后半，只改消费者；2026-12-16 编译并冒烟，不是证据）。** 四部分，做法写在各文件头：
    - `SweepObjects.cs`：有内容并挂在标签上的 OCAF 属性及其二进制/XML 驱动、文档存储驱动、旧存储格式的持久类、可显示对象、BVH 集合、形状检查、IGES 通用模块，以及约 90 个需要先装入或计算的类。
    - `SweepStates.cs`：需要对象处于某个状态（求交之后、流停在要读的表）或参数为某一种类的类。
    - `SweepForms.cs`：极值、局部形状、倒角数据、命名、转换、旧布尔运算、网格。
    - `SweepSolutions.cs`：需要算完的结果、读回的文件或选定几何的类：沿两个曲面的交线、拟合与光顺、STEP 读写的各级转换、边离散、隐藏线多面体、求解器、缝合与拔模、相切圆与线等。
    - wf-smoke-09 六轮，每轮只跑前面没有通过的：1859 个目标通过 1009 个、816 个目标通过 647 个、169 个目标通过 68 个、737 个目标通过 629 个、211 个目标通过 123 个、13 个目标通过 13 个。最后用最终源码把第 13 步全部 5792 个目标重跑一遍：4980 通过、555 异常、115 接收者异常、141 结束进程、1 个挂起；六轮合计比第四批多追踪到 2493 个。与前面各轮相比有 5 个目标不再通过：`TopOpeBRepDS_BuildTool` 的三个成员被后加的规则换了参数，`Handle_Units_UnitsLexicon.Creates(true)` 挂起（见第 16 点），这 4 个已改正并单独重跑通过；`Contap_TheIWalking.Value` 源码相同而结果不同（行走没有得到线），没有追查。PATH 前后一致。记录在 `reports/full04-workflows-20261214/smoke-09/`。
16. **两批之后的剩余（按冒烟推算，以矩阵为准）。** cp102-06 的 10373 个中还有约 5386 个没有追踪到：OCCT 异常 1717、没有对象 1082、结束进程 1013、OCCT 未实现 690、没有目标 631、本平台不存在的窗口系统 91、接收者没造出 73、封装层拒绝输入 47、断言 38。大部分不是对象不对：
    - OCCT 自己不支持：无条件未实现、构造时只对某一种几何有效的转换（`GccInt_*`、`Graphic3d_ArrayOf*`、`BRep_*` 表示类的其他种类成员），以及默认参数本身无效的重载（`GeomInt_WLApprox::Perform` 的 `indicemin`、`indicemax` 默认为 0）。
    - OCCT 的缺陷：`IGESData_ParamCursor` 的 `SetOne`、`SetXY`、`SetXYZ` 总是超出项长；`IGESSolid_TopoBuilder` 的 `EndLoop` 读错列表、`AddVoidShell` 用未创建的列表；`CDM_Reference::DumpJson` 在文档与引用之间无限递归；`Units_UnitsDictionary::Creates` 第二次读取单位字典时求解循环不结束（`Units::DictionaryOfUnits(true)`、`Units_UnitsLexicon::Creates(true)` 会挂起；由冒烟现象与源码中的循环推断）；`XCAFDoc_LengthUnit::DumpJson`。
    - C# 中取不到对象：`NCollection_TListIterator_*`（38，没有 `NCollection_BaseList` 的上转型）、`AppCont_Function`（没有委托版本）、`TObj_Model`（抽象）、`SelectMgr_Frustum`（私有构造）、`IVtkOCC_ViewerSelector`（65，OCCT 在 Windows 没有导出它需要的符号，preview.22 也没有）。前两项可在以后的版本补。
17. **schema 19 的矩阵。** 用 preview.22 的包（D189）：桌面 cp103-01（w103/p103）与 GLES c81-01（g81）于 2026-12-16 08:50、08:51 开始，18:06、18:09 通过（`passed_local_matrix_only`）；Linux lc37-01 于 14:20 开始，2026-12-17 00:14 通过。
    - 两个 Windows 矩阵都是：GC 压力 147/147，依赖框架与自包含各 148/148，7 个负面场景通过，PATH 前后一致，没有缺少运行证据的模块。
    - cp103-01：运行归因成员 174430/179506（cp102-06 为 169836），自包含 162755。第 13 步 7736 个目标：6919 通过、547 异常、114 接收者异常、155 结束进程、1 挂起。没有运行证据的绑定从 10373 降到 5351，按现行审核规则有 2704 个为 open。
    - c81-01：运行归因成员 174074/179098（c80-06 为 169480），自包含 162401。第 13 步 6911 个目标通过。没有运行证据的绑定 5299 个，其中 2683 个为 open。
    - 与 cp102-06 相比，有 24 个成员（GLES 19 个）上次跑完、这次没有。`Handle_TDataXtd_Triangulation` 的 11 个是用例的退步：第四批给所有 OCAF 属性加了通用的构造方式，它先于专用的工作流生效，造出的属性没有网格。其余依赖默认对象中未初始化的内存或某一次重试，两次结果不同。第 19 点的全量重跑中，这 24 个都能跑完。
    - D189 改动的成员：返回引用计数对象的 106 个中 103 个跑完，登记给接收者的 22 个中 19 个，指针参数改为代理的 119 个中 81 个，保存参数的 78 个中 46 个，返回 `byte[]` 的 30 个中 27 个。没有跑完的主要是隐藏线一族（`HLRBRep_CInter` 等），输入由第七批准备。
    - lc37-01（lp37，带 WSLg 的 X 显示）：GC 压力 143/143，依赖框架与自包含各 144/144，7 个负面场景通过，PATH 前后一致，24 个模块都有运行证据。运行归因成员 174592/179355（lc36-05 为 167115），自包含 163083。第 13 步 7375 个目标：6557 通过、561 异常、80 接收者异常、176 结束进程、1 挂起。没有运行证据的绑定从 13346 降到 5063，按 100 条审核规则有 2722 个为 open；schema 20 的试跑已把它们降到 1 个（第 23 点），以 preview.23 的矩阵为准。
    - 与 lc36-05 相比有 15 个绑定这次没有跑完：`TDataXtd_Triangulation` 的 11 个与桌面相同；`Transfer_TransientProcess::Graph` 在后来的试跑中能跑完；`IFSelect_SessionPilot` 的 3 个引用计数成员取决于顺序，进程中第一个会话对象被 OCCT 登记在静态命令表里，所以不是唯一持有者，封装器按规定拒绝手动生命期。
    - 归档在 `reports/full04-workflows-20261214/cp103-01/`、`c81-01/`、`lc37-01/`。
18. **Linux 矩阵使用 WSLg 的 X 显示（2026-12-16 用户回答“可以用”；只改消费者与测试驱动，试跑不是证据）。** 以前的 Linux 矩阵没有 X 显示，视图、查看器、交互上下文与图形驱动都造不出来。
    - 驱动：`unix_consumers.py` 新增 `--display`，只有明确给出时才把 `DISPLAY` 交给消费者进程，不从环境继承；值随环境记录在 `matrix.json`，扫描的 `sweep.json` 另记 `x_display`。`wsl_consumers_ws.sh` 的第 4 个参数传入 `:0`。不给时仍是无头矩阵。
    - 第 13 步的视图场景原来只在 Windows 编译，现在 Linux 用 OCCT 自己创建的 `Xw_Window`（64×48，与驱动共用一个显示连接），设为虚拟窗口，所以不会映射到屏幕。其他步骤中的 `ViewerTest`、Tk 等成员仍可能短暂显示窗口。
    - 试跑一：用 lc36-05 已发布的消费者（preview.21，schema 18），只加显示，重跑当时因 `Can not connect to the server` 失败的 13407 个目标：通过 11993、异常 1023、结束进程 389、接收者异常 2，没有一个再报连接失败，没有挂起。
    - 试跑二：新消费者隔离编译（preview.21 的 Linux 包），第 13 步视图类 1577 个目标通过 1516、结束进程 39、异常 21、接收者异常 1；有了显示后第 3 至 8 步新增的 2159 个目标通过 2004；Draw、IVtk、OpenGl、Aspect 等其余 6385 个目标通过 6078。都没有挂起。
    - 有效参数的崩溃中只有一个没有审查说明：`Xw_Window.Create(display, ulong)` 传入不存在的窗口编号，X 服务器回答 `BadWindow`，Xlib 的默认处理以退出码 1 结束进程（`Xw_Window.cxx:158`），已补说明。以退出码 1 结束的其余几个是把视图设为自己的子视图、伪造的 GL 上下文等，属于调用前提。
    - 合计新追踪到 3218 个 lc36-05 没有运行过的绑定。正式证据是 lc37-01（第 17 点）：比 lc36-05 多 8244 个有运行证据的绑定，其中 3559 个属于视图、图形驱动与交互对象各族。cp103-01 与 c81-01 在这些修改之前开始，Windows 上的扫描行为不变（只多一个值为 null 的 `x_display` 字段），所以仍称 schema 19。
    - 记录在 `reports/full04-workflows-20261214/smoke-linux-display/`。
19. **第七、八批工作流与审核规则（schema 20，随 preview.23；2026-12-16 在 preview.22 的包上冒烟，不是证据）。**
    - 第七批（`SweepRemainders.cs` 等 14 个文件，wf-smoke-11）：前几批留下的成员逐个给出所需的接收者或参数，30 轮，新追踪到 2051 个绑定。
    - 第八批（`SweepTail.cs`、`SweepEnds.cs`，wf-smoke-12）：需要某一个特定输入的成员，例如从 0 编号的曲线数组、已网格化的实体、被遗忘的属性、面上的直线、渲染到 Direct3D 表面的视图、调用方内存。9 轮共 490 个目标（含重复），249 个通过，新追踪到 250 个绑定，其中 224 个在 cp103-01 中没有运行过；没有挂起。结束进程的目标抽查了源码，查过的都是调用前提或 OCCT 的缺陷，没有发现封装器的新缺陷。
    - 两批的源码在桌面、GLES（g81）、Linux（lp37）三套包上都编译通过，警告视为错误。第七批的 `SweepRest.cs` 原来直接使用 `Handle_D3DHost_GraphicDriver`，在没有 D3DHost 模块的 GLES 与 Linux 包上不能编译，已改为按名称取得。依赖 preview.23 新接口的第六批（`SweepBases.cs`）只编译过、还没有运行。把第六批与这两批放在一起后，用 preview.22 的三套包试编译：发现并修正两处重名（`Wave`、`windowClasses`），其余 83 条错误在三个平台上相同，都是只有 preview.23 才有的接口。
    - 审核规则由 55 条增为 67 条。新增的 OCCT 8.0.1 缺陷（都核对了源码）：
      - `TopoDSToStep_MakeFacetedBrep` 的实体形式对三角化结果的判空写反，没有三角化的壳时使用空句柄。
      - `IGESGraph_ToolTextFontDef::OwnCopy` 从新建的空实体而不是来源读取字符原点。
      - `IFSelect_WorkSession::GiveListCombined` 向从未创建的列表追加，只要结果不为空就使用空句柄。
      - `IGESSelect_DispPerDrawing`、`DispPerSingleView` 的 `Remainder` 不像 `Packets` 那样把模型交给排序器，`Packeted` 因此使用空句柄。
      - `Transfer_ActorDispatch` 的默认执行者是它自己，`Transfer` 又请求同一个过程转换同一个实体，无限递归。
      - 未实现的功能：`IntAna_IntQuadQuad` 的孤立点计数被注释掉，`IntCurveSurface_Intersection` 的曲线与曲面公共段没有任何算法填写。
    - **全量重跑（wf-smoke-13，不是证据）。** 以前的冒烟只选没有运行证据的成员，看不到新对象让原来能跑的成员失败。用 cp103-01 第 1 至 12 步的追踪记录重新选目标（与矩阵的选法相同），把第 13 步 10100 个目标全部跑一遍：比 cp103-01 多追踪到 2287 个绑定，但也有 100 多个原来跑完的成员因为第七、八批换了对象而抛异常或结束进程（`FSD_BinaryFile`、`HLRBRep_Surface`、`Geom2dHatch_Hatcher`、IGES B 样条等）。
      - 修正：`SweepKept.cs` 列出 104 个成员，继续使用原来批次的对象。
      - 第 13 步结束进程的成员如果不是子进程的第一个目标，就在新的子进程中再跑一次。此前同一子进程里更早的目标写坏堆，会连累后面的成员（`Convert_CompPolynomialToPoles::Knots` 以 0xC0000374 结束，单独运行总是通过）。
      - 再次全量重跑：9219 通过、660 异常、81 接收者异常、140 结束进程，没有挂起；新增仍是 2288 个，cp103-01 由扫描跑完的成员只有 `FDS_EdgeIsConnexToSameDomainFaces` 没有再跑完，它用原来的对象也会崩溃。
    - 按这次重跑推算，还剩约 440 个绑定为 open，其中约 125 个由第六批准备对象，其余约 314 个（约占 0.17%）有对象、没有跑到结束，原因没有逐个核对；以 preview.23 的矩阵为准。
    - 记录在 `reports/full04-workflows-20261214/smoke-11/`、`smoke-12/`；持久 PATH 的散列与冒烟前相同。
20. **第九批：直接调用场景（schema 20，随 preview.23；2026-12-16 在 preview.22 的包上冒烟，不是证据）。** 上面剩下的 314 个绑定逐个核对了 OCCT 源码。
    - 前几批按参数类型给对象，不能表达“先做这几步、再调用”。`SweepDirect*.cs`（12 个文件）把每个场景写成一个方法，作为第 13 步的一个目标：先用 OCCT 自己的算法得到需要的状态，再调用成员。崩溃只结束这一个目标的进程。
    - preview.22 的包上共 191 个场景，最终版全部通过；314 个绑定中 254 个跑到结束。其中 `HoleOfAPlate` 不在 314 个之内：通用扫描把盒子当作线框和面交给 `BOPTools_AlgoTools::IsHole`，OCCT 不检查就转换，桌面能返回、GLES（c81-01）结束进程，所以另给真实的线框和面。另有 5 个场景（`SweepDirectBases.cs`）要用 D190、D192 的接口，对应 15 个绑定，还没有编译和运行。
    - 其余 45 个中，`RWObj_TriangulationReader::SetShapeReceiver` 由 D190 的用例调用（等 preview.23），44 个由新增的 27 条规则说明（规则共 94 条），每条都核对过源码。新增原因类别 `no_known_model`：成员可以调用，但没有找到能让 OCCT 进入所需状态的模型（圆角的 `BadShape`）。
    - 新查到的 OCCT 8.0.1 缺陷：
      - `Geom2dGcc_Circ2d2TanOnIter` 的三个“曲线加点”构造给求解器 3 元向量，而函数报告有 4 个变量，总是抛 `Standard_DimensionError`；“圆加曲线、圆心在圆上”的构造把类型记成两条曲线，使用从未设置的曲线而崩溃。
      - `AdvApp2Var_Patch::Poles` 要求的系数长度与 `MakeApprox` 留下的数组不同，总是抛异常。
      - `TopOpeBRepBuild_Builder::GdumpSAMDOM` 用默认的空指针构造字符串；`TopOpeBRepBuild_Builder1::PerformPieceIn2D` 读取的表只在一个没有代码设置的全局变量打开时才填写。
      - `GeomPlate_BuildAveragePlane` 在点共线时由构造函数抛异常，而 `Line` 只在这时有结果；`BiTgte_Blend` 的 `SupportShape1/2`、`ContactType` 用裁剪后的中心线查裁剪前的表。
      - `BRepTest::ExtremaCommands` 把 `distmini` 的说明文字和文件名写在一起，第一次注册总是抛异常（之后视为已注册），`BOPTest::Factory` 因此第一次调用也失败。
      - 光顺逼近（`PerformSmoothing`）对给出导数的截面总是失败：常数权的切向量为零，`AppDef_Variational` 仍去单位化。
    - 查到的两处封装限制归入 FULL-05 第 1 项：`FEmTool_Curve::Knots`、`BVH_ObjectSet::Objects` 返回可修改引用，C# 得到副本，因此两个准则的 `Gradient` 与 `BVH_ObjectSet` 的 `Center`、`Swap` 没有可用的对象。
    - 三个平台的 preview.22 包都编译过新文件，没有错误；剩下的错误只在依赖 preview.23 接口的文件中，三个平台相同。第 13 步的其他目标没有改动，全量重跑留到 preview.23 的桌面包。记录在 `reports/full04-workflows-20261214/smoke-14/`。
21. **具名用例补齐（随 preview.23；2026-12-16 在 preview.22 的三套包上单独试跑，不是证据）。** 对照 FULL-04 的验收条件，渲染只在扫描中调用过、没有核对画面，XDE 文档的二进制、XML 保存和带颜色的 IGES 没有核对内容。新增 4 个用例：
    - `full04-render-box-read-pixels-and-pick`（`RenderCases.cs`）：在不显示的窗口中画红色立方体，读回像素核对颜色与面积，改色、拾取、擦除后再核对。Linux 没有 X 显示时，用例不出现在报告中，不算通过。
    - `full04-xde-binary-assembly-save-reopen`、`full04-xde-xml-assembly-save-reopen`、`full04-xde-iges-colors-write-read`（`XdeCases.cs`）：保存后重新打开，核对名称、颜色、位置与体积（IGES 核对范围与颜色）。
    - OCCT 的 XML 格式只保存最接近的命名颜色（`XmlMXCAFDoc_ColorDriver` 写 `GetNOC()`），用例按此核对，不是封装造成的差异。
    - 桌面、GLES、Linux（WSLg 的 `:0`）都通过，桌面与 Linux 还在持续回收内存时各再通过一次以上；GLES 的 XDE 用例只在持续回收时运行过。记录在 `smoke-14/cases/`。
22. **只有 Linux 包才有或只在 Linux 上没跑完的绑定（schema 20，随 preview.23；2026-12-16 在 preview.22 的三套包上冒烟，不是证据）。** 前九批都按桌面的清单做，绑定编号又因 `unsigned long` 等类型而与 Linux 不同，所以这里按规范化的签名比较。
    - 第 13 步在 Linux 包 lp37 上全部试跑一遍（WSLg 的 `:0`）：9955 个目标，9044 通过、687 异常、46 接收者异常、174 结束进程、4 挂起。
    - 新文件 `SweepDirectPlatforms.cs`：三个平台共用的场景 14 个（控制台颜色、目录遍历、关闭动态库、单变量多项式求根、解析文本、面的网格、绑定缓冲区、函数表、保存着色器、存储的位置、视图中的视图、驱动的窗口等，其中旧版展示与阵列在 `SweepDirectDocuments.cs`），另有 24 个只在 Linux 编译（`ChFi3d_*` 平面倒角函数、STEP 记录、词法分析、X 窗口等，Windows 包没有导出这些函数）。
    - 改正 6 处扫描对象：字体改用 `Font_StrictLevel_Any`（系统没有 Arial 时用 OCCT 内置的字体，以前 WSL 上 14 个成员没有对象）；`V3d_View::SetWindow` 的接收者改为场景视图中的新视图；`FEmTool_Curve` 的 `GetPolynom`、`GetElement` 得到够大的数组（以前写出数组之外，Windows 上只是碰巧通过）；`Units_UnitsLexicon` 不再第二次读取单位字典（不会结束）；目录和文件遍历的 `Next` 用已经打开的对象；`OSD_File::UnLock` 之后先清除错误再关闭。
    - 最终版的直接调用场景在三套包上全部通过：桌面 205、GLES 205、Linux 229 个；受影响的其他目标也重跑过，桌面只有 10 个需要 VR 头显的视图函数仍结束进程（以前就如此，有审核规则）。
    - 审核规则增加 5 条，共 99 条，说明 14 个绑定。按 Linux 的追踪记录与规则重算，Linux 上仍为 open 的是 136 个，与桌面是同一批：120 个由第六批准备对象，16 个等 preview.23 的新接口。以 preview.23 的矩阵为准。
    - 新查到的 OCCT 8.0.1 问题：
      - `OSD_File::UnLock` 在 Linux 上没有设置 `flock` 的 `l_whence`、`l_start`、`l_len`，栈上有其他数据时解锁失败；带着错误的文件在析构时抛 `OSD_OSDError`，进程结束。用纯 C++ 重现（`smoke-15/unlock/`）。C# 程序可在 `UnLock` 后检查 `Failed()`，失败时先 `Reset()` 再 `Close()`。
      - `BRepMesh_Context` 保留原始默认参数时，`CDelaBella::Triangulate` 崩溃；`BRepMesh_IncrementalMesh` 会先整理参数，所以没有问题。用纯 C++ 重现（`smoke-15/delabella/`）。
      - `OSD_FileIterator::Initialize` 在 Windows 上是空函数；要用带参数的构造形式。
    - 新查到的封装限制登记在 FULL-05 的复核项第 1、4、5、6 条。记录在 `reports/full04-workflows-20261214/smoke-15/`；持久 PATH 的散列与之前相同；生成器单测 822 项（820 通过、2 项跳过）。
23. **preview.23 的 Linux 包 lp38：打包与试跑（2026-12-16 23:05 起；试跑不是证据）。**
    - lp38 打包 9 个包，SWIG、native、托管各 179394 个成员，比 lp37 多 39 个，正是 D192 的三个 `IntPolyh_Array` 实例；native 警告与 lp37 逐项相同，托管警告少了 8 条（列表迭代器的 `Create` 不再隐藏基类的同名成员，D190）。ABI `C5E79930E55D…`。包在 `feeds\8.0.1-preview.23-linux-lp38`。
    - 仓库中的消费者对这套包一次编译通过；依赖 D190、D192 接口的文件第一次真正编译。第六批工作流、5 个新场景（`SweepDirectBases.cs`）和全部其他直接场景都在 WSLg 的 `:0` 上试跑：最后一轮 588 个目标通过 578 个，没有通过的 10 个中，`NCollection_TListIterator<const char *>` 的 5 个由规则说明，`IntPolyh` 的 3 个和 `REM_Loop` 的 2 个由新场景调用成功。
    - 改正：第 13 步的挑选规则以前不认参数为基类视图的形式，`NCollection_BaseList_Iterator`、`Poly_MakeLoops::Reset` 等 12 个形式没有被选中；`AppCont_Function::Value`、`BVH_Set<float, 3>`、`GeomConvert_FuncCylinderLSDist::Gradient`、`math_GaussSetIntegration` 的参数。
    - 审核规则增加 1 条，共 100 条：`NCollection_TListIterator<const char *>` 需要的列表在 C# 中没有，`VrmlData_WorldInfo::InfoIterator` 返回的是不透明对象（FULL-05 复核项第 7 条）。
    - 按 Linux 的追踪记录与规则重算，lp38 中没有跑完也没有说明的绑定只剩 `RWObj_TriangulationReader::SetShapeReceiver`，由 D190 的具名用例调用。以矩阵为准。
    - 新查到的 OCCT 8.0.1 缺陷：
      - `IntWalk_IWalking::Perform` 的不带内部点的形式不调用 `Clear()`，数组缺少下标 0 的占位元素，之后读写都越过末尾（`IntWalk_IWalking.gxx:1852`）。场景 `OutlineOfAHalfSphere` 因此约十分之一的运行崩溃，还挂起过一次。用纯 C++ 与地址检查器重现（`smoke-16/iwalking/`）。OCCT 自己只用带内部点的形式。C# 程序应先用空序列调用带内部点的形式，或者只用那个形式；改正后连续 60 次正常，地址检查器没有报告。
      - `GeomConvert_FuncCylinderLSDist::Gradient` 只有 4 个变量，却写 `G(6)`；传入的向量至少要有 6 个元素。
    - 单跑一次通过的场景可能仍在写坏内存，所以又用 glibc 的堆检查（`MALLOC_CHECK_=3`）把全部直接场景跑了一遍，全部通过。记录在 `smoke-16/linux/`。
    - 在 lp38 上把第 13 步的全部目标重跑一遍（`nall`，10095 个，比 lp37 的 `lall` 多 140 个）：通过 9246 个，没有一个目标从通过变为失败，68 个从失败变为通过。`lall` 中执行完的绑定有 2 个这一轮没有执行，都在主扫描的前几步执行过（`Units_UnitsLexicon::Creates()`、一个列表迭代器的默认构造函数）。记录在 `smoke-16/linux-all/`。

## D187 补类型缺口与构造；math 函数委托（2026-12-12）

状态：源码实现完成；生成器单测 791 项，789 通过、2 项平台跳过；p100 索引上的离线生成见第 7 点。第一次三平台构建中 Linux lp35 原生编译失败，已修正并重新开始（第 9 点）。preview.21 三个平台都已构建打包（第 10 点）；桌面 cp102-01 与 GLES c80-01 因主机睡眠失败，扫描代码修正后重跑的 cp102-03、c80-03 已通过（本机矩阵）；Linux lc36-01 因主机断电中断，重跑的 lc36-02 已通过。preview.21 三个平台的本机矩阵都已通过；干净系统、CI、公共发布未执行。

1. **来源。** 用户在 FULL-04 中选择“补类型缺口与构造”。三类问题都要改 ABI：D184 补充所列 28 个成员只能以 `IntPtr` 传递 OCCT 自己的类型；七个 `math_*` 抽象函数类没有委托版本，`math_BrentMinimum`、`math_FunctionRoot`、`math_NewtonFunctionRoot`、`math_BFGS`、`math_NewtonMinimum`、`math_Powell`、`math_FunctionSetRoot`、`math_GaussSetIntegration` 等在 C# 里得不到可传的函数对象；`DrawFairCurve_Batten`、`DrawFairCurve_MinimalVariation` 只有 `void *` 构造，没有公开构造形式。
2. **模板实例（`generator/occtwrap/alias_instances.py`、`concrete_templates.py`）。**
   - 成员别名与命名空间别名（`BRepGraph_Tool::CoEdgeUsage`、`IMeshData::VectorOfInteger`）经名称解析找到它所指的特化。
   - `handle<const T>` 只去掉紧跟在 handle 实参前的限定符；此前去掉全部 `const`，`NCollection_Map<const Standard_Transient *>` 因此对不上。
   - 模板实参中的非模板类，其头文件记为 `argument_headers`；显式实例化失败时带上这些头文件再试一次，只有能编译、或失败的成员函数更少时才采用（`IntPolyh_Array<IntPolyh_Triangle>`：缺 `IntPolyh_Triangle` 的完整定义时构造函数、`Value` 等 6 个成员失败，带上后只剩 `Dump`）。
   - 显式实例化失败、而每个错误都能归到某个成员函数体时（`IntPolyh_Array<T>::Dump` 调用 `T` 没有的无参 `Dump`），改为隐式实例化（`static_assert(sizeof(T) > 0)`），这些成员记为 `uninstantiable_members`，按“C++ 中也不可调用”计入 cpp_noncallable，不算待办。诊断中有任何不带位置的错误（如 Clang 达到错误上限时的 “too many errors emitted”）就不采用，因为失败成员可能没列全。Clang 把隐式实例放在 `ClassTemplateDecl` 之内，`extract` 对这类配方也在其中查找。第 9 点补充：隐式实例按包装层的用法探测（删除对象，需要析构函数与 vtable），不可实例化的成员中有虚成员时整个实例待办。
   - 试跑（p100 的 OCCT 安装与真实 Clang，`G:\proCache\OCCT.CSharp.Wrapper\d187-probe-02`，已归档到 `reports/typed-gaps-20261212/`）：8 个实例全部进入索引，`IntPolyh_Array` 三种的 `uninstantiable_members` 都只有 `Dump`，`IntPolyh_Array<IntPolyh_Triangle>` 使用了实参头文件。它们是：`BRepGraphInc::Instance<…Kind::CoEdge>`、`NCollection_Shared` 的四种（`NCollection_DynamicArray<int>`、`NCollection_DataMap<int, bool>`、`NCollection_Array1<BRepMesh_Vertex>`、`NCollection_Map<const Standard_Transient *>`）、`IntPolyh_Array<IntPolyh_Edge/PointNormal/Triangle>`。`NCollection_Shared` 的代理带 `CopyContainer`/`AssignContainer`，C# 可以填入内容。改为“总是再试一次、更少才采用”后，d187-probe-03 用最终源码复查 IntPolyh 三种与 `NCollection_Shared<NCollection_DynamicArray<int>>`：都进入索引，`IntPolyh_Array<IntPolyh_Edge>` 不再多带头文件，三种都只排除 `Dump`。
3. **math 函数委托（D184 的同一机制）。** `native/common/MathEvaluatorCallbacks.hxx` 七个类、`generator/templates/EvaluatorCallbacks.Math.cs` 七个委托，归 Foundation：`MathFunctionEvaluator`（`math_Function`）、`MathFunctionWithDerivativeEvaluator`、`MathMultipleVarFunctionEvaluator`、`MathMultipleVarFunctionWithGradientEvaluator`、`MathMultipleVarFunctionWithHessianEvaluator`、`MathFunctionSetEvaluator`、`MathFunctionSetWithDerivativesEvaluator`。多变量的类构造时给出变量个数，方程组再给方程个数（`Evaluators.i` 的 `OCCT_MANAGED_VARIABLES_EVALUATOR`、`OCCT_MANAGED_EQUATIONS_EVALUATOR`）；个数不大于 0 时抛 `ArgumentException`。向量与矩阵逐个复制，下界任意；Hessian 与 Jacobian 按行；长度不符抛 `ArgumentException`。委托返回 `false` 即 OCCT 的“不能求值”。七个头文件按 SHA-256 审核。只有 `math_PSO`、`math_GlobOptMin` 保存函数地址，指针参数已由 D186 自动依赖，不需要新的保存规则。
4. **`void *` 构造（`generator/occtwrap/raw_pointers.py`）。** 配置 `typed_void_pointers` 按签名和参数名给出该地址实际所指的类（三个生产配置相同）：DrawFairCurve 只把这个地址转回 `FairCurve_Batten` / `FairCurve_MinimalVariation` 使用。参数改为该类的代理，并按 D186 让新对象依赖它。规则只接受 `void *` 参数和已批准的类；没有被使用的规则使生成失败（规则所属的类不在本次索引时不检查）。
5. **仍不处理，记为剩余：**
   - 元素是裸指针的容器（`Graphic3d_Structure` 的 `Network` 三个重载与 `RecomputeStructures`，`BRepMesh_Classifier::RegisterWire`）和 `NCollection_List<Handle(TopOpeBRepDS_Interference)>::Iterator`（`FDS_data`），仍以 `IntPtr` 传递；实际数目以 preview.21 的生成结果为准。
   - Windows 上 OCCT 没有导出构造函数或缺少 vtable 的类型（`IVtkOCC_SelectableObject`、`IVtkOCC_ViewerSelector` 等）：不修改 OCCT 源码就无法提供，C++ 同样不能构造。
   - 没有委托版本的其他抽象类：`Poly_MakeLoops2D/3D` 的 Helper、`BVH_BuildTool`/`BVH_Set`、`RWObj_IShapeReceiver`、`Media_IFrameQueue`。
6. **版本与用例。** ABI 变化，按 D178 升为 `8.0.1-preview.21`。消费者新增 5 个用例（需 preview.21 的包）：`managed-math-one-variable`、`managed-math-several-variables`、`managed-math-equation-systems`、`managed-math-errors`（`EvaluatorCases.cs`），`kept-batten-behind-a-void-pointer`（`KeptReferenceCases.cs`）。单测新增 7 项（`test_evaluator_callbacks`、`test_raw_pointers`、`test_alias_instances`）。
7. **离线生成（gen21，p100 索引，不含新模板实例）。** 作者目录的生成器与配置，加 p100 的索引、发现结果和 OCCT 头文件，只运行 `emit`，再对 Foundation、Draw 运行 SWIG。前四次失败都出在试跑的准备上，与生成器无关，日志都保留（`reports/typed-gaps-20261212/gen21/logs/gen21.emit-01` 至 `-04`）：01 准备脚本的正则在 heredoc 中丢失反斜杠，路径没有改写；02 记录的散列只改了一轮，引用了中途散列；03 复制时没有带 OCCT 安装的头文件；04 用目录联接指向 w99 的头文件，`Path.resolve()` 解析回 w99，与证据中的路径不符。第五次改为把所有旧散列映射到最终散列直到不变（2 轮后为 0），并复制 7478 个头文件，`emit` 通过（197 秒）。与 p100 的生产计划相比：
   - 成员 179383 个、排除 5993 项，均不变；除路径与随路径变化的证据散列外，只有两个 DrawFairCurve 构造变化：参数由 `void *`（`NativeAddress`）改为 `FairCurve_Batten *` / `FairCurve_MinimalVariation *`，`retained`，`parents` 为 `TheBatten` / `TheMVC`。
   - 求值委托约定由 4 个增至 11 个，支持类型新增 12 个（7 个 `Math*Evaluator` 与 5 个委托类型的归属）；`kept-references` 未审核 0、未使用 0。
   - ABI 指纹由 `BCC70587…` 变为 `31093B39…`（版本号与新支持类型）；其他 23 个接口文件只有指纹字符串不同。
   - SWIG（4.5.1）：Foundation、Draw 均退出 0，无警告；C# 中有 7 个 `Math*Evaluator` 类，构造函数与委托和消费者用例一致；`Handle_DrawFairCurve_Batten.Create(FairCurve_Batten)` 与 `Handle_DrawFairCurve_MinimalVariation.Create(FairCurve_MinimalVariation)` 调用 `BorrowedDependents.Depend`。
   - C# 编译（mt22h-01，只编译托管部分）：p100 的生成 C#，把 Foundation、Draw 换成 gen21 的 SWIG 输出与托管支持文件，再编译作者目录的消费者：0 错误；20 条警告与 p100 自身托管构建的完全相同（CS0108、CS8981），没有新增；用户 PATH 前后一致。
   - 新的模板实例只能由实际构建的索引产生，这里不检查；证据与脚本在 `reports/typed-gaps-20261212/`（gen21 与 mt22h 目录已删除，见清理第三十二轮）。
8. **附带修复。** `reports/linux-x64-20261120/scripts/wsl_cache_limit.sh` 用 `pgrep -f` 找目标进程时匹配到自己的命令行，目标结束后不会退出（lp34、lc34-02 的两个限制脚本一直空转到本次停止）；现忽略自身。
9. **第一次三平台构建：lp35 失败与修正（2026-12-13）。**
   - 桌面 w100/p101、GLES g79、Linux lp35 并行开始。lp35 约 2 小时后在原生编译失败（首次失败证据 `reports/typed-gaps-20261212/lp35-failed/`）：`Modeling_wrap.cxx` 的 `delete arg1` 需要 `BOPTools_PairSelector<2>` 的 vtable，vtable 实例化全部虚成员，而 `RejectNode`（`override`）在 N=2 时用三维 `BVH_Box` 构造，不能编译（OCCT 模板本身的缺陷）。
   - 原因在第 2 点的隐式实例规则：显式实例化只在 `RejectNode` 函数体出错，被当作“该成员不可调用、类可用”；但虚成员的函数体是每个对象都需要的，这个类在 C++ 中也无法创建或销毁。lp35 的 646 个候选中隐式实例共 4 个，只有它是多态类；IntPolyh 三种不受影响。
   - 修正（`alias_instances.py`）：隐式实例的探测按包装层的用法使用对象（`delete` 一个指针，定义析构函数及多态类的 vtable），失败则待办；另外不可实例化的成员中有虚成员时也待办。p100 安装上的真实 Clang 复查：探测重现 lp35 的同一错误，`BOPTools_PairSelector<2>` 改为待办；44 个候选中 9 个进入索引、35 个待办，其余结果不变（`d187-probe-04`、`-05`）。单测 791 项通过（2 项平台跳过）。
   - 桌面 p101 与 GLES g79 用的是同一生成器，当时仍在生成阶段（约 2 小时），停止以免几小时后在同一处失败；两者的小文件已归档，工作副本删除。没有任何 preview.21 的包产生，版本号不变。重新开始：桌面 w101/p102、GLES g80、Linux lp36。
10. **preview.21 构建；主机睡眠打断两个 Windows 矩阵（2026-12-13）。**
   - 三个构建都打出 9 个包，PATH 前后不变，`BOPTools_PairSelector<2>` 在三者都是待办。Linux lp36：生成成员 179355（lp34 为 179232），别名实例 606 个进入索引、39 个待办，ABI `3D04022115F85E95…`。桌面 p102：179506（p100 为 179383），607/35，托管警告 20 个与 p100 相同，ABI `BEF7BB975BAEDB96…`。GLES g80：179098（g78 为 178975），606/35，警告与 g78 相同，ABI `8FE9336A27105AC7…`。
   - 桌面 cp102-01、GLES c80-01 失败：收集那一遍 147/147，依赖框架那一遍 147/148，`full04-construct-dispose-sweep` 抛出 8 次（GLES 7 次）“The sweep child ended (exit code -1) outside a target”。原因不在封装器。主机 11:27:33 由应用程序接口请求睡眠（Kernel-Power 187、42），12:57:01 才唤醒。扫描处于重试阶段，子进程几乎都在第一个目标就结束，大部分时间花在启动上。父进程看门狗的 `Stopwatch` 把睡眠时间也计入了，唤醒后每个工作线程中仍在启动的子进程都被当作沉默超过 90 秒而终止（退出码 -1 即 `Kill`）。这些子进程还没写出任何行，于是以 “outside a target” 结束。睡眠时 cp102-01 有 8 个分段在运行，c80-01 有 7 个（另一个已在 11:27:41 完成），与异常次数一致；另外没有出现 “hung” 结果。
   - 修正（`tests/Production.Consumer/SweepCases.cs`）：看门狗每秒轮询一次，如果距上次轮询超过 30 秒，说明主机曾挂起，沉默计时重新开始。这不放宽对真正挂起的判断。证据：`reports/typed-gaps-20261212/matrix-sleep-20261213/`，含电源事件摘录与睡眠前一分钟内写过的 16 个扫描分段（其中 15 个仍在运行）。用旧代码开始的重跑 cp102-02、c80-02 在 5 分钟后停止，改为 cp102-03、c80-03；四个目录归档后已删除（manual-cleanup.md 第三十三轮）。这次修正只在正常路径上经过编译和运行，挂起路径本身没有被真正的睡眠检验过。
   - Linux lc36-01（WSL）同时在运行，用的是旧代码，睡眠前后没有中断：没有分段停在睡眠时刻；唤醒后 `Handle_AppStdL_Application.Retrieve` 的 8 个重载被判为 hung，lc34-02 中这 8 个重载同样是 hung，属于原有行为。
   - 本会话开启了“保持唤醒”，只阻止空闲睡眠，不改用户设置；手动睡眠或合盖仍会睡眠。
   - GLES c80-03 通过（20:05，PATH 不变，`passed_local_matrix_only`）：GC 压力那一遍 147/147，依赖框架与自包含各 148/148（含本决策新增的 math 委托、`void *` 构造与模板实例用例），7 个负面场景通过。扫描：依赖框架 245244 个目标、195589 通过、34203 个异常、20913 个子进程；自包含 205075 个目标、188395 通过。运行归因成员 167687/179098（c78-01 为 167427/178975），24 个模块都有运行证据。
   - 桌面 cp102-03 通过（20:19，PATH 不变，`passed_local_matrix_only`）：GC 压力 147/147，依赖框架与自包含各 148/148，7 个负面场景通过。扫描：依赖框架 245769 个目标、196001 通过、34247 个异常、20991 个子进程；自包含 205523 个目标、188817 通过。运行归因成员 168037/179506（cp100-01 为 167774/179383），25 个模块都有运行证据。两次 Windows 矩阵都用了修正后的扫描代码，期间没有睡眠，挂起路径仍未经检验。Linux lc36-01 仍在运行。
   - 证据归档到 `reports/consumers-preview21-20261213/`（cp102-03、c80-03，大文件 gzip，散列为原文件）。包已复制到 `feeds\8.0.1-preview.21-p102`、`feeds\8.0.1-preview.21-gles-g80`，与构建 feed 逐个核对散列。
   - Linux lc36-01 中断（2026-12-13 23:39）：主机断电重启（Kernel-Power 41，无蓝屏代码，电源键时间 23:39:14；Windows 事件日志最后一次心跳 23:19:53）。WSL 内扫描到 23:39:31 一直正常：依赖框架那一遍已有 579 个分段、约 46 万行，内存分配失败每小时几次，与白天相同；最后写入的 5 个分段末尾是空字节（断电截断）。矩阵无法续跑，证据归档到 `reports/typed-gaps-20261212/lc36-01-interrupted/`（含电源事件与 WSL 日志摘录）后删除工作副本，重跑为 lc36-02（23:50 开始，使用含挂起修正的扫描代码）。断电原因从日志中无法判断。
   - Linux lc36-02 通过（2026-12-13 23:51 至 2026-12-14 05:10，约 5 小时 20 分，期间没有其他构建；Windows 持久 PATH 前后不变，`passed_local_matrix_only`）：收集那一遍 143/143（40482 次回收），依赖框架与自包含各 144/144（lc34-02 为 139，新增的是本决策的 5 个用例），7 个负面场景通过。扫描：依赖框架 254316 个目标、193160 通过、36412 个异常、20946 个子进程（重试 49348 个目标），故障 14642 个；自包含 204968 个目标、185886 通过、10615 个异常。56 个 hung 按类别与 lc34-02 相同（含 `AppStdL_Application.Retrieve` 的 8 个重载）。没有对象的类型 265 个（lc34-02 为 258）。运行归因成员：依赖框架 165713/179355（lc34-02 为 165445/179232），自包含 160131，24 个模块都有运行证据；驱动现在对每种部署各运行一次成员归因。证据归档到 `reports/consumers-preview21-20261213/lc36-02/`（`lc36-02.SHA256SUMS`），包复制到 `feeds\8.0.1-preview.21-linux-lp36`，与构建 feed、消费者 feed 逐个核对散列。这次没有睡眠，挂起修正的挂起路径仍未经检验。
   - 类型缺口复核（p102 的绑定计划，`opaque-occt-p102.json`）：按引用接收 OCCT 自己的类型、而该类型没有 C# 类、只能以 `IntPtr` 传递的成员，从 D184 补充的 28 行、12 种类型降到 5 个成员、4 种类型：`NCollection_Map<Graphic3d_Structure *>`（2 个）、`NCollection_Sequence<const gp_Pnt2d *>`、`NCollection_Shared<NCollection_Map<const Standard_Transient *>>` 的句柄、`NCollection_List<Handle(TopOpeBRepDS_Interference)>::Iterator`（`FDS_data`），都是第 5 点列出的暂不处理项（元素为裸指针的容器、TopOpeBRepDS 的列表迭代器；`SelectMgr_AndOrFilter::SetDisabledObjects` 的共享集合元素也是裸指针）。另有系统与第三方类型（`HWND`、`tagMSG`、`AVStream` 等）同样以地址传递，不属于 OCCT 自己的类型。

## D186 保存地址的参数、副本与返回值（2026-12-11）

状态：完成，本机三平台。preview.20 的桌面 cp100-01、GLES c78-01、Linux lc34-02 消费矩阵通过；Linux lc34-01 因用例未跟上本决策的平台差异而失败（见第 9 点）。干净系统、CI、公共发布未执行。使用说明与规则格式见 [kept-references.md](kept-references.md)。

1. **来源。** 桌面 preview.19（w98/p99）打包后，cp99-01 的 `evaluator-errors-and-lifetime` 以 0xC0000005 结束：`AdvApprox_SimpleApprox` 构造时只保存求值函数的地址，C# 代理没有保活它。D184 说明文档写的“包装层会保活”不成立，已更正。自动保活（D179）只识别按存储类型能匹配的成员，基类指针、嵌套结构、`Handle` 背后的裸指针和无名联合都漏掉。
2. **核对范围。** 用 p99 的索引和源码逐项比较：源码中 396 处保存参数地址的位置；`Handle` 参数变成裸指针的位置；按值返回或隐式复制、且存有对象指针的类型；析构函数删除裸指针的类型。确认的缺陷类别：参数被提前释放；弱指针悬空；副本与返回值在来源之后使用；`IntPatch_Polyhedron` 等 17 个类型的隐式副本重复释放；`BinObjMgt_Persistent.SetOStream` 保存了只活一次调用的临时流；`OpenGl_Group.AddElement` 双重拥有。
3. **规则。** `generator/config/kept-references.json`（三个生产配置共用）列出已核对的成员及源码依据，`generator/occtwrap/kept_references.py` 应用。参数：96 行依赖、43 行共享 `Handle`、11 行接管依赖、1 行移交所有权、1 行输出流等；177 行“不保存”。凡接收者能保存而没有核对的参数、匹配不到成员的规则，都使生成失败。隐式副本的类型含对象指针时自动改为依赖来源的 `Create(other)`；非静态方法返回这种类型时自动依赖接收者。
4. **释放顺序。** `BorrowedDependents` 重写；生成的 `Dispose(bool)` 在终结路径上也先释放依赖者。原因：`Message_ProgressScope`、`BRepGraph_MutGuard` 等析构函数访问父对象，而终结器顺序不定。对照程序（20000 条链）旧代码 12 条顺序错误，新代码 0。
5. **不兼容变化。** 116 个类型的部分或全部公开构造函数改为 `Create(...)`，另有 134 个类型的复制构造改为 `Create(other)`；`SetOStream()` 改为 `SetOStream(NativeMemoryStream)`；17 个类型不再导出复制。释放被依赖的对象后，依赖者立即失效。
6. **平台差异。** 只有 Linux 的库导出 `BRepGraph_CopyRemap`、`LDOM_XmlReader`、`RWObj_MtlReader`、两个 `BRepClass3d_BndBoxTreeSelector*` 的构造函数，规则以 `platforms` 标注；离线检查发现了它们。
7. **不处理，作为原生合同写入文档：** `NativeAddress` 指针（D179）、未加入文档的 `TDataStd_TreeNode` 链接、对象释放后的 `SelectMgr_EntityOwner.Selectable()`、静态 `TDocStd_Owner.SetDocument`。
8. **preview.19 的处理。** p99 的包只作诊断；Linux lp33 人工停止（`/opt/occtwrap/work/lp33/ABORTED.txt`），GLES 未构建。包与 ABI 变化，按 D178 升为 preview.20。证据：`reports/kept-references-20261211/`。
9. **preview.20（2026-12-12）。** 桌面 w99/p100：179383 个成员，三个表面文件与 p99 逐字节相同，ABI `BCC70587…`；GLES g78：178975，与 g76 相同，ABI `068D4BB8…`；Linux lp34：179232，ABI `4D4CAA99…`。三个平台托管警告都是 CS0108 18 个、CS8981 2 个。桌面 cp100-01 与 GLES c78-01 都通过：GC 压力那一遍 142/142（含 `KeptReferenceCases.cs`），依赖框架与自包含各 143/143，7 个负面场景通过。Linux lc34-01 失败：`ldom-reader-records-and-integer-text` 仍用反射找 `LDOM_XmlReader` 的构造函数，而第 6 点使它在 Linux 上成为 `Create`；用例改为反射调用 `Create`（Windows 上确认它不存在），lc34-02 通过：依赖框架与自包含各 139/139，GC 压力那一遍 138/138，7 个负面场景通过。运行归因成员：桌面 167774/179383，GLES 167427/178975，Linux 165445/179232。证据：`reports/consumers-preview20-20261212/`。

## D185 Visual Studio 更新后的 vs_servicing_update 迁移（2026-12-11）

状态：新锁已冻结，两条迁移收据通过校验；单测 765 项，763 通过、2 项平台跳过；桌面构建 w98/p99 已通过工具链核对。

1. **现象。** preview.19 的首次桌面构建 w97/p98 在工具链核对处停止（退出码 1），没有生成或编译任何内容。原因不在本项目：Visual Studio 18 的两个实例于 2026-12-09 更新，2026-12-11 15:46 又装了一个 .NET 工作负载。p97（2026-12-07）早于这次更新。
2. **实际差异**（p98 的 `observed-tools.json` 与旧锁逐文件比较）：
   - 没有变化：MSVC 14.44、Clang、CMake、Ninja、SWIG、Python、SDK 补充目录、全部头文件、环境、OCCT 源码；冻结的 SDK 10.0.402 及其 10.0.13 运行时与 pack（10046 个文件逐字节相同）。
   - 系统 .NET：并存的 11.0.0 换成 11.0.1，10.0.15 换成 10.0.16（删 26082、增 25488 个文件），另有 `dotnet.exe`、`dnx.cmd`、`ThirdPartyNotices.txt`。
   - VC 辅助目录 12 个文件（ETW 堆分析库、图形调试组件）、Windows SDK 6 个工具辅助 DLL：都不在记录的 LIB 路径上，也不是编译器、链接器、`rc.exe` 或 `mt.exe`。
   - Windows SDK 的 `um/x64` 新增 6 个导入库（`Gdi32.Lib` 等）：SDK 补充目录里有同名库，并排在 LIB 的最前面，链接器不会读到新增的这几个。
3. **验证。** 用更新后的工具和 p54 原来的 ninja 命令，对没有改动过的 p54 目标文件重做一遍：4 个工具包的资源文件与原产物完全相同；重新链接的 `TKOpenGl.dll` 除时间戳外逐字节相同。另用 SDK 10.0.402 离线编译并运行一个 net10.0 程序：编译引用 10.0.13，不下载任何包，运行在 10.0.16 上。TKernel、TKService、TKV3d 通过 ninja 不保留的响应文件链接，没有重新链接。
4. **规则。** `toolchain_migration.py` 新增 `vs_servicing_update`：除上述三个根目录和 `dotnet.exe` 外，身份必须完全相同；冻结的 SDK、运行时、pack 必须逐字节相同；两个 native 根目录中每个变化的文件都要列在收据里，而且只能属于固定的三类辅助文件，或是被 LIB 中更靠前的同名库遮住的新增库；头文件、已有的链接库、删除文件一律拒绝。单测覆盖 16 种应拒绝的变化。只授权复用 native 输入（三方构建、OCCT 安装、Clang AST 证据），SWIG、C#、bridge、托管输出全部重新生成。
5. **记录。** 新锁 SHA-256 `1D89B42D…`，旧锁在 `versions/production/history/win-x64-before-vs-servicing-20261211.lock.json`；收据 `versions/production/migrations/20261211-vs-servicing-update.json`（来自 D170 的锁）与 `…-from-20261119.json`（来自 D170 之前的锁，p54 与三方构建使用）；采集与探针在 `reports/toolchains/20261211-vs-servicing-capture-04/` 和 `G:\proCache\OCCT.CSharp.Wrapper\vs-servicing-20261211-01`。
6. **后续。** Visual Studio 再次更新时还会停在同一处，需要重新采集并走同一条迁移。cp97-05、cp97-06 的依赖框架部署运行在更新之后的 10.0.16 上。

## D184 求值函数回调；第十九批并入 preview.19（2026-12-11）

状态：源码实现完成；单测、Linux 离线生成计划与 SWIG、真实 OCCT 上的小模块运行通过；生产构建、打包、消费者运行未执行（随 preview.19）。

1. **缺口。** 对 p97 的 14879 个托管类做可达性检查：89 个类在 C# 里得不到对象。其中 `Interval`、`FilletPoint`、`MyDirectPolynomialRoots`、`BRepGraph_CopyRemap` 的构造函数 OCCT 没有导出，C++ 同样用不了；`BRepLib_PointCloudShape` 是没有直接构造的抽象类。真正的封装缺口是只供调用方派生的抽象类，主要是四个求值函数类，它们让约 80 个成员无法使用（`AdvApprox_ApproxAFunction`、`AdvApprox_SimpleApprox`、`AdvApp2Var_ApproxAFunc2Var`、`GeomLib_MakeCurvefromApprox`、样条与函数相乘等）。此前这些成员都记为“已生成”。
2. **实现。** 每个抽象类对应一个密封的 C# 类，构造时传入委托；合同与用法见 [evaluator-callbacks.md](evaluator-callbacks.md)。没有新增公开的 `IntPtr`。托管异常不跨越 P/Invoke，以文本形式在 native 侧重新抛出。四个头文件按 SHA-256 审核，变化时生成失败。
3. **验证。** 单测新增 5 项，共 763 项，761 通过、2 项平台跳过。lp32 索引离线 `emit` 加 SWIG：四个类生成，成员 179232、待办 0 不变。小模块（WSL，真实 OCCT）：曲线乘积系数 0.125；圆弧曲线逼近误差 7.6e-08、曲面 1.8e-07，都在容差内；异常文本、空委托、释放后使用、终结器都符合合同。证据：`reports/evaluator-callbacks-20261211/`。离线检查先后发现审核摘要大小写与索引不一致（会让生产生成失败，已改并加单测）和检查脚本自身读错模板目录。
4. **消费者用例。** 新增 `EvaluatorCases.cs` 4 个、`RetainedTextCases.cs` 4 个（由 D182、D183 草稿移入），需 preview.19 的包才能编译；`full04-workflow-draw-step-session`（Draw 会话读 STEP）已在 preview.18 的包上单独运行通过。
5. **仍无对象的抽象类。** `Poly_MakeLoops2D/3D` 的 Helper（约 17 个成员）、`BVH_BuildTool`/`BVH_Set`、`RWObj_IShapeReceiver`、`Media_IFrameQueue`。列为待办，不计入“可用”。
   **补充（2026-12-11，扫描试跑 f20a 复查）：** 另有 28 个已生成成员按引用接收 OCCT 自己的完整类型，而该类型没有 C# 类，参数只能写成 `IntPtr`（D179 的“调用方负责地址”形式），C# 里得不到可传的对象。共 12 种类型：`BRepGraphInc::Instance<CoEdge>`、`IntPolyh_Array<Edge/Triangle/PointNormal>`、`NCollection_Shared<…>` 四种、`NCollection_Map<Graphic3d_Structure*>`、`NCollection_Map<const Standard_Transient*>` 的共享句柄、`NCollection_Sequence<const gp_Pnt2d*>`、`NCollection_List<Handle(TopOpeBRepDS_Interference)>::Iterator`。清单：`reports/full04-schema13-trial-20261211/opaque-occt.json`。补这些类型会改变 ABI，排在 preview.19 之后的版本，不在三平台构建中途改生成规则。
6. **第十九批。** 桌面 cp97-06（w96/p97，扫描源码 `3ea7d197…`）：依赖框架 128/128；自包含 127/128，负面场景未运行，矩阵失败。失败的是扫描自身的规则：`IGESGeom_ToolBSplineCurve.ReadOwnParams` 在扫描中结束进程，单独重跑 3 次却都通过，被判为“未复现”。单独运行 300 次，137 次结束进程（46%）：OCCT 读取未初始化的 `anIndex`（`IGESGeom_ToolBSplineCurve.cxx:59–129`），与封装无关。扫描改为单独重跑最多 20 次。preview.19 已改变 ABI，三个平台都要重建，因此不再为第十九批补跑 preview.18（不做 c76-04、lc32-05）；第十九批在 preview.18 上如实记为**未通过**，其内容随 preview.19 的矩阵验证。
7. **第 11 步试跑发现的两处所有权缺陷（未修，各版本都有）。** 修复要改生成输入和 ABI，放到 preview.19 之后的版本，不为此重建 preview.19：
   - `Handle_OpenGl_Group.AddElement(OpenGl_Element)`：`OpenGl_Group::Release` 以 `OpenGl_Element::Destroy` 删除元素（OpenGl_Element.hxx、OpenGl_Group.cxx），而元素的代理仍拥有并删除它，结果是堆损坏。p99 生成的 70 个“对象留存裸指针参数”中逐个查看，只有这一个会被接管并删除。计划：调用后代理放弃所有权并依附于组。
   - 隐式 C++ 拷贝与原对象共享由析构函数释放的裸指针：`IntPatch_Polyhedron`、`IntCurveSurface_ThePolyhedronOfHInter` 已由扫描证实；源码扫描另列出待逐个确认的 `IntPatch_PrmPrmIntersection_T3Bits`、`LDOM_SBuffer`、`OSD_File`、`OSD_SharedLibrary`、`RWObj_ObjWriterContext`、`Standard_ReadLineBuffer`、`LocOpe_CSIntersector` 等（reports/full04-schema14-trial-20261211/own-scan.txt）。计划：对确认的类不再提供拷贝构造，并单列原因。
   扫描报告中这两类目标的原因写作 OPEN WRAPPER DEFECT；它们的参数不是有效参数，所以不影响通过条件。

## D183 LDOM_XmlReader 的两个成员（2026-12-11）

状态：源码实现完成，单测、Linux 离线生成计划和原生对照程序通过；SWIG、wrapper 编译、托管运行、打包未运行（随 preview.19）。只影响 linux-x64：Windows 的 TKCDF.dll 不导出 `LDOM_XmlReader` 的成员，两个 Windows 配置仍按 C++ 不可调用排除。

1. **`ReadRecord`（Linux 唯一待办）。** 分析见到 `goto` 就拒绝，成员随后落入“流可能被 `LDOM_OSStream` 保存”的通用待办。源码逐条核对：输入流只用于 `getline`、`read`、`gcount`（LDOM_XmlReader.cxx 139–147）。分析与语句顺序无关，每个使用点都检查，函数内的 `goto` 藏不住任何使用；它只影响“返回流引用的函数不会落到函数末尾”的证明。`stream_arguments.py` 因此只在返回流引用时拒绝 `goto`；`try`、间接 goto、协程、内联汇编照旧拒绝。两个平台的索引中受影响的成员只有这一个。
2. **`getInteger`（封装语义缺陷）。** 原函数要求 `strtol(theStart)` 恰好停在 `theEnd`（787–801），两个托管字符串是两个缓冲区，条件永远不成立，preview.18 及以前的 Linux 包总是返回“不是整数”。`reviewed-inputs` 新增一类 `text_suffixes`：C# 签名不变，`theEnd` 传 `theStart` 中该位置之后的文本，`OCCTBinding::TextSuffix` 核对它是后缀（否则抛 `Standard_DomainError`），再传同一缓冲区内的地址。例：`getInteger(value, "12>", ">")`。已生成的成员里，带两个以上字符指针且名称表示首尾的只有这一个。
3. **验证。** 单测新增 4 项，共 758 项，756 通过、2 项平台跳过。lp32 索引离线 `emit`：成员 179231 → 179232，排除 5611 → 5610，待办 0，没有移除或改变其他成员；`getInteger` 经适配函数调用。原生程序（ASan，链接 lp32 的 OCCT）：一段 XML 依次得到声明、开始元素、文本、结束元素；直接传两个缓冲区时整数识别失败，经 `TextSuffix` 后正确。证据：`reports/stream-goto-20261211/`。
4. **消费者用例草稿**（D182、D183 共 4 个）已移入 `tests/Production.Consumer/RetainedTextCases.cs`（2026-12-11），编译需要 preview.19 的包。

## D182 补齐保存 C 字符串地址的成员（2026-12-11）

状态：源码实现完成，生成器单测与 Linux 离线生成计划通过；SWIG、编译、运行、打包未运行（随 preview.19 三平台构建）。来源：D179 第十九批的单独运行复查。

1. **缺陷。** D133/D134/D136 规定：OCCT 会保存传入地址的 `const char*` 参数，用进程期的 `Utf8Symbol` 传入，不能用调用后即释放的封送字符串。复查中 `NCollection_UtfIterator<char>` 以字符串构造后读 `BufferHere()`、`BufferNext()`，单独运行时解码失败（`DecoderFallbackException`）：迭代器的 `myPosition`/`myPosNext` 指向已释放的临时缓冲。扫描里它通过，应是那块内存当时还没被改写。preview.18 及以前含这些成员的包都有此缺陷。
2. **范围（文本扫描 1330 个带字符串参数的 OCCT 函数定义，人工核对每个命中）。** 漏登记 13 个原成员：`NCollection_UtfIterator<char>` 的构造与 `Init`；`Standard_ArrayStreamBuffer` 的构造与 `Init`；`IVtkTools_SubPolyDataFilter::SetIdsArrayName`；`MoniTool_Timer::Timer/Start/Stop` 与 `MoniTool_TimerSentry(name)`（名称地址本身就是进程级映射的键，MoniTool_Timer.cxx 64–78）；`TDF_DerivedAttribute::Register` 的两个名称（TDF_DerivedAttribute.cxx 67–79）；`Interface_FileReaderData::AddParam` 的 CString 形式（以长度 -1 追加，Interface_FileReaderData.cxx 73–79）与 `StepData_StepReaderData::AddStepParam`；`Draw_Drawable3D::RegisterFactory`（同为映射的键）。其余带字符字段的类型（VRML、LDOM、`Standard_Type`、`Message_ProgressScope` 等）复制文本，或只由内部以字面量设置，不改。`char16_t` 参数没有命中。
3. **修复。** `generator/config/retained-cstrings.json` 两个平台各加 13 条（10 → 23），每条固定原声明、符号与源文件哈希；`retained_cstrings.py` 的合同新增：静态成员、接收对象以外的存储（`retained_in` 必须写明位置）、多个参数与省略的原生默认值（`parameter_indexes`、`omitted_default`）、按字节数借用（`extent_parameter_index`，长度超过符号字节数时抛 `ArgumentOutOfRangeException`）。另修一处顺序问题：合同原来跳过当时被排除的类型，而 `auto_external_bases` 之后才放行 VTK 与 `std::streambuf` 的派生类，登记会被无声忽略；现在都保留，输出绑定计划时才按最终排除清单过滤。
4. **C# 影响（不兼容）。** 这些成员的参数由 `string` 改为 `Utf8Symbol`（`Utf8Symbol.Intern("…")`）。迭代器、计时器、数组名和工厂名拒绝 null 符号；`Register` 与 `AddParam` 保留原来的 null 含义。覆盖分母和成员数不变。
5. **验证。** `test_retained_cstrings.py` 新增 6 项，全套 754 项，752 通过、2 项平台跳过。用 lp32 的索引离线运行 `emit`（不含 SWIG 与编译）：成员 179231、排除 5611 都不变，合同 64 → 114 行（`RegisterFactory` 由 40 多个 Draw 派生类继承），改变参数形式的成员 49 个，其余不变。证据：`reports/retained-cstrings-20261211/`。
6. **待办（第十九批三平台拷贝完源码之后）。** 消费者加运行用例：释放符号代理并回收后继续迭代 UTF 文本、按名称重复取计时器、数组流按字节数读取与越界拒绝。`SweepCases.cs` 以非空符号代替 `Utf8Symbol()` 的 null 默认值，否则拒绝 null 的成员只会得到异常。

## D181 NCollection_Handle 由对象构造时接管参数的独立副本（2026-12-08）

状态：完成（本机）。preview.18 三个平台打包，消费矩阵 cp97-01、c76-01、lc32-01 本机通过（第 5 条）；干净系统、CI 未运行。来源：D179 第十六批扫描（cp96-06）。

1. **缺陷。** `NCollection_Handle<T>(T *theObject)` 把指针交给内部引用计数的 `Ptr`，最后一个句柄释放时 `delete` 它（NCollection_Handle.hxx 46–50、79–82）。生成器的可空值指针规则（`qualify_value_pointers`，D179）把该参数当作借用：C# 传入参数代理自己的对象，代理之后也删除它，形成两个所有者。cp96-06 中 DynamicArray 形式单独 12 次有 11 次结束进程，扫描中通过的一次也破坏了堆；第十六批只把这两个构造函数（STEP 模块的 `NCollection_Handle<NCollection_Array1<Handle(StepVisual_TessellatedItem)>>` 与 `NCollection_Handle<NCollection_DynamicArray<Handle(NCollection_HSequence<int>)>>`）改为单独运行，没有修复。
2. **修复：接管独立副本，与 `T&&` 规则（D179）一致。** 新规则 `generator/occtwrap/adopted_copies.py`（配置 `auto_adopted_pointer_copies`，三个生产配置都打开）：`NCollection_Handle<T>` 的单参数构造 `T *` 映射为 `const T &`，原生实参为 `OCCTBinding::AdoptedCopy(theObject)`（`native/common/BindingOwners.hxx`）——堆上的独立副本，由构造函数接管；整个表达式以异常结束时由临时对象删除副本（NCollection_Handle 的最后一个可抛出步骤 `new Ptr` 才接管指针，不会删除两次）。调用方代理仍拥有自己的对象，两个所有者各删各的。C# 签名不变（参数类型仍是该数组代理），`null` 与已释放代理同其他引用参数一样在托管端失败；绑定计划记 `adopted_copies`（`independent_heap_copy_adopted_by_callee_D181`）。与 C++ 的差别：构造后再改调用方对象，句柄里看不到。元素类型无复制构造时保持排除（原因 `constructor adopts its raw pointer argument; the argument type has no copy to hand over`）。改用 DISOWN（第十六批的设想）需要给每个代理加释放方法，并在原生侧摘下被接管对象的登记，改动面大，没有采用。
3. **测试。** 生成器单测新增 `tests/Generator.Tests/test_adopted_copies.py` 7 项；全套 748 项，746 通过、2 项平台跳过（2026-12-08）。消费程序新增运行用例 `ncollection-handle-adopts-independent-copy`（`LifetimeCases.cs`）：200 次，两种释放顺序交替，构造后改动参数，检查句柄内是构造时的副本、参数仍可用。`SweepCases.cs` 去掉这两个构造函数的单独运行规则，回到子进程中正常运行。
4. **版本。** 生成面与 ABI 指纹随之改变，按 D178 用开发版本 `8.0.1-preview.18`（配置、项目、消费者与示例早已是 preview.18）。D180 的析构修复也随 preview.18 进入 GLES 与 Linux。
5. **构建与验证（2026-12-08，本机）。** 三个平台按 preview.18 重建，源码相同，都含 D180 的析构顺序。桌面 p97（w96，复用 w54/p54 的 OCCT 安装、重放 w74/p76 的 AST）：9 个包，生成/原生/托管各 179383 个成员，与 p96 相同，ABI `A3F318BA…`（p96 为 `CAA70894…`）；GLES g76（复用 g60 的 OCCT）：178975，ABI `58510378…`；Linux lp32（WSL，复用 lp03 的 OCCT）：179231。三者的绑定计划各有 2 行 `adopted_copies`，生成的 `STEP_wrap.cxx` 中两个构造都是 `new …(OCCTBinding::AdoptedCopy(theObject))`。消费矩阵 cp97-01（桌面）、c76-01（GLES）两种部署各 128/128，lc32-01（Linux）两种部署各 125/125，负面 7/7，PATH 不变，passed_local_matrix_only；新用例 `ncollection-handle-adopts-independent-copy` 在六个部署中都通过。扫描：桌面 159086 个目标（依赖框架部署通过 141864、子进程 8958；cp96-09 为 141862、8962），GLES 158852 个目标，Linux 160069 个目标；两个构造在 cp96-09、c75-12 中“子进程内首次”结束进程，在 cp97-01、c76-01、lc32-01 中都不再出现，计入通过；其余 `NCollection_Handle` 故障是默认构造的空句柄被解引用（每种部署 12 个，OCCT 前提，前后相同）。故障集合的其余差异都是“子进程内首次”一类，随子进程内此前调用留下的堆状态变化，每次运行不同。运行归因成员桌面 101514（cp96-09 为 101511）、GLES 101377（c75-12 为 101373）。包在 `feeds\8.0.1-preview.18-p97`、`-gles-g76`、`-linux-lp32`。开发版本升为 8.0.1-preview.19。干净系统、CI 未运行，未签名、未发布。

## D180 代理析构的跨线程释放顺序（2026-12-04）

状态：已实现；原生测试与托管探针有修复前失败、修复后通过的本机证据；桌面 p96（8.0.1-preview.17）已打包，消费矩阵见第 7 条。来源：Cadoryx（WPF + OCCT，消费 8.0.1-preview.5）全量集成测试偶发 0xC0000005 崩溃与单线程空转挂起；Cadoryx 会话用 WinDbg 分析两份转储、用 dumpbin 对照导入表，并以压力探针复现（Cadoryx `docs/AF_RESUME_PLAN.md` 第 9.13 节，转储分析在 Cadoryx `.local/evidence/native-registry-race-20261204/dump-analysis`）。用户要求另开会话在包装仓库修复，不改 Cadoryx。

1. **缺陷。** 生成的 `CSharp_OCCT_delete_<T>` 依次为：① self 指针参数的类型映射（`generator/occtwrap/ownership.py` 的 `registry_typemaps`）压入 `RefreshOwnersOnExit<T>` 帧；② `OCCT_AUTO_DESTRUCTOR_EXCEPTION`（`generator/interfaces/common/AutoSafety.i`）打开 `OwnerCallScope`；③ `OCCTBinding::DeleteProxy`（`native/common/BindingOwners.hxx`）先 `delete` 代理，再由 `UnregisterOnExit` 调 `Untrack`；④ `bindingCall.Complete()` 刷新该帧：`IsTracked(地址)` 为真就 `TrackProxy<T>(地址)`。③ 释放之后，另一个线程（终结器或其他调用者）可能分到同一块内存并登记自己的代理（`TDF_Label` 与 `occ::handle<T>` 代理都是 8 字节）：在 `Untrack` 之前登记的，登记被抹掉、所有者提前释放；在 `Complete` 之前登记的，被删除线程当作 T 读取——`TDF_Label` 的刷新经 `OcafOwnerPolicy` 对垃圾指针加引用（访问冲突），`Handle_NCollection_HArray1_double` 的刷新按垃圾上下界遍历（挂起）。preview.5 至 preview.16 都是这个顺序。p95 生成代码中 3639 个压刷新帧的析构全部经过 `DeleteProxy`，另有 1 个压帧的析构不释放（`RWMesh_ShapeIterator`，不可析构）；3402 个原样 `delete` 的析构、106 个不释放、15 个 `DeleteGlobally`、6 个 `Delete()` 的析构都不压帧（扫描脚本见第 7 条）。同一线程内的单线程用法不受影响，这也是 serial 对照从不出错的原因。
2. **修复（只改 `native/common/BindingOwners.hxx/.cxx`，生成器与 SWIG 输入不变）。** `DeleteProxy` 在释放之前完成所有按地址进行的操作：`ForgetFrames(proxy)` 把本线程上所有指向该地址的帧（包括外层重入调用的帧）标为已刷新并清空其地址；`Detach(proxy)` 摘下登记，把因此释放的所有者交给局部变量 `retained`；然后才 `delete`。`retained` 在原生析构结束后（析构抛异常时在栈展开中）才释放，保持“析构期间所有者仍存活”（`ThrowingDestructorReleasesOwners` 等原有用例覆盖）。`Untrack` 改为调用 `Detach`。只做 `Detach` 不够：释放后另一个线程仍可在 `Complete` 之前登记同一地址，所以两步都做，并都放在 `DeleteProxy` 里，使所有经过它的删除路径一致。Foundation 新增两个导出（`Detach`、`ForgetFrames`），各桥接中实例化的 `DeleteProxy` 随之改变，ABI 指纹改变。同一代理的调用与 Dispose 并发仍不在承诺范围内。
3. **原生测试 `tests/NativeOwnership/ConcurrentDeleteCases.cxx`（ctest `native-owner-concurrent-delete`）。** 按生成的析构顺序执行；测试类型的类专属 `operator delete` 保留被释放的块，第二个线程的 `operator new` 正好拿到它，从而在两个位置确定性地交错：“`DeleteProxy` 内、释放之后”与“`DeleteProxy` 返回之后、`Complete` 之前”。检查另一线程的登记和所有者完好、被删代理不被刷新、其所有者在析构期间存活且析构后释放、登记表清空；每种交错 200 次。运行器 `tools/Test-LocalInfrastructure.py` 只复制 TKernel/TKMath/TKLCAF 及其依赖的 DLL，需要 TKDraw（及不在 install/bin 的 Tcl）、TKBool、TKXSBase 的 3 个夹具会停在加载；为此新增 `--ownership-tests`（ctest `-R`）与 `--ctest-timeout`（默认 900 秒）。均用 p95 的 OCCT 安装、descriptor-03：
   - own-20261204-01（修复前源码，全部用例）：failed。`native-owner-concurrent-delete` 两种交错第 1 次即失败（“释放后”：另一线程的登记被抹掉、所有者丢失；“Complete 前”：析构刷新了另一线程在该地址的代理、所有者丢失）。utf8-symbols、retained-cstring、paramset 三个夹具缺 DLL 停在加载，由 AI 结束进程，与本缺陷无关。
   - own-20261204-02（修复后）：failed，测试自身错误：末尾检查所有者引用数时，局部快照多持有一个引用。改为先释放快照，判定条件不变。
   - own-20261204-03（修复后，`^native-(owner-|memory-stream)`）：passed，registry（15 个场景 × 10000 次）、concurrent-delete、allocator（含 5 个启动分配故障点）、memory-stream 共 4/4。
   - own-20261204-04（同一测试，`BindingOwners.hxx/.cxx` 换回 p95 构建所用的副本，见 prefix-overlay.txt）：failed，只有 concurrent-delete 失败，失败项与 own-01 相同，其余 3 项通过。
4. **托管探针 `tests/OwnerRaceProbe`。** 与 Cadoryx `tools/OwnerRegistryRaceProbe` 同样设计、不含 Cadoryx 代码，直接引用本地 feed 的 `OCCT.Wrapper.OCAF` 与 `OCCT.Wrapper.Modeling`：标签线程反复 `FindChild` 并释放 `TDF_Label`，几何线程创建 `Handle_Geom2d_Line` 并保留最新 512 个；serial 为单线程对照，one-core 全部线程绑定处理器 0、几何线程高优先级每毫秒唤醒，concurrent 不绑定（每组 6 线程）；`--under-cdb` 让子进程在 cdb 下使用 Windows 调试堆（释放的块立即被同尺寸分配重用）。从仓库外的副本构建（无 Directory.Build.*），隔离 NuGet 缓存与 CLI 目录；运行时包取自 cp95-12 矩阵已从 nuget.org 还原的包目录（race-20261204-p95 与 -p95b 只配本地 feed，还原找不到运行时包而失败；-p95c 编译报 CA1416，已加 Windows 判断）。
   - race-20261204-p95d（preview.16 / p95 的包，2 轮 × 30 秒，cdb）：serial 2/2 跑满（每轮约 900 万次），one-core 2/2、concurrent 2/2 在 2～3 秒内访问冲突，栈为 `CSharp_OCCT_delete_TDF_Label → OwnerCallScope::Complete → 刷新`，与 Cadoryx 转储一致。
   - race-20261204-p96（preview.17 / p96 的包，5 轮 × 60 秒，cdb）：serial、one-core、concurrent 各 5/5 跑满，无访问冲突、无挂起；one-core 每轮约 3800 万～4100 万次标签释放、约 12.5 万次几何创建，且只在 1 个处理器上运行；concurrent 6+6 线程跨 24 个处理器；持久 PATH 不变。
5. **p96（w95）。** 与 p95 相同的输入方式：复用 w54/p54 的 OCCT 安装、重放 w74/p76 的 AST。w94 准备失败：复制期间作者目录写入了探针文件，`New-LocalWorkspace` 按设计拒绝（记录已归档，副本已删除）。p96 于 2026-12-04 打包 9 个包：SWIG/native/托管各 179383 个成员，与 p95 相同；生成的 C# 与 p95 逐文件相同，C++ wrap 文件去掉工作区路径后只差 ABI 指纹字符串；native-members 只多 Foundation 的 `Detach`、`ForgetFrames` 两个导出。原生编译中与 `BindingOwners.hxx` 有关的警告仍是 p95 已有的两条 C4996（OCCT 自身标为弃用的类型的析构被实例化），行号由 128 变为 138。按析构分类扫描 p96 的生成代码，各类数目与 p95 相同。ABI `CAA7089454C5…`（p95 为 `BC4CAEFC7150…`），版本 `8.0.1-preview.17`（D178），包在 `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.17-p96`（SHA256SUMS、README.txt）。开发版本随之升为 `8.0.1-preview.18`。生成器单测 741 项，2 项平台跳过（gt-20261204-01 用了不含上游源码的副本，1 项读 OCCT 源码的测试出错、8 项跳过；改用完整副本 gt-20261204-02 通过）。
6. **消费矩阵（cp96-01）。** 消费程序的 `SweepCases.cs` 固定为 cp95-12 通过时的副本（`cp96-01\consumer-pin.txt` 记两个哈希）：作者目录中的是另一个会话未收尾的 FULL-04 第 7 步改动（cp95-13 至 cp95-16 未入账，其中 cp95-14、cp95-15 failed，cp95-16 中断），与 D180 无关；矩阵用到的其余文件与 cp95-12 相同。cp96-01（11:31～16:26）：passed_local_matrix_only，框架依赖与自包含各 127 项通过，7 个负面场景通过，持久 PATH 不变；干净系统、CI 未运行。
7. **未做。** GLES、Linux 未按 preview.17 重建：g75、lp31 仍为 preview.16，带本缺陷。干净系统、CI 未运行。Cadoryx 未改动；它从 preview.5 升级需要迁移（不兼容变化见 D179 第四批起）。升级后用 Cadoryx 的 `tools/OwnerRegistryRaceProbe <目录> 5 60 --under-cdb %LOCALAPPDATA%\Microsoft\WindowsApps\cdbX64.exe` 复验，one-core 与 concurrent 都须跑满不出错。
8. **记录。** 修复前后的证据目录：`own-20261204-01`、`own-20261204-03`、`own-20261204-04`、`race-20261204-p95d`、`race-20261204-p96`、`cp96-01`；与缺陷无关的失败（还原或编译配置：race-20261204-p95/-p95b/-p95c；测试自身错误：own-20261204-02；单测副本缺上游源码：gt-20261204-01；准备被拒：w94）及单测副本 gt-20261204-02的日志归档在 `evidence-archive-20261204-d180` 后删除，见 manual-cleanup.md 第十九轮。驱动脚本与析构分类扫描脚本在 `session-scripts-20261204-d180`。

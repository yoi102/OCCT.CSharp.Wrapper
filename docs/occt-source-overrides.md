# OCCT 独立源码修补

官方 OCCT 8.0.1 归档和源码树保持原样。`generator/config/occt-source-overrides.json` 将原文件、公开头、精确替换规则、独立 unified diff 和结果字节全部绑定到 SHA-256。生产流程先通过原有官方源码校验，再向 G 盘本轮产物目录写入独立 C++ 文件；不覆盖 OCCT 原文件。

CMake 顶层 include 注册延迟执行的 target source 替换，只在同名 Toolkit 中恰好找到一个原文件时替换。实际 target 选择的副本、原文件和生成 hook 在配置后及生产结束前复核；未选择的 Toolkit 明确记录。没有重复编译原实现，不向 bridge 另外注入同名导出符号。当前只冻结 win-x64，地址范围检查按该平台的字节地址执行，不由此宣称其他 RID 已支持。

修补身份加入 wrapper ABI 输入和新 SDK 安装清单。生产 SDK 复用入口必须严格匹配该身份；当前 p49 等未修补 SDK 不能作为这批修补的编译、运行或包证据。新 SDK 尚未编译，输入冻结及配置 fixture 不能代替真实 Toolkit 构建。

本次源码修补包括：

- `Interface_FileParameter` 默认构造将字符字段设为 nullptr，保持原字段和借用语义。
- `Interface_ParamSet` 保留既有后续节点，透明追加只累计一次；扩容时只重新定位真实页内地址，跳过外部字符串；重复 Destroy 可安全清理，并拒绝已 Destroy 的访问、无效预留和下标范围。

后续修补输入继续加入 ParamSet 的字符/计数上界检查、自身页输入快照、临时页/节点的 RAII 准备及成功后发布计数，并将追加、索引访问、范围定位和唯一链清理改为迭代。CString 入口使用精确修补身份绑定的稳定符号和字节长度校验。

这些是源码发现及独立修补，尚未通过 native 运行重现或修复验收。底层 `NCollection_DynamicArray::expandArray` 在将新块登记进容器前已分配内存，容器登记失败时的清理仍未证明；不能由 ParamSet 的准备/发布顺序推断整个分配路径无泄漏。借用参数结果、外部原生持有者及共享列表的所有权映射仍为 FULL-03 待办，也不能把源码改动计为全生命周期通过。

`tests/NativeOwnership/ParamSetCases.cxx` 提供真实原生场景源码，后续集中编译、运行时须使用带相同修补身份的新 TKXSBase。生成、CMake source 选择、编译、运行和包消费分别记录在进度中。

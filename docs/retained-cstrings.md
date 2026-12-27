# 保留型 C 字符串输入

`Draw_Drawable3D::Name(const char*)` 保存传入地址。它的原生副本和其他 Handle 可以比传参时的 C# 代理活得更久，因此不能给这个接口传自动封送的临时字符串。

该类别使用显式 `OCCT.Utf8Symbol`。`Intern` 将文本编码为 UTF-8，相同字节只存一份；字节保持不可变，存续到进程结束。`Dispose` 释放当前符号代理的 C++ 值包装，原生对象保留的字符地址继续有效。这个约定不依赖当前有多少 C# 代理，也不需要修改 OCCT 的对象布局或析构函数。

```csharp
using var name = Utf8Symbol.Intern("part-1");
drawable.Name(name);
// name.Dispose() 后，原生名称字节仍然有效。

using var cleared = Utf8Symbol.Null();
drawable.Name(cleared); // 原生 nullptr，与空字符串不同。
```

`Intern` 拒绝嵌入 NUL 的文本。`Null()`、默认构造和 `Intern("")` 分别表示空指针、空指针和有效的空 C 字符串。传入已 Dispose 的符号代理或 C# null 参数须由托管代理检查拒绝。

`InternedCount()` 统计非 null 的唯一符号数；`InternedBytes()` 统计这些 UTF-8 字节及每项一个终止符，不包含哈希桶、节点和分配器开销。不断创建新的唯一名称会保留相应存储，直到进程结束；这属于该显式符号类型的寿命合同。普通字符串参数保持各自的封送规则，不会自动加入符号表。不能把符号表字节数当作全部原生内存或无泄漏证据。

这个修正保持原生虚调用和接收对象身份。原 `Name(string)` 调用形式迁移为 `Name(Utf8Symbol)`，原生公开成员身份和覆盖分母不变；不额外提供自动永久保留任意 string 的重载。原生 TCL 操作重新赋值的名称及其借用返回仍需独立审查，不因这里修正了直接 setter 而宣称整个 Draw 生命周期通过。

同一类别还覆盖 `BRepFill_AdvancedEvolved.SetTemporaryDirectory(Utf8Symbol)`、`Interface_FileParameter.Init(Utf8Symbol, Interface_ParamType)` 和 `Interface_MSG` 的六种原构造函数。消息构造只把首个 key 参数改为符号；其他格式化参数和 real 构造的两种原生默认参数调用形式保持不变。路径及消息 key 拒绝 null 符号，FileParameter 保留原生 null 输入。普通成员和构造分别调用原 setter 和原构造，未换接收对象或自动 intern 字符串。

这批修正只处理传入字符地址的寿命。FileParameter 的默认原生对象尚未初始化字符字段，其另一 AsciiString Init 分配的缓冲区、ParamSet 外部引用与内部页重分配混用、已格式化 Interface_MSG 的原生浅复制及固定 300 字节格式化缓冲区仍需独立处理；不得由符号寿命正确推断这些操作安全。VRML/LDOM/SharedLibrary 等部分接口实际会复制输入，不能仅凭裸字符字段就改为永久保留符号。

2026-12-11 的复查（D182）补齐了漏登记的 13 个原成员，随 `8.0.1-preview.19` 生效：

| 成员 | OCCT 保存地址的位置 | null 符号 |
|---|---|---|
| `NCollection_UtfIterator_char_` 构造、`Init` | `myPosition`、`myPosNext` | 拒绝 |
| `Standard_ArrayStreamBuffer` 构造、`Init` | `myBegin` 至 `myEnd`，长度不得超过符号的 UTF-8 字节数 | 仅长度 0 |
| `IVtkTools_SubPolyDataFilter.SetIdsArrayName` | `myIdsArrayName` | 拒绝 |
| `Handle_MoniTool_Timer.Timer/Start/Stop`、`MoniTool_TimerSentry` | 进程级计时器映射的键 | 拒绝 |
| `TDF_DerivedAttribute.Register` 的两个名称 | 静态创建者列表 | 保留原含义 |
| `Handle_Interface_FileReaderData.AddParam`（CString 形式） | 参数列表的 `theval` | 保留原含义 |
| `Handle_StepData_StepReaderData.AddStepParam` | 同上 | 拒绝 |
| `Handle_Draw_Drawable3D.RegisterFactory` 及派生类 | 进程级工厂映射的键 | 拒绝 |

```csharp
using var text = Utf8Symbol.Intern("naïve");
using var iterator = new NCollection_UtfIterator_char_(text);
```

`AddParam` 另有的 `TCollection_AsciiString` 形式会复制文本，不变。升级 OCCT 时用 `reports/retained-cstrings-20261211/retain_scan.py` 重新扫描，再逐条核对命中。

生成、C++/C# 编译、运行、GC/故障和包消费分别验收。当前结果见 [进度](progress.md)，此文不是运行通过证明。

`Interface_ParamSet.Append` 的 CString 形式同样改用显式 `Utf8Symbol`：负 `lnval` 仍借用符号字节，非负值按原生字节数复制前缀，入口先检查 `lnval` 不超过实际 UTF-8 字节数；它不是 C# 字符数。null 符号在负长度分支保持 null，长度零的复制分支生成非 null 空串。只读字节长度帮助函数不进入公开 C# 代理。

这一映射要求独立修补的精确 SDK 身份。修补先准备输入副本、页和参数槽，成功后才发布计数/后续节点；扩容前复制自身页别名，字符和计数运算检查 int 上界，链遍历及唯一链清理改为迭代。原始借用参数结果、外部共享列表和底层 DynamicArray 分配失败仍有独立待办，不能据此宣布整个 ParamSet 已安全或已运行通过。

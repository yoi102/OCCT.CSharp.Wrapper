# 有字节上限的输出流捕获

2026-11-12，D151 在已准入的 ostream 捕获方法旁增加带 maximumBytes 参数的调用形式。原捕获方法继续使用原签名。Boolean 诊断的准确消费合同如下，BRepAlgoAPI_BooleanOperation 通过其 C# 基类继承这些入口。

```csharp
public string DumpErrorsBounded(ulong maximumBytes);
public string DumpWarningsBounded(ulong maximumBytes);
```

应用分别同步调用，例如传入 `65536UL`。生成规则对同类已准入 capture 通用，采用 `<原C#名>Bounded`，原参数后追加 maximumBytes。原生名称冲突使用确定性后缀。文本返回沿用 string，原始字节 capture 沿用 byte[]。默认参数的各个原形式及原生虚派发均继续使用既有转发规则。

调用在 native 写入前分配最多 maximumBytes 字节的捕获存储。streambuf 的单字符和批量写入均在复制前核对剩余容量，超限写入失败并留下 sticky 标记。捕获 stream 启用 failbit/badbit 异常。原生方法正常返回后再次检查 stream 与 sticky 状态，只有完整成功输出才复制结果。

输出游标支持原 stringstream 的 tellp、已写范围内 seekp 和覆盖写入。上限按存储的最高字节范围计算，覆盖已有位置复用同一存储，越过已写范围的 seek 按原输出 stringstream 规则失败。

maximumBytes 限制本次捕获 payload 的存储容量。stream/缓冲对象有固定管理开销，成功调用后的字符串、封送包和托管结果分别分配。原生算法自己的其他内存仍遵循原方法实现。零上限允许空输出，首个非空写入失败。超出 native extent 的上限在分配前拒绝，分配失败沿用现有异常通道。

超限和 stream 错误经通用 pending 通道返回 .NET 异常。它们作为包装层/std 错误处理，原 OCCT 异常保留既有类型和来源标记。上限由调用方提供。

每个受限形式归属于同一个原生声明的 member ID，带独立 binding ID，原生槽分母保持原口径。后续集中检查需覆盖零/刚好/超一字节、批量与单字符、原生关闭异常/清空状态后的 sticky 失败、UTF-8 字节界限、binary capture、原虚派发、Dispose/异常来源及每次独立预算。当前只准备源码与输入，SWIG、编译、单测和行为待执行。

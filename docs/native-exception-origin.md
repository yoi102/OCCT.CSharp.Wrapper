# OCCT 异常来源合同

2026-11-12，D148 已完成生成器与异常通道支持源码，累计输入携带该合同。验证安排在应用源码迁移完成后集中执行。

包装器捕获真实 `Standard_Failure` 及其派生类型后，沿用既有 .NET 异常类，并向该次 pending 的同一个 Exception 对象写入以下数据。

| Exception.Data 键 | 值类型 | 来源 |
|---|---|---|
| `OCCT.Native.StandardFailure` | `bool`，值为 `true` | 当前 catch 的原生异常属于 OCCT Standard_Failure 家族 |
| `OCCT.Native.Type` | `string` | 原异常虚函数 `ExceptionType()` 返回的类型名 |

OCCT 8.0.1 的 `Standard_Failure` 继承 `std::exception`，提供 `ExceptionType() const noexcept`。生成器核对该声明及 `Standard_Failure.hxx`、`Standard_DefineException.hxx` 的原文件哈希。

既有映射继续使用 InvalidCastException、InvalidOperationException、ArgumentException、ArgumentOutOfRangeException 和 OutOfMemoryException 等相应 .NET 类型。来源标记在当前桥的异常回调中直接附加。每个模块独立注册来源回调，pending 对象使用 SWIG 原有线程状态。类型名先按 UTF-8 复制，随后写入 bool 标记。

包装层主动触发的空值、范围、类型、游标和生命周期前置保护使用 `OCCTBinding::Guard*` 类。这些类保留原 OCCT 异常继承关系及 .NET 映射，并实现 `BindingGuardError` 标识。来源回调先以动态类型识别该标识并跳过。std 异常、owner 失效及用户托管回调错误各沿用现有通道。

调用方可按数据键检查来源。

```csharp
catch (Exception error) when (error.Data["OCCT.Native.StandardFailure"] is true)
{
    string? nativeType = error.Data["OCCT.Native.Type"] as string;
    // 原窄范围 fallback 由应用决定。
}
```

应用应在原窄范围 catch 中使用此过滤。数值算法自己的 domain 错误继续由应用异常类型表示。

来源元数据分配失败时，保留已翻译的原 Exception，尽力附加的元数据可能缺失。reverse P/Invoke 回调捕获元数据处理错误，避免托管异常穿过 ABI。源码阶段已登记此限制，待故障矩阵实测。

后续集中检查需要覆盖真实基类/派生 OCCT 异常、每种既有 .NET 映射、各类保护错误、std/managed 错误、跨模块与跨线程、连续成功/失败调用、输入/输出 typemap、构造和释放以及 pending 清理。本轮 SWIG、编译、单测、行为及包消费均保持未运行。

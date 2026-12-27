# 标量引用返回的写入映射（D144）

此前已准入的 `bool&`、数值和枚举引用返回通常只映射为读取副本的 getter，C# 不能通过该返回值修改原生存储。本批保留所有 getter，通用增加在原生调用内赋值的辅助 setter；不手写 BOPAlgo 专用业务门面，不改变原 API 的默认值，不向 C# 暴露地址或可长期持有的 ref。

## 命名和调用

通常使用 `Set<实际C# getter名>(原参数..., value)`。原生存在同名 setter 时不覆盖它，改用确定性的 `SetRefReturn_<getter>_Native_<hash>`；原重载已因 C# 签名冲突获得 Mutable/Overload 名称时，setter 跟随那个实际名称。默认参数按已准入 getter 的各个省略形式分别生成，赋值参数置于末尾；如原参数已使用 value，赋值参数自动避开该名称。

本批为 `OCCT.BOPAlgo_ArgumentAnalyzer` 准备的准确 C# 签名如下（输入已生成与实际 SWIG/C# 生成、编译、运行状态分别记录）：

```csharp
public void SetArgumentTypeMode(bool value);
public void SetSelfInterMode(bool value);
public void SetSmallEdgeMode(bool value);
public void SetRebuildFaceMode(bool value);
public void SetTangentMode(bool value);
public void SetMergeVertexMode(bool value);
public void SetMergeEdgeMode(bool value);
public void SetContinuityMode(bool value);
public void SetCurveOnSurfaceMode(bool value);
public void SetStopOnFirstFaulty(bool value);
public void SetOperationType(BOPAlgo_Operation value);
```

需要只检查自干涉的应用，应逐项写入其所需模式，而不能假定 OCCT 的构造默认值符合应用要求：

```csharp
analyzer.SetStopOnFirstFaulty(false);
analyzer.SetArgumentTypeMode(false);
analyzer.SetSelfInterMode(true);
analyzer.SetSmallEdgeMode(false);
analyzer.SetRebuildFaceMode(false);
analyzer.SetTangentMode(false);
analyzer.SetMergeVertexMode(false);
analyzer.SetMergeEdgeMode(false);
analyzer.SetContinuityMode(false);
analyzer.SetCurveOnSurfaceMode(false);
// 原生 OperationType 由应用按实际操作需求选择，包装器不代替调用方决定。
```

上述组合是调用方工作流示例，不作为包装器新增的 CAD 操作。现有 `analyzer.SelfInterMode()` 等 getter 继续读取原值。

## 原生行为和安全边界

每个 setter 只调用对应原方法一次，然后直接对本次返回的左值赋值，例如 `($self->SelfInterMode()) = value;`。这不会调用虚构的 native SetSelfInterMode，不复制返回值再修改临时值，也不读取/写入私有字段。原生虚分派、const/static 接收方式、参数和必要的原下标/空值检查沿用通用转发规则。

仅对已准入且返回可写标量/已批准枚举左值引用的原方法生成。const/volatile 引用、右值、裸指针、对象引用以及需要其他专门转换的返回不据此开放。参数和值仍使用原有宽度/枚举封送；Handle 接收者保留空 Handle 检查，C# 接收者/代理参数保留已有 Dispose 检查。赋值位于原异常转译和 owner-refresh action 内，pending exception 规则不变。

getter 和 setter 归因到同一个原生成员 ID，setter 只增加调用形式，不新增 OCCT 声明槽、不抬高原生成员覆盖率。报告另列赋值形式和未运行层。现有不透明/未映射 API、对象引用别名、借用生命周期及其他安全缺口不因这批 helper 被视为解决。

## 验证安排

本批执行累计 SWIG 输入准备及必要源码核对；不调用 SWIG、不编译 wrapper/native/managed、不运行单元或行为测试，不构建/发布 NuGet。回归测试源码覆盖 getter保留/赋值、const与其他不合格返回、Handle空值、命名冲突、默认参数及命名空间转发，等待后续集中执行。

因此上述 setter 目前是已实现生成规则/待 SWIG 的输入 API；s113/s117 历史实际 C# 文件仍然只有原 getter。不能以本文示例或新输入当作可运行程序集。下一次完整冻结候选统一生成后，集中验证模式实际写入、自干涉结果、枚举、异常/Dispose、继承/跨模块及包消费。

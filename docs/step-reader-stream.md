# STEP 原路径与原生内存流读取

D161 · STEPControl_Reader · STEP

```csharp
public IFSelect_ReturnStatus ReadStream(string theName, NativeMemoryStream theIStream);
public IFSelect_ReturnStatus ReadStream(string theName, DESTEP_Parameters theParams, NativeMemoryStream theIStream);
```

两个入口沿用原 STEPControl_Reader 值代理，最后参数使用 Foundation 唯一拥有的 NativeMemoryStream。调用原 ReadStream 一次，传入原 theName、原参数对象和同一流的 Input() 引用。原路径使用既有 UTF-8 字符串映射。

```csharp
using var stream = new NativeMemoryStream();
stream.Reset(normalizedBytes);
IFSelect_ReturnStatus status = reader.ReadStream(originalPath, parameters, stream);
```

原方法构造 StepData_StepModel、复制显式 DESTEP_Parameters 或初始化静态参数，经工作库解析流。成功时原方法依次 SetModel、SetLoadedFile(theName)、InitTransferReader(4)。失败时保留原 IFSelect_ReturnStatus 和原会话状态顺序。原方法内部已捕获并转换的 Standard_Failure 继续按原返回状态处理，其他异常通过包装器公共通道转译。

StepSelect_WorkLibrary 将该流指针传给原 StepFile_Read，局部 scanner/parser 同步读取，解析文字进入原本地页存储及模型。scanner/parser 随读取过程结束销毁，流引用不会存入模型或会话。

## 调用期准入

原流调用图包含工作库虚调用。入口检查真实 STEPControl_Reader 类型，取得并保活工作库 Handle，非空工作库须为已审查的真实 StepSelect_WorkLibrary。未知 native 派生 reader/工作库的保留流合同继续待补。空工作库由原方法返回 IFSelect_RetVoid，空会话在进入原解引用前触发 GuardNullObject。

准入检查使用真实 typeid，继承 OCCT DynamicType 的未知派生类同样需要独立资格。原 protocol/状态读取仍交给原实现。调用方串行化 reader、会话/工作库变更以及流 Reset/Dispose，保持同一代理并发边界。

流字节规范化、关系兼容和原路径选择由应用完成。原字节输入当前游标及状态继续沿用，重复读取时由应用按原需要 SeekRead/ClearState 或 Reset。路径通过原 SetLoadedFile 处理，读取过程直接消费传入流。

## 当前证据

18份原声明、方法实现及实际编译的 scanner/parser 源按哈希冻结，两个原完整声明/导出符号、原调用/路径/流引用/异常 trace 及累计输入检查通过。当前仅源码/输入，SWIG、编译、行为和包消费待集中验证。后续集中检查 WS.LoadedFile 的原路径、显式参数及原错误状态、UTF-8路径、流游标、未知工作库拒绝、成功后释放流及失败重试。[D161 报告](../reports/full-coverage/20261116-step-reader-stream-01/status.json)

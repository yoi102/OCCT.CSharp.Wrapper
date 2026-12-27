# ShapeSet 共享输入流

2026-11-12，D150 为原 TopTools_ShapeSet 的两个 Read 入口补入现有 NativeMemoryStream 调用期引用映射。BRepTools_ShapeSet 在 C# 中通过基类继承取得这些方法。

```csharp
public void Read(NativeMemoryStream IS);
public void Read(NativeMemoryStream IS, Message_ProgressRange theProgress);
public void Read(TopoDS_Shape S, NativeMemoryStream IS);
```

原 graph Read 保留虚派发与默认 progress 形式，调用原 Clear、location 表读取、ReadGeometry、shape 表读取和原状态处理。第二种原 Read 保留输出到调用方 S 的语义，使用当前 ShapeSet 的同一形状与 location 表解析 token。两者返回 void。

参数转换取得同一 NativeMemoryStream 的 Input 引用。包装层只调用原方法一次，连续 graph/root 读取使用同一当前位置，独立 member token 流使用自己的当前位置。原 EOF、seek、fail/bad 状态及原算法的 locale 行为由原调用处理。应用负责按原算法的顺序组织输入并检查结果。

原生 graph Read 会虚调用几何读取，还可进入 GeomTools 的全局 UndefinedTypeHandler。当前输入资格覆盖 TopTools_ShapeSet 与 BRepTools_ShapeSet 这两个实际 native 动态类型，并在 graph 读取前确认全局处理器为原 GeomTools_UndefinedTypeHandler。该默认处理器的读取方法立即返回原流引用。自定义处理器和额外 native 派生类的流保留寿命继续待补，在原调用前通过保护错误拒绝。调用方须同步全局处理器修改，原生全局处理器并发替换继续受 OCCT 本身的线程约束。

生成器冻结7类声明/存储、两个原方法符号和16份原生源文件，覆盖 ShapeSet、LocationSet、GeomTools 三种集合及默认 handler 的读取链。guard 后仍通过原 receiver 调用 Read，原虚表及派生 ReadGeometry 保持生效。异常继续走既有 owner-call、OCCT 来源标记和 pending 通道。

ChangeLocations getter 继续返回独立快照。当前应用按原 Add(member) 先登记累计 location 再查询已有 TShape 的实现进行登记，并检查 shape 数量与返回索引。通用可写对象引用返回作为后续类别登记。

当前只完成源码与输入准备。后续集中检查需证明同一流的 graph→root 顺序、独立 token 流、位置/状态、原 geometry virtual 调用、默认 progress、输出 S、canonical Write 一致性、保护错误及异常来源。本批 SWIG、编译、单测、行为和包消费待执行。

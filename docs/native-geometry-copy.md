# 原生曲线与曲面复制构造

D155 · OCCT 8.0.1 · Wrapper 8.0.1-preview.2 · Geometry

## C# 输入合同

以下方法分别位于对应的 owning Handle 类。

```csharp
// Handle_Geom_BezierCurve
public static Handle_Geom_BezierCurve Create(Handle_Geom_BezierCurve theOther);
// Handle_Geom_BSplineCurve
public static Handle_Geom_BSplineCurve Create(Handle_Geom_BSplineCurve theOther);
// Handle_Geom_BezierSurface
public static Handle_Geom_BezierSurface Create(Handle_Geom_BezierSurface theOther);
// Handle_Geom_BSplineSurface
public static Handle_Geom_BSplineSurface Create(Handle_Geom_BSplineSurface theOther);
```

例如曲线编辑可以先按原生复制构造取得独立曲线，再执行原编辑方法。

```csharp
using var copy = Handle_Geom_BezierCurve.Create(source);
copy.Increase(degree);
copy.Reverse();
copy.Segment(first, last);
```

工厂先持有源对象的局部独立 Handle，检查空值，然后执行一次 `new NativeType(static_cast<const NativeType&>(*sourceHandle))` 并返回拥有该新对象的 Handle。原构造函数的完整声明、导出符号、类型特征、继承与实现源按合同核对。四个入口均归属 Geometry，新增四个原公开构造声明槽。

## 原复制状态

Bezier 曲线沿用原 poles、rational/closed 状态复制。BSpline 曲线还沿用 knots、flat knots、multiplicities、degree、periodic、knot distribution 和 smoothness 的原复制。曲面对应保留原 U/V 方向状态。rational weights 按原数组复制，nonrational weights 沿用原 UnitWeights 优化。

四个原复制构造均调用 `GeomEval_RepUtils::CloneCurveDesc` 或 `CloneSurfaceDesc`，并将 `myMaxDerivInvOk` 设为 false。其余导数界字段按各构造函数自身的初始化规则处理。descriptor 克隆内部按 OCCT 原实现调用 representation 的虚 `Copy()`，包括 descriptor 的 Full、DerivBounded、Mapped 状态和原异常行为。包装入口直接调用原复制构造，后续 Increase、Reverse、Segment 等操作由调用方选择。

源参数引用只在调用期借用，返回 Handle 拥有新构造的 native 曲线或曲面及其原生存储。源曲线 Handle 构造/Share 的现有共享语义另行沿用。托管已释放参数、原生空 Handle、构造/分配失败、owner 注册和 pending exception 使用已有保护及翻译通道。调用方须串行化同一代理的调用、变更和 Dispose。

## 验证记录

本批执行源码及累计输入核对，实际 SWIG、编译、运行和包消费待集中验证。新增工厂尚未进入已验证二进制或 NuGet。后续集中覆盖四种真实类型、原字段及 descriptor 状态、原缓存失效、源释放后编辑、副本与源分别变更、空值/Dispose、异常与分配故障恢复。[D155 报告](../reports/full-coverage/20261112-transient-copies-01/status.json)

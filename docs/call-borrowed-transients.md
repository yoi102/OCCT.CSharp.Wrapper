# 调用期 adaptor 引用

D154 · OCCT 8.0.1 · Wrapper 8.0.1-preview.2 · Geometry

## C# 输入合同

保留 `OCCT.GCPnts_AbscissaPoint.Length` 的原名称、参数顺序和 `double` 结果。3D、2D 各有四个原重载。

```csharp
public static double Length(Handle_Adaptor3d_Curve theC);
public static double Length(Handle_Adaptor3d_Curve theC, double theTol);
public static double Length(Handle_Adaptor3d_Curve theC, double theU1, double theU2);
public static double Length(Handle_Adaptor3d_Curve theC, double theU1, double theU2, double theTol);
public static double Length(Handle_Adaptor2d_Curve2d theC);
public static double Length(Handle_Adaptor2d_Curve2d theC, double theTol);
public static double Length(Handle_Adaptor2d_Curve2d theC, double theU1, double theU2);
public static double Length(Handle_Adaptor2d_Curve2d theC, double theU1, double theU2, double theTol);
```

例如，对边的原参数区间计算长度可以使用已有原生 Handle 构造及上转型。

```csharp
using var concrete = Handle_BRepAdaptor_Curve.Create(edge);
using var curve = concrete.AsAdaptor3d_Curve();
double length = GCPnts_AbscissaPoint.Length(
    curve, curve.FirstParameter(), curve.LastParameter());
```

`Handle_BRepAdaptor_Curve` 唯一归属 Topology，两个 adaptor 基类 Handle 和长度方法归属 Geometry，跨模块沿用已有 `%import` 和 Handle 上转型。

## 原生调用与所有权

每次调用先复制独立的局部 `opencascade::handle<T>`，检查空 Handle，再以 `static_cast<const T&>(*localHandle)` 调用对应原静态函数一次。Handle 引用计数在调用期间保活同一动态 adaptor，原虚函数通过原对象派发。参数边界、容差、解析分支、CN 分段和积分均由原 OCCT 实现处理。

原 `GCPnts_AbscissaPoint::Length` 仅返回标量。其 CPnts 积分分支使用局部 `CPnts_MyGaussFunction` 暂存 adaptor 地址，局部 `math_GaussSingleIntegration` 同步调用 `Value`，求导使用原 adaptor 的虚 `D1`。积分器仅保存 `Val`、`Done`，局部函数对象随 Length 调用结束销毁。该调用链的原声明、实现、内联文件、继承和 Handle 实现均有冻结哈希。

准入按原完整声明及 native symbol 核对。GCPnts_AbscissaPoint 的构造函数、Init 和其他可能保留 adaptor 的方法继续作为待办。新增规则只映射已审查调用的参数，通用裸 transient 参数仍遵守已有所有权检查。

已释放代理参数经过既有托管 `getCPtr` 防护，空 OCCT Handle 在解引用前触发 `GuardNullObject`。原生异常、包装层保护错误及 pending exception 沿用公共通道。调用方须串行化同一代理的调用、变更和 Dispose。

## 验证记录

本批累计输入、源码哈希、原声明身份、局部 Handle 保活、空值检查、八个原调用和异常 trace 已核对。实际 SWIG、C++/C# 编译、行为及包消费等待集中验证。新重载尚未进入已验证二进制或 NuGet。准确计数与证据见本批报告。[D154 报告](../reports/full-coverage/20261112-call-borrowed-transients-01/status.json)

后续集中检查涵盖真实 BRep/Geom adaptor 动态派发、解析及数值积分分支、3D/2D 八个重载、原区间/容差/异常、空值与 Dispose、Handle 别名保活、失败恢复及跨模块包消费。

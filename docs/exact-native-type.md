# C++ 精确动态类型查询

D156 原始方案 · D158 生成规则及累计输入完成 · SWIG/编译/运行待验证

## 当前缺口

D156 核对时通用 Handle 输入缺少公开的 C++ `typeid` 精确动态类型谓词。`Standard_Transient::IsInstance` 比较 `DynamicType()` 返回的 OCCT 类型 Handle 或名称。继承已有 `DynamicType()` 实现的自定义 C++ 派生类需要额外的真实 `typeid` 检查。D158 已补齐生成规则和累计输入。

项目已有 `typeid` 用于手动生命周期转移、allocator 资格、ShapeSet 流读取及持久化访问器。它们属于各自内部合同。历史源码核对及 D158 当前输入证据分别保留。[历史核对报告](../reports/full-coverage/20261112-native-type-audit-01/status.json) · [D158 输入报告](../reports/full-coverage/20261112-types-and-sampling-01/status.json)

## C# 输入合同

在每个已准入的 `Handle_<NativeType>` 类中由同一生成规则提供以下静态辅助方法。当前对应 2683 个 Handle 拥有者，辅助动作在原 OCCT 公开声明槽之外单列。

```csharp
public static bool IsExactNativeType(Handle_Standard_Transient value);
```

例如目标类型为 BRep_TFace 时，调用形式如下。

```csharp
using var sourceShape = face.TShape();
using var sourceType = sourceShape.AsStandard_Transient();
bool exact = Handle_BRep_TFace.IsExactNativeType(sourceType);
```

应用检查的是复制/变换前原对象的 Handle。返回 true 表示该对象的真实 C++ 动态类型与声明目标完全相等，其他动态类型返回 false。源代理及原对象保持原所有权，调用期取得一个独立局部根 Handle 保活。

null/Dispose 合同沿用现有通道。C# null 经 getCPtr 抛 ArgumentNullException，已释放代理抛 ObjectDisposedException，空 OCCT Handle 经 GuardNullObject 转译为 InvalidOperationException。保护错误沿用独立来源 marker，普通原生异常沿用既有 pending 通道。同一代理的并发调用、变更和 Dispose 仍由调用方串行化。

## 生成规则

`_handle` 对已准入 transient 类型统一生成静态谓词，目标 `NativeType` 使用编译期类型身份，输入统一为 Foundation 唯一拥有的根 Handle。C++ 动作取得局部 `opencascade::handle<Standard_Transient>`，检查空值，然后返回 `typeid(*source.get()) == typeid(NativeType)`。使用原头文件、`<typeinfo>`、正常 owner registry、跨模块 `%import`、异常翻译和 pending 检查。

辅助方法须做公共名称冲突检查和独立归因，不能增加 OCCT 声明分子或分母。生成后核对实际 C++ 导出、P/Invoke、C# 参数及返回类型、根 Handle 唯一拥有者和 getCPtr/Dispose/pending 通道。

## 原守卫需要的 24 个目标

当前输入已为以下所有目标提供唯一 owning Handle 及上述精确类型辅助动作。

| 归属 | NativeType |
|---|---|
| Topology | BRep_TFace、TopoDS_TWire、BRep_TEdge |
| Geometry | Geom_RectangularTrimmedSurface、Geom_BSplineSurface、Geom_BezierSurface |
| Geometry | Geom2d_TrimmedCurve、Geom2d_OffsetCurve、Geom2d_BSplineCurve、Geom2d_BezierCurve、Geom2d_Line、Geom2d_Circle、Geom2d_Ellipse、Geom2d_Hyperbola、Geom2d_Parabola |
| Topology | BRep_Curve3D、BRep_CurveOnSurface、BRep_CurveOnClosedSurface、BRep_CurveOn2Surfaces |
| Topology | BRep_Polygon3D、BRep_PolygonOnSurface、BRep_PolygonOnClosedSurface、BRep_PolygonOnTriangulation、BRep_PolygonOnClosedTriangulation |

应用继续拥有原对象遍历、预算、cycle guard、evaluator 检查和证明算法。后续资格必须包含精确同类为 true、基类/其他类/未知子类为 false，尤其验证继承原 DynamicType 而未覆写的未知派生类，以及 null/Dispose、源 Handle 别名保活和异常恢复。

D158 已实施该功能的生成器及累计输入。s142 首次检查未考虑既有嵌套/持久化类型 lowering 别名，失败证据保留；s143 按别名声明的原始右侧身份核对。SWIG、编译、行为及包消费仍待集中验证。

# 原生 API 的 C# 名称查找

本页解释已有生成规则，不新增业务门面或兼容层。当前接口参考为 D141/s113 的完整25模块生成，以及 D142/s117 的11个受影响模块；这些新源码的完整编译、运行和包验收仍待完成，不能混装不同 ABI 的产物。

## C++ 命名空间自由函数

C++ 命名空间的函数映射到 `OCCT.<命名空间标识符>Functions` 静态类。嵌套命名空间用下划线连接；全局函数使用 `OCCT<Module>Functions`。这个 `Functions` 后缀来自现有通用 SWIG 规则：直接把包装类命名为原 C++ 命名空间会引起 SWIG 名称冲突。模块入口 `OCCTTopology` 等不是查找所有原生函数的入口。

| 原生身份 | C# 入口示例 | 拥有模块 |
|---|---|---|
| `TopoDS::Face(const TopoDS_Shape&)` | `TopoDSFunctions.Face(shape)` | Topology |
| `TopoDS::Edge(const TopoDS_Shape&)` | `TopoDSFunctions.Edge(shape)` | Topology |
| `TopoDS::Wire(const TopoDS_Shape&)` | `TopoDSFunctions.Wire(shape)` | Topology |
| `TopoDS::Vertex(const TopoDS_Shape&)` | `TopoDSFunctions.Vertex(shape)` | Topology |
| `MathLin::<函数>` | `MathLinFunctions.<函数>` | Foundation |
| `LProp_SurfaceUtils::<函数>` | `LProp_SurfaceUtilsFunctions.<函数>` | Geometry |

例如：

```csharp
using OCCT;

// shape 是调用方已有的 TopoDS_Shape。
using TopoDS_Face face = TopoDSFunctions.Face(shape);
```

这里不是 C# 语言强制转换，也不是 `new TopoDS_Face(shape)`。真实源码位于：

`G:\proCache\OCCT.CSharp.Wrapper\s113\workspace\artifacts\mi01\generated\csharp\Topology\TopoDSFunctions.cs`

## TopoDS 转换的已生成范围

s113 中已有 Vertex、Edge、Wire、Face、Shell、Solid、CompSolid、Compound 共8种转换，每种均保留 const 和 mutable 两个原生入口，共16个原生成员。s117 输入台账保持相同16个成员及 binding ID；Topology 未受 D142 影响，因此没有在 s117 中重复生成。

C# 没有 `const T&` 重载维度：const 入口保留原名，mutable 入口使用 `FaceMutable`、`EdgeMutable` 等名称。两者均先调用相应原生重载，再返回独立 TopoDS 值包装。Mutable 名称区分调用的原重载，返回结果仍是值副本；修改副本的 Orientation/Location 不等于修改原输入包装。

原生转换负责 ShapeType 检查及 `Standard_TypeMismatch`。生成 bridge 没有替换为自行判断/构造形状；异常通道将该异常转换为 C# `InvalidCastException` 并检查 pending exception。原生空 Shape 转换允许返回空的派生值，不能自行改为拒绝。返回值通过原类型复制保持 TShape 的共享 Handle、Location 和 Orientation，C# 拥有自己的值包装并负责 Dispose。以上是原头及实际生成源码的核对结果，不代替新源码的运行验收。

## Handle 与值类型

普通值代理按实际生成构造函数使用，例如 `new gp_Pnt(...)`、`new BRepPrimAPI_MakeBox(...)`；transient 对象通过 `Handle_<Type>.Create(...)`、`As<Base>()` 和 `DownCast(...)` 等已有规则调用。不能根据原 C++ 类名猜测 C# 文件名或继承转换。对跨模块/嵌套类型/模板实例，先在本轮 binding-plan.json 中查 `receiver`、`signature`、`type`、`variants.selector`，再查对应真实 `.cs` 声明。

未查到方法时，先区别命名空间静态类、值代理、Handle 代理、基类继承和排除台账；只有真实缺口才修改生成器。不能手改 generated、增加 OcctSharp 兼容桥、开放任意 IntPtr 或把未运行 API 标为可用。

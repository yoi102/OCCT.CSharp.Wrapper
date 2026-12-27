# 省略默认标量指针的原生调用形式（D146）

本批只准备生成器规则和累计 SWIG 输入，不运行 SWIG、编译或测试。实际 C# API 和包仍待统一生成、编译及运行验收。

## BRep_Tool 的选定 face pcurve

此前 `BRep_Tool::CurveOnSurface(edge, face, First, Last, bool* theIsStored = nullptr)` 整个原方法因末尾裸指针被排除。原 C++ 声明已提供合法默认值，C# 可以只使用省略末尾参数的原生形式。准备的准确 C# 入口为：

```csharp
public static Handle_Geom2d_Curve CurveOnSurface(
    TopoDS_Edge E, TopoDS_Face F, ref double First, ref double Last);
```

同时准入原生 surface/location 重载的省略形式：

```csharp
public static Handle_Geom2d_Curve CurveOnSurface(
    TopoDS_Edge E, Handle_Geom_Surface S, TopLoc_Location L,
    ref double First, ref double Last);
```

生成输入直接调用 `BRep_Tool::CurveOnSurface(E, F, First, Last)` 或 `BRep_Tool::CurveOnSurface(E, S, L, First, Last)`。末尾参数由冻结原头中的原 C++ 默认值提供；不在包装器传一个自造指针、不选择另一份 face 表示、不重建替代曲线、不修改 First/Last，不假装已经提供可读写 bool* 的托管映射。返回值是独立 owning OCCT Handle 包装，可以保存原生 null Handle 并用 IsNull 检查。

face 原函数会使用 face 的 surface/location，并按 face 方向调整局部 edge 方向，以选择该面对应的 seam pcurve。原函数本身在未找到存储表示时可能执行其固有的平面投影分支；本包装器保留该原生行为，不追加自己的投影或其他回退。原路径返回 null 时由调用方保持跳过逻辑；First/Last 是否被赋值也照原函数行为，不能凭空换成适配器范围或零值。

## BRepAdaptor_Curve2d 不是完整等价替代

已核对冻结版本源码：

- `Initialize(E,F)` 确实调用同一个 BRep_Tool 函数，但只在结果非 null 时 Load。新建空 adaptor 的 Curve 可以是 null；已有 adaptor 重新 Initialize 遇到 null 时未 Reset，因此可能保留先前曲线/范围。
- `Geom2dAdaptor_Curve::Load` 遇到 Geom2d_TrimmedCurve 会继续 Load 其 BasisCurve，Curve() 最终不一定返回原始 trimmed pcurve 对象。
- adaptor 内部范围与调用方原函数的两个 ref 输出不是同一个 API 合同。

因此稳定积分应使用真正 edge/face 四参数形式，不能以“有 Curve() getter”判断与原始表示和 null/范围行为全等。

## 通用输入规则

只裁去原 AST 已记录默认实参、原来不支持、且连续位于参数列表末尾的单层标量/已准入枚举指针。原方法身份、native symbol、原参数列表和公开槽分母保持不变，托管形式仅省略这一后缀。原有所有可调用形式必须保留；若产生签名冲突，由既有重载别名规则处理并核对以前形式 ID。

不据此开放 required 指针、对象/void/多级/volatile 指针、函数指针或任意 IntPtr。已正常映射的 UTF-8 字符参数不移除。原方法参数对象不被改写；只改变该托管调用形式的参数列表，C++ 编译时使用原头的默认实参表达式。

完整显式 pointer 参数形式仍写入待办台账。一个原生槽可以已有省略形式而显式 pointer 形式继续待实现；不能因这一批称全部 API 语义完成。D144 的245个引用赋值输入和原有 getters 继续保留。本批新增回归测试只写源码，按用户要求留到后续集中执行。

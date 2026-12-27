# BRepFeat Form 原生分组状态快照

2026-11-12，D153 完成只读 protected 状态支持源码与累计输入规则。当前源码合同由 Modeling 程序集的 `OCCT.BRepFeatFormState` 静态类提供。

```csharp
public static TopoDS_Shape FirstSourceShape(BRepFeat_Form builder);
public static TopoDS_Shape LastSourceShape(BRepFeat_Form builder);
public static NCollection_List_TopoDS_Shape MappedShapes(BRepFeat_Form builder, TopoDS_Shape source);
public static NCollection_List_TopoDS_Shape NewEdges(BRepFeat_Form builder);
public static NCollection_List_TopoDS_Shape TangentEdges(BRepFeat_Form builder);
```

builder 可以是现有 `BRepFeat_MakePrism`、`BRepFeat_MakeDPrism`、`BRepFeat_MakeRevol` 或 `BRepFeat_MakePipe`。它们的 C# 代理继承 BRepFeat_Form，原构造函数及原 Init/Perform 工作流继续使用。辅助函数读取该实际对象中的基类状态。

| 方法 | 原 native 状态 | 返回合同 |
|---|---|---|
| FirstSourceShape | myFShape | 独立 TopoDS 值，可作为 myMap 查找键 |
| LastSourceShape | myLShape | 独立 TopoDS 值，可作为 myMap 查找键 |
| MappedShapes | const myMap.Seek(source) | 缺键时空列表，命中时复制原列表 |
| NewEdges | myNewEdges | 原顺序、重复项与形状值的独立列表副本 |
| TangentEdges | myTgtEdges | 原顺序、重复项与形状值的独立列表副本 |

原 FirstShape/LastShape getter 在 myFShape/myLShape 非空时直接调用 map 索引，缺键会由原 DataMap::Find 抛 Standard_NoSuchObject。新 helper 从源字段取得键，使用原 Seek 的 nullable 查找合同处理缺键。

```csharp
// builder 是应用已经用原构造函数建立并执行的实际 feature builder。
using TopoDS_Shape first = BRepFeatFormState.FirstSourceShape(builder);
using TopoDS_Shape last = BRepFeatFormState.LastSourceShape(builder);
using NCollection_List_TopoDS_Shape firstMapped = BRepFeatFormState.MappedShapes(builder, first);
using NCollection_List_TopoDS_Shape lastMapped = BRepFeatFormState.MappedShapes(builder, last);
using NCollection_List_TopoDS_Shape contacts = BRepFeatFormState.NewEdges(builder);
using NCollection_List_TopoDS_Shape tangentContacts = BRepFeatFormState.TangentEdges(builder);
```

myMap 查找沿用原 TopTools_ShapeMapHasher 与 IsSame 语义。复制出来的每个 TopoDS 值保留实际 TShape Handle、Location 和 Orientation。应用继续按 final map 过滤及选择最终 canonical orientation，laterals 从 profile-edge 的 Generated final faces 按原协议去重。

读取复用仓库已有 C++17 explicit-instantiation 的类型化成员指针机制。五个字段的实际类型、继承和源文件先经冻结清单核对，再取原对象的 const 字段。仅原生内部持有临时字段引用，SWIG 声明的结果均为值。输出列表复制节点并持有自己的 TopoDS 值，父 builder 显式 Dispose 或后续重建后，已返回快照按独立值合同存活。

接收者和 source 参数遵循原代理 getCPtr/Dispose 保护，跨模块形状/列表沿用 Topology 的唯一类型拥有者及 friend 图。native 动作与输出转换继续采用通用 owner-call、异常来源及 pending 通道。调用方负责同步 builder 的修改、读取与 Dispose。

五个辅助动作在公开 OCCT 声明槽之外单列。当前只准备源码与输入，SWIG、编译、单测和 native/managed 行为待应用源码迁移完成后集中执行。后续需验证四类真实 builder、限制切割后缺键、默认/空状态、原序与重复项、形状身份与方向、父释放/重建、复制失败、异常来源和跨模块生命周期。

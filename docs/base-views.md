# 基类视图（D190）

从 preview.23 起（尚未构建）。C# 类只有一个基类，OCCT 的一些类有几个；包装器只把其中一个作为 C# 基类，其余的以前无法使用。

| 对象 | 取得的基类 | 方法 |
|---|---|---|
| `NCollection_List_*` | `NCollection_BaseList` | `AsNCollection_BaseList()` |
| `NCollection_Sequence_*` | `NCollection_BaseSequence` | `AsNCollection_BaseSequence()` |
| `NCollection_Map_*`、`IndexedMap_*`、`DataMap_*`、`IndexedDataMap_*` | `NCollection_BaseMap` | `AsNCollection_BaseMap()` |
| 引用计数类的非引用计数基类，例如 `Handle_Graphic3d_MediaTextureSet` | `Media_IFrameQueue` | `AsMedia_IFrameQueue()` |

引用计数类共 13 个：`BVH_PrimitiveSet`（三种实例，`BVH_Set`）、`Graphic3d_MediaTextureSet`、`IMeshData_Edge/Face/Wire`（`IMeshData_StatusOwner`）、四个 `NCollection_Shared` 容器、`ShapePersistent_TopoDS::HShape`（`StdObject_Shape`）、`ViewerTest_EventManager`（`AIS_ViewController`）。清单在绑定计划的 `base_view_contracts`。

`NCollection_TListIterator_*` 的 `Create` 以前收 `NCollection_BaseList`，现在收它能读的那一种列表，例如 `NCollection_TListIterator_int_.Create(NCollection_List_int)`。元素类型没有列表代理时（`const char *`）保持原样。

```csharp
using var list = new NCollection_List_int();
list.Append(5);
using var item = NCollection_TListIterator_int_.Create(list);
for (; item.More(); item.Next()) Console.WriteLine(item.Value());
```

## 合同

- 视图就是原对象本身，不是副本，也不拥有它：`Dispose` 视图不影响原对象；原对象 `Dispose` 后视图及由它创建的对象都失效（`ObjectDisposedException`）。
- 只给直接基类。更上层的先转到上一层：`AsBVH_PrimitiveSet…()` 再 `AsBVH_Set…()`。
- `NCollection_BaseList.Create(other)` 复制的只是基类部分，与原列表共用节点，因此依赖原对象。
- 残余风险：`NCollection_TListIterator_*` 从基类继承的 `Init`、`Initialize` 仍收 `NCollection_BaseList`，与 C++ 相同，不检查元素类型；传入另一种列表的视图会读错内存。请使用 `Create`。

## 实现

规则在 `generator/occtwrap/base_views.py`，开关是生产配置的 `auto_base_views`；单测为 `tests/Generator.Tests/test_base_views.py`。

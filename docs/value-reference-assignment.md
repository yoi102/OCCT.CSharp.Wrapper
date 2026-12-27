# 可写对象及列表引用的受控赋值

2026-11-12，D152 扩展同次调用引用赋值规则，初步覆盖已批准 owning NCollection_List 和源资格确认的 TopTools_LocationSet。原快照 getter 继续返回独立值包装。

```csharp
// Handle_Law_Composite
public void SetChangeLaws(NCollection_List_opencascade__handle_Law_Function value);

// TopTools_ShapeSet，BRepTools_ShapeSet 可通过C#继承调用
public void SetChangeLocations(TopTools_LocationSet value);
```

应用可按原顺序构造独立列表、追加各个 Trim 后的 Law_Function Handle，再向原 composite 赋值。helper 同次取得原 ChangeLaws 引用并执行原列表 copy assignment。原 Law_Composite::Trim 本身也使用 `ChangeLaws() = funclist`，该访问器直接返回内部 funclist。

NCollection_List::operator= 调用原 Assign，保留元素顺序，复制列表节点，元素按原值复制。Handle 元素取得自己的 intrusive 引用。原实现先 Clear 再 append，分配/元素复制失败可能留下部分列表，包装器沿用该异常和状态语义。Law 内部缓存及其他字段遵循原访问器和原赋值操作。

LocationSet 赋值同次取得原 ChangeLocations 引用，再复制源位置表。其 native storage 为 owning NCollection_IndexedMap<TopLoc_Location>，复制可用性来自实际 Clang traits 及原容器声明。helper 额外发射 compile-time copy-assignability 检查。

接收者和参数继续走原 getCPtr/Dispose 防护、native owner-call、异常和 pending 检查。赋值完成或失败时执行已有 owner refresh，相关代理失效沿用通用规则。快照拥有自己的原生存储，父 ShapeSet 显式释放或重新 Read/Clear 后，快照按独立值语义存活。再次赋值会对当时的原生接收者执行一次原引用赋值。

泛型规则仅选择已准入的 mutable lvalue reference、已有独立复制 getter、已审查 owning list/对象来源和原 copy assignment。const/volatile/rvalue/pointer、未知对象及其他 borrowed 返回继续待补。每个 helper 作为原 getter 声明的额外调用形式记账，原槽分母保持原口径。

含文档 label、属性等额外父对象依赖的列表单独登记为待补，需先具备赋值后按实际字段重取父对象的 receiver owner 遍历。当前生成的 helper 用于独立元素寿命的列表及位置表。

后续集中检查需覆盖列表顺序、Trim后law寿命、参数/接收者先后释放、独立getter快照、替换/清空、异常后部分赋值、owner刷新失败与registry归零。当前只准备源码与输入，SWIG、编译、单测和行为待执行。

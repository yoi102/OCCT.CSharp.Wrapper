# 网格迭代器与样式值映射

当前任务为 FULL-03 / D141，OCCT 8.0.1、Wrapper 8.0.1-preview.2、SWIG 4.5.1。
这里说明生成规则；实际生成、编译和运行状态分别见 progress 与 D141 报告。

## 批量输入

`mesh-iterators.json` 绑定 RWMesh_ShapeIterator、RWMesh_FaceIterator、RWMesh_EdgeIterator、
RWMesh_VertexIterator 的完整原始存储、基类、调用清单、类型特征及源码哈希。
生成器整组接入，不手写各方法的 C# 或 P/Invoke。
这些原生类型不可复制；具体迭代器拥有自己的 Shape、样式、游标和网格 Handle。
抽象基类只提供继承视图，不构造或删除独立的基类对象。

公开方法继续调用原 OCCT 实现。解引用网格前检查 More，节点和三角形按实际上下界检查。
Next 在耗尽后保留原生安全重置行为；不会统一禁止耗尽后的 Shape、颜色和样式快照。
无 UV 时保留原 NodeTexCoord 的默认值行为，无可用法线时保留原 normal 的默认值行为。
若构造时已有法线而未初始化曲面适配器，之后通过共享 Triangulation 删除法线，
则在进入未初始化适配器的回退路径前报错。

派生类型在其他模块作为参数出现时，生成规则同时闭合其基类和样式的原生所有权特征。
这不新增重复的 C# 类型拥有者。

## 样式和文档

`style-values.json` 绑定 XCAFPrs_Style、XCAFPrs_DocumentNode、XCAFPrs_DocumentExplorer、
RWMesh_NodeAttributes 及相关集合、子标签游标的实际源码。
它们使用现有 registry 的 owning proxy、释放和调用结束刷新协议。

材质和 NamedData 属性通过 OwnerTraversal.Attribute 形成隐藏的共享 identity pin。
这样会独立保住 TDF_Data，也能跟随其他托管 Handle 对同一属性的变更和失效；
不会只保留一个旧文档快照或依赖原 C# 对象尚未 Dispose。
DocumentNode 另外提取 Label、RefLabel、Style 和 ChildIter 的真实当前标签所有者，
不推进原游标。Explorer 提取 root 序列、完整节点栈、默认样式、当前节点和工具属性。

Explorer 的原生隐式复制会复制指向旧 root 序列的游标。
自动补出的 C# 复制构造因此使用独立 factory：先复制对象，再按原游标的真实 identity
在源序列和新序列中同步定位，把新游标重绑定到新序列后才发布代理。
源游标不属于其序列时拒绝复制，失败时由 unique_ptr 清理；默认和耗尽位置也保留。
原生公开构造、Init 和其他已生成调用形式不减少。

## 验证入口

在新的 G 盘源码副本执行 `tools/Test-MeshIteratorInputs.py`。
它重资格当前源码、保留旧原生调用形式、核对原始分母，再执行 SWIG；
`--emit-only` 与 `--generate-only` 可分别执行输入和生成，后者校验成功输入的哈希。
本批也覆盖公共 typemap 的变化，所以执行全部 25 个产品模块的 SWIG。

`tools/Prepare-PresentationOwnerFixture.py` 只把同一套已资格的生产特征导出为原生测试输入。
后续 native 测试通过 `OCCT_PRESENTATION_OWNER_FIXTURE` CMake 参数显式选入。
PresentationValueCases 检查样式复制、属性重关联、独立标签/游标/元数据所有者、
非首位及耗尽 Explorer 的复制和 registry 清零；Production.Consumer 的 MeshIteratorCases
检查真实盒体网格、父释放、继承视图、边界、空/耗尽游标、共享法线变更及材质快照。
这些测试的源码和输入准备不等于编译或执行通过。

用户要求先完成生成阶段；本批不执行 wrapper 语法编译、native/managed 构建、运行、
GC/故障长循环或包消费，也不运行 CI、干净系统和发布。

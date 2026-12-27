# 持久化 driver 的调用期虚函数回调

D162 · 源码与输入合同 · OCAF/XDE

## 注册与调用

复用 Foundation 的 `ScopedCallbackRegistration<TTool>` 和 `ScopedCallbackScope`。OCAF 的 `PersistenceCallbacks` 与 XDE 的 `XdePersistenceCallbacks` 提供25个真实 native 派生 driver 工厂，返回现有原类型的 owning Handle。每个原类的完整工厂签名见机器合同。

```csharp
// OCCT.PersistenceCallbacks
public static ScopedCallbackRegistration<Handle_BinMDataStd_NamedDataDriver>
    CreateBinMDataStd_NamedDataDriver(Handle_Message_Messenger messenger,
        Action<PersistenceCallbackState> callback);

// OCCT.XdePersistenceCallbacks
public static ScopedCallbackRegistration<Handle_XmlXCAFDrivers_DocumentStorageDriver>
    CreateXmlXCAFDrivers_DocumentStorageDriver(TCollection_ExtendedString copyright,
        Action<PersistenceCallbackState> callback);
```

8个 document driver 包含 BinDrivers、XmlDrivers、BinXCAFDrivers、XmlXCAFDrivers 的 Storage/Retrieval 两类。17个 attribute driver 包含 BinMDataStd/XmlMDataStd 的 NamedData、IntegerArray、RealArray、ExtStringArray、ByteArray、ReferenceArray、ReferenceList，以及 XmlMXCAFDoc 的 NoteComment、NoteBinData、Color。

document driver 覆写原 `AttributeDrivers`，attribute driver 覆写原 storage/retrieval 两个 `Paste`。原 NewEmpty、SourceType、GUID及其余方法沿用原基类。

```csharp
// binaryNamedData 是应用自行配置的属性回调注册。
using var binaryWriter = XdePersistenceCallbacks.CreateBinXCAFDrivers_DocumentStorageDriver(state =>
{
    using var table = state.BinaryTableBase();
    using var driver = binaryNamedData.Tool.AsBinMDF_ADriver();
    table.AddDriver(driver);
    state.SetBinaryTable(table);
});
```

应用通过原 DefineFormat 安装这些 Tool 的原 PCDM 基类 Handle，并对原 Create/Open/Save 调用使用 `ScopedCallbackScope.Invoke`，传入该次可能触发的全部 document/attribute 注册。原 application 及各 driver 实例由应用独立拥有，格式注册顺序和初次缓存行为继续依原 OCCT 实现。

Scope 在当前同步调用内保活独立 Handle Share、注册和委托，回调异常由外层 Scope 保留并优先重抛原实例及栈。未注册、已禁用、跨线程、过期和嵌套回调使用既有保护通道。已被原 table/application 保留的 native driver 仍需在每次后续调用的 scope 中激活对应注册。

## 当前帧状态

`PersistenceCallbackState` 唯一归属 OCAF。`IsDocument()`、`IsXml()`、`IsRetrieval()` 标识当前原生事件。所有方法先核对原注册/帧/类型及线程，错误事件上的操作失败。

| 方法 | 原语义 |
|---|---|
| SourceAttribute() / TargetAttribute() | 返回当前storage源/retrieval目标的独立 owning Handle，使用原对象 |
| Messenger() | 当前消息对象的独立 Handle |
| BinaryTableBase() / XmlTableBase() | 显式qualified调用该document原基类的AttributeDrivers |
| SetBinaryTable(table) / SetXmlTable(table) | 将Handle作为本次原虚函数返回表，须非空 |
| PasteStorageBase(source) | 以指定源属性调用原qualified storage Paste，使用同一原target/table |
| PasteRetrievalBase() | 调用原qualified retrieval Paste，使用同一原source/target/table，返回原bool |
| SetRetrievalResult(bool) | 明确设置该次retrieval原bool返回值 |

document 回调和 retrieval 回调必须明确设置结果。storage 回调可以完全自行写入，也可调用原基类。原基类失败后的部分状态由原方法决定。

二进制当前帧提供 `BinaryLength`、`BinaryPosition`、`BinarySetPosition`、`BinaryIsOk`，以及原 `GetInteger(ref int)`、`GetAsciiString(TCollection_AsciiString)`、`GetGuid(Standard_GUID)` 与 `PutInteger`、`PutAsciiString`、`PutGuid`。读取方法在同一原 const BinObjMgt_Persistent 上推进原可变游标并返回其 IsOK，写入方法修改同一原 target。数据编码/marker/条件分支由应用处理。

## Relocation table

原 Paste 的 table 参数保留于 native 当前帧，state 提供 `IsBound(int)`、`Find(int)`、`Bind(int, Handle_Standard_Transient)`，以及 storage 的 `Add(Handle_Standard_Transient)`、`FindIndex`、`FindKey`。`RelocationExtent` 返回原表大小，`HeaderData`/`SetHeaderData` 对 binary/XML retrieval 和 XML storage 使用原附加头数据字段。Binary storage 的原 IndexedMap 没有 HeaderData。

原 qualified Paste 始终收到同一个完整 relocation table，包括 header data、已有映射和原修改。state 输出的 transient/header Handle 依原引用计数独立保留。帧结束后 token 操作失败，原 map 地址留在 native 栈中。

普通独立 `BinObjMgt_RRelocationTable`、`XmlObjMgt_RRelocationTable`、`XmlObjMgt_SRelocationTable` 代理的模板基类资格仍待补，本批只建立原回调参数的受控帧合同，保持原公开覆盖计数。

## XML 节点

`XmlElement()` 返回 `PersistenceXmlNode` 帧节点。它保存当前帧token及真实LDOM节点的原生值副本，节点自身的MemManager Handle保活实际存储，保留原节点identity及原生子/兄弟游标语义。每个操作均先核对当前帧。可用方法包括 `IsNull`、`FirstChild`、`NextSibling`、`HasAttribute`、`AttributeInteger`、`AttributeText`、`SetAttributeInteger`、`SetAttributeText`、`StringValue`、`SetStringValue`、`AppendElement`。

保留原子节点顺序和原LDOM integer/string表示，所有返回文本独立复制。写操作限storage事件，节点/属性的实际写入使用原LDOM及XmlObjMgt方法。回调后保留的token可以安全Dispose，后续原生访问会在解析原节点前失败。

## 资格与剩余范围

本批按25类原构造/virtual声明、relocation继承与91份原源码冻结，提供42个真实override动作、25个工厂及受控状态动作。新增辅助能力单列，OCCT公开槽分子/分母保持。

TDF_Attribute 的 NewEmpty/Restore/Paste、应用旧 SafeReferences 属性派生语义属于另一虚函数合同，仍待补。当前输入没有默认替换旧payload、Note或color实现。全部legacy格式兼容、二进制/XML精确round-trip和新的回调寿命必须在后续集中生成、编译、运行、GC/故障及包消费中核验。[D162报告](../reports/full-coverage/20261116-persistence-callbacks-01/status.json)

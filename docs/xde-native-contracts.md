# XDE 持久化、映射及材质合同核对

D160 · 2026-11-16 · 当前输入 D159/s145 · 实际 C# 生成基线 D141/s113

## 私有应用与文档驱动

以下签名已存在于实际生成的 C#，命名空间均为 OCCT。

```csharp
// Handle_TDocStd_Application，OCAF
public static Handle_TDocStd_Application Create();
public void DefineFormat(TCollection_AsciiString theFormat,
    TCollection_AsciiString theDescription, TCollection_AsciiString theExtension,
    Handle_PCDM_RetrievalDriver theReader, Handle_PCDM_StorageDriver theWriter);

// 各自对应的 Handle 类，XDE
public static Handle_BinXCAFDrivers_DocumentStorageDriver Create();
public static Handle_BinXCAFDrivers_DocumentRetrievalDriver Create();
public static Handle_XmlXCAFDrivers_DocumentStorageDriver Create(TCollection_ExtendedString theCopyright);
public static Handle_XmlXCAFDrivers_DocumentRetrievalDriver Create();

// 两个 Binary driver 分别提供
public Handle_BinMDF_ADriverTable AttributeDrivers(Handle_Message_Messenger theMsgDriver);
// 两个 XML driver 分别提供
public Handle_XmlMDF_ADriverTable AttributeDrivers(Handle_Message_Messenger theMsgDriver);
```

准确逐文件签名在机器合同中保留。

Create 每次构造原 `TDocStd_Application`。原 Resources 按该实例保存 myResources，DefineFormat 将 reader/writer Handle 保存于实例 myReaders/myWriters，原文件格式注册采用 IndexedDataMap::Add，已有 key 保留首次 driver。driver 的 Format 字段会被原方法设置，独立应用隔离需要使用各自 driver 实例。包装器沿用原方法的状态与顺序。

AttributeDrivers 返回独立 owning Handle 包装，实际 table 保存 driver Handle。四个公开实现走原 factory 建立 table；读写过程在 myDrivers 为空时另行调用虚 AttributeDrivers 并缓存所获 table。应用提前调用公开 AttributeDrivers 后修改其返回表，仅修改该次取得的表。原读写过程使用的表需要由其实际虚调用链返回。

```csharp
// Handle_BinMDF_ADriverTable，OCAF
public void AddDriver(Handle_BinMDF_ADriver theDriver);
// Handle_XmlMDF_ADriverTable，OCAF
public void AddDriver(Handle_XmlMDF_ADriver anHDriver);
```

Bin table 的 DataMap::Bind 按 SourceType 覆盖已有值，Xml table 先 UnBind 再 Bind。新 driver 由 table 的原 Handle 字段保留，托管 table/driver 包装分别遵守既有 Dispose 合同。

### 尚缺的覆写与扩展接入

当前 C# Handle 代理的 AttributeDrivers/Paste 是普通方法。现有 scoped callbacks 仅准入三个 ShapeUpgrade 家族，持久化 driver 的 director/reverse-PInvoke 覆写协议尚缺。当前普通 Paste 入口存在以下状态。

```csharp
// Handle_BinMDataStd_NamedDataDriver，已生成 storage Paste
public void Paste(Handle_TDF_Attribute Source, BinObjMgt_Persistent Target,
    NCollection_IndexedMap_opencascade__handle_Standard_Transient RelocTable);
```

Binary retrieval Paste 被 `BinObjMgt_RRelocationTable` 排除阻断。XML 两种 Paste 分别被 `XmlObjMgt_RRelocationTable`、`XmlObjMgt_SRelocationTable` 排除阻断，具体原因是模板基类尚未准入为该类型的真实继承视图。

原 C++ 允许应用本地 native 派生 driver 和 AttributeDrivers override，旧 NamedDataPersistence.cpp 正使用该机制。当前 wrapper 缺少已审查的应用扩展类型工厂/拥有型 Handle 交接合同。后续可以按匹配 OCCT/CRT/ABI 的 native 扩展模块提供生成器可识别的 typed Handle factory，并沿用唯一类型拥有者、%import、owner registry 及异常边界；该接入尚待实施与资格验证。

真实通用缺口登记为 XDE-PERSIST-VIRTUAL、XDE-RELOCATION-TYPES。旧扩展 marker、payload、NamedData 和 NoteComment 兼容逻辑继续由应用持有，兼容结果待后续实际读写资格。

## Label、克隆与样式映射

```csharp
// TDF_Tool，OCAF。aLabel/anEntry 是调用方提供的可写值代理。
public static void Entry(TDF_Label aLabel, TCollection_AsciiString anEntry);
public static void Label(Handle_TDF_Data aDF, string anEntry, TDF_Label aLabel);
public static void Label(Handle_TDF_Data aDF, string anEntry, TDF_Label aLabel, bool create);
public static void Label(Handle_TDF_Data aDF, TCollection_AsciiString anEntry, TDF_Label aLabel);
public static void Label(Handle_TDF_Data aDF, TCollection_AsciiString anEntry, TDF_Label aLabel, bool create);
public static void Label(Handle_TDF_Data aDF, NCollection_List_int aTagList, TDF_Label aLabel);
public static void Label(Handle_TDF_Data aDF, NCollection_List_int aTagList, TDF_Label aLabel, bool create);

// XCAFDoc_Editor，XDE
public static TDF_Label CloneShapeLabel(TDF_Label theSrcLabel,
    Handle_XCAFDoc_ShapeTool theSrcShapeTool, Handle_XCAFDoc_ShapeTool theDstShapeTool,
    NCollection_DataMap_TDF_Label_TDF_Label theMap);

// XCAFPrs，XDE
public static void CollectStyleSettings(TDF_Label L, TopLoc_Location loc,
    NCollection_IndexedDataMap_TopoDS_Shape_XCAFPrs_Style_TopTools_ShapeMapHasher settings);
public static void CollectStyleSettings(TDF_Label L, TopLoc_Location loc,
    NCollection_IndexedDataMap_TopoDS_Shape_XCAFPrs_Style_TopTools_ShapeMapHasher settings,
    Quantity_ColorRGBA theLayerColor);
```

Label-label map 唯一归属 OCAF，indexed shape/style map 唯一归属 XDE。原引用参数由包装对象传入，原 native 操作修改同一 map。Label、style 和文档 owner 刷新遵守现有 OCAF owner 政策。

CloneMetaData 当前仍被排除。原第三参数是 `NCollection_DataMap<Handle_XCAFDoc_VisMaterial, Handle_XCAFDoc_VisMaterial>*`，后接五个默认 bool。当前缺少对应 owning map 实例及经审查的可空、调用期借用 map 指针映射，因此尚无准确可调用的 C# 入口。原签名、参数及排除记录保留于机器合同，登记 XDE-CLONE-METADATA。

## PBR 和 Common 字段

原公开字段在 C# 使用 `T GetField_X()` 和 `void SetField_X(T value)`。PBR/Common 均提供默认构造、同类型复制构造和 IDisposable。字段 getter 复制 native 值或独立 Handle 包装，setter 将原字段赋值；取得嵌套值后需显式调用对应 setter 写回。

| 类型 | 字段 X | C# 类型 T |
|---|---|---|
| PBR | BaseColor | Quantity_ColorRGBA |
| PBR | EmissiveFactor | NCollection_Vec3_float_ |
| PBR | Metallic、Roughness、RefractionIndex | float |
| PBR | IsDefined | bool |
| PBR | BaseColorTexture、MetallicRoughnessTexture、EmissiveTexture、OcclusionTexture、NormalTexture | Handle_Image_Texture |
| Common | AmbientColor、DiffuseColor、EmissiveColor、SpecularColor | Quantity_Color |
| Common | Shininess、Transparency | float |
| Common | IsDefined | bool |
| Common | DiffuseTexture | Handle_Image_Texture |

例如 `GetField_BaseColor()` / `SetField_BaseColor(Quantity_ColorRGBA value)`，以及 `GetField_EmissiveFactor()` / `SetField_EmissiveFactor(NCollection_Vec3_float_ value)`。字段 API 名称保持上述实际生成拼写。

### Texture

这些材质字段的原类型为 Image_Texture Handle。当前 OCCT 类型清单没有独立的 XCAFDoc_VisMaterialTexture 类型。`Handle_Image_Texture` 唯一归属 Visualization，提供以下实际生成入口。

```csharp
public static Handle_Image_Texture Create(TCollection_AsciiString theFileName);
public static Handle_Image_Texture Create(TCollection_AsciiString theFileName, long theOffset, long theLength);
public static Handle_Image_Texture Create(Handle_NCollection_Buffer theBuffer, TCollection_AsciiString theId);
public Handle_NCollection_Buffer DataBuffer();
public long FileLength();
public long FileOffset();
public TCollection_AsciiString FilePath();
public TCollection_AsciiString MimeType();
public TCollection_AsciiString TextureId();
```

这些查询按原方法返回，myTextureId/myImagePath/myBuffer/myOffset/myLength 为原 protected 存储。具体材质纹理替换使用对应 PBR/Common 的 SetField_XTexture。传入空纹理时可以使用非 null 的空 OCCT Handle 包装，继续遵循原 Handle 与托管 null 参数合同。

## 证据状态

本轮读取当前 D159/s145 输入、17 个实际生成 C# 文件和44份原源码，记录 SHA-256、准确签名及排除原因。输入覆盖保持159253/172082，92.54%，168782形式；本轮为只读合同核对及缺口登记，全部生成、编译、测试与运行未执行。[D160 报告](../reports/full-coverage/20261116-xde-contract-audit-01/status.json)

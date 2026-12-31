"""Native persistence-driver overrides with synchronous, token-checked arguments."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .ownership import lifetime_features
from .source import cmake_list


STATE_METHODS = [
    ('bool', 'IsDocument', ''), ('bool', 'IsXml', ''), ('bool', 'IsRetrieval', ''),
    ('bool', 'IsNewEmpty', ''),
    ('opencascade::handle<TDF_Attribute>', 'NewEmptyBase', ''),
    ('void', 'SetNewEmptyResult', 'const opencascade::handle<TDF_Attribute>& value'),
    ('opencascade::handle<TDF_Attribute>', 'SourceAttribute', ''),
    ('opencascade::handle<TDF_Attribute>', 'TargetAttribute', ''),
    ('opencascade::handle<Message_Messenger>', 'Messenger', ''),
    ('void', 'PasteStorageBase', 'const opencascade::handle<TDF_Attribute>& source'),
    ('bool', 'PasteRetrievalBase', ''), ('void', 'SetRetrievalResult', 'bool value'),
    ('opencascade::handle<BinMDF_ADriverTable>', 'BinaryTableBase', ''),
    ('opencascade::handle<XmlMDF_ADriverTable>', 'XmlTableBase', ''),
    ('void', 'SetBinaryTable', 'const opencascade::handle<BinMDF_ADriverTable>& value'),
    ('void', 'SetXmlTable', 'const opencascade::handle<XmlMDF_ADriverTable>& value'),
    ('int', 'BinaryLength', ''), ('int', 'BinaryPosition', ''), ('bool', 'BinarySetPosition', 'int value'),
    ('bool', 'BinaryIsOk', ''), ('bool', 'GetInteger', 'int& value'),
    ('bool', 'GetAsciiString', 'TCollection_AsciiString& value'), ('bool', 'GetGuid', 'Standard_GUID& value'),
    ('void', 'PutInteger', 'int value'), ('void', 'PutAsciiString', 'const TCollection_AsciiString& value'),
    ('void', 'PutGuid', 'const Standard_GUID& value'), ('PersistenceXmlNode', 'XmlElement', ''),
    ('bool', 'IsBound', 'int key'), ('opencascade::handle<Standard_Transient>', 'Find', 'int key'),
    ('bool', 'Bind', 'int key, const opencascade::handle<Standard_Transient>& value'),
    ('int', 'Add', 'const opencascade::handle<Standard_Transient>& value'),
    ('int', 'FindIndex', 'const opencascade::handle<Standard_Transient>& value'),
    ('opencascade::handle<Standard_Transient>', 'FindKey', 'int index'),
    ('int', 'RelocationExtent', ''), ('opencascade::handle<Storage_HeaderData>', 'HeaderData', ''),
    ('void', 'SetHeaderData', 'const opencascade::handle<Storage_HeaderData>& value')]
XML_METHODS = [
    ('bool', 'IsNull', ''), ('PersistenceXmlNode', 'FirstChild', ''), ('PersistenceXmlNode', 'NextSibling', ''),
    ('bool', 'HasAttribute', 'const char* name'), ('bool', 'AttributeInteger', 'const char* name, int& value'),
    ('std::string', 'AttributeText', 'const char* name'),
    ('void', 'SetAttributeText', 'const char* name, const char* value'),
    ('void', 'SetAttributeInteger', 'const char* name, int value'),
    ('std::string', 'StringValue', ''), ('void', 'SetStringValue', 'const char* value'),
    ('PersistenceXmlNode', 'AppendElement', 'const char* tag')]

SUPPORT_HEADERS = ('BinObjMgt_Persistent.hxx','BinObjMgt_RRelocationTable.hxx','XmlObjMgt_Persistent.hxx',
                   'XmlObjMgt_RRelocationTable.hxx','XmlObjMgt_SRelocationTable.hxx','BinMDF_ADriverTable.hxx',
                   'XmlMDF_ADriverTable.hxx','Storage_HeaderData.hxx','LDOM_Node.hxx','LDOM_Element.hxx',
                   'LDOM_Document.hxx','XmlObjMgt.hxx','TDF_Attribute.hxx','Message_Messenger.hxx')


def snapshot(record):
    return {'bases': record['bases'], 'storage_bases': record['storage_bases'],
            'methods': [{**declaration(method), 'virtual_method': method['virtual_method']} for method in record['methods']]}


def qualify(index, discovery, config):
    if not config.get('persistence_driver_callbacks'):
        return []
    manifest = read_json(platform_config('persistence-callbacks.json', config.get('rid', 'win-x64')))
    records = {record['qualified_name']: record for record in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    if not any(row['type'] in records for row in manifest['drivers']):
        return []
    for name, expected in manifest['records'].items():
        if name not in records or snapshot(records[name]) != expected:
            raise ValueError('Original persistence callback declaration/base changed: ' + name)
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Persistence callback source identity absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Persistence callback original source changed: ' + source['file'])
    for driver in manifest['drivers']:
        record = records[driver['type']]
        if record['module'] != driver['owner']:
            raise ValueError('Persistence callback native Handle owner changed')
        methods = [m for m in record['methods'] if m['name'] == ('AttributeDrivers' if driver['document'] else 'Paste')]
        if len(methods) != (1 if driver['document'] else 2) or not all(m['virtual_method'] and m['access'] == 'public' for m in methods):
            raise ValueError('Original persistence callback virtual methods are incomplete')
        if not driver['document']:
            empty = [method for method in record['methods'] if method['name'] == 'NewEmpty']
            if len(empty) != 1 or not empty[0]['virtual_method'] or empty[0]['access'] != 'public' or not empty[0]['const']:
                raise ValueError('Original persistence NewEmpty virtual method is incomplete')
    return manifest['drivers']


def native_source(drivers, owner):
    selected = [row for row in drivers if row['owner'] == owner]
    lines = ['#pragma once', '#include "PersistenceCallbacks.hxx"',
             *['#include <' + row['type'] + '.hxx>' for row in selected], 'namespace OCCTBinding {']
    factories = []
    for row in selected:
        native, kind = row['type'], row['kind']
        tool = native + 'ScopedPersistence'
        args = ('const TCollection_ExtendedString& copyright' if row['copyright'] else
                'const opencascade::handle<Message_Messenger>& messenger' if not row['document'] else '')
        base_args = 'copyright' if row['copyright'] else 'messenger' if not row['document'] else ''
        factory_args = args if row['document'] else args + ', bool overrideNewEmpty'
        constructor_args = base_args if row['document'] else base_args + ', overrideNewEmpty'
        namespace_storage = row['document'] and row['xml'] and row['copyright']
        lines += [f'class {tool} final : public ::{native}, public PersistenceCallbackProvider {{',
                  '  std::shared_ptr<ScopedCallbackControl> callback;']
        if not row['document']:
            lines += ['  const bool overrideNewEmpty;']
        if namespace_storage:
            lines += ['  bool writing = false;']
        initializer = '' if row['document'] else ', overrideNewEmpty(overrideNewEmpty)'
        lines += ['public:',
                  f'  {tool}({factory_args}) : ::{native}({base_args}), callback(CreateScopedCallbackControl({kind})){initializer} {{}}',
                  '  ScopedCallbackId RegistrationId() const noexcept { return callback->id; }']
        if namespace_storage:
            lines += ['  void ConfigureNamespace(const TCollection_AsciiString& prefix, const TCollection_AsciiString& uri) {',
                      '    if (writing) throw ScopedCallbackInvalidState();',
                      '    this->XmlLDrivers_DocumentStorageDriver::AddNamespace(prefix, uri);', '  }',
                      '  void Write(const opencascade::handle<CDM_Document>& document, const TCollection_ExtendedString& filename, const Message_ProgressRange& range) override {',
                      f'    PersistenceWriteScope guard(writing); this->{native}::Write(document, filename, range);', '  }',
                      '  void Write(const opencascade::handle<CDM_Document>& document, Standard_OStream& stream, const Message_ProgressRange& range) override {',
                      f'    PersistenceWriteScope guard(writing); this->{native}::Write(document, stream, range);', '  }']
        if row['document']:
            table = 'XmlMDF_ADriverTable' if row['xml'] else 'BinMDF_ADriverTable'
            field = 'xmlTable' if row['xml'] else 'binaryTable'
            lines += [f'  opencascade::handle<{table}> AttributeDrivers(const opencascade::handle<Message_Messenger>& messenger) override {{',
                      '    PersistenceArguments data; data.document = true;', f'    data.xml = {str(row["xml"]).lower()}; data.messenger = messenger;',
                      f'    data.{field}Base = [&] {{ return this->{native}::AttributeDrivers(messenger); }};',
                      '    ScopedCallbackFrame frame(callback, *this, 1); PersistenceArgumentScope arguments(*this, data); frame.Dispatch(false);',
                      '    if (!data.resultSet) throw ScopedCallbackInvalidState();', f'    return data.{field};', '  }']
        else:
            lines += ['  opencascade::handle<TDF_Attribute> NewEmpty() const override {',
                      f'    if (!overrideNewEmpty) return this->{native}::NewEmpty();',
                      f'    PersistenceArguments data; data.newEmpty = true; data.xml = {str(row["xml"]).lower()};',
                      '    data.messenger = this->MessageDriver();',
                      f'    data.newEmptyBase = [&] {{ return this->{native}::NewEmpty(); }};',
                      f'    auto& subject = const_cast<{tool}&>(*this);',
                      '    ScopedCallbackFrame frame(callback, subject, 4); PersistenceArgumentScope arguments(subject, data); frame.Dispatch(false);',
                      '    if (!data.resultSet) throw ScopedCallbackInvalidState();',
                      '    return data.newEmptyResult;', '  }']
            persistent = 'XmlObjMgt_Persistent' if row['xml'] else 'BinObjMgt_Persistent'
            read_map = 'XmlObjMgt_RRelocationTable' if row['xml'] else 'BinObjMgt_RRelocationTable'
            write_map = 'XmlObjMgt_SRelocationTable' if row['xml'] else 'PersistenceStorageMap'
            prefix = 'xml' if row['xml'] else 'binary'
            lines += [f'  void Paste(const opencascade::handle<TDF_Attribute>& source, {persistent}& target, {write_map}& table) const override {{',
                      f'    PersistenceArguments data; data.xml = {str(row["xml"]).lower()}; data.source = source; data.messenger = this->MessageDriver();',
                      f'    data.{prefix}Target = &target; data.{prefix}WriteMap = &table;',
                      f'    data.storageBase = [&](const opencascade::handle<TDF_Attribute>& value) {{ this->{native}::Paste(value, target, table); }};',
                      f'    auto& subject = const_cast<{tool}&>(*this);',
                      '    ScopedCallbackFrame frame(callback, subject, 2); PersistenceArgumentScope arguments(subject, data); frame.Dispatch(false);', '  }',
                      f'  bool Paste(const {persistent}& source, const opencascade::handle<TDF_Attribute>& target, {read_map}& table) const override {{',
                      f'    PersistenceArguments data; data.xml = {str(row["xml"]).lower()}; data.retrieval = true; data.target = target; data.messenger = this->MessageDriver();',
                      f'    data.{prefix}Source = &source; data.{prefix}ReadMap = &table;',
                      f'    data.retrievalBase = [&] {{ return this->{native}::Paste(source, target, table); }};',
                      f'    auto& subject = const_cast<{tool}&>(*this);',
                      '    ScopedCallbackFrame frame(callback, subject, 3); PersistenceArgumentScope arguments(subject, data); frame.Dispatch(true);',
                      '    if (!data.resultSet) throw ScopedCallbackInvalidState();', '    return data.result;', '  }']
        lines.append('};')
        handle = f'opencascade::handle<{native}>'
        factories += [f'  static {handle} Create{native}({factory_args}) {{ return {handle}(new {tool}({constructor_args})); }}',
                      f'  static ScopedCallbackId Id{native}(const {handle}& tool) {{ auto* value = dynamic_cast<{tool}*>(tool.get()); if (!value) throw ScopedCallbackInvalidState(); return value->RegistrationId(); }}']
        if namespace_storage:
            factories += [f'  static void AddNamespace(const {handle}& tool, const TCollection_AsciiString& prefix, const TCollection_AsciiString& uri) {{',
                          f'    auto* value = dynamic_cast<{tool}*>(tool.get()); if (!value) throw ScopedCallbackInvalidState();',
                          '    value->ConfigureNamespace(prefix, uri);', '  }']
    if owner == 'OCAF':
        factories += ['  static PersistenceCallbackState State(ScopedCallbackId id, ScopedCallbackId context, unsigned int kind) { RequireScopedCallbackState(id, context, kind); return PersistenceCallbackState(id, context, kind); }']
    lines += [f'class {owner}PersistenceFactory {{ public:', *factories, '};', '}']
    return '\n'.join(lines) + '\n'


def interface(drivers, owner):
    factory = owner + 'PersistenceFactory'
    lines = [f'%{{ #include "OCCT{owner}PersistenceCallbacks.hxx" %}}',
             f'%typemap(csclassmodifiers) OCCTBinding::{factory} "internal static class";',
             *[f'%typemap({kind}) OCCTBinding::{factory} "";' for kind in ('csbody','csinterfaces','csdispose','csdisposing')]]
    if owner == 'OCAF':
        for name, methods in [('PersistenceXmlNode', XML_METHODS), ('PersistenceCallbackState', STATE_METHODS)]:
            lines += [f'%feature("valuewrapper") OCCTBinding::{name};', lifetime_features('OCCTBinding::' + name, name),
                      f'namespace OCCTBinding {{ class {name} {{ public:', f'  ~{name}();',
                      *[f'  {result} {method}({parameters}) const;' for result,method,parameters in methods], '}; }']
    lines += [f'namespace OCCTBinding {{ class {factory} {{ public:']
    for row in drivers:
        if row['owner'] != owner:
            continue
        native = row['type']
        args = ('const TCollection_ExtendedString& copyright' if row['copyright'] else
                'const opencascade::handle<Message_Messenger>& messenger' if not row['document'] else '')
        handle = f'opencascade::handle<{native}>'
        if not row['document']:
            args += ', bool overrideNewEmpty'
        lines += [f'  static {handle} Create{native}({args});', f'  static unsigned long long Id{native}(const {handle}& tool);']
        if row['document'] and row['xml'] and row['copyright']:
            lines += [f'  static void AddNamespace(const {handle}& tool, const TCollection_AsciiString& prefix, const TCollection_AsciiString& uri);']
    if owner == 'OCAF':
        lines += ['  static PersistenceCallbackState State(unsigned long long id, unsigned long long context, unsigned int kind);']
    return lines + ['}; }']


def managed_source(drivers, owner, namespace):
    name = 'PersistenceCallbacks' if owner == 'OCAF' else 'XdePersistenceCallbacks'
    factory = owner + 'PersistenceFactory'
    lines = ['using System;', f'namespace {namespace};', f'public static class {name} {{']
    for row in drivers:
        if row['owner'] != owner:
            continue
        native = row['type']
        args = ('TCollection_ExtendedString copyright, ' if row['copyright'] else
                'Handle_Message_Messenger messenger, ' if not row['document'] else '')
        native_args = 'copyright' if row['copyright'] else 'messenger' if not row['document'] else ''
        callback_args = 'Action<PersistenceCallbackState> callback'
        if not row['document']:
            lines += [f'  public static ScopedCallbackRegistration<Handle_{native}> Create{native}({args}{callback_args})',
                      f'    => Create{native}({native_args}, callback, false);']
            callback_args += ', bool overrideNewEmpty'
            native_args += ', overrideNewEmpty'
        lines += [f'  public static ScopedCallbackRegistration<Handle_{native}> Create{native}({args}{callback_args}) {{',
                  '    if (callback is null) throw new ArgumentNullException(nameof(callback)); ScopedCallbackScope.ValidateSynchronous(callback);',
                  f'    var tool = {factory}.Create{native}({native_args});', '    try {',
                  f'      return new ScopedCallbackRegistration<Handle_{native}>(tool, {factory}.Id{native}(tool), {row["kind"]},',
                  '        () => tool.Share(), (registration, context, retrieval) => {',
                  f'          var state = OCAFPersistenceFactory.State(registration, context, {row["kind"]});',
                  '          try { callback(state); } catch { try { state.Dispose(); } catch { } throw; }',
                  '          state.Dispose();', '        });', '    } catch { tool.Dispose(); throw; }', '  }']
        if row['document'] and row['xml'] and row['copyright']:
            lines += [f'  public static void AddNamespace(Handle_{native} tool, TCollection_AsciiString prefix, TCollection_AsciiString uri)',
                      f'    => {factory}.AddNamespace(tool, prefix, uri);']
    return '\n'.join([*lines, '}']) + '\n'


def prepare(output, contracts, namespace):
    if not contracts:
        return {'native_headers': [], 'managed_sources': []}
    result = {'native_headers': [], 'managed_sources': []}
    for owner in ('OCAF','XDE'):
        header = output / 'native-includes' / ('OCCT' + owner + 'PersistenceCallbacks.hxx')
        header.parent.mkdir(parents=True,exist_ok=True)
        header.write_text(native_source(contracts,owner),encoding='utf-8')
        result['native_headers'].append(dict(filename=header.name,path=str(header),sha256=sha256(header)))
        managed = output / 'managed-support' / owner / 'PersistenceCallbacks.Managed.cs'
        managed.parent.mkdir(parents=True,exist_ok=True)
        managed.write_text(managed_source(contracts,owner,namespace),encoding='utf-8')
        result['managed_sources'].append(dict(module=owner,filename=managed.name,path=str(managed),sha256=sha256(managed)))
    return result

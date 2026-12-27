"""Automatic call-scoped borrowing of raw transient references (D179). Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.call_borrowed_transients import native_argument
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.policy import Policy


def configuration(enabled=True):
    return {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"},
            "auto_call_borrowed_transients": enabled}


def transient(name, bases=('Standard_Transient',), fields=()):
    return Record(name, name, name + '.hxx', 'Geometry', bases=list(bases), transient=True,
                  storage_fields=list(fields), storage_bases=list(bases), storage_complete=True)


def value(name, fields=(), complete=True):
    return Record(name, name, name + '.hxx', 'Geometry', storage_fields=list(fields), storage_complete=complete,
                  default_constructible=True)


def world(*extra):
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation',
                  transient=True, storage_complete=True)
    curve = transient('Adaptor3d_Curve')
    return [root, curve, *extra]


def method(owner, name, parameters, static=False, kind='CXXMethodDecl', result='double'):
    text = ', '.join(p.type for p in parameters)
    return Method(name, kind, '' if kind == 'CXXConstructorDecl' else result, parameters,
                  f'{owner}::{name}({text})', static=static, native_symbol='?' + name)


class AutoBorrowedTransients(unittest.TestCase):
    def test_static_call_maps_const_reference_to_pinned_handle(self):
        owner = value('Measure', [Field('myValue', 'double')])
        call = method('Measure', 'Length', [Parameter('theC', 'const Adaptor3d_Curve &')], static=True)
        owner.methods = [call]
        policy = Policy(configuration(), world(owner), [])
        binding = policy.method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('const opencascade::handle<Adaptor3d_Curve> &', binding.parameters[0].type)
        contract = binding.call_borrowed_transients
        self.assertEqual('auto_call_scoped_no_raw_storage_in_writable_objects', contract['lifetime'])
        self.assertEqual('static_cast<const Adaptor3d_Curve&>(*OCCT_callBorrowed_0)', native_argument(contract['parameters'][0]))

    def test_mutable_reference_keeps_its_constness(self):
        owner = value('Editor', [Field('myCount', 'int')])
        call = method('Editor', 'Touch', [Parameter('theC', 'Adaptor3d_Curve &')], result='void')
        owner.methods = [call]
        binding = Policy(configuration(), world(owner), []).method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('static_cast<Adaptor3d_Curve&>(*OCCT_callBorrowed_0)',
                         native_argument(binding.call_borrowed_transients['parameters'][0]))

    def test_receiver_with_raw_storage_stays_pending(self):
        for field in ('const Adaptor3d_Curve *', 'void *', 'Standard_Address', 'Unknown *', 'Adaptor3d_Curve &'):
            owner = value('Extrema', [Field('myC', field)])
            call = method('Extrema', 'Extrema', [Parameter('theC', 'const Adaptor3d_Curve &')], kind='CXXConstructorDecl')
            owner.methods = [call]
            binding = Policy(configuration(), world(owner), []).method(owner, call)
            self.assertIn('retained by raw pointer/reference storage of Extrema', binding.reason, field)
            self.assertIsNone(binding.call_borrowed_transients)

    def test_handle_scalar_pointer_and_nested_clean_storage_are_admitted(self):
        inner = value('Inner', [Field('myPoints', 'double *'), Field('myCurve', 'opencascade::handle<Adaptor3d_Curve>')])
        owner = value('Holder', [Field('myInner', 'Inner'), Field('myItems', 'NCollection_Sequence<int>'),
                                 Field('myName', 'TCollection_AsciiString')])
        call = method('Holder', 'Holder', [Parameter('theC', 'const Adaptor3d_Curve &')], kind='CXXConstructorDecl')
        owner.methods = [call]
        binding = Policy(configuration(), world(inner, owner), []).method(owner, call)
        self.assertIsNone(binding.reason)

    def test_nested_value_with_raw_storage_or_incomplete_storage_blocks(self):
        inner = value('Inner', [Field('myC', 'const Adaptor3d_Curve *')])
        for fields, records in (([Field('myInner', 'Inner')], [inner]),
                                ([Field('mySeq', 'NCollection_Sequence<const Adaptor3d_Curve *>')], []),
                                ([], [])):
            owner = value('Holder', fields, complete=bool(fields))
            call = method('Holder', 'Run', [Parameter('theC', 'const Adaptor3d_Curve &')], result='void')
            owner.methods = [call]
            binding = Policy(configuration(), world(*records, owner), []).method(owner, call)
            self.assertIn('retained by raw', binding.reason)

    def test_raw_storage_of_a_transient_base_is_part_of_the_receiver(self):
        base = transient('Owner', fields=[Field('mySource', 'const Adaptor3d_Curve *', canonical_type='const Adaptor3d_Curve *')])
        derived = transient('MeshOwner', bases=('Owner',))
        holder = value('Holder', [Field('myOwner', 'Owner', canonical_type='Owner')])
        call = method('MeshOwner', 'Set', [Parameter('theC', 'const Adaptor3d_Curve &')], result='void')
        derived.methods = [call]
        # Asking about a class that contains one must not memoize an answer about it as a receiver.
        probe = method('Holder', 'Use', [Parameter('theC', 'const Adaptor3d_Curve &')], result='void')
        holder.methods = [probe]
        policy = Policy(configuration(), world(base, derived, holder), [])
        policy.method(holder, probe)
        self.assertIn('raw pointer/reference storage of MeshOwner', policy.method(derived, call).reason)

    def test_container_storage_is_judged_by_its_arguments(self):
        vector = Record('Vec3', 'Vec3', 'Vec3.hxx', 'Foundation', template=True)
        pair = value('Pair', [Field('myFirst', 'int')])
        for spelling, held in (('NCollection_DataMap<int, opencascade::handle<Adaptor3d_Curve>>', False),
                               ('NCollection_Array1<Vec3<double>>', False), ('NCollection_List<Pair, KeyHasher>', False),
                               ('BVH_Tree<double, 3>', False), ('std::mutex', False), ('std::atomic<Pair *>', False),
                               ('NCollection_Sequence<void *>', True), ('NCollection_List<const Adaptor3d_Curve *>', True),
                               ('NCollection_Array1<NCollection_List<Adaptor3d_Curve *>>', True), ('std::any', True)):
            owner = value('Keeper', [Field('myItems', spelling, canonical_type=spelling)])
            call = method('Keeper', 'Set', [Parameter('theC', 'const Adaptor3d_Curve &')], result='void')
            owner.methods = [call]
            binding = Policy(configuration(), world(owner, vector, pair), []).method(owner, call)
            self.assertEqual(held, binding.reason is not None, spelling)

    def test_only_a_pointer_of_a_related_type_can_hold_the_argument(self):
        surface = transient('Adaptor3d_Surface')
        node = value('LabelNode', [Field('myCount', 'int')])
        for pointee, held in (('Adaptor3d_Surface', False), ('LabelNode', False), ('Adaptor3d_Curve', True),
                              ('Standard_Transient', True), ('void', True), ('Unknown', True)):
            owner = value('Keeper', [Field('myPointer', pointee + ' *', canonical_type=pointee + ' *')])
            call = method('Keeper', 'Set', [Parameter('theC', 'const Adaptor3d_Curve &')], result='void')
            owner.methods = [call]
            binding = Policy(configuration(), world(owner, surface, node), []).method(owner, call)
            self.assertEqual(held, binding.reason is not None, pointee)

    def test_mutable_reference_argument_is_a_writable_object(self):
        sink = value('Sink', [Field('myC', 'Standard_Address')])
        call = method('Tool', 'Put', [Parameter('theC', 'const Adaptor3d_Curve &'), Parameter('theSink', 'Sink &')],
                      static=True, result='void')
        owner = value('Tool', [], complete=True)
        owner.methods = [call]
        binding = Policy(configuration(), world(sink, owner), []).method(owner, call)
        self.assertIn('storage of Sink', binding.reason)
        const_sink = method('Tool', 'Peek', [Parameter('theC', 'const Adaptor3d_Curve &'), Parameter('theSink', 'const Sink &')],
                            static=True, result='void')
        self.assertIsNone(Policy(configuration(), world(sink, owner), []).method(owner, const_sink).reason)

    def test_defaults_pointers_and_disabled_flag_keep_the_original_reason(self):
        owner = value('Measure', [Field('myValue', 'double')])
        defaulted = method('Measure', 'Length', [Parameter('theC', 'const Adaptor3d_Curve &', 'Default()')], static=True)
        owner.methods = [defaulted]
        self.assertIn('raw Standard_Transient object', Policy(configuration(), world(owner), []).method(owner, defaulted).reason)
        plain = method('Measure', 'Length', [Parameter('theC', 'const Adaptor3d_Curve &')], static=True)
        self.assertIn('raw Standard_Transient object', Policy(configuration(False), world(owner), []).method(owner, plain).reason)


class AutoTransientReferenceReturns(unittest.TestCase):
    def test_reference_return_from_handle_storage_becomes_shared_handle(self):
        from occtwrap.auto_borrowed_transients import return_statement
        owner = value('Holder', [Field('myCurve', 'opencascade::handle<Adaptor3d_Curve>')])
        call = Method('Curve', 'CXXMethodDecl', 'const Adaptor3d_Curve &', [], 'Holder::Curve()', const=True, native_symbol='?Curve')
        owner.methods = [call]
        binding = Policy(configuration(), world(owner), []).method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('opencascade::handle<Adaptor3d_Curve>', binding.result)
        self.assertEqual('return OCCTBinding::HandleOfMember<Adaptor3d_Curve>(const_cast<Adaptor3d_Curve*>(&($self->Curve())));',
                         return_statement(binding.transient_reference_return, '$self->Curve()'))

    def test_embedded_raw_static_and_disabled_returns_stay_pending(self):
        embedded = value('Wrapper', [Field('myCurve', 'Adaptor3d_Curve')])
        call = Method('Curve', 'CXXMethodDecl', 'const Adaptor3d_Curve &', [], 'Wrapper::Curve()', native_symbol='?C')
        embedded.methods = [call]
        self.assertIn('by-value transient member of Wrapper', Policy(configuration(), world(embedded), []).method(embedded, call).reason)
        holder = value('Holder', [Field('myCurve', 'opencascade::handle<Adaptor3d_Curve>')])
        static = Method('Shared', 'CXXMethodDecl', 'Adaptor3d_Curve &', [], 'Holder::Shared()', static=True, native_symbol='?S')
        holder.methods = [static]
        self.assertIn('static or global storage', Policy(configuration(), world(holder), []).method(holder, static).reason)
        plain = Method('Curve', 'CXXMethodDecl', 'const Adaptor3d_Curve &', [], 'Holder::Curve()', native_symbol='?C')
        self.assertIn('raw Standard_Transient object', Policy(configuration(False), world(holder), []).method(holder, plain).reason)


    def test_pointer_result_from_raw_storage_becomes_nullable_shared_handle(self):
        from occtwrap.auto_borrowed_transients import return_statement
        owner = value('Child', [Field('myParent', 'Adaptor3d_Curve *')])
        call = Method('Parent', 'CXXMethodDecl', 'Adaptor3d_Curve *', [], 'Child::Parent()', const=True, native_symbol='?P')
        owner.methods = [call]
        binding = Policy(configuration(), world(owner), []).method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('return OCCTBinding::HandleOfMember<Adaptor3d_Curve>(($self->Parent()));',
                         return_statement(binding.transient_reference_return, '$self->Parent()'))
        value_pointer = Method('Raw', 'CXXMethodDecl', 'double *', [], 'Child::Raw()', native_symbol='?R')
        self.assertEqual('raw pointer is not approved', Policy(configuration(), world(owner), []).method(owner, value_pointer).reason)


def pointer_config():
    return {**configuration(), 'auto_value_pointer_parameters': True, 'auto_cstring_return_snapshots': True}


class AutoValuePointersAndCStrings(unittest.TestCase):
    def weights(self):
        return value('Weights', [Field('myData', 'double *'), Field('mySize', 'int')])

    def test_nullable_const_value_pointer_is_admitted_for_a_clean_static_call(self):
        owner = value('Spline', [])
        call = method('Spline', 'Eval', [Parameter('theU', 'double'), Parameter('theWeights', 'const Weights *')], static=True)
        owner.methods = [call]
        binding = Policy(pointer_config(), world(self.weights(), owner), []).method(owner, call)
        self.assertIsNone(binding.reason)

    def test_count_argument_or_object_pointer_storage_keeps_pending(self):
        owner = value('Spline', [])
        counted = method('Spline', 'Eval', [Parameter('thePoles', 'const Weights *'), Parameter('theNbPoles', 'int')], static=True)
        self.assertIn('raw pointer is not approved', Policy(pointer_config(), world(self.weights(), owner), []).method(owner, counted).reason)
        keeper = value('Keeper', [Field('myWeights', 'const Weights *')])
        stored = method('Keeper', 'Keeper', [Parameter('theWeights', 'const Weights *')], kind='CXXConstructorDecl')
        keeper.methods = [stored]
        reason = Policy(pointer_config(), world(self.weights(), keeper), []).method(keeper, stored).reason
        self.assertIn('object pointer storage of Keeper', reason)

    def test_scalar_void_and_transient_pointers_are_not_value_pointers(self):
        owner = value('Spline', [])
        for spelling in ('const double *', 'void *', 'const Adaptor3d_Curve *'):
            call = method('Spline', 'Eval', [Parameter('theValue', spelling)], static=True)
            reason = Policy(pointer_config(), world(owner), []).method(owner, call).reason
            self.assertIsNotNone(reason, spelling)

    def test_const_cstring_result_is_snapshotted_but_mutable_char_pointer_is_not(self):
        owner = value('Named', [])
        name = Method('Name', 'CXXMethodDecl', 'const char *', [], 'Named::Name()', const=True, native_symbol='?Name')
        raw = Method('Buffer', 'CXXMethodDecl', 'char *', [], 'Named::Buffer()', native_symbol='?Buffer')
        owner.methods = [name, raw]
        policy = Policy(pointer_config(), world(owner), [])
        binding = policy.method(owner, name)
        self.assertIsNone(binding.reason)
        self.assertEqual('OCCTBinding::NullableUtf8', binding.result)
        self.assertEqual('auto_const_cstring_return_snapshot_D179', binding.owned_cstring['policy'])
        self.assertIsNotNone(policy.method(owner, raw).reason)


def stream_config():
    return {**configuration(), 'auto_stream_arguments': True, 'native_memory_streams': True}


class AutoStreams(unittest.TestCase):
    def test_input_stream_and_returned_alias_map_to_memory_stream(self):
        owner = value('Reader', [Field('myCount', 'int')])
        read = Method('Read', 'CXXMethodDecl', 'bool', [Parameter('theStream', 'std::istream &')], 'Reader::Read(std::istream &)', native_symbol='?Read')
        write = Method('Write', 'CXXMethodDecl', 'std::ostream &', [Parameter('theStream', 'std::ostream &'), Parameter('theLevel', 'int')],
                       'Reader::Write(std::ostream &,int)', native_symbol='?Write')
        owner.methods = [read, write]
        policy = Policy(stream_config(), world(owner), [])
        binding = policy.method(owner, read)
        self.assertIsNone(binding.reason)
        self.assertEqual('const OCCTBinding::NativeMemoryStream &', binding.parameters[0].type)
        self.assertEqual([{'index': 0, 'direction': 'input'}], binding.stream_arguments['parameters'])
        returned = policy.method(owner, write)
        self.assertIsNone(returned.reason)
        self.assertEqual('OCCTBinding::NativeMemoryStream', returned.result)
        self.assertEqual([0], returned.stream_arguments['return_alias_parameters'])

    def test_void_single_output_keeps_text_capture_and_raw_storage_blocks(self):
        owner = value('Dumper', [Field('myCount', 'int')])
        dump = Method('Dump', 'CXXMethodDecl', 'void', [Parameter('theStream', 'std::ostream &')], 'Dumper::Dump(std::ostream &)', native_symbol='?Dump')
        owner.methods = [dump]
        binding = Policy(stream_config(), world(owner), []).method(owner, dump)
        self.assertTrue(binding.stream_capture)
        self.assertIsNone(binding.stream_arguments)
        keeper = value('Keeper', [Field('myStream', 'std::ostream *')])
        attach = Method('Attach', 'CXXMethodDecl', 'bool', [Parameter('theStream', 'std::ostream &')], 'Keeper::Attach(std::ostream &)', native_symbol='?Attach')
        keeper.methods = [attach]
        reason = Policy(stream_config(), world(keeper), []).method(keeper, attach).reason
        self.assertIn('retained-stream protocol', reason)


class AutoUtf16Strings(unittest.TestCase):
    def config(self):
        return {**configuration(), 'auto_utf16_strings': True}

    def test_utf16_argument_and_result_map_to_utf8_strings(self):
        owner = value('Text', [Field('myLength', 'int')])
        setter = Method('Assign', 'CXXMethodDecl', 'void', [Parameter('theText', 'const char16_t *const')],
                        'Text::Assign(const char16_t *const)', native_symbol='?Assign')
        getter = Method('Value', 'CXXMethodDecl', 'const char16_t *', [], 'Text::Value()', const=True, native_symbol='?Value')
        owner.methods = [setter, getter]
        policy = Policy(self.config(), world(owner), [])
        binding = policy.method(owner, setter)
        self.assertIsNone(binding.reason)
        self.assertEqual('const std::string &', binding.parameters[0].type)
        self.assertEqual([0], binding.utf16_arguments)
        result = policy.method(owner, getter)
        self.assertIsNone(result.reason)
        self.assertTrue(result.utf16_return)
        self.assertEqual('OCCTBinding::NullableUtf8', result.result)

    def test_retaining_counted_defaulted_and_constructor_forms_stay_pending(self):
        keeper = value('Keeper', [Field('myText', 'const char16_t *')])
        keep = Method('Keep', 'CXXMethodDecl', 'void', [Parameter('theText', 'const char16_t *')], 'Keeper::Keep(const char16_t *)', native_symbol='?K')
        keeper.methods = [keep]
        self.assertIn('retained-string protocol', Policy(self.config(), world(keeper), []).method(keeper, keep).reason)
        owner = value('Text', [])
        counted = Method('Set', 'CXXMethodDecl', 'void', [Parameter('theText', 'const char16_t *'), Parameter('theLength', 'int')],
                         'Text::Set(const char16_t *,int)', native_symbol='?S')
        ctor = Method('Text', 'CXXConstructorDecl', '', [Parameter('theText', 'const char16_t *')], 'Text::Text(const char16_t *)', native_symbol='?T')
        owner.methods = [counted, ctor]
        policy = Policy(self.config(), world(owner), [])
        self.assertIsNotNone(policy.method(owner, counted).reason)
        self.assertIsNotNone(policy.method(owner, ctor).reason)


class AutoRvalueCopies(unittest.TestCase):
    def test_rvalue_reference_receives_a_temporary_copy(self):
        owner = value('Store', [])
        item = value('Item', [Field('myValue', 'double')])
        call = Method('Put', 'CXXMethodDecl', 'void', [Parameter('theItem', 'Item &&')], 'Store::Put(Item &&)', native_symbol='?Put')
        owner.methods = [call]
        binding = Policy({**configuration(), 'auto_rvalue_copies': True}, world(item, owner), []).method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('const Item &', binding.parameters[0].type)
        self.assertEqual({0: 'Item'}, binding.rvalue_copies)
        disabled = Policy(configuration(), world(item, owner), []).method(owner, call)
        self.assertIn('rvalue reference', disabled.reason)


class D179Accounting(unittest.TestCase):
    def test_exclusion_classes(self):
        from occtwrap.surface import exclusion_class
        self.assertEqual('cpp_noncallable', exclusion_class([{'reason': 'deleted method; not callable in C++'},
                                                             {'reason': 'abstract type has no direct constructor'}]))
        self.assertEqual('template_pattern', exclusion_class([{'reason': 'owning type excluded: unapproved class template'}]))
        self.assertEqual('pending', exclusion_class([{'reason': 'deleted method; not callable in C++'},
                                                     {'reason': 'raw pointer is not approved'}]))
        self.assertEqual('pending', exclusion_class([]))

    def test_deleted_and_function_template_reasons_are_distinct(self):
        owner = value('Thing', [])
        deleted = Method('Copy', 'CXXMethodDecl', 'void', [], 'Thing::Copy()', deleted=True, native_symbol='?D')
        template = Method('Get', 'CXXMethodDecl', 'void', [], 'Thing::Get()', template=True, native_symbol='?G')
        owner.methods = [deleted, template]
        policy = Policy(configuration(), world(owner), [])
        self.assertEqual('deleted method; not callable in C++', policy.method(owner, deleted).reason)
        self.assertEqual('unapproved function template', policy.method(owner, template).reason)


class AutoIteratorsAndNestedHandles(unittest.TestCase):
    def test_pointer_free_iterator_is_a_value_but_container_cursor_is_not(self):
        free = value('Seq_Iterator', [Field('myIndex', 'int'), Field('myItem', 'opencascade::handle<Adaptor3d_Curve>')])
        cursor = value('List_Iterator', [Field('myCurrent', 'Node *')])
        config = {**configuration(), 'auto_pointer_free_iterators': True}
        policy = Policy(config, world(free, cursor), [])
        self.assertNotIn('Seq_Iterator', policy.excluded_types)
        self.assertIn('retained-owner', policy.excluded_types['List_Iterator'])
        self.assertIn('retained-owner', Policy(configuration(), world(free), []).excluded_types['Seq_Iterator'])


class AutoBorrowedViews(unittest.TestCase):
    def setup(self):
        container = value('Seq', [Field('myCount', 'int')])
        cursor = value('Seq_Iterator', [Field('myNode', 'Node *')])
        make = Method('Seq_Iterator', 'CXXConstructorDecl', '', [Parameter('theSeq', 'const Seq &')],
                      'Seq_Iterator::Seq_Iterator(const Seq &)', native_symbol='?I')
        empty = Method('Seq_Iterator', 'CXXConstructorDecl', '', [], 'Seq_Iterator::Seq_Iterator()', native_symbol='?E')
        cursor.methods = [make, empty]
        begin = Method('Begin', 'CXXMethodDecl', 'Seq_Iterator', [], 'Seq::Begin()', const=True, native_symbol='?B')
        static = Method('Make', 'CXXMethodDecl', 'Seq_Iterator', [], 'Seq::Make()', static=True, native_symbol='?M')
        container.methods = [begin, static]
        config = {**configuration(), 'auto_borrowed_views': True}
        return Policy(config, world(container, cursor), []), container, cursor, make, empty, begin, static

    def test_cursor_type_becomes_a_borrowed_view(self):
        policy, container, cursor, make, empty, begin, static = self.setup()
        self.assertIn('Seq_Iterator', policy.borrowing_types)
        self.assertNotIn('Seq_Iterator', policy.excluded_types)
        self.assertEqual(['theSeq'], policy.method(cursor, make).borrowed_factory)
        self.assertIsNone(policy.method(cursor, empty).borrowed_factory)
        self.assertTrue(policy.method(container, begin).borrowed_result)
        self.assertIn('no proxy to register it with', policy.method(container, static).reason)

    def test_disabled_flag_keeps_the_retained_owner_exclusion(self):
        container = value('Seq', [])
        cursor = value('Seq_Iterator', [Field('myNode', 'Node *')])
        self.assertIn('retained-owner', Policy(configuration(), world(container, cursor), []).excluded_types['Seq_Iterator'])


    def test_borrowed_view_still_needs_a_linkable_destructor(self):
        scope = value('Cache_TempScope', [Field('myCache', 'Cache *', canonical_type='Cache *')])
        scope.nested, scope.nested_public, scope.traits_measured = True, True, True
        scope.methods = [Method('~Cache_TempScope', 'CXXDestructorDecl', '', [], 'Cache_TempScope::~Cache_TempScope()',
                                linkage='missing_native_definition')]
        policy = Policy({**configuration(), 'auto_borrowed_views': True}, world(scope), [])
        self.assertNotIn('Cache_TempScope', policy.borrowing_types)
        self.assertIn('destructor has no visible definition', policy.excluded_types['Cache_TempScope'])


    def test_nested_view_of_an_unexported_class_stays_excluded(self):
        parser = value('Parser', [Field('myState', 'int')])
        parser.methods = [Method('Parse', 'CXXMethodDecl', 'int', [], 'Parser::Parse()', linkage='missing_native_definition')]
        context = Record('context', 'Parser::context', 'Parser.hxx', 'Geometry', storage_complete=True,
                         storage_fields=[Field('myParser', 'const Parser &', canonical_type='const Parser &')],
                         nested=True, nested_public=True, traits_measured=True)
        policy = Policy({**configuration(), 'auto_borrowed_views': True}, world(parser, context), [])
        self.assertNotIn('Parser::context', policy.borrowing_types)
        self.assertIn('no installed native export', policy.excluded_types['Parser::context'])

    def test_member_template_instance_of_an_unexported_class_is_excluded(self):
        def instance(linkage):
            row = value('Parser::symbol<Parser::kind>', [Field('value', 'int')])
            row.name, row.concrete_template = 'symbol', {'template': 'Parser::symbol'}
            row.methods = [Method('move', 'CXXMethodDecl', 'void', [], 'Parser::symbol<Parser::kind>::move()', linkage=linkage)]
            return row

        def outer(linkage):
            row = value('Parser', [Field('myState', 'int')])
            row.methods = [Method('Parse', 'CXXMethodDecl', 'int', [], 'Parser::Parse()', linkage='missing_native_definition'),
                           Method('Other', 'CXXMethodDecl', 'int', [], 'Parser::Other()', linkage=linkage)]
            return row

        name = 'Parser::symbol<Parser::kind>'
        for own, other, excluded in (('missing_native_definition', 'visible_definition', True),
                                     ('visible_definition', 'visible_definition', False),
                                     ('missing_native_definition', 'installed_native_export', False)):
            policy = Policy(configuration(), world(outer(other), instance(own)), [])
            self.assertEqual(excluded, 'no installed native export' in policy.excluded_types.get(name, ''), (own, other))


class AutoStringViews(unittest.TestCase):
    def test_string_view_argument_and_result(self):
        owner = value('Named', [Field('myCount', 'int')])
        find = Method('Find', 'CXXMethodDecl', 'int', [Parameter('theName', 'std::string_view')], 'Named::Find(std::string_view)', native_symbol='?F')
        name = Method('Name', 'CXXMethodDecl', 'std::string_view', [], 'Named::Name()', const=True, native_symbol='?N')
        owner.methods = [find, name]
        policy = Policy({**configuration(), 'auto_string_views': True}, world(owner), [])
        binding = policy.method(owner, find)
        self.assertIsNone(binding.reason)
        self.assertEqual('const std::string &', binding.parameters[0].type)
        result = policy.method(owner, name)
        self.assertIsNone(result.reason)
        self.assertEqual('std::string', result.result)
        self.assertTrue(result.string_view_return)

    def test_view_storage_blocks_arguments_and_function_templates_are_patterns(self):
        from occtwrap.surface import exclusion_class
        keeper = value('Keeper', [Field('myName', 'std::string_view')])
        keep = Method('Keep', 'CXXMethodDecl', 'void', [Parameter('theName', 'std::string_view')], 'Keeper::Keep(std::string_view)', native_symbol='?K')
        keeper.methods = [keep]
        reason = Policy({**configuration(), 'auto_string_views': True}, world(keeper), []).method(keeper, keep).reason
        self.assertIn('retained-string protocol', reason)
        self.assertEqual('template_pattern', exclusion_class([{'reason': 'unapproved function template'}]))


class AutoContainerBases(unittest.TestCase):
    def test_value_class_with_an_approved_container_base_is_admitted_after_discovery(self):
        table = value('RelocTable', [])
        table.bases = ['NCollection_IndexedMap<int>']
        holder = transient('Holder', bases=('Standard_Transient', 'NCollection_IndexedMap<int>'))
        policy = Policy(configuration(), world(table, holder), [])
        self.assertIn('base type is absent', policy.excluded_types['RelocTable'])
        policy.container = lambda spelling: object() if spelling == 'NCollection_IndexedMap<int>' else None
        self.assertEqual(['RelocTable'], policy.admit_container_bases())
        self.assertNotIn('RelocTable', policy.excluded_types)
        self.assertIn('Holder', policy.excluded_types)


class AutoPinnedMembers(unittest.TestCase):
    def bind(self, fields, *others):
        owner = value('Explorer', fields)
        call = Method('Curve', 'CXXMethodDecl', 'const Adaptor3d_Curve &', [Parameter('theIndex', 'int')], 'Explorer::Curve(int)', const=True, native_symbol='?C')
        owner.methods = [call]
        return Policy({**configuration(), 'auto_pinned_member_returns': True}, world(owner, *others), []).method(owner, call)

    def test_member_of_a_container_element_is_pinned(self):
        # D189: Geom2dHatch_Hatcher keeps its elements, each with a curve by value, in an NCollection_DataMap.
        element = value('Element', [Field('myCurve', 'Adaptor3d_Curve')])
        binding = self.bind([Field('myElements', 'NCollection_DataMap<int, Element>')], element)
        self.assertIsNone(binding.reason)
        self.assertTrue(binding.borrowed_result)
        self.assertTrue(binding.transient_reference_return['pinned'])
        shared = value('Shared', [Field('myCurve', 'opencascade::handle<Adaptor3d_Curve>')])
        binding = self.bind([Field('myElements', 'NCollection_DataMap<int, Shared>')], shared)
        self.assertIsNone(binding.reason)
        self.assertFalse(binding.borrowed_result)

    def test_object_that_raw_storage_can_address_is_pinned(self):
        # D189: BRepClass3d_SolidExplorer keeps the intersectors that it allocates, and deletes, as void pointers.
        binding = self.bind([Field('myIntersectors', 'NCollection_DataMap<int, void *>')])
        self.assertIsNone(binding.reason)
        self.assertTrue(binding.borrowed_result)
        self.assertTrue(binding.transient_reference_return['pinned'])

    def test_embedded_member_return_is_pinned_and_registered(self):
        from occtwrap.auto_borrowed_transients import return_statement
        owner = transient('Wrapper', fields=[Field('myCurve', 'Adaptor3d_Curve')])
        call = Method('Curve', 'CXXMethodDecl', 'const Adaptor3d_Curve &', [], 'Wrapper::Curve()', const=True, native_symbol='?C')
        owner.methods = [call]
        binding = Policy({**configuration(), 'auto_pinned_member_returns': True}, world(owner), []).method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertTrue(binding.borrowed_result)
        self.assertTrue(binding.transient_reference_return['pinned'])
        statement = return_statement(binding.transient_reference_return, '$self->Curve()')
        self.assertIn('OCCTBinding::HandleOfMember<Adaptor3d_Curve>', statement)  # It adds the reference (RawPointers.i).
        other = transient('Other_Curve', bases=('Standard_Transient',))
        holder = transient('Holder2', fields=[Field('myCurve', 'Adaptor3d_Curve'), Field('myOther', 'opencascade::handle<Other_Curve>')])
        unrelated = Method('Other', 'CXXMethodDecl', 'const Other_Curve &', [], 'Holder2::Other()', const=True, native_symbol='?O')
        holder.methods = [unrelated]
        plain = Policy({**configuration(), 'auto_pinned_member_returns': True}, world(other, holder), []).method(holder, unrelated)
        self.assertIsNone(plain.reason)
        self.assertFalse(plain.borrowed_result)
        self.assertNotIn('pinned', plain.transient_reference_return)
        static = Method('Shared', 'CXXMethodDecl', 'Adaptor3d_Curve &', [], 'Wrapper::Shared()', static=True, native_symbol='?S')
        reason = Policy({**configuration(), 'auto_pinned_member_returns': True}, world(owner), []).method(owner, static).reason
        self.assertIn('static or global storage', reason)


if __name__ == '__main__':
    unittest.main()

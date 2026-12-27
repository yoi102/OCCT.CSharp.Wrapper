"""Source fixtures for the automated binding rules. Execution is deferred."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.containers import discover_instances, emit_instance, key
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import Policy, bare
from occtwrap.type_names import TypeNames, normalize_index_types, assign_type_owners
from occtwrap.clang_index import result_type
from occtwrap.overloads import managed_parameter, select
from occtwrap.policy import BindingMethod


def configuration():
    return {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"},
            "retained_value_owners": {"TDF_Label": {}}}


class BindingPolicies(unittest.TestCase):
    def test_std_string_reference_results_copy_and_mutable_parameters_use_owned_buffer(self):
        policy = Policy(configuration(), [], [])
        for result in ('const std::string &', 'std::string &'):
            binding = policy.method(None, Method('Text','FunctionDecl',result,[],'Text()'))
            self.assertIsNone(binding.reason)
            self.assertTrue(binding.copy_return)
            self.assertEqual('std::string',binding.result)
        self.assertIsNone(policy.type_reason('std::string &',parameter=True))
        self.assertEqual('OCCT.Utf8String', managed_parameter('std::string &','win-x64'))
        self.assertEqual('string', managed_parameter('const std::string &','win-x64'))
        self.assertIsNotNone(policy.type_reason('std::string &&',parameter=True))

    def test_const_and_mutable_string_parameters_remain_distinct_overloads(self):
        policy = Policy(configuration(), [], [])
        bindings = [policy.method(None,Method('Text','FunctionDecl','void',[Parameter('value',spelling)],'Text('+spelling+')'))
                    for spelling in ('const std::string &','std::string &')]
        excluded=[]
        selected=select(bindings,'Foundation','Fixture','win-x64',excluded)
        self.assertEqual(2,len(selected))
        self.assertEqual([],excluded)

    def test_allocator_only_creation_does_not_remove_existing_handle_operations(self):
        allocation = Method('operator new', 'CXXMethodDecl', 'void *', [Parameter('size', 'size_t'), Parameter('allocator', 'const Allocator &')], 'Object::operator new(size_t, const Allocator &)')
        constructor = Method('Object', 'CXXConstructorDecl', '', [], 'Object::Object()')
        read = Method('Value', 'CXXMethodDecl', 'int', [], 'Object::Value()')
        record = Record('Object', 'Object', 'Object.hxx', 'Foundation', methods=[allocation, constructor, read], transient=True, default_constructible=True)
        policy = Policy(configuration(), [record], [])
        self.assertIn('allocator', policy.method(record, constructor).reason)
        self.assertIsNone(policy.method(record, read).reason)
        self.assertNotIn('Object', policy.excluded_types)

    def test_nonmethod_hiding_blocks_inherited_methods_but_public_using_reexposes_them(self):
        methods = [Method(name, 'CXXMethodDecl', 'int', [], 'Base::' + name + '()') for name in ('Hidden', 'Exposed', 'DisplayMode', 'Untouched')]
        base = Record('Base', 'Base', 'Base.hxx', 'Geometry', transient=True, methods=methods)
        derived = Record('Derived', 'Derived', 'Derived.hxx', 'Geometry', bases=['Base'],
                         hidden_names=['Hidden', 'Exposed', 'DisplayMode'], public_using=['Base::Exposed'])
        policy = Policy(configuration(), [base, derived], [])
        self.assertEqual({'Exposed', 'Untouched'}, {m.name for m in policy.visible_methods(derived)})

    def test_nested_container_names_are_bounded_stable_and_identity_specific(self):
        config = configuration()
        config["default_hash_key_types"] = ["TopoDS_Shape"]
        config["container_hashers"] = {"TopTools_ShapeMapHasher": ["TopoDS_Shape"]}
        records = [Record(name, name, name + ".hxx", "Topology")
                   for name in ("TopoDS_Shape", "TopTools_ShapeMapHasher")]
        types = ["NCollection_DataMap<TopoDS_Shape, NCollection_DataMap<TopoDS_Shape, "
                 + inner + "<TopoDS_Shape>, TopTools_ShapeMapHasher>, TopTools_ShapeMapHasher>"
                 for inner in ("NCollection_List", "NCollection_Sequence")]
        types += ["opencascade::handle<NCollection_HSequence<" + native + ">>" for native in types]
        aliases = [{"name": "Nested" + str(i), "type": native} for i, native in enumerate(types)]
        policy = Policy(config, records, [])
        first = discover_instances(policy, {"aliases": aliases})
        second = discover_instances(policy, {"aliases": list(reversed(aliases))})
        self.assertEqual({k: v.json() for k, v in first.items()}, {k: v.json() for k, v in second.items()})
        self.assertEqual(len(first), len({v.name for v in first.values()}))
        for native in types:
            instance = first[key(native)]
            self.assertEqual(key(native), instance.binding_type)
            self.assertEqual(100, len(instance.name))
            self.assertRegex(instance.name, r"_[0-9a-f]{16}$")
        self.assertEqual("NCollection_Sequence_TopoDS_Shape", first["NCollection_Sequence<TopoDS_Shape>"].name)

    def test_uninstantiable_copy_retains_reference_calls_but_not_value_marshaling(self):
        record = Record('Algorithm', 'Algorithm', 'Algorithm.hxx', 'Foundation', copyable=False)
        policy = Policy(configuration(), [record], [])
        self.assertIsNone(policy.type_reason('const Algorithm &', parameter=True))
        self.assertIsNotNone(policy.type_reason('Algorithm', parameter=True))
        copy = Method('Algorithm', 'CXXConstructorDecl', '', [Parameter('other', 'const Algorithm &')], 'Algorithm::Algorithm(const Algorithm &)')
        self.assertIn('copy constructor body', policy.method(record, copy).reason)
        plain = Method('Algorithm', 'CXXConstructorDecl', '', [], 'Algorithm::Algorithm()')
        self.assertIsNone(policy.method(record, plain).reason)

    def test_product_owner_override_moves_nested_identities_without_duplicate_types(self):
        record = Record('Style', 'Style', 'Style.hxx', 'STEP')
        index = {'records': [record.json()], 'enums': [{'name': 'Style::Mode', 'module': 'STEP'}], 'aliases': []}
        config = {'modules': [{'name': 'STEP'}, {'name': 'XDE'}, {'name': 'All', 'meta_package': True}],
                  'type_owner_overrides': {'Style': 'XDE'}}
        assign_type_owners(index, config)
        self.assertEqual(['XDE'], [r['module'] for r in index['records']])
        self.assertEqual('XDE', index['enums'][0]['module'])
        with self.assertRaisesRegex(ValueError, 'Invalid explicit type owner'):
            assign_type_owners(index, {**config, 'type_owner_overrides': {'Style': 'All'}})

    def test_const_pointer_by_value_keeps_readonly_utf8_pointee(self):
        method = Method('ReadFile', 'CXXMethodDecl', 'int', [Parameter('path', 'const char *const')], 'Reader::ReadFile(const char *const)')
        record = Record('Reader', 'Reader', 'Reader.hxx', 'STEP', methods=[method])
        index = normalize_index_types({'records': [record.json()], 'aliases': []})
        normalized = Record.from_json(index['records'][0])
        self.assertEqual('const char *', normalized.methods[0].parameters[0].type)
        self.assertIsNone(Policy(configuration(), [normalized], []).method(normalized, normalized.methods[0]).reason)
        method.parameters[0].type = 'const char *const&'
        index = normalize_index_types({'records': [record.json()], 'aliases': []})
        self.assertEqual('const char *const&', index['records'][0]['methods'][0]['parameters'][0]['type'])

    def test_dependent_template_aliases_remain_raw_until_instantiated(self):
        alias = {'name': 'Template::Vector', 'type': 'typename Parent<T>::Vector'}
        record = Record('Template', 'Template', 'Template.hxx', 'Foundation', template=True,
                        methods=[Method('Get', 'CXXMethodDecl', 'Vector', [], 'Template::Get()')])
        normalized = normalize_index_types({'records': [record.json()], 'aliases': [alias]})
        self.assertEqual(alias, normalized['aliases'][0])
        self.assertEqual('Vector', normalized['records'][0]['methods'][0]['result'])

    def test_allocator_owned_nodes_are_not_exposed_as_owning_values(self):
        node = Record("Node", "Node", "Node.hxx", "Foundation", heap_deletable=False)
        view = Record("Base", "Base", "Base.hxx", "Foundation", public_destructor=False, heap_deletable=False)
        policy = Policy(configuration(), [node, view], [])
        self.assertIn("ordinary delete", policy.excluded_types["Node"])
        self.assertIsNotNone(policy.type_reason("Node"))
        self.assertIsNone(policy.type_reason("const Base&", parameter=True))
        self.assertIsNotNone(policy.type_reason("Base"))

    def test_readonly_utf8_pointer_qualifiers_do_not_admit_pointer_outputs(self):
        policy = Policy(configuration(), [], [])
        for spelling in ("const char *", "char const*"):
            self.assertIsNone(policy.type_reason(spelling, parameter=True))
        for spelling in ("char *", "const char **", "const char *&", "const char * volatile"):
            self.assertIsNotNone(policy.type_reason(spelling, parameter=True))

    def test_nested_const_does_not_become_a_mutable_container(self):
        self.assertEqual("opencascade::handle<const Object>", bare("const opencascade::handle<const Object> &"))
        self.assertEqual("NCollection_Array1<const int>", key("const NCollection_Array1<const int> &"))
        policy = Policy(configuration(), [], [])
        policy.containers = discover_instances(policy, {"aliases": [{"name": "Immutable", "type": "NCollection_Array1<const int>"}]})
        self.assertEqual({}, policy.containers)

    def test_explicit_default_hasher_has_one_native_instance(self):
        policy = Policy(configuration(), [], [])
        policy.containers = discover_instances(policy, {"aliases": [
            {"name": "ShortName", "type": "NCollection_Map<int>"},
            {"name": "FullName", "type": "NCollection_Map<int, NCollection_DefaultHasher<int>>"},
        ]})
        container = policy.container("NCollection_Map<int>")
        self.assertEqual(["FullName", "ShortName"], container.aliases)
        self.assertEqual(2, len(policy.containers))  # Map plus safe key snapshot.
        self.assertIs(container, policy.container("NCollection_Map<int, NCollection_DefaultHasher<int>>"))

    def test_datamap_owner_accounts_for_both_key_and_value(self):
        config = configuration()
        config["modules"] = [{"name": "Foundation", "depends_on": []}, {"name": "OCAF", "depends_on": ["Foundation"]}]
        label = Record("TDF_Label", "TDF_Label", "TDF_Label.hxx", "OCAF")
        policy = Policy(config, [label], [])
        native = "NCollection_DataMap<int, TDF_Label>"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "LabelsById", "type": native}]})
        self.assertEqual("OCAF", policy.container(native).module)
        self.assertEqual("int", policy.container(native).key_type)
        self.assertIn("TDF_Label", policy.container(native).dependencies)

    def test_custom_shape_hash_is_not_merged_with_default_equality(self):
        config = configuration()
        config["default_hash_key_types"] = ["TopoDS_Shape"]
        config["container_hashers"] = {"TopTools_ShapeMapHasher": ["TopoDS_Shape"]}
        shape = Record("TopoDS_Shape", "TopoDS_Shape", "TopoDS_Shape.hxx", "Topology")
        hasher = Record("TopTools_ShapeMapHasher", "TopTools_ShapeMapHasher", "TopTools_ShapeMapHasher.hxx", "Topology")
        policy = Policy(config, [shape, hasher], [])
        default, custom = "NCollection_IndexedMap<TopoDS_Shape>", "NCollection_IndexedMap<TopoDS_Shape, TopTools_ShapeMapHasher>"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "A", "type": default}, {"name": "B", "type": custom}]})
        self.assertNotEqual(policy.container(default).name, policy.container(custom).name)
        self.assertEqual("TopTools_ShapeMapHasher", policy.container(custom).hasher)

    def test_unapproved_custom_hash_has_signature_level_reason(self):
        policy = Policy(configuration(), [], [])
        native = "NCollection_Map<int, ExternalHasher>"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "Unknown", "type": native}]})
        self.assertIsNone(policy.container(native))
        self.assertIn("custom native hasher", policy.type_reason(native))

    def test_native_long_managed_contract_is_stable_across_data_models(self):
        for rid in ("win-x64", "linux-x64", "osx-arm64"):
            self.assertEqual("long", managed_parameter("long", rid))
            self.assertEqual("ulong", managed_parameter("const unsigned long &", rid))
            self.assertEqual("ref long", managed_parameter("long &", rid))

    def test_native_const_overloads_keep_primary_and_named_mutable_member(self):
        const = Method("Face", "FunctionDecl", "const TopoDS_Face&", [Parameter("shape", "const TopoDS_Shape&")], "TopoDS::Face(const TopoDS_Shape&)")
        mutable = Method("Face", "FunctionDecl", "TopoDS_Face&", [Parameter("shape", "TopoDS_Shape&")], "TopoDS::Face(TopoDS_Shape&)")
        excluded = []
        result = select([BindingMethod(const, "TopoDS_Face", const.parameters), BindingMethod(mutable, "TopoDS_Face", mutable.parameters)], "Topology", "TopoDS", "win-x64", excluded)
        self.assertEqual(2, len(result))
        self.assertEqual(const.signature, result[0].method.signature)
        self.assertEqual([], excluded)
        self.assertEqual('FaceMutable', result[1].overload_aliases[1]['managed_name'])

    def test_clang_reference_return_without_space_before_parenthesis(self):
        self.assertEqual("const TopoDS_Shape &", result_type("const TopoDS_Shape &(int) const noexcept"))
        self.assertEqual("opencascade::handle<Geom_Curve>", result_type("opencascade::handle<Geom_Curve> () const"))
        self.assertIn("(*", result_type("void (*(int))(double)"))

    def test_typedefs_resolve_in_their_declaring_scope(self):
        names = TypeNames([
            {"name": "Standard_Real", "type": "double"},
            {"name": "a::Value", "type": "Standard_Real"},
            {"name": "b::Value", "type": "int"},
            {"name": "a::Values", "type": "NCollection_Array1<a::Value>"},
        ])
        self.assertEqual("const NCollection_Array1<double> &", names.resolve("const Values &", "a::Object"))
        self.assertEqual("int", names.resolve("Value", "b"))
        self.assertEqual("Value", names.resolve("Value"))

    def test_missing_template_base_cannot_become_an_owning_raw_proxy(self):
        records = [Record("Array", "Array", "Array.hxx", "Geometry", bases=["UnknownTemplate<gp_Pnt>"]),
                   Record("Derived", "Derived", "Derived.hxx", "Geometry", bases=["Array"])]
        policy = Policy(configuration(), records, [])
        self.assertIn("Array", policy.excluded_types)
        self.assertIn("Derived", policy.excluded_types)

    def test_container_alias_has_one_owner_and_reference_result_is_copied(self):
        record = Record("TDF_Label", "TDF_Label", "TDF_Label.hxx", "OCAF")
        method = Method("Labels", "CXXMethodDecl", "const NCollection_Sequence<TDF_Label>&", [], "Tool::Labels()")
        record.methods.append(method)
        policy = Policy(configuration(), [record], [])
        index = {"aliases": [{"name": "TDF_LabelSequence", "type": "NCollection_Sequence<TDF_Label>"}]}
        policy.containers = discover_instances(policy, index)
        container = policy.container(method.result)
        self.assertEqual("OCAF", container.module)
        self.assertEqual(["TDF_LabelSequence"], container.aliases)
        binding = policy.method(record, method)
        self.assertIsNone(binding.reason)
        self.assertTrue(binding.copy_return)

    def test_nested_container_and_handle_elements_share_element_module(self):
        root = Record("Standard_Transient", "Standard_Transient", "Standard_Transient.hxx", "Foundation")
        attribute = Record("TDF_Attribute", "TDF_Attribute", "TDF_Attribute.hxx", "OCAF", bases=[root.name])
        policy = Policy(configuration(), [root, attribute], [])
        nested = "NCollection_Array2<NCollection_List<opencascade::handle<TDF_Attribute>>>"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "Nested", "type": nested}]})
        self.assertEqual(2, len(policy.containers))
        self.assertEqual("OCAF", policy.container(nested).module)
        self.assertIsNone(policy.type_reason("const " + nested + "&"))

    def test_handle_array_is_intrusive_handle_with_independent_backing_copy(self):
        root = Record("Standard_Transient", "Standard_Transient", "Standard_Transient.hxx", "Foundation")
        label = Record("TDF_Label", "TDF_Label", "TDF_Label.hxx", "OCAF")
        policy = Policy(configuration(), [root, label], [])
        native = "NCollection_HArray1<TDF_Label>"
        handle = "opencascade::handle<" + native + ">"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "FixtureLabels", "type": native}]})
        instance = policy.container(handle)
        self.assertTrue(instance.handle_managed)
        self.assertEqual("OCAF", instance.module)
        self.assertEqual("NCollection_Array1<TDF_Label>", instance.backing)
        self.assertIsNotNone(policy.container(instance.backing))
        self.assertIsNone(policy.type_reason(handle))
        self.assertIsNotNone(policy.type_reason(native))
        emitted = "\n".join(emit_instance(instance, "OCCTBinding::OcafOwnerPolicy"))
        self.assertIn("static " + handle + " Create", emitted)
        self.assertIn("AsStandard_Transient", emitted)
        self.assertIn("NCollection_Array1<TDF_Label> Array1()", emitted)
        self.assertNotIn("ChangeArray1", emitted)

    def test_nested_handle_sequence_is_owned_by_element_module(self):
        point = Record("gp_Pnt", "gp_Pnt", "gp_Pnt.hxx", "Foundation")
        policy = Policy(configuration(), [point], [])
        inner = "opencascade::handle<NCollection_HSequence<gp_Pnt>>"
        outer = "opencascade::handle<NCollection_HSequence<" + inner + ">>"
        policy.containers = discover_instances(policy, {"aliases": [{"name": "NestedPoints", "type": outer}]})
        self.assertEqual("Foundation", policy.container(outer).module)
        self.assertIsNotNone(policy.container(inner))
        self.assertEqual(4, len(policy.containers))
        self.assertIsNone(policy.type_reason(outer))

    def test_unapproved_element_and_raw_container_pointer_are_excluded(self):
        policy = Policy(configuration(), [], [])
        policy.containers = discover_instances(policy, {"aliases": [
            {"name": "Bad", "type": "NCollection_Sequence<void*>"},
            {"name": "Pointer", "type": "NCollection_Sequence<int>*"},
        ]})
        self.assertEqual({}, policy.containers)
        self.assertIsNotNone(policy.type_reason("NCollection_Sequence<void*>"))

    def test_manual_transient_refcount_mutation_is_not_callable(self):
        root = Record("Standard_Transient", "Standard_Transient", "Standard_Transient.hxx", "Foundation")
        policy = Policy(configuration(), [root], [])
        for name in ("Delete", "IncrementRefCounter", "DecrementRefCounter"):
            method = Method(name, "CXXMethodDecl", "void", [], name + "()")
            self.assertIsNotNone(policy.method(root, method).reason)

    def test_public_using_exports_status_without_owning_protected_base(self):
        status = Method("HasErrors", "CXXMethodDecl", "bool", [], "Options::HasErrors()", const=True)
        options = Record("Options", "Options", "Options.hxx", "Modeling", methods=[status])
        algorithm = Record("Algorithm", "Algorithm", "Algorithm.hxx", "Modeling", public_destructor=False,
                           public_using=["Options::HasErrors"])
        derived = Record("Boolean", "Boolean", "Boolean.hxx", "Modeling", bases=["Algorithm"])
        policy = Policy(configuration(), [options, algorithm, derived], [])
        self.assertNotIn("Algorithm", policy.excluded_types)
        self.assertNotIn("Boolean", policy.excluded_types)
        self.assertEqual("HasErrors", policy.declared_methods(algorithm)[0].name)
        self.assertIsNotNone(policy.type_reason("Algorithm"))
        self.assertIsNone(policy.type_reason("const Algorithm&", parameter=True))


if __name__ == "__main__":
    unittest.main()

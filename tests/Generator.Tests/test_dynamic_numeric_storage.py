from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap import dynamic_numeric_storage as ds
from occtwrap.model import Record, Method, Parameter, sha256
from occtwrap.concrete_templates import selected_recipes, conversion_sources, primary_member
from occtwrap.policy import Policy
from occtwrap.emit import _value


class DynamicNumericStorage(unittest.TestCase):
    def test_out_of_class_definition_requires_actual_redeclaration_chain_to_exact_primary(self):
        declaration = {'kind': 'CXXMethodDecl', 'id': 'member', 'name': 'Value', 'inner': []}
        primary = {'kind': 'CXXRecordDecl', 'id': 'primary', 'inner': [declaration]}
        definition = {'kind': 'CXXMethodDecl', 'id': 'definition', 'name': 'Value',
                      'parentDeclContextId': 'primary', 'previousDecl': 'member'}
        self.assertEqual(declaration, primary_member('definition', primary, [primary, definition]))
        for mutation in ('wrong-owner', 'wrong-name', 'missing-link', 'cycle'):
            with self.subTest(mutation=mutation):
                changed = deepcopy(definition)
                if mutation == 'wrong-owner': changed['parentDeclContextId'] = 'OtherPrimary'
                elif mutation == 'wrong-name': changed['name'] = 'Different'
                elif mutation == 'missing-link': changed['previousDecl'] = 'NotIndexed'
                else: changed['previousDecl'] = 'definition'
                if mutation == 'cycle':
                    with self.assertRaises(ValueError): primary_member('definition', primary, [primary, changed])
                else:
                    self.assertIsNone(primary_member('definition', primary, [primary, changed]))

    def recipe(self):
        return {'template': 'math_VectorBase', 'element': 'double', 'type': 'math_VectorBase<double>',
                'capacity': 32, 'header': 'math_VectorBase.hxx', 'implementation': 'math_VectorBase.lxx',
                'semantics': ds.SEMANTICS}

    def ast(self):
        return {'kind': 'ClassTemplateSpecializationDecl', 'name': 'math_VectorBase', 'completeDefinition': True,
                'inner': [{'kind': 'TemplateArgument', 'type': {'qualType': 'double'}},
                          {'kind': 'FieldDecl', 'name': 'myBuffer', 'type': {'qualType': 'std::array<double, 32>'}},
                          {'kind': 'FieldDecl', 'name': 'Array', 'type': {'qualType': 'NCollection_Array1<double>'}}]}

    def test_dynamic_shape_is_a_separate_contract_not_static_scalar_storage(self):
        row = self.recipe()
        shape = ds.inspect_ast(json.dumps(self.ast()), row)
        self.assertEqual(ds.SEMANTICS, shape['semantics'])
        config = {'rid': 'win-x64', 'inline_template_contracts': [], 'dynamic_numeric_contracts': [row],
                  'concrete_template_types': [row['type']], 'concrete_template_member_types': [row['type']],
                  'enable_concrete_template_conversions': True}
        self.assertEqual([row], selected_recipes(config))
        self.assertEqual([], conversion_sources(row, config))
        from occtwrap.inline_template_storage import validate_recipe
        with self.assertRaises(ValueError): validate_recipe(row)

    def test_storage_pointer_extent_element_base_and_unknown_recipe_are_rejected(self):
        for mutation in ('pointer', 'extent', 'element', 'base', 'extra-field', 'unknown-type'):
            with self.subTest(mutation=mutation):
                row, ast = self.recipe(), self.ast()
                if mutation == 'pointer': ast['inner'][2]['type']['qualType'] = 'double*'
                elif mutation == 'extent': ast['inner'][1]['type']['qualType'] = 'std::array<double, 31>'
                elif mutation == 'element': ast['inner'][0]['type']['qualType'] = 'int'
                elif mutation == 'base': ast['bases'] = [{'type': {'qualType': 'BorrowedBuffer'}}]
                elif mutation == 'extra-field': ast['inner'].append({'kind': 'FieldDecl', 'name': 'borrow', 'type': {'qualType': 'void*'}})
                elif mutation == 'unknown-type': row['template'] = 'OtherVector'
                with self.assertRaises(ValueError): ds.inspect_ast(json.dumps(ast), row)

    def test_header_and_implementation_both_remain_frozen(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            row = self.recipe()
            header, impl = root/row['header'], root/row['implementation']
            header.write_text('header'); impl.write_text('body')
            row.update(header_sha256=sha256(header), implementation_sha256=sha256(impl))
            self.assertEqual(str(impl), ds.verify_source(row, header)['implementation'])
            impl.write_text('changed body')
            with self.assertRaises(ValueError): ds.verify_source(row, header)

    def test_constructor_and_resize_initialize_new_values_and_check_bounds_without_upstream_edits(self):
        native = 'math_VectorBase<double>'
        proof = {'template': 'math_VectorBase', 'element': 'double', 'storage_semantics': ds.SEMANTICS}
        constructor = Method('math_VectorBase<double>', 'CXXConstructorDecl', '',
            [Parameter('lower', 'const int'), Parameter('upper', 'const int')], native+'::ctor(int,int)')
        resize = Method('Resize', 'CXXMethodDecl', 'void', [Parameter('size', 'const int')], native+'::Resize(int)')
        record = Record('math_VectorBase<double>', native, 'math_VectorBase.hxx', 'Foundation',
                        methods=[constructor, resize], concrete_template=proof, nothrow_destructible=True)
        config = {'exclude_types': [], 'rid': 'win-x64', 'type_policy': {'transient_root': 'Standard_Transient'}}
        policy = Policy(config, [record], [])
        bindings = [policy.method(record, method) for method in record.methods]
        self.assertTrue(all(b.reason is None for b in bindings))
        before = deepcopy(record.json())
        support = []
        text = '\n'.join(_value(record, bindings, config, support, 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('value->Init(double{});', text)
        self.assertIn('std::unique_ptr<math_VectorBase<double>>', text)
        self.assertIn('static_cast<long long>(upper) - lower + 1', text)
        self.assertIn('oldLength', text)
        self.assertIn('$self->Resize(size)', text)
        self.assertIn('= double{}', text)
        self.assertTrue(all(row['kind'] == 'semantic_adapter' for row in support))
        self.assertEqual(before, record.json())

    def test_reindexing_checks_wide_upper_bound_before_original_update(self):
        native = 'math_VectorBase<int>'
        method = Method('SetLower', 'CXXMethodDecl', 'void', [Parameter('lower', 'const int')], native+'::SetLower(int)')
        record = Record(native, native, 'math_VectorBase.hxx', 'Foundation', methods=[method],
            concrete_template={'storage_semantics': ds.SEMANTICS, 'element': 'int'})
        config = {'exclude_types': [], 'rid': 'win-x64', 'type_policy': {'transient_root': 'Standard_Transient'}}
        binding = Policy(config, [record], []).method(record, method)
        text = '\n'.join(_value(record, [binding], config, [], 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('static_cast<long long>(lower) + $self->Length() - 1', text)
        self.assertLess(text.index('upper >= 2147483647LL'), text.index('$self->SetLower(lower)'))


if __name__ == '__main__': unittest.main()

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'generator'))
from occtwrap.model import Method, Parameter, Record, sha256
from occtwrap.policy import Policy, BindingMethod
from occtwrap.overloads import select, alternatives, named_variant, managed_parameter
from occtwrap.emit import _value, _handle, _namespace
from occtwrap.member_evidence import variants
from occtwrap.overload_defaults import extract


class OverloadAliases(unittest.TestCase):
    def fixture(self):
        record = Record('Value', 'Value', 'Value.hxx', 'Foundation')
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [record], [])
        const = Method('ValueAt', 'CXXMethodDecl', 'double', [], 'Value::ValueAt() const', const=True)
        mutable = Method('ValueAt', 'CXXMethodDecl', 'double &', [], 'Value::ValueAt()')
        return record, policy, [policy.method(record, m) for m in (const, mutable)]

    def test_const_mutable_primary_names_and_native_calls_are_preserved_in_each_emitter(self):
        record, policy, bindings = self.fixture()
        original = deepcopy([b.method for b in bindings])
        excluded = []
        selected = select(bindings, 'Foundation', record.name, 'win-x64', excluded)
        self.assertEqual([], excluded)
        self.assertEqual(['ValueAt', 'ValueAtMutable'], [named_variant(b, alternatives(b)[0]).name for b in selected])
        self.assertEqual(original, [b.method for b in selected])
        for render in ('value', 'handle', 'namespace'):
            support = []
            if render == 'value': code = _value(record, selected, {}, support, 'OCCTBinding::DefaultOwnerPolicy')
            elif render == 'handle': code = _handle(record, selected, policy, support, 'OCCTBinding::DefaultOwnerPolicy')
            else: code = _namespace({'name': 'Value', 'module': 'Foundation'}, selected, support, static_owner=record)
            text = '\n'.join(code)
            self.assertIn('ValueAtMutable', text)
            self.assertIn('ValueAt(', text)
            self.assertNotIn('->ValueAtMutable(', text)
            self.assertEqual(2, len(support))
            self.assertEqual(2, len(variants({'members': support})))

    def test_partial_default_arity_gets_alias_without_renaming_surviving_existing_arity(self):
        short = Method('Read', 'CXXMethodDecl', 'int', [], 'Value::Read() const', const=True)
        long = Method('Read', 'CXXMethodDecl', 'int', [Parameter('index','int','<native-default>')], 'Value::Read(int) const', const=True)
        first = BindingMethod(short, 'int', [])
        second = BindingMethod(long, 'int', long.parameters, native_default_expressions={0:'static_cast<int>(7)'})
        selected = select([second, first], 'Foundation', 'Value', 'win-x64', [])
        binding = next(b for b in selected if b.method.signature == long.signature)
        names = {len(p): named_variant(binding,p).name for p in alternatives(binding)}
        self.assertEqual({0:'ReadOverload', 1:'Read'}, names)
        support=[]
        text='\n'.join(_value(Record('Value','Value','Value.hxx','Foundation',methods=[short,long]), selected, {}, support, 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('$self->Read(static_cast<int>(7))', text)
        self.assertIn('ReadOverload', text)
        self.assertEqual(3,len(variants({'members':support})))

    def test_alias_does_not_steal_a_later_original_signature_and_is_input_order_stable(self):
        record, policy, bindings = self.fixture()
        original = Method('ValueAtMutable','CXXMethodDecl','double',[],'Value::ValueAtMutable() const',const=True)
        bindings.append(policy.method(record,original))
        results=[]
        for order in (bindings,list(reversed(bindings))):
            chosen=select(deepcopy(order),'Foundation','Value','win-x64',[])
            results.append([(b.method.signature,[named_variant(b,p).name for p in alternatives(b)]) for b in chosen])
        self.assertEqual(results[0],results[1])
        names=[names[0] for _,names in results[0]]
        self.assertEqual(3,len(set(names)))
        self.assertTrue(any(name.startswith('ValueAtMutable_Native_') for name in names))

    def test_parameter_constness_collapses_but_width_and_ref_signatures_remain_distinct(self):
        methods=[Method('Pick','FunctionDecl','int',[Parameter('value',t)],'Pick('+t+')')
                 for t in ('const Value &','Value &','int','long long','int &')]
        chosen=select([BindingMethod(m,m.result,m.parameters) for m in methods],'Foundation','Scope','win-x64',[])
        signatures=[(named_variant(b,p).name,*(managed_parameter(x.type,'win-x64') for x in p)) for b in chosen for p in alternatives(b)]
        self.assertEqual(5,len(chosen))
        self.assertEqual(5,len(set(signatures)))

    def test_constructor_collision_becomes_a_named_owning_factory_or_stays_pending(self):
        methods=[Method('Value','CXXConstructorDecl','',[Parameter('text',t)],'Value::Value('+t+')') for t in ('const char *','std::string')]
        excluded=[]
        chosen=select([BindingMethod(m,'',m.parameters) for m in methods],'Foundation','Value','win-x64',excluded)
        self.assertEqual([],excluded)
        self.assertEqual(['CreateOverload'],[a['managed_name'] for b in chosen for a in b.overload_aliases.values()])
        for options in ({'fixed_array_arguments':{'parameters':[]}},{'retained_shares':['text']}):
            excluded=[]
            chosen=select([BindingMethod(m,'',m.parameters,**options) for m in methods],'Foundation','Value','win-x64',excluded)
            self.assertEqual(1,len(chosen))
            self.assertIn('named owning factory',excluded[0]['reason'])
        excluded=[]
        chosen=select([BindingMethod(m,'',m.parameters) for m in methods],'Foundation','Value','win-x64',excluded,handle=True)
        self.assertEqual([],excluded)  # A Handle's factories share one body; a collision only needs another name.
        self.assertEqual(['CreateOverload'],[a['managed_name'] for b in chosen for a in b.overload_aliases.values()])

    def test_swig_proxy_constructor_signature_is_reserved_for_value_proxies(self):
        method=Method('Value','CXXConstructorDecl','',[Parameter('node','OCCTBinding::NativeAddress'),Parameter('flag','bool',default='false')],'Value::Value(Node *,bool)')
        chosen,=select([BindingMethod(method,'',method.parameters)],'Foundation','Value','win-x64',[])
        self.assertEqual({2},set(chosen.overload_aliases))
        self.assertEqual(['CreateOverload','Value'],sorted(named_variant(chosen,p).managed_name or 'Value' for p in alternatives(chosen)))
        chosen,=select([BindingMethod(method,'',method.parameters)],'Foundation','Value','win-x64',[],handle=True)
        self.assertEqual({},chosen.overload_aliases)

    def test_native_default_literal_uses_exact_AST_identity_header_and_integer_type(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'DDF_Browser.hxx'
            path.write_text('Information(const int index=7) const;')
            rule={'type':'DDF_Browser','header':path.name,'header_sha256':sha256(path),
                  'signature':'DDF_Browser::Information(const int) const','native_symbol':'?Info',
                  'parameter_index':0,'kind':'IntegerLiteral','literal_type':'int'}
            literal={'kind':'IntegerLiteral','type':{'qualType':'int'},'value':'7','range':{'begin':{'file':str(path),'offset':28},'end':{'offset':28,'tokLen':1}}}
            node={'kind':'CXXMethodDecl','name':'Information','mangledName':'?Info','type':{'qualType':'int (const int) const'},
                  'loc':{'file':str(path),'offset':0},'inner':[{'kind':'ParmVarDecl','name':'index','type':{'qualType':'const int'},'init':'c','inner':[literal]}]}
            import json
            self.assertEqual('static_cast<int>(7)',extract(json.dumps(node),rule)['expression'])
            for mutation in ('call','type','overflow','symbol','header'):
                bad=deepcopy(node)
                if mutation=='call':bad['inner'][0]['inner'][0]['kind']='CallExpr'
                elif mutation=='type':bad['inner'][0]['inner'][0]['type']['qualType']='unsigned int'
                elif mutation=='overflow':bad['inner'][0]['inner'][0]['value']=str(1<<40)
                elif mutation=='symbol':bad['mangledName']='?Other'
                else:bad['inner'][0]['inner'][0]['range']['begin']['file']=str(Path(directory)/'Other.hxx')
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):extract(json.dumps(bad),rule)


if __name__=='__main__':unittest.main()

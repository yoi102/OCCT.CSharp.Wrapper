"""D190: containers and reference-counted objects as one of their other C++ base classes. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap import base_views  # noqa: E402
from occtwrap.containers import discover_instances, emit_instance  # noqa: E402
from occtwrap.emit import _handle  # noqa: E402
from occtwrap.model import Method, Parameter, Record  # noqa: E402
from occtwrap.policy import Policy  # noqa: E402

CONFIG = {'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}, 'auto_base_views': True,
          'container_families': ['NCollection_List', 'NCollection_Sequence', 'NCollection_Map', 'NCollection_Array1'],
          'modules': [{'name': 'Foundation', 'depends_on': []}]}


def record(name, *constructors, **changes):
    methods = [Method(name, 'CXXConstructorDecl', 'void', [Parameter('p0', kind)], f'{name}::{name}({kind})') for kind in constructors]
    return Record(name, name, name + '.hxx', 'Foundation', methods=methods,
                  **{'copyable': True, 'public_destructor': True, 'heap_deletable': True, 'default_constructible': True, **changes})


def iterator(element):
    return record(f'NCollection_TListIterator<{element}>', base_views.ANY_LIST)


def typed(*records, config=CONFIG):
    policy = Policy(config, list(records), [])
    changed = base_views.type_list_iterators(policy)
    policy.containers = discover_instances(policy, {'aliases': [], 'scopes': []})
    return policy, base_views.confirm(policy, changed)


class ListIterators(unittest.TestCase):
    def test_constructor_takes_the_list_it_can_read(self):
        item = iterator('gp_Pnt')
        signature = item.methods[0].signature
        policy, names = typed(record('gp_Pnt'), item, record('NCollection_BaseList'))
        self.assertEqual(['NCollection_TListIterator<gp_Pnt>'], names)
        self.assertEqual('const NCollection_List<gp_Pnt> &', item.methods[0].parameters[0].type)
        self.assertEqual(signature, item.methods[0].signature)  # The member keeps its identity.
        self.assertIn('NCollection_List<gp_Pnt>', policy.containers)
        self.assertTrue(policy.records['NCollection_BaseList'].copy_shares_addresses)

    def test_a_list_without_a_proxy_keeps_the_type_of_occt(self):
        pointers, unknown = iterator('gp_Pnt *'), iterator('Unknown')
        policy, names = typed(record('gp_Pnt'), pointers, unknown)
        self.assertEqual([], names)
        self.assertEqual([base_views.ANY_LIST] * 2, [item.methods[0].parameters[0].type for item in (pointers, unknown)])

    def test_only_the_list_iterator_is_changed(self):
        other = record('NCollection_TListIterator', base_views.ANY_LIST), record('Other<gp_Pnt>', base_views.ANY_LIST)
        _, names = typed(record('gp_Pnt'), *other)
        self.assertEqual([], names)
        self.assertEqual({base_views.ANY_LIST}, {item.methods[0].parameters[0].type for item in other})


class Views(unittest.TestCase):
    def containers(self):
        owner = record('Owner', 'const NCollection_List<int> &', 'const NCollection_Map<int> &', 'const NCollection_Array1<int> &')
        policy = Policy(CONFIG, [owner], [])
        return discover_instances(policy, {'aliases': [], 'scopes': []})

    def test_container_gets_a_view_that_depends_on_it(self):
        found = self.containers()
        text = '\n'.join(emit_instance(found['NCollection_List<int>'], 'P', {'NCollection_BaseList'}))
        self.assertEqual(1, text.count('%extend NCollection_List<int> {'))
        self.assertIn('NCollection_BaseList & AsNCollection_BaseList() { return static_cast<NCollection_BaseList &>(*$self); }', text)
        typemap = text.index('%typemap(csout, excode=SWIGEXCODE) NCollection_BaseList & NCollection_List<int>::AsNCollection_BaseList {')
        self.assertLess(typemap, text.index('%extend NCollection_List<int> {'))
        self.assertIn('new $csclassname($imcall, false);$excode', text)
        self.assertIn('BorrowedDependents.Register(this, ret)', text)
        self.assertIn('AsNCollection_BaseMap()', '\n'.join(emit_instance(found['NCollection_Map<int>'], 'P', {'NCollection_BaseMap'})))

    def test_no_view_without_a_proxy_of_the_base(self):
        found = self.containers()
        self.assertEqual(emit_instance(found['NCollection_List<int>'], 'P'),
                         emit_instance(found['NCollection_List<int>'], 'P', {'NCollection_BaseMap'}))
        self.assertNotIn('AsNCollection', '\n'.join(emit_instance(found['NCollection_Array1<int>'], 'P', {'NCollection_BaseList'})))

    def test_handle_gets_views_of_its_uncounted_direct_bases(self):
        queue = record('Media_IFrameQueue', abstract=True)
        texture = record('Texture')
        texture.bases = ['Standard_Transient', 'Media_IFrameQueue']
        policy = Policy(CONFIG, [record('Standard_Transient'), queue, texture], [])
        self.assertTrue(texture.transient)
        policy.base_views = base_views.viewable(policy, {'Media_IFrameQueue', 'Texture', 'Standard_Transient'})
        self.assertEqual({'Media_IFrameQueue'}, policy.base_views)
        text = '\n'.join(_handle(texture, [], policy, [], 'P'))
        self.assertIn('Media_IFrameQueue & AsMedia_IFrameQueue() { if ($self->IsNull()) throw', text)
        self.assertIn('return static_cast<Media_IFrameQueue &>(**$self); }', text)
        self.assertIn('%typemap(csout, excode=SWIGEXCODE) Media_IFrameQueue & opencascade::handle<Texture>::AsMedia_IFrameQueue {', text)
        self.assertEqual([], base_views.handle_bases(queue, policy, policy.base_views))

    def test_excluded_base_has_no_view(self):
        queue = record('Media_IFrameQueue')
        policy = Policy({**CONFIG, 'exclude_types': ['Media_IFrameQueue']}, [queue], [])
        self.assertEqual(set(), base_views.viewable(policy, {'Media_IFrameQueue'}))


if __name__ == '__main__':
    unittest.main()

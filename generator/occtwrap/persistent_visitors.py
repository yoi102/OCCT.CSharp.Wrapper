"""Emit native-only readers from measured storage, without admitting public APIs.

The dispatcher recognizes exact known dynamic types. Unknown subclasses remain
nonauthoritative; this preparation is deliberately separate from production
qualification and from C++ compilation or runtime validation.
"""
from __future__ import annotations

import hashlib
from collections import Counter

from .persistent_owners import source, nested_source


def emit(plan: dict, initial: list[dict], nested: list[dict], structured: list[dict],
         graph: dict, neutral: list[dict], headers: list[str], factory_plan: dict | None = None) -> tuple[str, dict]:
    if plan.get('unmapped_leaf_types') or plan.get('summary', {}).get('unmapped_leaf_types') != 0:
        raise ValueError('All storage leaf operations must be classified before reader emission')
    measured = [*initial, *nested, *structured]
    identities = {}
    for row in measured:
        key = (row.get('receiver', row.get('receiver_canonical_type')), row['field'])
        if key in identities or not row.get('observed'):
            raise ValueError('Duplicate or unmeasured native storage access')
        identities[key] = row
    if factory_plan:
        for receiver in factory_plan['targets']:
            if (receiver.get('observed', {}).get('canonical_type') != receiver['type']
                    or not receiver['observed'].get('declaration_usr')):
                raise ValueError('Factory reader receiver lacks an actual semantic identity')
            for row in receiver['fields']:
                key = (receiver['type'], row['field'])
                if key in identities:
                    if identities[key]['observed'] != row.get('observed'):
                        raise ValueError('Factory and original field observations disagree')
                elif row.get('observed'):
                    identities[key] = row
                else:
                    raise ValueError('Factory reader field was not semantically observed')
    actual = {(r['receiver'], r['field']): r for r in plan['fields']}
    if len(actual) != len(plan['fields']) or set(actual) != set(identities):
        raise ValueError('Traversal operations do not exactly cover measured storage')
    for key, row in actual.items():
        if any(row[name] != identities[key][name] for name in ('tag', 'type_alias', 'declaring_record')):
            raise ValueError('Traversal operation changed its measured field identity')

    types = {}

    def add(name, spelling, transient, kind):
        digest = hashlib.sha256(name.encode()).hexdigest()[:24]
        item = {'type': name, 'alias': 'Type_' + digest, 'reader': 'Read_' + digest,
                'spelling': spelling, 'transient': transient, 'kind': kind}
        if name in types and types[name] != item:
            raise ValueError('Native reader type has conflicting identities: ' + name)
        types[name] = item

    def is_transient(name, active=()):
        if name == 'Standard_Transient':
            return True
        if name in active:
            raise ValueError('Cyclic native reader inheritance')
        return any(is_transient(base, (*active, name))
                   for base in graph['records'][name]['resolved_storage_bases'])

    for name, row in graph['records'].items():
        if row['name_accessible']:
            add(name, '::' + name, is_transient(name), 'public_family')
    for row in nested:
        name = row['receiver_canonical_type']
        # The receiver expression was measured from a field value or a real
        # Handle element. Its private canonical spelling is never a C++ RHS.
        transient = row['receiver_expression'].startswith('typename ')
        if name not in types:
            add(name, 'typename ' + row['tag'] + '::Receiver', transient, 'private_storage')
        elif types[name]['transient'] != transient:
            raise ValueError('Nested receiver has inconsistent measured value/Handle identity')
    for row in structured:
        if row['receiver'] not in types:
            add(row['receiver'], '::' + row['receiver'], False, 'structured_value')
    for row in neutral:
        if row.get('through_handle'):
            if not row.get('exact_dynamic_type_required'):
                raise ValueError('Neutral dynamic storage needs an exact-type guard')
            add(row['type'], '::' + row['type'], True, 'neutral_handle')
    if factory_plan:
        for row in factory_plan['targets']:
            if row['type'] not in types:
                add(row['type'], row['type_alias'], True, 'factory_storage')

    arrays = {}

    def collect(operation, field_alias):
        role, name = operation['role'], operation['type']
        if role == 'owned_array_handle':
            if operation['family'] not in ('NCollection_HArray1', 'NCollection_HArray2'):
                raise ValueError('Unknown native array reader family')
            if name not in types:
                add(name, 'typename ' + field_alias + '::element_type', True, 'owned_array')
                arrays[name] = operation
            elif name not in arrays or arrays[name] != operation:
                raise ValueError('Native array operations disagree')
        elif role in ('private_storage_value', 'private_storage_handle', 'structured_storage_value'):
            if name not in types:
                raise ValueError('Recursive storage has no typed reader: ' + name)
        elif role not in ('independent_scalar', 'owner_neutral_value', 'owner_neutral_handle',
                           'persistent_dynamic_handle', 'attribute_dependency'):
            raise ValueError('Unsupported native reader operation: ' + role)

    for row in plan['fields']:
        if row['receiver'] not in types:
            raise ValueError('Measured receiver has no typed reader')
        collect(row['operation'], row['type_alias'])
    for array in arrays.values():
        element = array['element']
        if element['role'] == 'owned_array_handle':
            raise ValueError('Nested arrays require a separately measured receiver alias')
        collect(element, '')

    ordered = sorted(types.values(), key=lambda row: row['type'])
    lines = ['#pragma once', '// Generated native owner readers; not production-qualified.',
             source([*initial, *structured], headers).rstrip(), nested_source(nested, None).rstrip()]
    if factory_plan:
        from .persistent_factories import source as factory_source
        lines.append(factory_source(factory_plan, headers).rstrip())
    lines += [
             '#include "BindingOwnerTraversal.hxx"', '#include <TDF_Attribute.hxx>',
             '#include <typeinfo>', '#include <stdexcept>', 'namespace OCCTBinding::OwnerStorage {']
    for row in ordered:
        lines.append(f'using {row["alias"]} = {row["spelling"]};')
    lines += ['template<class Policy> void Dispatch(OwnerTraversal&, const occ::handle<Standard_Transient>&, Policy&);']
    for row in ordered:
        lines.append(f'template<class Policy> void {row["reader"]}(OwnerTraversal&, const {row["alias"]}&, Policy&);')

    def operation_lines(operation, expression, indent):
        role = operation['role']
        if role in ('independent_scalar', 'owner_neutral_value'):
            return [indent + f'(void){expression};']
        if role == 'attribute_dependency':
            return [indent + f'walk.Attribute({expression}, [&policy](const auto& attribute) {{ return policy.AcquireAttribute(attribute); }});']
        if role in ('private_storage_value', 'structured_storage_value'):
            return [indent + f'{types[operation["type"]]["reader"]}(walk, {expression}, policy);']
        # All Handle roles share exact native dynamic dispatch, including
        # neutral leaves and arrays. No subclass inherits an empty contract.
        return [indent + f'Dispatch(walk, occ::handle<Standard_Transient>({expression}), policy);']

    groups = {}
    for row in plan['fields']:
        groups.setdefault(row['receiver'], []).append(row)
    for row in ordered:
        lines += [f'template<class Policy> void {row["reader"]}(OwnerTraversal& walk, const {row["alias"]}& value, Policy& policy)',
                  '{', '  (void)walk; (void)value; (void)policy;']
        if row['type'] in arrays:
            array = arrays[row['type']]
            accessor = 'Array1' if array['family'] == 'NCollection_HArray1' else 'Array2'
            lines += [f'  for (const auto& item : value.{accessor}())', '  {']
            lines += operation_lines(array['element'], 'item', '    ')
            lines += ['  }']
        for position, field in enumerate(groups.get(row['type'], [])):
            expression = 'field_' + str(position)
            lines.append(f'  const auto& {expression} = BindingOwnerField({field["tag"]}{{}}, value);')
            lines += operation_lines(field['operation'], expression, '  ')
        lines += ['}']

    lines += ['template<class Policy> void Dispatch(OwnerTraversal& walk, const occ::handle<Standard_Transient>& value, Policy& policy)',
              '{', '  if (value.IsNull()) return;',
              '  const auto attribute = occ::handle<TDF_Attribute>::DownCast(value);',
              '  if (!attribute.IsNull())', '  {',
              '    walk.Attribute(attribute, [&policy](const auto& item) { return policy.AcquireAttribute(item); });',
              '    return;', '  }',
              '  walk.Visit(value, [&policy](OwnerTraversal& next, const Standard_Transient& current)', '  {']
    for row in ordered:
        if row['transient']:
            lines += [f'    if (typeid(current) == typeid({row["alias"]}))', '    {',
                      f'      const auto* typed = dynamic_cast<const {row["alias"]}*>(&current);',
                      '      if (!typed) throw std::logic_error("Owner reader dynamic identity mismatch");',
                      f'      {row["reader"]}(next, *typed, policy);', '      return;', '    }']
    lines += ['    next.Unknown(&current);', '  });', '}',
              'template<class Policy> OwnerSnapshot Capture(const occ::handle<Standard_Transient>& value, Policy& policy)',
              '{', '  if (value.IsNull()) return {{}, true};',
              '  OwnerTraversal walk(OwnersForIdentity(value.get()).owners);',
              '  Dispatch(walk, value, policy);', '  return std::move(walk).Finish();', '}', '}']
    return '\n'.join(lines) + '\n', {
        'status': 'native_readers_emitted_not_compiled_or_owner_qualified',
        'measured_fields': len(actual), 'types': ordered,
        'type_kinds': dict(sorted(Counter(row['kind'] for row in ordered).items())),
        'exact_dynamic_types': sum(row['transient'] for row in ordered),
        'unknown_dynamic_types': 'nonauthoritative_qualification_gap',
        'factory_private_dynamic_types': 'registered_factories_emitted_not_compiled' if factory_plan else 'not_covered',
        'production_integration': 'not_implemented',
        'new_API_inputs': 0, 'SWIG': 'not_run', 'native_compile': 'not_run', 'runtime': 'not_run'}

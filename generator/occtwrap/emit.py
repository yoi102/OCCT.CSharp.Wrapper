"""Emit normalized SWIG declarations from Clang records, not handwritten API mirrors."""
from __future__ import annotations

from dataclasses import asdict, replace
from pathlib import Path
import hashlib
import json
import re

from .model import Method, Parameter, Record, confined, read_json, write_json, sha256
from .policy import CSHARP_KEYWORDS, BindingMethod, Policy, bare, references
from .source import topological_order
from .ownership import owner_policy, registry_typemaps, lifetime_features, constructor, destructor
from .containers import discover_instances, emit_instance, key as container_key
from .base_views import (NULL_HANDLE, confirm as confirm_list_iterators, container_base, handle_bases as base_view_names, type_list_iterators,
                         view as base_view, viewable)
from .type_names import normalize_index_types, assign_type_owners
from .overloads import alternatives, select, managed_parameter, named_variant
from .surface import coverage_report, inspect_required
from .member_evidence import member, tag
from .versioning import validate_version
from .header_context import prerequisites, ordered_headers
from .projects import bridge_compile_context
from .enum_abi import emit_enum
from .nested_records import alias as nested_alias, native_alias, lower as lower_nested_records
from .native_definitions import qualify as qualify_native_definitions
from .array_fields import extent_name
from .buffer_views import qualify as qualify_buffer_views, lifetime_traits as view_lifetime_traits, factory as view_factory, VIEW_TYPES
from .argument_vectors import qualify as qualify_argument_vectors, NATIVE_TYPE as ARGUMENT_TYPE
from .owned_storage import qualify as qualify_owned_storage
from .inline_template_storage import qualify as qualify_inline_template_storage
from .inline_template_views import qualify as qualify_inline_template_views
from .unsigned_vector_abs import qualify as qualify_unsigned_abs, forward as unsigned_abs_forward
from .raw_allocations import qualify as qualify_raw_allocations, emit as emit_raw_allocations, public_name as allocation_name
from .transient_bridges import qualify as qualify_transient_bridges, forward as transient_forward
from .immutable_strings import qualify as qualify_immutable_strings
from .owned_iterators import qualify as qualify_owned_iterators, native_traits as iterator_native_traits, guards as iterator_guards
from .manual_lifetimes import qualify as qualify_manual_lifetimes, native_traits as manual_native_traits, begin as manual_begin, emit as emit_manual_lifetimes, public_name as manual_name
from .dynamic_numeric_storage import constructor_body as numeric_constructor, resize_body as numeric_resize, set_lower_body as numeric_set_lower
from .allocator_storage import qualify as qualify_allocator_storage, begin as allocator_begin
from .allocator_operations import qualify as qualify_allocator_operations, emit as emit_allocator_operations, public_name as allocator_operation_name
from .support_bases import qualify as qualify_support_bases, emit as emit_support_base
from .exception_storage import qualify as qualify_exception_storage, native_wrappers as exception_native_wrappers
from .exception_cstrings import qualify as qualify_exception_cstrings
from .overload_defaults import qualify as qualify_overload_defaults
from .fixed_array_arguments import qualify as qualify_fixed_arrays,SHAPES as FIXED_ARRAY_SHAPES,constructor_arguments as array_constructor_arguments
from .retained_cstrings import guards as retained_cstring_guards, constructor_arguments as retained_constructor_arguments, symbol_parameter
from .scalar_references import assignments as scalar_assignments
from .bounded_streams import captures as bounded_captures
from .value_references import assignments as value_assignments, source_contracts as value_reference_contracts
from .mutable_references import handle_assignments, mutable_views
from .reviewed_member_templates import qualify as qualify_reviewed_member_templates, extend as extend_reviewed_member_templates
from .feature_form_state import qualify as qualify_feature_form_state
from .surface_properties import qualify as qualify_surface_properties, interface as surface_property_interface
from .native_type_queries import qualify as qualify_native_type_queries, method as native_type_query_method
from .runtime_version import qualify as qualify_runtime_version, interface as runtime_version_interface
from .step_streams import qualify as qualify_step_streams
from .descriptor_strings import qualify as qualify_descriptor_strings
from .persistence_callbacks import (qualify as qualify_persistence_callbacks, prepare as prepare_persistence_callbacks,
                                    interface as persistence_callback_interface, SUPPORT_HEADERS as persistence_support_headers)
from .assignment_copies import (qualify as qualify_assignment_copies, native_result as assigned_copy_result,
                                return_statement as assigned_copy_return, typemaps as assigned_copy_typemaps)
from .reviewed_inputs import qualify as qualify_reviewed_inputs
from . import raw_pointers
from .call_borrowed_transients import (qualify as qualify_call_borrowed_transients, pin_statements as transient_pin_statements,
                                      native_argument as transient_native_argument, constructor_arguments as transient_constructor_arguments,
                                      qualify_implicit_copies as qualify_implicit_transient_copies, implicit_copy_factory)
from .scoped_callbacks import qualify as qualify_scoped_callbacks, prepare as prepare_scoped_callbacks, interface as scoped_callback_interface, managed_contract as scoped_callback_managed_contract
from . import evaluator_callbacks
from .exception_origin import qualify as qualify_exception_origin


def identifier(name: str) -> str:
    value = name.replace("::", "_").replace("<", "_").replace(">", "_").replace(",", "_").replace(" ", "")
    if re.fullmatch(r"Handle_\w+", name):
        return "Native" + name  # A native class of that name; Handle_T is the proxy of opencascade::handle<T>.
    if re.fullmatch(r"[A-Za-z_]\w*", value) and len(value) <= 100:
        return value
    # D179 alias template instances can carry pointer arguments (void *) and deep
    # argument lists. Keep a valid C# identifier and a bounded proxy file name with
    # a stable identity suffix, as container proxy names do.
    value = re.sub(r"\W", "_", value)
    if len(value) > 100:
        value = value[:83] + "_" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]
    return value


def scoped(name: str, declaration: str) -> str:
    parts = name.split("::")
    return "".join("namespace " + part + " { " for part in parts[:-1]) + declaration + " }" * (len(parts) - 1)


def validate_managed_names(rows) -> None:
    """One public type identity per C# name across the package graph."""
    names = {}
    for managed_name, identity in rows:
        if managed_name in names:
            raise ValueError(f'Managed type name collision: {managed_name}: {names[managed_name]} / {identity}')
        names[managed_name] = identity


def parameter_text(parameters: list[Parameter]) -> str:
    return ", ".join(f"{p.type} {p.name}" for p in parameters)


def arities(parameters: list[Parameter]) -> list[list[Parameter]]:
    result = [parameters]
    while parameters and parameters[-1].default is not None:
        parameters = parameters[:-1]
        result.append(parameters)
    return list(reversed(result))


def declaration(method: Method, parameters: list[Parameter], name: str | None = None, result: str | None = None) -> str:
    prefix = "static " if method.static else ""
    if method.kind == "CXXConstructorDecl":
        return f"{name or method.name}({parameter_text(parameters)});"
    return f"{prefix}{result or method.result} {name or method.name}({parameter_text(parameters)})" + (" const" if method.const else "") + ";"


def binding_member(owner: str, receiver: str, proxy: str, binding: BindingMethod, kind: str) -> dict:
    method = binding.method
    row = member(owner, receiver, proxy, method.signature,
                 ('field_assign' if method.kind == 'FieldWrite' else 'field_value_copy') if method.field_name else kind)
    if binding.semantic_adapter:
        row.update(kind='semantic_adapter', semantic_adapter=binding.semantic_adapter,
                   original_native_body=binding.semantic_adapter['original_native_body'])
    if method.template_specialization:
        row['template_specialization'] = method.template_specialization
    if method.field_name:
        row.update(native_field=method.field_name, declared_field_owner=method.field_owner,
                   field_access='write' if method.kind == 'FieldWrite' else 'read')
        if method.field_extents:
            row.update(field_extents=method.field_extents, field_access_shape='indexed_element_copy_or_assignment')
    if binding.buffer_view:
        row.update(buffer_view=binding.buffer_view,native_result_policy='owner_checked_reacquired_scalar_buffer')
    if binding.argument_vector:
        row.update(argument_vector=binding.argument_vector,native_parameter_policy='count_checked_call_borrowed_utf8_argv')
    if binding.transient_bridge:
        row.update(transient_bridge=binding.transient_bridge,
                   native_result_policy='independently_owned_Handle_of_original_transient')
    if binding.immutable_cstring:
        row.update(immutable_cstring=binding.immutable_cstring, native_result_policy='independent_UTF8_literal_copy')
    if binding.owned_cstring:
        row.update(owned_cstring=binding.owned_cstring, native_result_policy=
                   'original_call_once_nonnull_UTF8_snapshot' if binding.owned_cstring.get('nonnull') else 'original_call_once_nullable_UTF8_snapshot')
    if binding.stream_alias:
        row.update(stream_alias=binding.stream_alias, native_result_policy='same_output_stream_byte_capture')
    elif binding.stream_capture and binding.result == 'OCCTBinding::CapturedStreamBytes':
        row.update(native_result_policy='binary_output_stream_byte_capture_D189')
    if binding.stream_arguments:
        row.update(stream_arguments=binding.stream_arguments,native_parameter_policy='owned_native_memory_stream_call_scoped')
        if binding.stream_arguments['return_alias_parameters']:row['native_result_policy']='checked_independent_shared_stream_wrapper'
    if binding.retained_cstring:
        row.update(retained_cstring=binding.retained_cstring, native_parameter_policy='explicit_process_lifetime_immutable_UTF8_symbol')
    if binding.iterator_guard:
        row.update(iterator_guard=binding.iterator_guard)
    if binding.dynamic_numeric:
        row.update(dynamic_numeric_storage=binding.dynamic_numeric['storage_semantics'])
        if (method.kind == 'CXXConstructorDecl' and len(method.parameters) == 2) or method.name == 'Resize':
            row.update(kind='semantic_adapter', initialization_policy='zero_initialize_new_numeric_elements_after_original_native_operation')
    if binding.exception_storage:
        row['exception_storage_guard'] = 'actions_arguments_outputs_and_native_temporary_destruction'
    if binding.exception_cstring:
        row.update(exception_cstring=binding.exception_cstring,
                   native_result_policy='independent_UTF8_copy_under_exception_storage_guard')
    if binding.overload_aliases:
        row['managed_overload_aliases'] = [{'arity': arity, **value} for arity, value in sorted(binding.overload_aliases.items())]
    if binding.native_default_expressions:
        row['explicit_native_default_expressions'] = binding.native_default_expressions
    if binding.fixed_array_arguments:
        row['fixed_array_arguments']=binding.fixed_array_arguments
    if binding.call_borrowed_transients:
        row.update(call_borrowed_transients=binding.call_borrowed_transients,
                   native_parameter_policy=('local_Handle_pin_original_reference_call_only_auto_D179'
                                            if binding.call_borrowed_transients['lifetime'].startswith('auto_')
                                            else 'local_Handle_pin_original_const_reference_call_only'))
        if binding.call_borrowed_transients['lifetime'] == 'copy_constructor_owned_result_no_source_reference_escape':
            row['native_result_policy'] = 'independent_Handle_of_original_native_copy_constructor'
    if binding.assignment_copy:
        row['native_result_policy'] = binding.assignment_copy['policy']
    if binding.string_view_arguments:
        row['string_view_arguments'] = {'indexes': binding.string_view_arguments, 'policy': 'call_scoped_view_of_managed_string_D179'}
    if binding.string_view_return:
        row['native_result_policy'] = 'independent_string_copy_of_returned_view_D179'
    if binding.borrowed_result:
        row['borrowed_view_result'] = 'registered_with_receiver_proxy_invalidated_on_receiver_dispose_D179'
    if binding.borrowed_factory:
        row['borrowed_view_factory'] = {'owners': binding.borrowed_factory, 'managed_name': 'Create',
                                        'policy': 'registered_with_argument_proxies_invalidated_on_their_dispose_D179'}
    if binding.retained_shares or binding.retained_parents:
        row['retained_arguments'] = {'shared_copies': binding.retained_shares or [], 'parents': binding.retained_parents or [],
                                     'policy': 'held_by_receiver_proxy_D179'}
    if (binding.inherited_parents or binding.result_owners or binding.transferred or binding.result_share
            or binding.dependent_arguments or binding.holding_arguments):
        from .kept_references import POLICY as KEPT_POLICY
        row['kept_references'] = {'inherited': binding.inherited_parents or [], 'result_owners': binding.result_owners or [],
                                  'transferred': binding.transferred or [], 'result_holds_receiver': binding.result_share,
                                  'arguments_depend_on_receiver': binding.dependent_arguments or [],
                                  'arguments_hold_receiver': binding.holding_arguments or [], 'policy': KEPT_POLICY}
    if binding.raw_pointers:
        row['raw_pointers'] = {'parameters': [{'index': i, **{k: v for k, v in r.items()}} for i, r in sorted(binding.raw_pointers.items())],
                               'policy': raw_pointers.POLICY}
    if binding.raw_pointer_return or binding.raw_address_field or binding.field_address:
        row['native_result_policy'] = 'address_only_' + raw_pointers.POLICY
    if binding.rvalue_copies:
        row['rvalue_copies'] = {'indexes': sorted(binding.rvalue_copies), 'policy': 'independent_temporary_copy_bound_to_rvalue_D179'}
    if binding.adopted_copies:
        from .adopted_copies import POLICY as ADOPTED_POLICY
        row['adopted_copies'] = {'indexes': binding.adopted_copies, 'policy': ADOPTED_POLICY}
    if binding.utf16_arguments:
        row['utf16_arguments'] = {'indexes': binding.utf16_arguments,
                                  'policy': 'call_scoped_utf16_temporary_from_utf8_D179'}
    if binding.utf16_return:
        row['native_result_policy'] = 'independent_UTF8_snapshot_of_UTF16_result_D179'
    if binding.transient_reference_return:
        row.update(transient_reference_return=binding.transient_reference_return,
                   native_result_policy=binding.transient_reference_return['policy'])
    if binding.reviewed_inputs:
        row['reviewed_inputs'] = [{key: value[key] for key in ('index', 'name', 'category', 'policy', 'managed_type')}
                                  for value in binding.reviewed_inputs]
    if binding.scalar_reference:
        row['scalar_reference_return'] = binding.scalar_reference
    if binding.value_reference:
        row['value_reference_return'] = binding.value_reference
    if binding.value_reference_pending:
        row['value_reference_assignment_pending'] = binding.value_reference_pending
    if binding.handle_reference:
        row['handle_reference_return'] = binding.handle_reference
    if binding.mutable_view:
        row['mutable_view_return'] = binding.mutable_view
    if binding.omitted_default_parameters:
        row['omitted_default_parameters'] = binding.omitted_default_parameters
    return row


def emit(workspace: Path, config: dict, discovery: dict, index: dict, output: Path) -> dict:
    if index["status"] != "indexed_not_generated_or_compiled":
        raise ValueError("A successful, complete AST index is required.")
    from .persistent_templates import reject_unqualified_projections
    from .persistent_admission import qualify as qualify_persistent
    persistent = qualify_persistent(workspace, index, discovery, config)
    reject_unqualified_projections(index, persistent['records'])
    from .owned_cstrings import qualify as qualify_owned_cstrings
    owned_cstrings = qualify_owned_cstrings(index, discovery, config)
    from .literal_cstrings import qualify as qualify_literal_cstrings
    literal_cstrings = qualify_literal_cstrings(index, discovery, config)
    if owned_cstrings.keys() & literal_cstrings.keys():
        raise ValueError('Literal and owned-field CString source contracts overlap')
    owned_cstrings.update(literal_cstrings)
    descriptor_strings = qualify_descriptor_strings(index,discovery,config)
    if owned_cstrings.keys() & descriptor_strings.keys():
        raise ValueError('Descriptor-owned strings overlap an existing source contract')
    owned_cstrings.update(descriptor_strings)
    from .stream_aliases import qualify as qualify_stream_aliases
    stream_aliases=qualify_stream_aliases(index,discovery,config)
    from .stream_arguments import qualify as qualify_stream_arguments
    stream_arguments=qualify_stream_arguments(index,discovery,config)
    step_streams = qualify_step_streams(index, discovery, config)
    persistence_callbacks = qualify_persistence_callbacks(index, discovery, config)
    from .concrete_templates import qualify as qualify_concrete_templates
    concrete_contracts = qualify_concrete_templates(index, discovery, config)
    external_bases = qualify_support_bases(index, config)
    index = normalize_index_types(index)
    from .alias_instances import size_container_spellings
    size_container_spellings({row['qualified_name']: row for row in index['records']}, config['rid'])
    index['records'] += external_bases
    assign_type_owners(index, config)
    from .shape_set_streams import qualify as qualify_shape_set_streams
    shape_set_streams = qualify_shape_set_streams(index, discovery, config)
    if stream_arguments.keys() & shape_set_streams.keys():
        raise ValueError('Stream call graph and native-dispatch source families overlap')
    stream_arguments.update(shape_set_streams)
    if stream_arguments.keys() & step_streams.keys():
        raise ValueError('STEP stream source family overlaps an existing stream contract')
    stream_arguments.update(step_streams)
    exception_origin_contract = qualify_exception_origin(index, discovery, config)
    feature_form_contract = qualify_feature_form_state(index, discovery, config)
    surface_property_contract = qualify_surface_properties(index, discovery, config)
    runtime_version_contract = qualify_runtime_version(index, discovery, config)
    reviewed_member_template_contracts = qualify_reviewed_member_templates(index, discovery, config)
    config = {**config, 'qualified_value_reference_contracts': value_reference_contracts(index, discovery, config)}
    callback_contracts = qualify_scoped_callbacks(index, discovery, config)
    callback_support = prepare_scoped_callbacks(workspace, output, config, callback_contracts)
    if persistence_callbacks:
        if not callback_contracts:
            raise ValueError('Persistence callbacks require the qualified shared scoped callback transport')
        persistence_support = prepare_persistence_callbacks(output, persistence_callbacks, config['namespace'])
        for category in ('native_headers', 'managed_sources'):
            callback_support[category] += persistence_support[category]
    evaluator_contracts = evaluator_callbacks.qualify(index, discovery, config)
    evaluator_owners = evaluator_callbacks.owners(evaluator_contracts)
    callback_support['managed_sources'] += evaluator_callbacks.prepare(workspace, output, config, evaluator_contracts)
    native_definitions = qualify_native_definitions(index, discovery, config['rid'])
    if config.get('production_toolchain'):
        unmeasured = [row['name'] for row in index['enums'] if not row.get('template') and not row.get('measured_abi')]
        if unmeasured:
            raise ValueError('Production enum ABI measurements are missing: ' + ', '.join(unmeasured))
    records = [Record.from_json(value) for value in index["records"]]
    owned_storage_contracts=qualify_owned_storage(index,discovery,config)
    inline_storage_contracts=qualify_inline_template_storage(index,discovery,config)
    semantic_contracts=qualify_unsigned_abs(index,discovery,config)
    iterator_contracts = qualify_owned_iterators(index, discovery, config)
    from .style_values import qualify as qualify_style_values
    style_contracts = qualify_style_values(index, discovery, config)
    if (any(row.get('category') == 'owning_mesh_iterator' for row in iterator_contracts)
            and 'XCAFPrs_Style' not in {row['type'] for row in style_contracts}):
        raise ValueError('Owning mesh iterators require the qualified independent style owner contract')
    exception_contracts = qualify_exception_storage(index, discovery, config)
    exception_types = {row['type'] for row in exception_contracts}
    assignment_copy_contracts = qualify_assignment_copies(index, discovery, config)
    config = {**config, 'qualified_owned_iterators': {row['type'] for row in iterator_contracts},
              'retained_value_owners': {**config.get('retained_value_owners', {}),
                                       **{row['type']: 'owning_Handle_iterator_value' for row in iterator_contracts},
                                       **{row['type']: 'retained_presentation_value' for row in style_contracts},
                                       **{name: 'serialized_exception_value' for name in exception_types}},
              'qualified_value_copy_factories': {row['type']: row['copy_factory'] for row in style_contracts + iterator_contracts if row.get('copy_factory')},
              'qualified_cursor_constructor_factories': {row['type']: row['constructor_factory'] for row in iterator_contracts if row.get('constructor_factory')},
              'qualified_exception_storage': exception_types,
              'qualified_assignment_copies': set(assignment_copy_contracts)}
    from . import kept_references
    kept = kept_references.load(workspace, config)
    policy = Policy({**config,'uncopyable_types': kept.uncopyable if kept else {},
                     'qualified_owned_storage':{row['type'] for row in owned_storage_contracts},
                     'qualified_inline_template_storage':{row['type'] for row in inline_storage_contracts},
                     'qualified_semantic_adapters':{(row['type'],row['signature']):row for row in semantic_contracts}}, records, index["enums"])
    policy.kept_references = kept
    if kept:
        kept.used.update(('uncopyable', name) for name in kept.uncopyable if name in policy.records)
    for record in records if kept else ():
        record.copy_shares_addresses = kept.shares_addresses(policy, record.qualified_name)
        record.handed_over = record.qualified_name in kept.transferred_types
    policy.exception_storage_types = exception_types | ({'std::exception'} if external_bases else set())
    policy.exception_cstrings = qualify_exception_cstrings(index, discovery, config, exception_contracts)
    policy.native_default_arguments = qualify_overload_defaults(index, discovery, config)
    policy.fixed_array_arguments=qualify_fixed_arrays(index,discovery,config)
    policy.call_borrowed_transients = qualify_call_borrowed_transients(index, discovery, config)
    policy.assignment_copies = assignment_copy_contracts
    policy.reviewed_inputs = qualify_reviewed_inputs(index, discovery, config)
    policy.implicit_transient_copies = qualify_implicit_transient_copies(index, discovery, config)
    policy.fixed_array_types={'OCCTBinding::'+r['proxy'] for c in policy.fixed_array_arguments.values() for r in c['parameters']}
    buffer_contracts=qualify_buffer_views(index,discovery,config)
    buffer_contracts+=qualify_inline_template_views(index,discovery,config)
    policy.buffer_views={(row['type'],row['signature']):row for row in buffer_contracts}
    argument_contracts=qualify_argument_vectors(index,discovery,config)
    policy.argument_vectors={(row['type'],row['signature']):row for row in argument_contracts}
    policy.transient_bridges = qualify_transient_bridges(policy, discovery, config)
    policy.immutable_cstrings = qualify_immutable_strings(index, discovery, config)
    policy.owned_cstrings = owned_cstrings
    policy.stream_aliases = stream_aliases
    policy.stream_arguments = stream_arguments
    from .retained_cstrings import qualify as qualify_retained_cstrings
    policy.retained_cstrings = qualify_retained_cstrings(policy, discovery, config)
    policy.iterator_guards = {(row['type'], guard['signature']): guard for row in iterator_contracts for guard in row['guards']}
    allocator_contracts = qualify_allocator_storage(policy, discovery, config)
    policy.allocator_lease_types = {row['type'] for row in allocator_contracts}
    allocator_operations = qualify_allocator_operations(policy, config)
    allocator_operation_slots = {(row['record'].qualified_name, method.signature)
                                 for row in allocator_operations for method in row['methods'].values()}
    allocation_contracts = qualify_raw_allocations(policy, discovery, config)
    typed_iterators = type_list_iterators(policy) if config.get('auto_base_views') else []
    policy.containers = discover_instances(policy, index)
    typed_list_iterators = confirm_list_iterators(policy, typed_iterators) if config.get('auto_base_views') else []
    container_base_types = policy.admit_container_bases() if config.get('auto_container_bases') else []
    manual_contracts = qualify_manual_lifetimes(policy, discovery, config)
    manual_slots = {(row['record'].qualified_name, method.signature)
                    for row in manual_contracts for method in row['methods'].values()}
    policy.manual_lifetime_types = {row['record'].qualified_name for row in manual_contracts}
    allocation_slots = {(row['record'].qualified_name, method.signature)
                        for row in allocation_contracts for method in row['methods'].values()}
    for borrowed_name in getattr(policy, 'borrowing_types', set()):
        policy.records[borrowed_name].borrowed_view = True
    lock = json.loads((workspace / config["source_lock"]).read_text(encoding="utf-8-sig"))
    validate_version(config, lock)
    if config.get("production_toolchain"):
        production_toolchain = config["production_toolchain"]
        if production_toolchain["identity"]["rid"] != config["rid"]:
            raise ValueError("Production toolchain RID differs from generation configuration.")
        from .frameworks import package_frameworks
        abi_inputs = {"framework": config["framework"], "frameworks": list(package_frameworks(config)), "rid": config["rid"],
                      "toolchain_fingerprint": production_toolchain["fingerprint"],
                      "abi": production_toolchain["identity"]["abi"]}
    else:
        # Legacy/source fixtures retain the historical Windows identity; product
        # build entry points require a separately captured production lock.
        if config["rid"] != lock["rid"]:
            raise ValueError("A separate production toolchain identity is required for this RID.")
        abi_inputs = {key: lock[key] for key in ("framework", "rid", "configuration", "cpp_standard", "crt", "msvc_tools", "msvc_compiler", "windows_sdk")}
    abi_inputs["sources"] = [{"id": source["id"], "version": source["version"], "commit": source.get("commit")} for source in lock["downloads"] if source["id"] in ("occt", "swig")]
    abi_inputs["wrapper_version"] = config["wrapper_version"]
    from .source_overrides import identity as source_override_identity
    source_overrides = source_override_identity(workspace, config)
    if source_overrides:
        abi_inputs['occt_source_override_fingerprint'] = source_overrides['fingerprint']
    if persistent['report']:
        abi_inputs['persistent_owner_protocol'] = persistent['report']['source_contract']
    if config.get("occt_feature_inputs"):
        abi_inputs["occt_feature_fingerprint"] = config["occt_feature_inputs"]["fingerprint"]
    if config.get("source_fingerprint"):
        abi_inputs["wrapper_source_fingerprint"] = config["source_fingerprint"]
    abi = hashlib.sha256(json.dumps(abi_inputs, sort_keys=True).encode("utf-8")).hexdigest().upper()
    by_name = policy.records
    module_graph = {module["name"]: set(module["depends_on"]) for module in discovery["modules"]}
    all_names = set(by_name) | set(policy.enums)
    accepted: dict[str, list[BindingMethod]] = {}
    static_facades: dict[str, list[BindingMethod]] = {}
    excluded: list[dict] = [{"kind": "type", "identity": name, "owner": by_name[name].module, "reason": reason} for name, reason in sorted(policy.excluded_types.items())]
    excluded += index.get('excluded_declarations', [])
    excluded += [{"kind": "enum", "identity": enum["name"], "owner": enum["module"], "reason": policy.excluded_enums[enum["name"]]} for enum in index["enums"] if enum["name"] in policy.excluded_enums]
    candidates = []

    referenced_types: dict[str, set[str]] = {name: set() for name in module_graph}

    def dependencies(module: str, spellings: list[str]):
        for spelling in spellings:
            if module != 'Foundation' and bare(spelling)==ARGUMENT_TYPE:
                module_graph[module].add('Foundation')
            if module != 'Foundation' and bare(spelling)=='OCCTBinding::Utf8Symbol':
                module_graph[module].add('Foundation')
            if module != 'Foundation' and bare(spelling) in ('OCCTBinding::NativeMemoryStream', raw_pointers.OBJECT):
                module_graph[module].add('Foundation')
            if module != 'Foundation' and bare(spelling) in policy.fixed_array_types:
                module_graph[module].add('Foundation')
            if module != 'Foundation' and spelling.startswith('OCCTBinding::BufferView<'):
                module_graph[module].add('Foundation')
            if module != 'Foundation' and bare(spelling) == 'std::string' and '&' in spelling and 'const' not in spelling:
                module_graph[module].add('Foundation')
            container = policy.container(spelling)
            if container and container.module != module:
                module_graph[module].add(container.module)
            for dependency in references(spelling, all_names):
                referenced_types[module].add(dependency)
                owner = by_name[dependency].module if dependency in by_name else policy.enums[dependency]["module"]
                if owner != module:
                    module_graph[module].add(owner)

    for record in records:
        if record.support_kind:
            accepted[record.qualified_name] = []
            continue  # External base/cast support is not an OCCT API inventory.
        native_methods = policy.visible_methods(record) if record.transient else policy.declared_methods(record)
        field_bindings = policy.field_methods(record)
        methods = [*native_methods, *[binding.method for binding in field_bindings]]
        fields_by_signature = {binding.method.signature: binding for binding in field_bindings}
        type_reason = policy.excluded_types.get(record.qualified_name)
        if not type_reason:
            accepted[record.qualified_name] = []
        described_fields = {item.name for item in record.field_declarations}
        for field in record.fields:
            if field in described_fields:
                continue
            excluded.append({"kind": "field", "identity": record.qualified_name + "::" + field, "owner": record.module,
                             "reason": type_reason or "field declaration type/expressions are absent from this index; fresh Clang indexing is required"})
        for method in methods:
            if method.access != "public" or method.kind == "CXXDestructorDecl":
                continue
            candidates.append({"owner": record.module, "receiver": record.qualified_name, "signature": method.signature})
            if ((record.qualified_name, method.signature) in allocation_slots
                    or (record.qualified_name, method.signature) in manual_slots
                    or (record.qualified_name, method.signature) in allocator_operation_slots):
                continue  # Emitted as a traced raw-storage action, not an object method.
            static_only = bool(type_reason and method.static and policy.can_static_facade(record))
            if type_reason and not static_only:
                # Whatever keeps the type out, a body that exists in no header and no installed
                # library cannot be called by any C++ program either.
                unlinkable = (method.linkage == 'missing_native_definition' and not method.template and not record.template and not record.concrete_template
                              and not method.field_name)
                excluded.append({"kind": "method", "identity": method.signature, "receiver": record.qualified_name, "owner": record.module,
                                 "reason": 'declaration has no visible definition, virtual dispatch, or installed native export'
                                 if unlinkable else "owning type excluded: " + type_reason})
                continue
            binding = fields_by_signature.get(method.signature) or policy.method(record, method)
            if binding.reason:
                excluded.append({"kind": "method", "identity": method.signature, "receiver": record.qualified_name, "owner": record.module, "reason": binding.reason})
                continue
            if binding.omitted_default_parameters:
                from .default_scalar_pointers import unresolved_form
                excluded.append(unresolved_form(binding, record.module, record.qualified_name))
            target = static_facades.setdefault(record.qualified_name, []) if static_only else accepted[record.qualified_name]
            target.append(binding)
        if not type_reason:
            accepted[record.qualified_name] = select(accepted[record.qualified_name], record.module, record.qualified_name, config["rid"], excluded, record.transient, policy.enums)
            for binding in accepted[record.qualified_name]:
                for parameters in alternatives(binding):
                    dependencies(record.module, [binding.result, *(p.type for p in parameters)])
            dependencies(record.module, [*record.bases, *getattr(record, 'handle_bases', [])])
            # A Handle proxy converts to every transient ancestor. An indirect ancestor that is a
            # template instance or nested type is spelled through its native alias, which this
            # bridge only declares for referenced headers.
            referenced_types[record.module].update(name for name in policy.transient_ancestors(record)
                                                   if '<' in name or by_name[name].nested)
        elif record.qualified_name in static_facades:
            bindings = select(static_facades[record.qualified_name], record.module, record.qualified_name,
                              config['rid'], excluded, enums=policy.enums)
            if bindings:
                static_facades[record.qualified_name] = bindings
                for binding in bindings:
                    for parameters in alternatives(binding):
                        dependencies(record.module, [binding.result, *(p.type for p in parameters)])
            else:
                del static_facades[record.qualified_name]
    for container in policy.containers.values():
        dependencies(container.module, container.dependencies)
        if container.backing:
            dependencies(container.module, [container.backing, "opencascade::handle<Standard_Transient>"])
        if container.module != "Foundation":
            module_graph[container.module].add("Foundation")
    for contract in allocation_contracts:
        if contract['record'].module != 'Foundation':
            module_graph[contract['record'].module].add('Foundation')
    for contract in manual_contracts:
        if contract['record'].module != 'Foundation':
            module_graph[contract['record'].module].add('Foundation')
    for contract in reviewed_member_template_contracts:
        dependencies(contract['module'], contract.get('dependencies', []))
    scope_bindings = {}
    for scope in index["scopes"]:
        bindings = []
        for raw in scope["methods"]:
            method = Method(**{**raw, "parameters": [Parameter(**p) for p in raw["parameters"]]})
            candidates.append({"owner": scope["module"], "receiver": scope["name"], "signature": method.signature})
            binding = policy.method(None, method)
            if not binding.reason:
                bindings.append(binding)
                if binding.omitted_default_parameters:
                    from .default_scalar_pointers import unresolved_form
                    excluded.append(unresolved_form(binding, scope['module'], scope['name']))
            else:
                excluded.append({"kind": "function", "identity": method.signature, "receiver": scope["name"], "owner": scope["module"], "reason": binding.reason})
        bindings = select(bindings, scope["module"], scope["name"], config["rid"], excluded, enums=policy.enums)
        scope_bindings[(scope["module"], scope["name"])] = bindings
        for binding in bindings:
            for parameters in alternatives(binding):
                dependencies(scope["module"], [binding.result, *(p.type for p in parameters)])
    exact_type_contract = qualify_native_type_queries(policy, discovery, config, accepted)
    policy.exact_native_query_types = {row['native_type'] for row in exact_type_contract['types']} if exact_type_contract else set()
    validate_managed_names([
        *((name, 'scoped persistence support ' + name) for name in
          ('PersistenceCallbackState','PersistenceXmlNode','OCAFPersistenceFactory','XDEPersistenceFactory',
           'PersistenceCallbacks','XdePersistenceCallbacks') if persistence_callbacks),
        *((surface_property_contract['managed_type'], 'original owning surface property alias') for _ in [0] if surface_property_contract),
        *(('BRepFeatFormState', 'feature form protected-state snapshots') for _ in [0] if feature_form_contract),
        *((name, 'scoped callback support ' + name) for name in
          ['ScopedCallbackRegistration', 'ScopedCallbackRegistration`1', 'ScopedCallbackScope',
           'ScopedCallbackTransport', 'ScopedShapeUpgradeFactory', 'ShapeUpgradeCallbacks',
           *(row['type'] + 'CallbackState' for row in callback_contracts)] if callback_contracts),
        *((name, 'evaluator callback support ' + name) for name in evaluator_owners),
        ('Utf8String', 'support OCCTBinding::Utf8String'),
        ('Utf8Arguments', 'support OCCTBinding::Utf8Arguments'),
        *(('Utf8Symbol', 'support OCCTBinding::Utf8Symbol') for _ in [0] if config.get('retained_cstring_inputs')),
        *((name,'support OCCTBinding::'+name) for name in ('NativeMemoryStream', 'NativeObject') if config.get('native_memory_streams')),
        *((name, 'support OCCTBinding::' + native) for name, native in
          (('NativeStorage', 'RawStorage'), ('NativeStorageKind', 'RawStorageKind')) if allocation_contracts or allocator_operations),
        *((allocation_name(row['record']), 'allocation facade ' + row['record'].qualified_name) for row in allocation_contracts),
        *((allocator_operation_name(row['record']), 'allocator operations '+row['record'].qualified_name) for row in allocator_operations),
        *(('NativeTransientLifetime', 'support OCCTBinding::ManualLifetime') for _ in [0] if manual_contracts),
        *(('NativeAllocator', 'support OCCTBinding::AllocatorLease') for _ in [0] if allocator_contracts),
        *((manual_name(row['record']), 'manual lifetime facade ' + row['record'].qualified_name) for row in manual_contracts),
        *((name,'support OCCTBinding::BufferView<'+element+'>') for element,name in VIEW_TYPES.items()),
        *((name,'support OCCTBinding::'+name) for name in FIXED_ARRAY_SHAPES.values() if policy.fixed_array_arguments),
        *((('Handle_' if by_name[name].transient else '') + identifier(name), name) for name in accepted),
        *((identifier(name), 'static facade ' + name) for name in static_facades),
        *((identifier(name), name) for name in policy.enums),
        *((value.name, value.binding_type) for value in policy.containers.values()),
        *((identifier(name) + 'Functions' if name else f'OCCT{module}Functions', 'namespace ' + module + ':' + name)
          for (module, name), bindings in scope_bindings.items() if bindings),
    ])
    # Never hide a type cycle by duplicating a generated C# class.
    module_order = topological_order(module_graph)
    required = None
    if config.get("required_surface"):
        required = inspect_required(read_json(confined(workspace, config["required_surface"])), policy, accepted, scope_bindings, index["enums"], static_facades)
        write_json(output / "required-surface.json", required)
        if required["status"] != "required_inputs_admitted":
            write_json(output / "excluded-apis.json", {"status": "required_inputs_missing", "excluded": excluded})
            raise ValueError("Required product capabilities are absent after binding policy; see required-surface.json and excluded-apis.json.")
    module_config = {module["name"]: module for module in discovery["modules"]}
    # Reserve real inherited/native setter names as well as the actual emitted
    # managed names. A helper must not shadow an existing SetX implementation.
    config['scalar_reference_reserved_names'] = {
        record.qualified_name: sorted({method.name for method in policy.visible_methods(record)})
        for record in records if any(binding.scalar_reference for binding in accepted.get(record.qualified_name, []))}
    config['reference_helper_reserved_names'] = {
        record.qualified_name: sorted({method.name for method in policy.visible_methods(record)})
        for record in records if any(
            binding.scalar_reference or binding.value_reference or binding.handle_reference or binding.mutable_view
            for binding in accepted.get(record.qualified_name, []))}
    inherited_signatures = {}

    def value_signatures(name):
        if name in inherited_signatures:
            return inherited_signatures[name]
        record = by_name[name]
        result = set()
        for base in record.bases:
            if base in accepted:
                result.update(value_signatures(base))
        for binding in accepted[name]:
            if binding.method.kind != 'CXXConstructorDecl':
                result.update((named_variant(binding, parameters).name, *(managed_parameter(p.type, config['rid'], policy.enums) for p in parameters))
                              for parameters in alternatives(binding))
                if binding.method.field_extents:
                    result.add((extent_name(binding.method.field_name), 'int'))
        for rows in scalar_assignments(accepted[name], config['rid'], policy.enums,
                                       config['scalar_reference_reserved_names'].get(name, [])).values():
            for row in rows:
                result.add((row['name'], *(managed_parameter(p.type, config['rid'], policy.enums) for p in row['parameters'])))
        for rows in value_assignments(accepted[name], config['rid'], policy.enums,
                                      [method.name for method in record.methods]).values():
            for row in rows:
                result.add((row['name'], *(managed_parameter(p.type, config['rid'], policy.enums) for p in row['parameters'])))
        helper_reserved = config['reference_helper_reserved_names'].get(name, [method.name for method in record.methods])
        for rows in handle_assignments(accepted[name], config['rid'], policy.enums, helper_reserved).values():
            for row in rows:
                result.add((row['name'], *(managed_parameter(p.type, config['rid'], policy.enums) for p in row['parameters'])))
        for rows in mutable_views(accepted[name], config['rid'], policy.enums, helper_reserved).values():
            for row in rows:
                result.add((row['name'], *(managed_parameter(p.type, config['rid'], policy.enums) for p in row['parameters'])))
        for contract in reviewed_member_template_contracts:
            if contract['type'] == name:
                result.add((contract['managed_name'], *(managed_parameter(p['type'], config['rid'], policy.enums) for p in contract['parameters'])))
        if config.get('bounded_stream_captures'):
            for rows in bounded_captures(accepted[name], config['rid'], policy.enums,
                                         [method.name for method in record.methods]).values():
                for row in rows:
                    result.add((row['name'], *(managed_parameter(p.type, config['rid'], policy.enums) for p in row['parameters'])))
        inherited_signatures[name] = result
        return result
    generated_modules: list[dict] = []
    support: list[dict] = []
    policy.base_views = viewable(policy, accepted) if config.get('auto_base_views') else set()
    view_owners={record.qualified_name for record in records if any(binding.buffer_view for binding in accepted.get(record.qualified_name,[]))}
    persistent_header = None
    if persistent['header']:
        if any(row['include'] == 'OCCTPersistentOwners.hxx' for row in discovery['headers']):
            raise ValueError('Generated persistent owner header collides with an upstream header')
        path = output / 'native-includes' / 'OCCTPersistentOwners.hxx'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(persistent['header'], encoding='utf-8')
        persistent_header = {'path': str(path.resolve()), 'sha256': sha256(path)}
    for module_name in module_order:
        module = module_config[module_name]
        if module.get("meta_package"):
            continue
        selected = [r for r in records if r.module == module_name and r.qualified_name in accepted]
        static_selected = [r for r in records if r.module == module_name and r.qualified_name in static_facades]
        raw_selected = [row for row in allocation_contracts if row['record'].module == module_name]
        manual_selected = [row for row in manual_contracts if row['record'].module == module_name]
        module_headers = sorted({r.header for r in [*selected, *static_selected]} | {e["header"] for e in index["enums"] if e["module"] == module_name} | {h for s in index["scopes"] if s["module"] == module_name for h in s["headers"]})
        module_headers = sorted(set(module_headers) | {policy.records[c.hasher].header for c in policy.containers.values() if c.module == module_name and c.hasher})
        module_headers = sorted(set(module_headers) | {row['record'].header for row in raw_selected})
        if module_name in ('OCAF','XDE') and persistence_callbacks:
            module_headers = sorted(set(module_headers) | set(persistence_support_headers))
        # %import supplies SWIG declarations, but its %{ #includes %} are not
        # emitted into this bridge. Value copies and Handle conversions need
        # complete native definitions of referenced cross-module types.
        module_headers = sorted(set(module_headers) | {
            by_name[name].header if name in by_name else policy.enums[name]["header"]
            for name in referenced_types[module_name]})
        from .style_values import required_headers as style_headers, native_traits as style_native_traits
        from .owned_iterators import required_headers as iterator_headers
        # Both families can add headers requiring traits from the other family.
        # Close the union before emitting either set, including imported values.
        while True:
            closed = sorted(iterator_headers(iterator_contracts, style_headers(style_contracts, module_headers)))
            if closed == module_headers:
                break
            module_headers = closed
        lines = [f"%module OCCT{module_name}", '%include "common/AutoSafety.i"', '%include "common/Handle.i"', '%include "common/Utf8.i"', '%include "common/Scalars.i"', '%include "common/Containers.i"', *(['%include "common/AssignedCopies.i"'] if policy.assignment_copies else []),
                 *(['%include "common/ReviewedInputs.i"'] if any(policy.reviewed_inputs.values()) else []), "%{", "#include <sstream>"]
        if exact_type_contract:
            lines.append('#include <typeinfo>')
        if stream_aliases or stream_arguments:lines.append('#include <Standard_ProgramError.hxx>')
        if config.get('native_memory_streams'):lines.append('#include "MemoryStreams.hxx"')
        if config.get('bounded_stream_captures'):lines.append('#include "BoundedStreams.hxx"')
        if shape_set_streams and 'TopTools_ShapeSet.hxx' in module_headers:
            lines.append('#include "BindingShapeSetStreams.hxx"')
        if step_streams and module_name == 'STEP':
            lines.append('#include "BindingStepStreams.hxx"')
        policy_name = owner_policy(module_name, module_graph)
        lines += ['#include "BindingOwners.hxx"']
        if policy.assignment_copies:
            lines += ['#include "BindingAssignedCopy.hxx"']
        # Foundation's RawStorage.i owns the SWIG declarations; %import does not
        # emit its %{ #include %}, so every bridge with its own raw allocation or
        # allocator facades needs the exported native declarations directly.
        if raw_selected or any(row['record'].module == module_name for row in allocator_operations):
            lines += ['#include "BindingRawStorage.hxx"']
        if config.get('retained_cstring_inputs'):
            lines += ['#include "Utf8Symbols.hxx"']
        lines += evaluator_callbacks.includes(evaluator_contracts, module_name)
        if policy.fixed_array_arguments:
            lines+=['#include "BindingFixedArrays.hxx"']
        if any(binding.method.template_specialization or binding.dynamic_numeric for record in selected for binding in accepted[record.qualified_name]):
            lines += ['#include "BindingNumericConversions.hxx"']
        if policy_name == "OCCTBinding::OcafOwnerPolicy":
            if persistent_header:
                lines += ['#define OCCT_BINDING_PERSISTENT_OWNER_HEADER "OCCTPersistentOwners.hxx"']
            lines += ['#include "OcafBindingOwners.hxx"']
            if persistent_header:
                lines += ['#undef OCCT_BINDING_PERSISTENT_OWNER_HEADER']
        lines += [f"#include <{header}>" for header in ordered_headers(module_headers, prerequisites(config, discovery))]
        if any(binding.reviewed_inputs for record in selected for binding in accepted[record.qualified_name]) or any(
                binding.reviewed_inputs for record in static_selected for binding in static_facades[record.qualified_name]):
            lines.append('#include "BindingReviewedInputs.hxx"')
        if module_name == 'Geometry' and surface_property_contract:
            lines.append('#include <GeomLProp_SLProps.hxx>')
        if module_name == 'Foundation' and runtime_version_contract:
            lines.append('#include <Standard_VersionInfo.hxx>')
        lifetime_names={row.qualified_name for row in selected}|referenced_types[module_name]
        lines.append('// OCCTWRAPPER_NESTED_NATIVE_ALIASES')
        if any(row['header'] in module_headers for row in style_contracts) and policy_name != 'OCCTBinding::OcafOwnerPolicy':
            raise ValueError('Presentation values require an OCAF-capable module owner policy')
        lines += iterator_native_traits(iterator_contracts, module_headers)
        document_traits = any(row.get('category') == 'document_cursor' and row['type'] == 'TDF_ChildIterator'
                              and row['header'] in module_headers for row in iterator_contracts)
        if document_traits and policy_name != 'OCCTBinding::OcafOwnerPolicy':
            raise ValueError('Document cursors require an OCAF-capable module owner policy')
        lines += style_native_traits(style_contracts, module_headers, document_cursor_traits=document_traits)
        lines += manual_native_traits(manual_contracts, module_headers)
        lines += view_lifetime_traits(by_name,view_owners,[by_name[name] for name in sorted(lifetime_names) if name in by_name])
        lines += exception_native_wrappers(lifetime_names & exception_types)
        lines += ["%}", f'%inline %{{ std::string OcctWrapperAbiFingerprint() {{ return "{abi}"; }} %}}', "%nodefaultctor;", "%nodefaultdtor;"]
        if policy.assignment_copies:
            # Typemaps must precede every helper returning the carrier, which can
            # be declared before the value record in this or a dependent module.
            reachable, pending = set(), [module_name]
            while pending:
                current = pending.pop()
                if current not in reachable:
                    reachable.add(current)
                    pending.extend(module_graph[current])
            for type_name, row in sorted(policy.assignment_copies.items()):
                if row['module'] in reachable:
                    lines.append(assigned_copy_typemaps(type_name, owner_policy(row['module'], module_graph),
                                                        type_name in config.get('retained_value_owners', {})))
        if module_name == 'Foundation' and runtime_version_contract:
            lines += runtime_version_interface()
        if exception_contracts:
            lines.append('%include "common/ExceptionStorage.i"')
        if module_name == 'Foundation':
            lines.append('%include "common/MutableUtf8String.i"')
            lines.append('%include "common/BufferViews.i"')
            lines.append('%include "common/ArgumentVectors.i"')
            if config.get('native_memory_streams'):lines.append('%include "common/MemoryStreams.i"')
            if callback_contracts: lines.append('%include "common/ScopedCallbacks.i"')
            if config.get('retained_cstring_inputs'):
                lines.append('%include "common/Utf8Symbols.i"')
            if policy.fixed_array_arguments:
                lines.append('%include "common/FixedArrays.i"')
            if allocation_contracts or allocator_operations:
                lines.append('%include "common/RawStorage.i"')
            if allocator_contracts:
                lines.append(registry_typemaps('OCCTBinding::AllocatorLease', 'OCCTBinding::DefaultOwnerPolicy', 'AllocatorLease'))
                lines.append('%include "common/AllocatorLease.i"')
            if manual_contracts:
                lines.append(registry_typemaps('OCCTBinding::ManualLifetime', 'OCCTBinding::DefaultOwnerPolicy', 'ManualLifetime'))
                lines.append('%include "common/ManualLifetime.i"')
        for dependency in module_order:
            if dependency in module_graph[module_name] and not module_config[dependency].get("meta_package"):
                lines.append(f'%import "{dependency}.i"')
        # C# generation flattens C++ namespaces. Preserve the qualified native
        # identity in the managed name before SWIG sees any forward declaration.
        for record in selected:
            if not record.transient and ("::" in record.qualified_name or record.concrete_template or record.qualified_name.startswith("Handle_")):
                lines.append(f"%rename({identifier(record.qualified_name)}) {record.qualified_name};")
        for enum in index["enums"]:
            if enum["module"] == module_name and enum["name"] in policy.enums and "::" in enum["name"]:
                lines.append(f"%rename({identifier(enum['name'])}) {enum['name']};")
        for record in selected:
            if not record.transient:
                lines.append(f'class {native_alias(record)};' if record.nested or record.concrete_template else scoped(record.qualified_name, f"class {record.name};"))
        for record in selected:
            if record.transient:
                lines.append(f'class {native_alias(record)};' if record.nested or record.concrete_template
                             or record.persistent_template and '<' in record.qualified_name
                             else scoped(record.qualified_name, f"class {record.name};"))
        for enum in index["enums"]:
            if enum["module"] != module_name:
                continue
            if enum["name"] not in policy.enums:
                continue
            lines += emit_enum(enum, config['rid'])
        class_graph = {r.qualified_name: {base for base in r.bases if base in accepted and by_name[base].module == module_name} for r in selected}
        for name in topological_order(class_graph):
            record = by_name[name]
            bindings = accepted[name]
            if record.support_kind:
                lines += emit_support_base(record)
            elif record.transient:
                lines += _handle(record, bindings, policy, support, policy_name)
            else:
                inherited = set().union(*(value_signatures(base) for base in record.bases if base in accepted))
                lines += _value(record, bindings, config, support, policy_name, inherited, policy.enums,
                                reviewed_member_templates=reviewed_member_template_contracts)
        for record in sorted(static_selected, key=lambda row: row.qualified_name):
            lines += _namespace({'name': record.qualified_name, 'module': module_name},
                                static_facades[record.qualified_name], support, static_owner=record,
                                bounded=config.get('bounded_stream_captures', False), rid=config['rid'], enums=policy.enums)
        for contract in sorted(raw_selected, key=lambda row: row['record'].qualified_name):
            lines += emit_raw_allocations(contract, support)
        for contract in sorted(allocator_operations, key=lambda row: row['record'].qualified_name):
            if contract['record'].module == module_name:
                lines += emit_allocator_operations(contract, support)
        for contract in sorted(manual_selected, key=lambda row: row['record'].qualified_name):
            lines += emit_manual_lifetimes(contract, support)
        containers = {name: value for name, value in policy.containers.items() if value.module == module_name}
        container_graph = {name: {container_key(item) for item in value.dependencies} & containers.keys() for name, value in containers.items()}
        for name in topological_order(container_graph):
            lines += emit_instance(containers[name], policy_name, policy.base_views)
        if module_name == 'Modeling' and callback_contracts:
            required_handles = {row['type'] for row in callback_contracts} | {row['geometry'] for row in callback_contracts}
            if not required_handles <= accepted.keys() or not any(value.name == 'Handle_NCollection_HSequence_double' for value in policy.containers.values()):
                raise ValueError('Scoped callbacks require their original tool/geometry/sequence Handle proxies')
            lines += scoped_callback_interface(callback_contracts)
        lines += evaluator_callbacks.interface(evaluator_contracts, module_name, accepted)
        if module_name == 'Modeling' and feature_form_contract:
            if ('BRepFeat_Form' not in accepted or not any(value.name == 'NCollection_List_TopoDS_Shape' for value in policy.containers.values())):
                raise ValueError('Feature form snapshots require the original Form and unique shape-list proxies')
            lines.append('%include "common/FeatureFormState.i"')
        if module_name == 'Geometry' and surface_property_contract:
            if not {'Geom_Surface', 'gp_Pnt', 'gp_Vec', 'gp_Dir'} <= accepted.keys():
                raise ValueError('Surface property alias requires original surface Handle and gp value proxies')
            lines += surface_property_interface(surface_property_contract)
        if module_name in ('OCAF', 'XDE') and persistence_callbacks:
            required_driver_types = {row['type'] for row in persistence_callbacks if row['owner'] == module_name}
            if not required_driver_types <= accepted.keys():
                raise ValueError('Persistence callback factories require existing original owning Handle proxies')
            lines += persistence_callback_interface(persistence_callbacks, module_name)
        if module_name == "Foundation":
            lines.append('#define OCCT_WRAPPER_EXPLICIT_STRING_TYPES 1')
            for string_type, marker in (('TCollection_ExtendedString', 'EXTENDED'), ('TCollection_AsciiString', 'ASCII')):
                if string_type in accepted and by_name[string_type].module == module_name:
                    lines.append('#define OCCT_WRAPPER_HAS_' + marker + '_STRING 1')
            lines.append('%include "common/Strings.i"')
            lines.append('%inline %{ void OcctWrapperBeginMemberTrace() { OCCTBinding::BeginMemberTrace(); } '
                         'std::string OcctWrapperEndMemberTrace() { return OCCTBinding::EndMemberTrace(); } %}')
        for scope in index["scopes"]:
            if scope["module"] == module_name:
                lines += _namespace(scope, scope_bindings[(scope["module"], scope["name"])], support,
                                    bounded=config.get('bounded_stream_captures', False), rid=config['rid'], enums=policy.enums)
        directory = output / "interfaces"
        directory.mkdir(parents=True, exist_ok=True)
        interface = directory / f"{module_name}.i"
        interface.write_text(lower_nested_records(lines, by_name, module_headers), encoding="utf-8", newline="\n")
        linked_toolkits = sorted(set(module["toolkits"]) | {h['toolkit'] for h in discovery['headers'] if h['include'] in module_headers})
        linked_toolkits = sorted(set(linked_toolkits) | {toolkit for record in selected for binding in accepted[record.qualified_name]
                                for toolkit in binding.method.native_toolkits} |
                                {toolkit for record in static_selected for binding in static_facades[record.qualified_name]
                                 for toolkit in binding.method.native_toolkits} |
                                {toolkit for scope in index["scopes"] if scope["module"] == module_name
                                 for binding in scope_bindings[(scope["module"], scope["name"])] for toolkit in binding.method.native_toolkits})
        linked_toolkits = [name for name in linked_toolkits if discovery.get('toolkit_kinds', {}).get(name, 'library') == 'library']
        generated_modules.append({"name": module_name, "interface": str(interface), "production": True, "namespace": config["namespace"], "bridge": f"OCCT.Wrapper.{module_name}.Native", "managed_project": f"managed/OCCT.Wrapper.{module_name}/OCCT.Wrapper.{module_name}.csproj", "depends_on": sorted(module_graph[module_name]), "toolkits": linked_toolkits})
        definitions = [row for row in native_definitions if row['module'] == module_name]
        if definitions:
            generated_modules[-1]['native_definitions'] = definitions
            generated_modules[-1]['native_exports'] = [row['link_symbol'] for definition in definitions for row in definition.get('link_exports', [])]
        if index.get('toolkit_flags'):
            generated_modules[-1]['native_compilation'] = bridge_compile_context(linked_toolkits, index['toolkit_flags'])
    native_records = [record for record in records if not record.support_kind]
    native_accepted = {name: bindings for name, bindings in accepted.items() if not by_name[name].support_kind}
    coverage = coverage_report(native_records, index["enums"], native_accepted, candidates, support, excluded, [module["name"] for module in generated_modules])
    field_member_ids = {}
    for row in support:
        if row.get('native_field'):
            field_member_ids.setdefault((row['receiver'], row['native_field']), []).append(row['member_id'])
    coverage['public_fields'] = [{'owner': record.module, 'type': record.qualified_name, 'name': name,
        'declaration': next((asdict(item) for item in record.field_declarations if item.name == name), None),
        'accessor_members': field_member_ids.get((record.qualified_name, name), [])}
        for record in native_records for name in record.fields]
    coverage['candidate_public_fields'] = len(coverage['public_fields'])
    coverage['emitted_static_facades'] = len(static_facades)
    write_json(output / "coverage.json", coverage)
    if kept:
        write_json(output / "kept-references.json", kept.report(policy))
        kept.finish(policy)
    unused_addresses = raw_pointers.unused_typed_addresses(policy)
    if unused_addresses:
        raise ValueError('Typed void pointer rules match no binding: ' + '; '.join(unused_addresses))
    policy._scopes_checked = index["scopes"]
    unused_object_arrays = raw_pointers.unused_object_array_pointers(policy)
    if unused_object_arrays:
        raise ValueError('Object array pointer rules match no binding: ' + '; '.join(unused_object_arrays))
    write_json(output / "excluded-apis.json", {"status": "binding_inputs_only", "excluded": excluded, "container_instances": policy.container_rejections})
    report = {
        "schema_version": 1, "status": "inputs_emitted_not_swig_generated_or_compiled",
        "strategy": "Clang AST -> normalized declarations and category adapters -> SWIG C# backend",
        "abi_fingerprint": abi, "abi_inputs": abi_inputs,
        "modules": generated_modules,
        "type_owners": {name: record.module for name, record in sorted(by_name.items()) if name in accepted},
        "static_class_owners": {name: by_name[name].module for name in sorted(static_facades)},
        "explicit_type_owner_overrides": config.get('type_owner_overrides', {}),
        "nested_record_adapters": {name: native_alias(record) for name, record in sorted(by_name.items())
                                   if record.nested and name in accepted},
        "persistent_template_adapters": {name: native_alias(record) for name, record in sorted(by_name.items())
                                         if record.persistent_template and '<' in name and name in accepted},
        "persistent_template_contract": persistent['report'],
        "persistent_template_owner_header": persistent_header,
        "concrete_template_adapters": {name: native_alias(record) for name, record in sorted(by_name.items())
                                       if record.concrete_template and name in accepted},
        "concrete_template_contracts": concrete_contracts,
        "external_support_bases": [{'type': row['qualified_name'], 'owner': row['module'], 'role': row['support_kind'], 'OCCT_denominator_addition': 0} for row in external_bases],
        "exception_storage_contracts": exception_contracts,
        "native_exception_origin_contract": exception_origin_contract,
        "feature_form_state_contract": feature_form_contract,
        "surface_property_contract": surface_property_contract,
        "exact_native_type_contract": exact_type_contract,
        "runtime_version_contract": runtime_version_contract,
        "step_stream_contracts": list(step_streams.values()),
        "persistence_callback_contracts": persistence_callbacks,
        "scoped_callback_contracts": callback_contracts,
        "scoped_callback_managed_contract": scoped_callback_managed_contract(callback_contracts, config['namespace']),
        "scoped_callback_support": callback_support,
        "evaluator_callback_contracts": evaluator_contracts,
        "shape_set_stream_contracts": shape_set_streams,
        "exception_cstring_contracts": [{'type': name, 'signature': signature, **row}
            for (name, signature), row in sorted(policy.exception_cstrings.items())],
        "overload_aliases": [{'receiver': row['receiver'], 'signature': row['signature'], **alias}
                             for row in support for alias in row.get('managed_overload_aliases', [])],
        "overload_native_defaults": policy.native_default_arguments,
        "fixed_array_argument_contracts":list(policy.fixed_array_arguments.values()),
        "allocator_storage_contracts": allocator_contracts,
        "allocator_operation_contracts": [{'type': row['record'].qualified_name, 'module': row['record'].module,
            'managed_type': allocator_operation_name(row['record']),
            'methods': {name: method.signature for name, method in row['methods'].items()},
            'verification': 'source_qualified_not_compiled_or_runtime_tested'} for row in allocator_operations],
        "semantic_adapter_contracts": semantic_contracts,
        "raw_allocation_contracts": [{'type': row['record'].qualified_name, 'module': row['record'].module,
                                      'managed_type': allocation_name(row['record']),
                                      'methods': {role: method.signature for role, method in row['methods'].items()},
                                      'verification': 'source_qualified_not_compiled_or_runtime_tested'}
                                     for row in allocation_contracts],
        "transient_handle_bridges": [{'receiver': receiver, **row} for (receiver, _), row in sorted(policy.transient_bridges.items())],
        "call_borrowed_transient_contracts": list(policy.call_borrowed_transients.values()),
        "assignment_copy_contracts": list(policy.assignment_copies.values()),
        "implicit_transient_copy_contracts": list(policy.implicit_transient_copies.values()),
        "reviewed_input_contracts": {category: list(rows.values()) for category, rows in policy.reviewed_inputs.items()},
        "immutable_cstring_contracts": [{'signature': signature, **row} for signature, row in sorted(policy.immutable_cstrings.items())],
        "owned_cstring_contracts": owned_cstrings,
        "literal_cstring_contracts": literal_cstrings,
        "stream_alias_contracts": stream_aliases,
        "stream_argument_contracts": stream_arguments,
        "retained_cstring_contracts": [{'receiver':receiver, **row} for (receiver, signature), row in sorted(policy.retained_cstrings.items()) if receiver not in policy.excluded_types],
        "owned_iterator_contracts": iterator_contracts,
        "scalar_reference_setters": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            **setter} for row in support for setter in row.get('scalar_reference_setters', [])],
        "bounded_stream_captures": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            **form} for row in support for form in row.get('bounded_stream_captures', [])],
        "value_reference_setters": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            **form} for row in support for form in row.get('value_reference_setters', [])],
        "handle_reference_setters": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            **form} for row in support for form in row.get('handle_reference_setters', [])],
        "mutable_reference_views": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            **form} for row in support for form in row.get('mutable_reference_views', [])],
        "reviewed_member_template_contracts": reviewed_member_template_contracts,
        "value_reference_assignment_pending": [{"owner": row['owner'], "receiver": row['receiver'],
            "native_signature": row['signature'], **row['value_reference_assignment_pending']}
            for row in support if row.get('value_reference_assignment_pending')],
        "omitted_default_scalar_pointers": [{"owner": row['owner'], "receiver": row['receiver'],
            "managed_type": row['type'], "native_signature": row['signature'],
            "parameters": row['omitted_default_parameters'], "variants": row['variants']}
            for row in support if row.get('omitted_default_parameters')],
        "retained_style_value_contracts": style_contracts,
        "manual_lifetime_contracts": [{'type': row['record'].qualified_name, 'module': row['record'].module,
                                      'methods': {name: method.signature for name, method in row['methods'].items()},
                                      'verification': 'source_qualified_not_compiled_or_runtime_tested'} for row in manual_contracts],
        "handle_owners": {"Handle_" + identifier(name): record.module for name, record in sorted(by_name.items()) if name in accepted and record.transient},
        "support_type_owners": {"Utf8String": "Foundation","Utf8Arguments":"Foundation",**{name:'Foundation' for name in VIEW_TYPES.values()},
                               **({**{name: 'OCAF' for name in ('PersistenceCallbackState','PersistenceXmlNode','OCAFPersistenceFactory','PersistenceCallbacks')},
                                   **{name: 'XDE' for name in ('XDEPersistenceFactory','XdePersistenceCallbacks')}} if persistence_callbacks else {}),
                               **({'GeomLProp_SLProps': 'Geometry'} if surface_property_contract else {}),
                               **({'BRepFeatFormState': 'Modeling'} if feature_form_contract else {}),
                               **({**{name: 'Foundation' for name in ('ScopedCallbackRegistration', 'ScopedCallbackRegistration`1', 'ScopedCallbackScope', 'ScopedCallbackTransport')},
                                   **{name: 'Modeling' for name in ('ScopedShapeUpgradeFactory', 'ShapeUpgradeCallbacks', *(row['type'] + 'CallbackState' for row in callback_contracts))}} if callback_contracts else {}),
                               **({'NativeMemoryStream':'Foundation','NativeObject':'Foundation'} if config.get('native_memory_streams') else {}),
                               **({'Utf8Symbol':'Foundation'} if config.get('retained_cstring_inputs') else {}),
                               **evaluator_owners,
                               **({name:'Foundation' for name in FIXED_ARRAY_SHAPES.values()} if policy.fixed_array_arguments else {}),
                               **({'NativeStorage': 'Foundation', 'NativeStorageKind': 'Foundation'} if allocation_contracts or allocator_operations else {}),
                               **({'NativeTransientLifetime': 'Foundation'} if manual_contracts else {}),
                               **({'NativeAllocator': 'Foundation'} if allocator_contracts else {})},
        "owned_storage_contracts": owned_storage_contracts,
        "inline_template_storage_contracts": inline_storage_contracts,
        "buffer_view_contracts":buffer_contracts,
        "containers": [instance.json() for instance in policy.containers.values()],
        "base_view_contracts": {"typed_list_iterators": sorted(typed_list_iterators),
                                "containers": {name: container_base(value.family, policy.base_views) for name, value in sorted(policy.containers.items())
                                               if container_base(value.family, policy.base_views)},
                                "handles": {record.qualified_name: names for record in records if record.qualified_name in accepted
                                            for names in [base_view_names(record, policy, policy.base_views)] if names}},
        "container_type_aliases": index.get('container_type_aliases',{}).get('aliases',{}),
        "excluded_container_instances": policy.container_rejections,
        "ownership": {"retained_values": sorted(config.get("retained_value_owners", {})), "handle_and_container_policy": "native owner registry shared by all bridges; independent Data Handles; refresh on call exit", "verification": "not_run"},
        "required_surface": required,
        "excluded": excluded, "members": support,
        "coverage": coverage,
    }
    write_json(output / "binding-plan.json", report)
    return report


def _value(record: Record, bindings: list[BindingMethod], config: dict, support: list[dict], policy_name: str,
           inherited: set[tuple] | None = None, enums=(), reviewed_member_templates=()) -> list[str]:
    name = record.qualified_name
    new = '::new' if record.lifetime == 'global' else 'new'
    declaration_name = native_alias(record) if record.nested or record.concrete_template else record.name
    tracked = name in config.get("retained_value_owners", {})
    inheritance_view = not record.public_destructor or record.abstract
    bases = " : " + ", ".join("public " + base for base in record.bases) if record.bases else ""
    declarations = [f"class {declaration_name}{bases} {{", "public:"]
    if not tracked and not inheritance_view:
        declarations.append(f"  ~{declaration_name}();")
    if any(b.retained_shares or b.retained_parents or b.inherited_parents for b in bindings):
        # A declared copy constructor copies the kept address as well.
        for b in bindings:
            if (b.method.kind == 'CXXConstructorDecl' and len(b.method.parameters) == 1 and not b.retained_shares and not b.inherited_parents
                    and bare(b.method.parameters[0].type) in (name, record.name) and b.method.parameters[0].name not in CSHARP_KEYWORDS):
                b.retained_parents = [b.method.parameters[0].name]
    extensions: list[str] = [f"%extend {name} {{", destructor(declaration_name), "}"] if tracked and not inheritance_view else []
    if inheritance_view:
        # A protected base dtor must never be called directly. Derived Dispose
        # owns the actual object; this proxy is only its managed inheritance view.
        # A VTK object is released through its own reference count.
        release = ('$self->Delete();' if getattr(record, 'vtk_object', False) else
                   'OCCTBinding::DeleteGlobally($self);' if record.lifetime == 'global' else '(void)$self;')
        extensions += [f"%extend {name} {{", f"~{declaration_name}() {{ {release} }}", "}"]
    if record.lifetime == 'undestroyable':
        declarations[:0] = ['%{', f'namespace OCCTBinding {{ template<> struct Undestroyable<{name}> : std::true_type {{}}; }}', '%}']
    if (record.default_constructible and record.public_destructor and not record.abstract and not record.allocation_reason
            and not any(binding.method.kind == "CXXConstructorDecl" and any(not parameters for parameters in alternatives(binding)) for binding in bindings)):
        if tracked:
            extensions += [f"%extend {name} {{", constructor(name, policy_name, declaration_name), "}"]
        else:
            declarations.append(f"  {declaration_name}();")
    seen: set[str] = set()
    features: list[str] = []
    scalar_setters = scalar_assignments(bindings, config.get('rid', 'win-x64'), enums,
        config.get('scalar_reference_reserved_names', {}).get(name, []))
    bounded_forms = bounded_captures(bindings, config.get('rid', 'win-x64'), enums,
        [method.name for method in record.methods]) if config.get('bounded_stream_captures') else {}
    value_setters = value_assignments(bindings, config.get('rid', 'win-x64'), enums,
        [method.name for method in record.methods])
    helper_reserved = config.get('reference_helper_reserved_names', {}).get(name, [method.name for method in record.methods])
    handle_setters = handle_assignments(bindings, config.get('rid', 'win-x64'), enums, helper_reserved)
    view_helpers = mutable_views(bindings, config.get('rid', 'win-x64'), enums, helper_reserved)
    view_typemaps: set[tuple[str, str, str]] = set()
    for binding in bindings:
        original_binding = binding
        method = binding.method
        row = binding_member(record.module, name, identifier(name), binding, "value_copy_return" if binding.copy_return else "native")
        if binding.managed_name:
            row['managed_name'] = binding.name
            row['operator_result_policy'] = ('owner_checked_reacquired_scalar_buffer' if binding.buffer_view else
                                             'independent_copy' if binding.copy_return else 'native_value')
        guarded = method.name in config.get("null_receiver_guards", {}).get(name, []) and not method.static
        for parameters in alternatives(binding):
            binding = named_variant(original_binding, parameters)
            signature = declaration(method, parameters, declaration_name if method.kind == 'CXXConstructorDecl' else None)
            if (signature, binding.name) in seen:
                continue
            seen.add((signature, binding.name))
            target = declaration_name if method.kind == 'CXXConstructorDecl' else method.name
            retained = method.kind == 'CXXConstructorDecl' and retained_statement(binding, parameters, 'ret')
            if retained and not tracked:
                key = hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                adapter = 'OCCT_Retain_' + key
                arguments = (transient_constructor_arguments(binding, parameters) if binding.call_borrowed_transients else
                             raw_pointers.call_arguments(binding, parameters))
                before = ' '.join(transient_pin_statements(binding.call_borrowed_transients)) + ' ' if binding.call_borrowed_transients else ''
                features += [f'%newobject {name}::{adapter};',
                             f'%typemap(csout, excode=SWIGEXCODE) {name} *{name}::{adapter} {{',
                             '    global::System.IntPtr cPtr = $imcall;$excode',
                             '    $csclassname ret = new $csclassname(cPtr, true);',
                             *retained, '    return ret;', '  }']
                extensions += [f'%rename(Create) {name}::{adapter};',
                               f'%extend {name} {{',
                               f'  static {name}* {adapter}({parameter_text(parameters)}) {{ {before}return {new} {name}({arguments}); }}',
                               '}']
                features += tag(row, name + "::" + adapter, parameters, name + '*', False)
                continue
            borrowed_factory = method.kind == 'CXXConstructorDecl' and binding.borrowed_factory and not tracked and [
                p.name for p in parameters if p.name in binding.borrowed_factory]
            if borrowed_factory:
                key = hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                adapter = 'OCCT_Borrow_' + key
                target = adapter
                arguments = (transient_constructor_arguments(binding, parameters) if binding.call_borrowed_transients else
                             raw_pointers.call_arguments(binding, parameters))
                before = ' '.join(transient_pin_statements(binding.call_borrowed_transients)) + ' ' if binding.call_borrowed_transients else ''
                owners = ', '.join(borrowed_factory)
                # Typemaps must precede the class declaration: %extend members merge into it.
                features += [f'%newobject {name}::{adapter};',
                             f'%typemap(csout, excode=SWIGEXCODE) {name} *{name}::{adapter} {{',
                             '    global::System.IntPtr cPtr = $imcall;$excode',
                             '    $csclassname ret = new $csclassname(cPtr, true);',
                             f'    return global::OCCT.BorrowedDependents.Register(new object[] {{ {owners} }}, ret);',
                             '  }']
                factory = binding.name if len(parameters) in (original_binding.overload_aliases or {}) else 'Create'
                extensions += [f'%rename({factory}) {name}::{adapter};',
                               f'%extend {name} {{',
                               f'  static {name}* {adapter}({parameter_text(parameters)}) {{ {before}return {new} {name}({arguments}); }}',
                               '}']
                features += tag(row, name + "::" + target, parameters, name + '*', False)
                continue
            if method.kind == 'CXXConstructorDecl' and len(parameters) in (original_binding.overload_aliases or {}):
                # Its C# constructor signature is taken: an owning static factory.
                adapter = 'OCCT_Create_' + hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                arguments = (transient_constructor_arguments(binding, parameters) if binding.call_borrowed_transients else
                             raw_pointers.call_arguments(binding, parameters))
                before = ' '.join(transient_pin_statements(binding.call_borrowed_transients)) if binding.call_borrowed_transients else ''
                factory_name = f'static {name}* {adapter}'
                body = (constructor(name, policy_name, factory_name, parameter_text(parameters), arguments, before) if tracked else
                        f'{factory_name}({parameter_text(parameters)}) {{ {before + " " if before else ""}return {new} {name}({arguments}); }}')
                features.append(f'%newobject {name}::{adapter};')
                extensions += [f'%rename({binding.name}) {name}::{adapter};', f'%extend {name} {{', body, '}']
                features += tag(row, name + '::' + adapter, parameters, name + '*', False)
                continue
            if binding.dynamic_numeric and method.kind == 'CXXConstructorDecl':
                extensions += [f'%extend {name} {{', numeric_constructor(record, method, parameters, declaration_name), '}']
            elif method.template_specialization:
                if not record.concrete_template or method.kind != 'CXXConstructorDecl' or len(parameters) != 1:
                    raise ValueError('Template specialization requires a qualified concrete constructor')
                proof = method.template_specialization
                before = f'OCCTBinding::RequireDefinedVectorConversion<{proof["target_element"]}, {proof["extent"]}>({parameters[0].name});'
                body = (constructor(name, policy_name, declaration_name, parameter_text(parameters), parameters[0].name, before)
                        if tracked else f'{declaration_name}({parameter_text(parameters)}) {{ {before} return {new} {name}({parameters[0].name}); }}')
                extensions += [f'%extend {name} {{', body, '}']
            elif binding.call_borrowed_transients and method.kind == 'CXXConstructorDecl':
                arguments = transient_constructor_arguments(binding, parameters)
                before = ' '.join(transient_pin_statements(binding.call_borrowed_transients))
                body = (constructor(name, policy_name, declaration_name, parameter_text(parameters), arguments, before)
                        if tracked else f'{declaration_name}({parameter_text(parameters)}) {{ {before} return {new} {name}({arguments}); }}')
                extensions += [f'%extend {name} {{', body, '}']
            elif binding.fixed_array_arguments and method.kind=='CXXConstructorDecl':
                arguments=array_constructor_arguments(binding,parameters)
                body=(constructor(name, policy_name, declaration_name, parameter_text(parameters), arguments)
                      if tracked else f'{declaration_name}({parameter_text(parameters)}) {{ return {new} {name}({arguments}); }}')
                extensions += [f'%extend {name} {{',body,'}']
            elif binding.retained_cstring and method.kind == 'CXXConstructorDecl':
                arguments = retained_constructor_arguments(binding, parameters)
                before = retained_cstring_guards(binding)
                body = (constructor(name, policy_name, declaration_name, parameter_text(parameters), arguments, before)
                        if tracked else f'{declaration_name}({parameter_text(parameters)}) {{ {before} return {new} {name}({arguments}); }}')
                extensions += [f'%extend {name} {{', body, '}']
            elif tracked and method.kind == "CXXConstructorDecl":
                factory = config.get('qualified_cursor_constructor_factories', {}).get(name)
                arguments = raw_pointers.call_arguments(binding, parameters)
                extensions += [f"%extend {name} {{", constructor(name, policy_name, declaration_name, parameter_text(parameters),
                               arguments, iterator_guards(binding, record, parameters),
                               allocation=f'{factory}({arguments})' if factory else ''), "}"]
            elif ((binding.raw_pointers or binding.rvalue_copies or binding.argument_expressions or record.lifetime == 'global'
                   or binding.stream_arguments)
                  and method.kind == 'CXXConstructorDecl'):
                arguments = raw_pointers.call_arguments(binding, parameters)
                extensions += [f'%extend {name} {{',
                               f'{declaration_name}({parameter_text(parameters)}) {{ return {new} {name}({arguments}); }}', '}']
            elif method.field_name or binding.managed_name or binding.copy_return or binding.stream_capture or binding.stream_arguments or binding.buffer_view or binding.argument_vector or binding.semantic_adapter or binding.immutable_cstring or binding.exception_cstring or binding.owned_cstring or binding.retained_cstring or binding.fixed_array_arguments or binding.call_borrowed_transients or binding.transient_reference_return or binding.utf16_arguments or binding.utf16_return or binding.raw_pointers and method.kind != 'CXXConstructorDecl' or binding.raw_pointer_return or (binding.retained_shares or binding.retained_parents or binding.inherited_parents or binding.result_owners or binding.transferred or binding.dependent_arguments or binding.holding_arguments) and method.kind != 'CXXConstructorDecl' or binding.rvalue_copies or binding.argument_expressions and method.kind != 'CXXConstructorDecl' or binding.result_expression or binding.reference_result or binding.borrowed_result or binding.string_view_arguments or binding.string_view_return or binding.iterator_guard or binding.omitted_default_parameters and method.kind != 'CXXConstructorDecl' or binding.dynamic_numeric and method.name in ('Resize', 'SetLower') or guarded or needs_exact_call(record, method):
                key = hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                adapter = "OCCT_Auto_" + key
                target = adapter
                if retained_statement(binding, parameters, 'this'):
                    features += retained_call_typemap(binding, parameters, f'{name}::{adapter}')
                if binding.owned_result:
                    features += [f'%newobject {name}::{adapter};',
                                 f'%typemap(csout, excode=SWIGEXCODE) {binding.result} {name}::{adapter} {{',
                                 '    global::System.IntPtr cPtr = $imcall;$excode',
                                 '    $csclassname ret = new $csclassname(cPtr, true);',
                                 '    return ' + ('ret;' if method.static or getattr(record, 'vtk_object', False) else 'global::OCCT.BorrowedDependents.Register(this, ret);'),
                                 '  }']
                if binding.reference_result and not method.static:
                    features += [f'%typemap(csout, excode=SWIGEXCODE) {binding.result} {name}::{adapter} {{',
                                 '    $csclassname ret = new $csclassname($imcall, false);$excode',
                                 '    return global::OCCT.BorrowedDependents.Register(this, ret);',
                                 '  }']
                if binding.result_owners:
                    features += owned_result_typemap(binding, f'{name}::{adapter}')
                if binding.borrowed_result:
                    features += [f'%typemap(csout, excode=SWIGEXCODE) {binding.result} {name}::{adapter} {{',
                                   *retained_statement(binding, parameters, 'this'),
                                   '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
                                   '    return global::OCCT.BorrowedDependents.Register(this, ret);',
                                   '  }']
                extensions += [f"%rename({binding.name}) {name}::{adapter};", f"%extend {name} {{", _forward(record, binding, parameters, adapter, guarded), "}"]
            else:
                declarations.append("  " + signature)
            managed_signature = (binding.name, *(managed_parameter(p.type, config.get('rid', 'win-x64'), enums) for p in parameters))
            if ((method.name in ('GetType', 'ToString', 'GetHashCode') and not parameters)
                    or inherited and managed_signature in inherited):
                features.append(f'%csmethodmodifiers {name}::{target}({parameter_text(parameters)})' + (' const' if method.const else '') + ' "public new";')
            features += tag(row, name + "::" + target, parameters, binding.result, method.const and not method.static,
                            constructor_result=method.kind == "CXXConstructorDecl")
        scalar_features, scalar_code = _scalar_reference_helpers(record, original_binding, row,
            scalar_setters.get(method.signature, []), name, guarded=guarded, inherited=inherited,
            rid=config.get('rid', 'win-x64'), enums=enums)
        features += scalar_features
        if scalar_code:
            extensions += [f'%extend {name} {{', *scalar_code, '}']
        bounded_features, bounded_code = _bounded_stream_helpers(record, row,
            bounded_forms.get(method.signature, []), name, guarded=guarded, inherited=inherited,
            rid=config.get('rid', 'win-x64'), enums=enums)
        features += bounded_features
        if bounded_code:
            extensions += [f'%extend {name} {{', *bounded_code, '}']
        value_features, value_code = _scalar_reference_helpers(record, original_binding, row,
            value_setters.get(method.signature, []), name, guarded=guarded, inherited=inherited,
            rid=config.get('rid', 'win-x64'), enums=enums, category='value_reference_setters')
        features += value_features
        if value_code:
            extensions += [f'%extend {name} {{', *value_code, '}']
        handle_features, handle_code = _scalar_reference_helpers(record, original_binding, row,
            handle_setters.get(method.signature, []), name, guarded=guarded, inherited=inherited,
            rid=config.get('rid', 'win-x64'), enums=enums, category='handle_reference_setters')
        features += handle_features
        if handle_code:
            extensions += [f'%extend {name} {{', *handle_code, '}']
        view_features, view_code = _mutable_view_helpers(record, original_binding, row,
            view_helpers.get(method.signature, []), name, guarded=guarded, inherited=inherited,
            rid=config.get('rid', 'win-x64'), enums=enums, emitted_typemaps=view_typemaps)
        features += view_features
        if view_code:
            extensions += [f'%extend {name} {{', *view_code, '}']
        support.append(row)
    # Clang omits implicit copy constructors from the public declaration list.
    # Expose the copy category explicitly, without mirroring individual classes.
    has_copy = any(b.method.kind == "CXXConstructorDecl" and any(
        len(parameters) == 1 and bare(parameters[0].type) in (name, record.name)
        for parameters in alternatives(b)) for b in bindings)
    if record.copyable and record.public_destructor and not record.abstract and not record.allocation_reason and not has_copy:
        parameters = f"const {name}& other"
        if (getattr(record, 'borrowed_view', False) or getattr(record, 'copy_shares_addresses', False) or any(b.retained_shares or b.retained_parents or b.inherited_parents for b in bindings)) and not tracked:
            # D179: a copy of a borrowed view points into the same storage; it is a
            # dependent of its source view, so it is created by a registered factory.
            adapter = 'OCCT_BorrowCopy'
            features += [f'%newobject {name}::{adapter};',
                         f'%typemap(csout, excode=SWIGEXCODE) {name} *{name}::{adapter} {{',
                         '    global::System.IntPtr cPtr = $imcall;$excode',
                         '    $csclassname ret = new $csclassname(cPtr, true);',
                         '    return global::OCCT.BorrowedDependents.Register(other, ret);',
                         '  }']
            extensions += [f'%rename(Create) {name}::{adapter};',
                           f'%extend {name} {{', f'  static {name}* {adapter}({parameters}) {{ return {new} {name}(other); }}', '}']
        elif tracked:
            factory = config.get('qualified_value_copy_factories', {}).get(name)
            extensions += [f"%extend {name} {{", constructor(name, policy_name, declaration_name, parameters, "other",
                            allocation=f'{factory}(other)' if factory else ''), "}"]
        else:
            declarations.append(f"  {declaration_name}({parameters});")
    declarations.append("};")
    for base in getattr(record, 'handle_bases', []):
        extensions += [f'%extend {name} {{', f'  {base} AsHandle() const {{ return static_cast<const {base}&>(*$self); }}', '}']
    extent_features, helpers = _field_extent_helpers(record, bindings, inherited=inherited)
    features += extent_features
    if helpers:
        extensions += [f'%extend {name} {{', *helpers, '}']
    extensions += extend_reviewed_member_templates(reviewed_member_templates, name)
    serialized = name in config.get('qualified_exception_storage', set())
    prefix = [registry_typemaps(name, policy_name, declaration_name, serialized,
                               copyable=record.copyable and not inheritance_view) if tracked else lifetime_features(name, declaration_name, serialized)]
    if getattr(record, 'handed_over', False):
        prefix.append(TRANSFERRED_BODY.replace('$name', name))
    if record.nothrow_destructible is True:
        prefix.insert(0, f'%feature("valuewrapper") {name};')
    declaration_text = '\n'.join(declarations)
    return [*prefix, *features, declaration_text if record.nested or record.concrete_template else scoped(name, declaration_text), *extensions]


def retained_statement(binding, parameters, receiver):
    """C# statements that make the receiver proxy hold what its native storage may keep."""
    names = [p.name for p in parameters]
    shares = [f'{name}?.Share()' for name in binding.retained_shares or [] if name in names]
    lines = [f'    global::OCCT.BorrowedDependents.Hold({receiver}, {", ".join(shares)});'] if shares else []
    lines += [f'    global::OCCT.BorrowedDependents.Depend({name}, {receiver});'
              for name in binding.retained_parents or [] if name in names]
    lines += [f'    global::OCCT.BorrowedDependents.Inherit({name}, {receiver});'
              for name in binding.inherited_parents or [] if name in names]
    lines += [f'    if ({name} is not null) global::OCCT.BorrowedDependents.Depend({receiver}, {name});'
              for name in binding.dependent_arguments or [] if name in names]
    lines += [f'    if ({name} is not null) global::OCCT.BorrowedDependents.Hold({name}, {receiver}.Share());'
              for name in binding.holding_arguments or [] if name in names]
    lines += [f'    {name}.RequireNativeOwnership();' for name in binding.transferred or [] if name in names]
    lines += [f'    global::OCCT.BorrowedDependents.MoveFrom({name}, {receiver});' for name in binding.moved or [] if name in names]
    return lines


# D186: the two steps of a call that hands a proxy's object over to the native receiver.
TRANSFERRED_BODY = """%typemap(cscode) $name %{
  internal void RequireNativeOwnership() {
    if (!swigCMemOwn)
      throw new global::System.InvalidOperationException("The native object already belongs to another native object.");
  }
  internal void ReleaseNativeOwnership() { swigCMemOwn = false; }
%}"""


def owned_result_typemap(binding, target):
    """D186: the value a static method returns points into the named arguments, or an object to its receiver."""
    return [f'%typemap(csout, excode=SWIGEXCODE) {binding.result} {target} {{',
            '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
            '    return global::OCCT.BorrowedDependents.Hold(ret, Share());' if binding.result_share else
            f'    return global::OCCT.BorrowedDependents.Register(new object[] {{ {", ".join(binding.result_owners)} }}, ret);', '  }']


def inherited_proxy_typemap(result, target, source):
    """D191: another proxy of an object in an allocator's memory needs what the source proxy holds."""
    return [f'%typemap(csout, excode=SWIGEXCODE) {result} {target} {{',
            '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
            f'    global::OCCT.BorrowedDependents.Inherit({source}, ret);', '    return ret;', '  }']


def retained_call_typemap(binding, parameters, target):
    """The method's ordinary result code after the registration (before the native call)."""
    result = assigned_copy_result(binding.result) if binding.assignment_copy else binding.result
    given = [name for name in binding.transferred or [] if name in [p.name for p in parameters]]
    if given:
        if result != 'void':
            raise ValueError('A method that takes an object over must return nothing: ' + binding.method.signature)
        # The receiver owns the object once the call has succeeded; its proxy stays usable as a view of it.
        return [f'%typemap(csout, excode=SWIGEXCODE) {result} {target} {{', *retained_statement(binding, parameters, 'this'),
                '    $imcall;$excode',
                *(f'    {name}.ReleaseNativeOwnership(); global::OCCT.BorrowedDependents.Depend(this, {name});' for name in given), '  }']
    if binding.borrowed_result:
        # D189: the receiver keeps the arguments, and the result depends on the receiver.
        return [f'%typemap(csout, excode=SWIGEXCODE) {result} {target} {{', *retained_statement(binding, parameters, 'this'),
                '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
                '    return global::OCCT.BorrowedDependents.Register(this, ret);', '  }']
    return [f'%typemap(csout, excode=SWIGEXCODE) {result} {target} {{',
            *retained_statement(binding, parameters, 'this'), f'$typemap(csout, {result})', '  }']


def needs_exact_call(record: Record, method: Method) -> bool:
    """A private/defaulted overload also participates in native overload resolution."""
    return method.kind != "CXXConstructorDecl" and any(
        other.name == method.name and len(other.parameters) > len(method.parameters)
        and all(p.default is not None for p in other.parameters[len(method.parameters):])
        for other in record.methods)


def _forward(record: Record, binding: BindingMethod, parameters: list[Parameter], name: str, guarded: bool = False, handle: bool = False) -> str:
    method = binding.method
    if binding.dynamic_numeric and method.name == 'Resize':
        return numeric_resize(record, parameters, name)
    if binding.dynamic_numeric and method.name == 'SetLower':
        return numeric_set_lower(parameters, name)
    prefix = "static " if method.static else ""
    const = " const" if method.const and not method.static else ""
    target = record.qualified_name + "::" if method.static else (f"static_cast<const {record.qualified_name}&>(**$self)." if method.const else "(*$self)->") if handle else "$self->"
    if handle and not method.static and method.name == record.qualified_name.rpartition('::')[2]:
        # The class's own name hides an inherited method of that name; the call stays virtual.
        owner = method.signature.split('(')[0].rpartition('::')[0]
        if owner and owner != record.qualified_name:
            target = f'static_cast<{"const " if method.const else ""}{owner}&>(**$self).'
    if method.friend_owner:
        target = ''  # Hidden friends require argument-dependent lookup.
    if handle and method.signature.startswith('Standard_Transient::operator='):
        target = 'static_cast<Standard_Transient&>(**$self).Standard_Transient::'  # A derived class's own assignment hides it.
    invocation: list[str] = []
    visible = {p.name for p in parameters}
    borrowed = {row['index']: row for row in binding.call_borrowed_transients['parameters']} if binding.call_borrowed_transients else {}
    for parameter_index, parameter in enumerate(method.parameters):
        streams={row['index']:row['direction'] for row in binding.stream_arguments['parameters']} if binding.stream_arguments else {}
        if parameter_index in streams:
            invocation.append(parameter.name+('.Input()' if streams[parameter_index]=='input' else '.Output()'))
        elif binding.stream_capture and bare(parameter.type) in ("std::ostream", "Standard_OStream"):
            invocation.append("capture.Stream()" if binding.bounded_stream else "capture")
        elif binding.argument_vector and parameter is method.parameters[binding.argument_vector['pointer_index']]:
            invocation.append('OCCT_arguments.Data()')
        elif parameter.name in visible and symbol_parameter(binding, parameter_index):
            invocation.append(parameter.name+'.CString()')
        elif parameter.name in visible and binding.fixed_array_arguments and any(r['index']==parameter_index for r in binding.fixed_array_arguments['parameters']):
            invocation.append(parameter.name+'.Elements()')
        elif parameter_index in borrowed:
            invocation.append(transient_native_argument(borrowed[parameter_index]))
        elif binding.utf16_arguments and parameter_index in binding.utf16_arguments:
            invocation.append('OCCTBinding::Utf8ToUtf16(' + parameter.name + ').c_str()')
        elif parameter_index in (binding.argument_expressions or {}) and parameter.name in visible:
            invocation.append(binding.argument_expressions[parameter_index])
        elif binding.string_view_arguments and parameter_index in binding.string_view_arguments:
            invocation.append('std::string_view(' + parameter.name + ')')
        elif binding.rvalue_copies and parameter_index in binding.rvalue_copies:
            invocation.append(raw_pointers.rvalue_argument(binding, parameter_index, parameter.name))
        elif parameter.name in visible and parameter_index in (binding.raw_pointers or {}):
            invocation.append(raw_pointers.argument(binding.raw_pointers[parameter_index], parameter.name))
        elif parameter.name in visible:
            invocation.append(parameter.name)
        elif parameter_index in (binding.native_default_expressions or {}):
            invocation.append(binding.native_default_expressions[parameter_index])
        elif parameter.default is None:
            raise ValueError("Required parameter missing while emitting " + method.signature)
        else:
            break
    body: list[str] = []
    if binding.call_borrowed_transients:
        body.extend(transient_pin_statements(binding.call_borrowed_transients))
    if binding.retained_cstring and retained_cstring_guards(binding):
        body.append(retained_cstring_guards(binding))
    if binding.argument_vector:
        count=method.parameters[binding.argument_vector['count_index']].name
        pointer=method.parameters[binding.argument_vector['pointer_index']].name
        body.append(f'auto OCCT_arguments={pointer}.ForCall({count});')
    if handle and not method.static:
        body.append('if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle");')
    elif guarded:
        body.append('if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null TopoDS_Shape");')
    if binding.fixed_array_arguments and binding.fixed_array_arguments['nonnull_structure']:
        if not handle:raise ValueError('Original mesh structure guard requires its owning Handle')
        body.append('if ((*$self)->GetStructure().IsNull()) throw OCCTBinding::GuardNullObject("Null mesh data structure");')
    if binding.iterator_guard:
        body.append(iterator_guards(binding, record, parameters))
    if binding.stream_arguments and binding.stream_arguments.get('source_family') == 'reviewed_shape_set_native_dispatch':
        reads_graph = 'true' if binding.stream_arguments['reads_graph'] else 'false'
        body.append(f'OCCTBinding::RequireReviewedShapeSetRead(*$self, {reads_graph});')
    if binding.stream_arguments and binding.stream_arguments.get('source_family') == 'reviewed_STEP_reader_native_dispatch':
        body.append('[[maybe_unused]] const auto OCCT_stepLibrary = OCCTBinding::ReviewedStepStreamLibrary(*$self);')
    if binding.transient_bridge:
        if not handle:
            raise ValueError('Transient bridge requires an owning Handle receiver')
        body.append(transient_forward(binding))
        return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ "+' '.join(body)+' }'
    if binding.buffer_view:
        body.append('return '+view_factory(record,binding)+';')
        return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ "+' '.join(body)+' }'
    if binding.semantic_adapter:
        body.append(unsigned_abs_forward(record,binding.semantic_adapter))
        return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ "+' '.join(body)+' }'
    if method.field_name:
        access = target + method.field_name
        for axis, extent in enumerate(method.field_extents):
            index = 'index' + str(axis)
            body.append(f'if ({index} < 0 || {index} >= {extent}LL) throw OCCTBinding::GuardOutOfRange("Array field {method.field_name} index{axis}");')
            body.append(f'static_assert(std::extent_v<std::remove_reference_t<decltype(std::declval<{record.qualified_name}&>().{method.field_name})>, {axis}> == {extent}ULL);')
            access += '[' + index + ']'
        if binding.function_address:
            # D179: the entry address only; nothing here or in C# calls through it. A write
            # stores the caller's address unchanged (0 is the native null pointer).
            body.append(f'static_assert(std::is_function_v<std::remove_pointer_t<std::remove_reference_t<decltype({access})>>>);')
            body.append(f'{access} = reinterpret_cast<std::remove_reference_t<decltype({access})>>(value);'
                        if method.kind == 'FieldWrite' else f'return reinterpret_cast<OCCTBinding::FunctionAddress>({access});')
            return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
        if binding.field_address:
            body.append(f'{access} = *reinterpret_cast<const std::remove_reference_t<decltype({access})>*>(value);'
                        if method.kind == 'FieldWrite' else f'return OCCTBinding::ToAddress(std::addressof({access}));')
            return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
        if binding.reference_result:
            body.append(f'return const_cast<{binding.result}>({access});')
            return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
        if binding.raw_address_field:
            body.append(f'{access} = reinterpret_cast<std::remove_reference_t<decltype({access})>>(value);'
                        if method.kind == 'FieldWrite' else f'return OCCTBinding::ToAddress({access});')
            return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
        mapped = (binding.raw_pointers or {}).get(len(method.parameters) - 1)
        stored = raw_pointers.argument(mapped, 'value') if mapped else 'value'
        body.append(access + ' = ' + stored + ';' if method.kind == 'FieldWrite' else 'return ' + access + ';')
        return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
    if binding.stream_capture:
        if binding.bounded_stream:
            body.append('OCCTBinding::BoundedOutputCapture capture(' + binding.bounded_stream + ');')
        else:
            body.append("std::ostringstream capture;")
            body.append('capture.exceptions(std::ios::badbit | std::ios::failbit);')
    native_name = 'operator ' + method.result if method.kind == 'CXXConversionDecl' else method.name
    call = target + native_name + "(" + ", ".join(invocation) + ")"
    if binding.iterator_guard and binding.iterator_guard['role'] == 'retained_topology_checks' and method.name == 'Initialize':
        call = 'OCCTBinding::TopologyCursorStorage::Initialize(' + ', '.join(['$self', *invocation]) + ')'
    if needs_exact_call(record, method) and len(invocation) == len(method.parameters):
        owner = record.qualified_name
        arguments = ", ".join(p.type for p in method.parameters)
        ref_qualifier = (' ' + method.ref_qualifier) if method.ref_qualifier else ''
        pointer = f"{method.result} (*)({arguments})" if method.static else f"{method.result} ({owner}::*)({arguments}){const}{ref_qualifier}"
        selected = f"static_cast<{pointer}>(&{owner}::{method.name})"
        receiver = "(*$self).get()" if handle else "$self"
        callable = selected if method.static else f"({receiver}->*{selected})"
        call = callable + "(" + ", ".join(invocation) + ")"
    if binding.scalar_reference_value:
        if binding.value_reference:
            body.append('static_assert(std::is_copy_assignable_v<' + binding.value_reference['value_type'] + '>);')
        body.append('(' + call + ') = ' + binding.scalar_reference_value + ';')
    elif binding.stream_arguments and binding.stream_arguments['return_alias_parameters']:
        body.append('auto& OCCT_returnedStream = '+call+';')
        for index in binding.stream_arguments['return_alias_parameters']:
            parameter=method.parameters[index]
            access=parameter.name+('.Input()' if binding.stream_arguments['return_kind']=='input' else '.Output()')
            body.append(f'if (&OCCT_returnedStream == &{access}) return {parameter.name}.Share();')
        body.append('throw OCCTBinding::GuardProgramError("Method returned an unqualified stream");')
    elif binding.stream_alias:
        body.append('auto& OCCT_returnedStream = '+call+';')
        stream = 'capture.Stream()' if binding.bounded_stream else 'capture'
        body.append('if (&OCCT_returnedStream != &' + stream + ') throw OCCTBinding::GuardProgramError("Output method returned a different stream");')
    elif binding.transient_reference_return:
        from .auto_borrowed_transients import return_statement as transient_return_statement
        body.append(transient_return_statement(binding.transient_reference_return, call))
    else:
        body.append(binding.result_expression.replace('{call}', call) if binding.result_expression else
                f'return const_cast<{binding.result}>({call});' if binding.reference_result else
                'return OCCTBinding::ToAddress(' + call + ');' if binding.raw_pointer_return else
                'return std::string(' + call + ');' if binding.string_view_return else
                'return OCCTBinding::CopyNullableUtf16(' + call + ');' if binding.utf16_return else
                'return OCCTBinding::' + ('CopyNonNullCString' if binding.owned_cstring.get('nonnull') else 'CopyNullableCString') + '(' + call + ');' if binding.owned_cstring else
                'return OCCTBinding::CopyExceptionCString(' + call + ');' if binding.exception_cstring else
                'return OCCTBinding::CopyNonNullCString(' + call + ');' if binding.immutable_cstring and binding.immutable_cstring.get('instance_literal') else
                'return std::string(' + call + ');' if binding.immutable_cstring else
                ("" if method.result == "void" or binding.result == "void" else "return ") + call + ";")
    if binding.stream_capture:
        copied = 'capture.Finish()' if binding.bounded_stream else 'capture.str()'
        body.append('return OCCTBinding::CapturedStreamBytes{' + copied + '};' if binding.result == 'OCCTBinding::CapturedStreamBytes' else 'return ' + copied + ';')
    if binding.assignment_copy:
        if (method.result == "void" or binding.owned_cstring or binding.exception_cstring or binding.immutable_cstring
                or binding.stream_capture or binding.scalar_reference_value or binding.stream_alias or binding.stream_arguments
                or not binding.copy_return or binding.result != binding.assignment_copy['type']):
            raise ValueError('Assignment copy requires a plain copied value return: ' + method.signature)
        body[-1] = assigned_copy_return(binding.result, call)
        return f"  {prefix}{assigned_copy_result(binding.result)} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"
    return f"  {prefix}{binding.result} {name}({parameter_text(parameters)}){const} {{ " + " ".join(body) + " }"


def _scalar_reference_helpers(record, binding, row, setters, scope, guarded=False,
                              handle=False, namespace=False, inherited=None, rid='win-x64', enums=(), category='scalar_reference_setters'):
    features, code = [], []
    for setter in setters:
        forwarded = setter['binding']
        if namespace:
            forwarded = replace(forwarded, method=replace(forwarded.method, static=True))
        name, parameters = setter['name'], setter['parameters']
        const = forwarded.method.const and not forwarded.method.static
        retained = [] if namespace else retained_statement(forwarded, parameters, 'this')
        if retained:
            target = 'OCCT_RefSet_' + hashlib.sha256((binding.method.signature + name + parameter_text(parameters)).encode()).hexdigest()[:12]
            features += [f'%rename({name}) {scope}::{target};',
                         *retained_call_typemap(forwarded, parameters, f'{scope}::{target}')]
        else:
            target = name
        code.append(_forward(record, forwarded, parameters, target, guarded=guarded, handle=handle))
        signature = (name, *(managed_parameter(parameter.type, rid, enums) for parameter in parameters))
        if inherited and signature in inherited:
            features.append(f'%csmethodmodifiers {scope}::{target}({parameter_text(parameters)})' +
                            (' const' if const else '') + ' "public new";')
        features += tag(row, scope + '::' + target, parameters, 'void', const)
        row.setdefault(category, []).append({
            'managed_name': name, 'getter_name': setter['getter_name'],
            'native_value_type': setter['native_value_type'],
            'parameter_types': [parameter.type for parameter in parameters],
            'value_parameter': setter['value_parameter'],
            'binding_id': row['variants'][-1]['binding_id'],
            'operation': 'original_reference_call_once_then_assign',
            'helper_only_no_new_native_declaration': True})
    return features, code


def _mutable_view_helpers(record, binding, row, views, scope, guarded=False,
                          handle=False, inherited=None, rid='win-x64', enums=(), emitted_typemaps=None):
    features, code = [], []
    seen_typemaps = set() if emitted_typemaps is None else emitted_typemaps
    for view in views:
        forwarded = view['binding']
        name, parameters, ref_result = view['name'], view['parameters'], view['result']
        const = forwarded.method.const and not forwarded.method.static
        retained = retained_statement(forwarded, parameters, 'this')
        if retained:
            target = 'OCCT_View_' + hashlib.sha256((binding.method.signature + name + parameter_text(parameters)).encode()).hexdigest()[:12]
            features += [f'%rename({name}) {scope}::{target};',
                         f'%typemap(csout, excode=SWIGEXCODE) {ref_result} {scope}::{target} {{',
                         *retained,
                         '    global::System.IntPtr OCCT_cPtr = $imcall;$excode',
                         '    $csclassname OCCT_ret = new $csclassname(OCCT_cPtr, false);',
                         '    return global::OCCT.BorrowedDependents.Register(this, OCCT_ret);',
                         '  }']
        else:
            target = name
            typemap_key = (ref_result, scope, target)
            if typemap_key not in seen_typemaps:
                seen_typemaps.add(typemap_key)
                features += [f'%typemap(csout, excode=SWIGEXCODE) {ref_result} {scope}::{target} {{',
                             '    global::System.IntPtr OCCT_cPtr = $imcall;$excode',
                             '    $csclassname OCCT_ret = new $csclassname(OCCT_cPtr, false);',
                             '    return global::OCCT.BorrowedDependents.Register(this, OCCT_ret);',
                             '  }']
        code.append(_forward(record, forwarded, parameters, target, guarded=guarded, handle=handle))
        signature = (name, *(managed_parameter(parameter.type, rid, enums) for parameter in parameters))
        if inherited and signature in inherited:
            features.append(f'%csmethodmodifiers {scope}::{target}({parameter_text(parameters)})' +
                            (' const' if const else '') + ' "public new";')
        features += tag(row, scope + '::' + target, parameters, ref_result, const)
        row.setdefault('mutable_reference_views', []).append({
            'managed_name': name, 'getter_name': view['getter_name'],
            'native_value_type': view['native_value_type'],
            'result': ref_result,
            'parameter_types': [parameter.type for parameter in parameters],
            'binding_id': row['variants'][-1]['binding_id'],
            'operation': 'return_non_owning_mutable_view_registered_with_receiver',
            'helper_only_no_new_native_declaration': True})
    return features, code


def _bounded_stream_helpers(record, row, forms, scope, guarded=False, handle=False,
                            namespace=False, inherited=None, rid='win-x64', enums=()):
    features, code = [], []
    for form in forms:
        binding = form['binding']
        if namespace:
            binding = replace(binding, method=replace(binding.method, static=True))
        name, parameters = form['name'], form['parameters']
        code.append(_forward(record, binding, parameters, name, guarded=guarded, handle=handle))
        const = binding.method.const and not binding.method.static
        signature = (name, *(managed_parameter(p.type, rid, enums) for p in parameters))
        if inherited and signature in inherited:
            features.append(f'%csmethodmodifiers {scope}::{name}({parameter_text(parameters)})' +
                            (' const' if const else '') + ' "public new";')
        features += tag(row, scope + '::' + name, parameters, binding.result, const)
        row.setdefault('bounded_stream_captures', []).append({
            'managed_name': name, 'original_capture_name': form['original_capture_name'],
            'limit_parameter': form['limit_parameter'], 'native_limit_type': 'unsigned long long',
            'parameter_types': [p.type for p in parameters], 'result': binding.result,
            'binding_id': row['variants'][-1]['binding_id'],
            'operation': 'original_output_call_once_with_write_time_byte_limit_then_checked_copy',
            'helper_only_no_new_native_declaration': True})
    return features, code


def _field_extent_helpers(record: Record, bindings: list[BindingMethod], scope: str | None = None,
                          inherited: set[tuple] | None = None) -> tuple[list[str], list[str]]:
    """Extent queries are category helpers, not extra native declaration slots."""
    features, lines, emitted = [], [], set()
    for binding in bindings:
        method = binding.method
        if not method.field_extents or method.field_name in emitted:
            continue
        emitted.add(method.field_name)
        name = extent_name(method.field_name)
        if inherited and (name, 'int') in inherited:
            features.append(f'%csmethodmodifiers {scope or record.qualified_name}::{name}(int) "public new";')
        native_array = f'std::remove_reference_t<decltype(std::declval<{record.qualified_name}&>().{method.field_name})>'
        body = [f'if (dimension == {axis}) return static_cast<long long>(std::extent_v<{native_array}, {axis}>);'
                for axis in range(len(method.field_extents))]
        body.append('throw OCCTBinding::GuardOutOfRange("Array field dimension");')
        lines.append(f'  static long long {name}(int dimension) {{ ' + ' '.join(body) + ' }')
    return features, lines


def _handle(record: Record, bindings: list[BindingMethod], policy: Policy, support: list[dict], policy_name: str) -> list[str]:
    native = record.qualified_name
    handle = f"opencascade::handle<{native}>"
    lines = [registry_typemaps(handle, policy_name), f"%extend {handle} {{",
             constructor(handle, policy_name, "handle"),
             constructor(handle, policy_name, "handle", f"const {handle}& other", "other"),
             destructor("handle"),
             f"  {handle} Share() const {{ return *$self; }}",
             f"  bool IsSameHandle(const {handle}& other) const {{ return *$self == other; }}",
             '  int GetRefCount() const { return $self->IsNull() ? 0 : (*$self)->GetRefCount(); }']
    emitted: set[str] = {"int GetRefCount() const;"}
    borrowed_names = sorted({(binding.result, binding.name) for binding in bindings if binding.borrowed_result})
    for result, method_name in borrowed_names:
        # D179: a pinned member Handle is a borrowed view of this Handle proxy.
        lines[1:1] = [f'%typemap(csout, excode=SWIGEXCODE) {result} {handle}::{method_name} {{',
                      '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
                      '    return global::OCCT.BorrowedDependents.Register(this, ret);',
                      '  }']
    for result, method_name in sorted({(b.result, b.name) for b in bindings if b.reference_result and not b.method.static}):
        lines[1:1] = [f'%typemap(csout, excode=SWIGEXCODE) {result} {handle}::{method_name} {{',
                      '    $csclassname ret = new $csclassname($imcall, false);$excode',
                      '    return global::OCCT.BorrowedDependents.Register(this, ret);',
                      '  }']
    if native in getattr(policy, 'exact_native_query_types', set()):
        lines.append(native_type_query_method(native))
    if native in getattr(policy, 'manual_lifetime_types', set()):
        lines.append(manual_begin(record))
    if native in getattr(policy, 'allocator_lease_types', set()):
        lines.append(allocator_begin(record))
    features: list[str] = []
    visible_names = [method.name for method in policy.visible_methods(record)]
    scalar_setters = scalar_assignments(bindings, policy.config.get('rid', 'win-x64'), policy.enums, visible_names)
    bounded_forms = bounded_captures(bindings, policy.config.get('rid', 'win-x64'), policy.enums,
        visible_names) if policy.config.get('bounded_stream_captures') else {}
    value_setters = value_assignments(bindings, policy.config.get('rid', 'win-x64'), policy.enums, visible_names)
    handle_setters = handle_assignments(bindings, policy.config.get('rid', 'win-x64'), policy.enums, visible_names)
    view_helpers = mutable_views(bindings, policy.config.get('rid', 'win-x64'), policy.enums, visible_names)
    view_typemaps: set[tuple[str, str, str]] = set()
    if (record.default_constructible and not record.abstract and not record.allocation_reason
            and not any(binding.method.kind == "CXXConstructorDecl" and any(not parameters for parameters in alternatives(binding)) for binding in bindings)):
        lines.append(f"  static {handle} Create() {{ return {handle}(new {native}()); }}")
        emitted.add("Create()")
    implicit_copy = getattr(policy, 'implicit_transient_copies', {}).get(native)
    if implicit_copy:
        if record.abstract or record.allocation_reason or not record.copyable:
            raise ValueError('Reviewed implicit transient copy is not constructible: ' + native)
        lines.append(implicit_copy_factory(implicit_copy, handle))
    for binding in bindings:
        original_binding = binding
        method = binding.method
        row = binding_member(record.module, native, "Handle_" + identifier(native), binding, "shared_handle_forwarder")
        row["native_type"] = native
        for parameters in alternatives(binding):
            binding = named_variant(original_binding, parameters)
            if method.kind == "CXXConstructorDecl":
                factory = binding.name if len(parameters) in (original_binding.overload_aliases or {}) else 'Create'
                signature = factory + "(" + parameter_text(parameters) + ")"
                if signature not in emitted:
                    arguments=(transient_constructor_arguments(binding, parameters) if binding.call_borrowed_transients else
                               array_constructor_arguments(binding,parameters) if binding.fixed_array_arguments else
                               retained_constructor_arguments(binding, parameters) if binding.retained_cstring else
                               raw_pointers.call_arguments(binding, parameters))
                    before = retained_cstring_guards(binding)
                    if binding.call_borrowed_transients:
                        before = ' '.join(transient_pin_statements(binding.call_borrowed_transients))
                    preamble = before + ' ' if before else ''
                    retained = retained_statement(binding, parameters, 'ret')
                    if retained:
                        target = 'OCCT_Retain_' + hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                        lines[1:1] = [f'%rename({factory}) {handle}::{target};',
                                      f'%typemap(csout, excode=SWIGEXCODE) {handle} {handle}::{target} {{',
                                      '    $&csclassname ret = new $&csclassname($imcall, true);$excode',
                                      *retained, '    return ret;', '  }']
                        signature_text = target + signature[len(factory):]
                    else:
                        target, signature_text = factory, signature
                    allocated = f'OCCTBinding::GloballyAllocated<{native}>' if record.allocation_reason else native
                    lines.append(f"  static {handle} {signature_text} {{ {preamble}return {handle}(new {allocated}(" + arguments + ")); }")
                    emitted.add(signature)
                    features += tag(row, handle + "::" + target, parameters, handle)
            else:
                signature = declaration(method, parameters, name=binding.name, result=binding.result)
                if binding.name in ('GetType', 'ToString', 'GetHashCode') and not parameters:
                    features.append(f'%csmethodmodifiers {handle}::{binding.name}()' + (' const' if method.const else '') + ' "public new";')
                target = binding.name
                if signature not in emitted:
                    if binding.result_owners or binding.result_share or retained_statement(binding, parameters, 'this'):
                        target = 'OCCT_Retain_' + hashlib.sha256((method.signature + signature).encode()).hexdigest()[:12]
                        lines[1:1] = [f'%rename({binding.name}) {handle}::{target};',
                                      *(owned_result_typemap(binding, f'{handle}::{target}') if binding.result_owners or binding.result_share else
                                        retained_call_typemap(binding, parameters, f'{handle}::{target}'))]
                    lines.append(_forward(record, binding, parameters, target, handle=True))
                    emitted.add(signature)
                features += tag(row, handle + "::" + target, parameters, binding.result, method.const and not method.static)
        scalar_features, scalar_code = _scalar_reference_helpers(record, original_binding, row,
            scalar_setters.get(method.signature, []), handle, handle=True)
        features += scalar_features
        lines += scalar_code
        bounded_features, bounded_code = _bounded_stream_helpers(record, row,
            bounded_forms.get(method.signature, []), handle, handle=True)
        features += bounded_features
        lines += bounded_code
        value_features, value_code = _scalar_reference_helpers(record, original_binding, row,
            value_setters.get(method.signature, []), handle, handle=True, category='value_reference_setters')
        features += value_features
        lines += value_code
        handle_features, handle_code = _scalar_reference_helpers(record, original_binding, row,
            handle_setters.get(method.signature, []), handle, handle=True,
            rid=policy.config.get('rid', 'win-x64'), enums=policy.enums, category='handle_reference_setters')
        features += handle_features
        lines += handle_code
        view_features, view_code = _mutable_view_helpers(record, original_binding, row,
            view_helpers.get(method.signature, []), handle, handle=True,
            rid=policy.config.get('rid', 'win-x64'), enums=policy.enums, emitted_typemaps=view_typemaps)
        features += view_features
        lines += view_code
        support.append(row)
    if policy.config.get('auto_shared_containers'):
        for base in record.bases:
            # D179 batch 6: a reference-counted container (NCollection_Shared) keeps its elements in a
            # container base. They cross as one independent copy, or are replaced by one assignment.
            container = policy.container(base) if base not in policy.records else None
            if container is None or container.handle_managed:
                continue
            guard = 'if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle");'
            lines += [f'  {base} CopyContainer() const {{ {guard} return static_cast<const {base}&>(**$self); }}',
                      f'  void AssignContainer(const {base}& value) {{ {guard} static_cast<{base}&>(**$self) = value; }}']
            break
    for base in base_view_names(record, policy, getattr(policy, 'base_views', ())):
        typemap, member = base_view(handle, base, identifier(base), '**$self', NULL_HANDLE)
        lines[1:1] = typemap
        lines.append(member)
    kept = getattr(policy, 'kept_references', None)
    in_arena = kept is not None and kept.in_arena(native)
    if in_arena:
        # Every overload of DownCast has one argument named value.
        lines[1:1] = [*inherited_proxy_typemap(handle, f'{handle}::Share', 'this'),
                      *inherited_proxy_typemap(handle, f'{handle}::DownCast', 'value')]
    for base in sorted(policy.transient_ancestors(record)):
        base_handle = f"opencascade::handle<{base}>"
        if in_arena:
            lines[1:1] = inherited_proxy_typemap(base_handle, f'{handle}::As{identifier(base)}', 'this')
        lines += [
            f"  {base_handle} As{identifier(base)}() const {{ return {base_handle}(*$self); }}",
            f"  static {handle} DownCast(const {base_handle}& value) {{ return {handle}::DownCast(value); }}",
        ]
    extent_features, helpers = _field_extent_helpers(record, bindings, scope=handle)
    features += extent_features
    lines += [*helpers, "}", f"%template(Handle_{identifier(native)}) {handle};"]
    return [*features, *lines]


def _namespace(scope: dict, bindings: list[BindingMethod], support: list[dict], static_owner: Record | None = None,
               bounded=False, rid='win-x64', enums=()) -> list[str]:
    name = scope["name"]
    utility = "OCCT_AutoNamespace_" + (identifier(name) or scope["module"])
    # A proxy named exactly like the C++ namespace is rejected by SWIG's
    # symbol table, silently dropping functions with warning 302.
    public = identifier(name) if static_owner else identifier(name) + "Functions" if name else f"OCCT{scope['module']}Functions"
    # Namespace forwarders have no native instance or ownership. Do not emit
    # IDisposable/finalizers with an inaccessible destructor and dead code.
    lines = [f"%rename({public}) {utility};", f'%typemap(csclassmodifiers) {utility} "public static class";',
             *[f'%typemap({kind}) {utility} "";' for kind in ('csbody', 'csinterfaces', 'csdispose', 'csdisposing')],
             "%inline %{", f"class {utility} {{", "public:"]
    seen: set[str] = set()
    features: list[str] = []
    ns_reserved = ([method.name for method in static_owner.methods] if static_owner else
                   [method['name'] for method in scope.get('methods', [])])
    scalar_setters = scalar_assignments(bindings, reserved_names=ns_reserved)
    bounded_forms = bounded_captures(bindings, rid, enums, ns_reserved) if bounded else {}
    value_setters = value_assignments(bindings, rid, enums, ns_reserved)
    handle_setters = handle_assignments(bindings, rid, enums, ns_reserved)
    for binding in bindings:
        original_binding = binding
        method = binding.method
        row = binding_member(scope["module"], name, public, binding, "static_class_forwarder" if static_owner else "namespace_forwarder")
        for parameters in alternatives(binding):
            binding = named_variant(original_binding, parameters)
            signature = f"static {binding.result} {binding.name}({parameter_text(parameters)})"
            if signature in seen:
                continue
            seen.add(signature)
            forwarded = Method(**{**method.__dict__, "static": True})
            forwarded_binding = BindingMethod(forwarded, binding.result, binding.parameters, copy_return=binding.copy_return,
                                             stream_capture=binding.stream_capture, immutable_cstring=binding.immutable_cstring,
                                             exception_storage=binding.exception_storage)
            forwarded_binding.exception_cstring = binding.exception_cstring
            forwarded_binding.owned_cstring = binding.owned_cstring
            forwarded_binding.stream_alias = binding.stream_alias
            forwarded_binding.stream_arguments = binding.stream_arguments
            forwarded_binding.native_default_expressions = binding.native_default_expressions
            forwarded_binding.fixed_array_arguments=binding.fixed_array_arguments
            forwarded_binding.call_borrowed_transients = binding.call_borrowed_transients
            forwarded_binding.utf16_arguments = binding.utf16_arguments
            forwarded_binding.rvalue_copies = binding.rvalue_copies
            forwarded_binding.string_view_arguments = binding.string_view_arguments
            forwarded_binding.string_view_return = binding.string_view_return
            forwarded_binding.raw_pointers = binding.raw_pointers
            forwarded_binding.raw_pointer_return = binding.raw_pointer_return
            forwarded_binding.result_expression = binding.result_expression
            forwarded_binding.argument_expressions = binding.argument_expressions
            forwarded_binding.reference_result = binding.reference_result
            forwarded_binding.utf16_return = binding.utf16_return
            forwarded_binding.transient_reference_return = binding.transient_reference_return
            owner = static_owner or Record(utility, name, "", scope["module"])
            lines.append(_forward(owner, forwarded_binding, parameters, binding.name))
            features += tag(row, utility + "::" + binding.name, parameters, binding.result)
        owner = static_owner or Record(utility, name, '', scope['module'])
        scalar_features, scalar_code = _scalar_reference_helpers(owner, original_binding, row,
            scalar_setters.get(method.signature, []), utility, namespace=True)
        features += scalar_features
        lines += scalar_code
        bounded_features, bounded_code = _bounded_stream_helpers(owner, row,
            bounded_forms.get(method.signature, []), utility, namespace=True, rid=rid, enums=enums)
        features += bounded_features
        lines += bounded_code
        value_features, value_code = _scalar_reference_helpers(owner, original_binding, row,
            value_setters.get(method.signature, []), utility, namespace=True, category='value_reference_setters')
        features += value_features
        lines += value_code
        handle_features, handle_code = _scalar_reference_helpers(owner, original_binding, row,
            handle_setters.get(method.signature, []), utility, namespace=True, rid=rid, enums=enums, category='handle_reference_setters')
        features += handle_features
        lines += handle_code
        support.append(row)
    if static_owner:
        extent_features, helpers = _field_extent_helpers(static_owner, bindings, scope=utility)
        features += extent_features
        lines += helpers
    lines += ["};", "%}"]
    return [*features, *lines] if seen else []



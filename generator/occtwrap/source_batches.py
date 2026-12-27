"""Admit completed source-only batches without promoting their binary status."""
from copy import deepcopy


QUALIFIED_INPUT_STATES = {
    'passed_syntax_and_inputs_only',
    'passed_dynamic_numeric_inputs_only',
    'passed_allocator_inputs_and_focused_SWIG_only',
    'passed_allocator_operations_inputs_and_focused_SWIG_only',
    'passed_exception_support_inputs_and_focused_SWIG_only',
    'passed_exception_cstring_inputs_and_focused_SWIG_only',
    'passed_overload_alias_inputs_and_focused_SWIG_only',
    'passed_fixed_array_inputs_and_focused_SWIG_only',
    'passed_inline_cstring_inputs_and_focused_SWIG_only',
    'passed_container_alias_inputs_and_focused_SWIG_only',
    'passed_persistent_inputs_and_OCAF_SWIG_only',
    'passed_collection_iterator_inputs_and_affected_SWIG_only',
    'passed_mesh_iterator_inputs_and_affected_SWIG_only',
    'passed_document_cursor_inputs_and_affected_SWIG_only',
    'passed_scalar_reference_inputs_only',
    'passed_default_scalar_pointer_inputs_only',
    'passed_scoped_callback_inputs_only',
    'passed_topology_cursor_inputs_only',
    'passed_bounded_and_value_reference_inputs_only',
    'passed_feature_form_state_inputs_only',
    'passed_call_borrowed_transient_inputs_only',
    'passed_transient_copy_constructor_inputs_only',
    'passed_surface_property_alias_inputs_only',
    'passed_exact_type_and_uniform_abscissa_inputs_only',
    'passed_native_version_inputs_only',
    'passed_STEP_reader_stream_inputs_only',
    'passed_persistence_driver_callback_inputs_only',
    'passed_descriptor_Name_inputs_only',
    'passed_owned_CString_inputs_and_affected_SWIG_only',
    'passed_literal_CString_inputs_and_affected_SWIG_only',
    'passed_stream_alias_inputs_and_affected_SWIG_only',
    'passed_memory_stream_inputs_and_affected_SWIG_only',
    'passed_retained_CString_inputs_and_affected_SWIG_only',
    'passed_source_overlay_CMake_and_inputs_only',
}


def cumulative_config(current, prior, receipt):
    if receipt.get('status') not in QUALIFIED_INPUT_STATES:
        raise ValueError('Combined source inputs must have a successful source-only qualification')
    config = deepcopy(current)
    for key in ('concrete_template_types', 'concrete_template_member_types'):
        for rows in (current.get(key), prior.get(key)):
            if not isinstance(rows, list) or any(not isinstance(row, str) for row in rows) or len(set(rows)) != len(rows):
                raise ValueError('Explicit candidate template selection is absent/invalid: '+key)
        config[key] = list(dict.fromkeys([*current[key], *prior[key]]))
    # These are measured inputs, not old policy options. emit requalifies every
    # concrete instance and current source contract before any SWIG invocation.
    for key in ('production_toolchain', 'occt_feature_inputs'):
        if not isinstance(prior.get(key), dict):
            raise ValueError('Measured source batch input is missing: '+key)
        config[key] = deepcopy(prior[key])
    if prior.get('persistent_template_qualification'):
        config['persistent_template_qualification'] = deepcopy(prior['persistent_template_qualification'])
    return config

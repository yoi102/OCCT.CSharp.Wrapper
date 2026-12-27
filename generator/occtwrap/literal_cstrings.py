"""Batch class/member CString returns backed by literal/null control paths."""
from .cstring_flow import classify
from .owned_cstrings import observation as original_observation,qualify as qualify_original


def candidates(index):
    owned={p['declaration']['signature'] for b in index.get('owned_cstring_returns',{}).get('batches',[]) for p in b['observations']}
    exceptions={p['signature'] for p in index.get('exception_cstring_literals',{}).get('literals',[])}
    result={}
    for record in index['records']:
        if record.get('template') or record.get('concrete_template') or record.get('persistent_template'):continue
        methods={m['native_symbol']:m for m in record['methods'] if m.get('native_symbol')
                 and m.get('access')=='public' and not m.get('template') and not m.get('deleted') and not m.get('abstract')
                 and m.get('linkage') in ('visible_definition','installed_native_export','virtual_dispatch')
                 and not m.get('immutable_cstring_origin') and m['signature'] not in owned|exceptions
                 and ''.join(m['result'].split()) in ('constchar*','charconst*')}
        if methods:result[record['qualified_name']]={'record':record,'methods':methods}
    return result


def observation(node,reader,record,method,discovery):
    return original_observation(node,reader,record,method,discovery,classifier=classify)


def qualify(index,discovery,config):
    return qualify_original(index,discovery,config,candidate_factory=candidates,classifier=classify,
                            bundle_key='literal_cstring_returns',require_storage=False)

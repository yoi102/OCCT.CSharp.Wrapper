"""Reviewed native pointer views; lifetime aliases follow actual public bases."""
from pathlib import Path
from .model import read_json,sha256

VIEW_TYPES={'double':'DoubleBufferView','unsigned long long':'UInt64BufferView',
            'int':'Int32BufferView','float':'Float32BufferView',
            'short':'Int16BufferView','unsigned int':'UInt32BufferView',
            'unsigned char':'UInt8BufferView','bool':'BooleanBufferView'}

def qualify(index:dict,discovery:dict,config:dict)->list[dict]:
    recipes=config.get('buffer_view_contracts')
    if recipes is None:
        recipes=read_json(Path(__file__).resolve().parents[1]/'config/buffer-views.json').get(config['rid'],[])
    records={r['qualified_name']:r for r in index['records']};selected=[];seen=set()
    for recipe in recipes:
        if not recipe['methods']:raise ValueError('Buffer view recipe has no exact declarations')
        record=records.get(recipe['type'])
        if record is None:continue
        methods={m['signature']:m for m in record['methods']}
        pending=[r for r in recipe['methods'] if r['signature'] in methods]
        if not pending and not config.get('require_buffer_contracts',False):continue
        if config.get('require_buffer_contracts',False) and len(pending)!=len(recipe['methods']):
            raise ValueError('Required buffer view declaration is missing: '+recipe['type'])
        headers=[h for h in discovery['headers'] if h['include']==recipe['header']]
        if (record['module']!=recipe['module'] or len(headers)!=1 or headers[0]['sha256']!=recipe['header_sha256']
                or sha256(Path(headers[0]['path']))!=recipe['header_sha256']):
            raise ValueError('Buffer view owner/header requires review: '+recipe['type'])
        for rule in pending:
            method=methods[rule['signature']];element=rule['element'];mode=rule['mode']
            expected=('const ' if mode=='read_only' else '')+element+' *'
            if (element not in VIEW_TYPES or mode not in ('read_only','mutable') or method['result']!=expected
                    or method.get('native_symbol')!=rule['native_symbol'] or method.get('access','public')!='public'
                    or method.get('static') or method.get('parameters') or method.get('deleted') or method.get('template')
                    or method.get('linkage')=='missing_native_definition' or (mode=='mutable' and method.get('const'))
                    or (recipe['type'],rule['signature']) in seen):
                raise ValueError('Buffer view native identity/access requires review: '+rule['signature'])
            length=rule['length']
            if set(length)=={'fixed'}:
                if type(length['fixed']) is not int or not 0<length['fixed']<=0xffffffff:
                    raise ValueError('Buffer view fixed length is invalid')
                length_method=None
            elif set(length)=={'signature','native_symbol'}:
                length_method=methods.get(length['signature'])
                if (length_method is None or length_method.get('native_symbol')!=length['native_symbol']
                        or not length_method.get('const') or length_method.get('static') or length_method.get('parameters')
                        or length_method.get('access','public')!='public' or length_method.get('deleted')
                        or length_method.get('linkage')=='missing_native_definition'
                        or length_method['result'] not in ('int','unsigned int','size_t','std::size_t','long long','unsigned long long')):
                    raise ValueError('Buffer view length accessor requires review: '+rule['signature'])
            else:raise ValueError('Unknown buffer view length protocol')
            seen.add((recipe['type'],rule['signature']))
            selected.append({**rule,'type':recipe['type'],'module':record['module'],'header':recipe['header'],
                             'header_sha256':recipe['header_sha256'],'proxy':VIEW_TYPES[element],
                             'native_type':'OCCTBinding::BufferView<'+element+'>','method_name':method['name'],
                             'length_method':length_method['name'] if length_method else None})
    return selected

def lifetime_traits(records:dict,targets:set[str],selected:list)->list[str]:
    lines=[]
    def paths(name,active=()):
        if name in active:raise ValueError('Cyclic buffer lifetime inheritance')
        result=[()] if name in targets else []
        for base in records[name].bases:
            if base in records:
                result += [(base,*tail) for tail in paths(base,(*active,name))]
        return result
    for record in selected:
        chain=paths(record.qualified_name)
        if not chain:continue
        native='opencascade::handle<'+record.qualified_name+'>' if record.transient else record.qualified_name
        addresses=['proxy']
        if not record.transient:
            for path in chain:
                expression='proxy'
                for base in path:expression=f'static_cast<const {base}*>({expression})'
                addresses.append(expression)
        lines += ['namespace OCCTBinding {',f'template<> struct ViewProxyTraits<{native}> {{',
                  '  static constexpr bool Enabled=true;',
                  f'  static std::vector<const void*> Aliases(const {native}* proxy) {{ return {{'+', '.join(addresses)+'}; }',
                  '};','}']
    return lines

def factory(record,binding)->str:
    rule=binding.buffer_view;native=record.qualified_name
    storage='opencascade::handle<'+native+'>' if record.transient else native
    def access(name,constant):
        if record.transient:
            check='auto* owner=static_cast<const '+storage+'*>(pointer); if(owner->IsNull()) throw OCCTBinding::GuardNullObject("Null buffer owner Handle"); '
            expression=f'static_cast<const {native}&>(**owner).' if constant else '(*owner)->'
            value=expression+name+'()'
            return check,'return '+('std::addressof('+value+')' if rule.get('access_shape')=='scalar_reference' else value)+';'
        cast='static_cast<const '+native+'*>(pointer)' if constant else 'static_cast<'+native+'*>(const_cast<void*>(pointer))'
        value=f'{cast}->{name}()'
        return '', 'return '+('std::addressof('+value+')' if rule.get('access_shape')=='scalar_reference' else value)+';'
    pre,body=access(rule['method_name'],binding.method.const)
    reader='[](const void* pointer) -> const '+rule['element']+'* { '+pre+body+' }'
    writer='nullptr'
    if rule['mode']=='mutable':
        pre,body=access(rule['method_name'],False)
        writer='[](void* pointer) -> '+rule['element']+'* { '+pre+body+' }'
    if rule['length_method']:
        pre,body=access(rule['length_method'],True)
        # Replace the return expression only; it comes from the qualified
        # original member identity, never from user-supplied C++ source text.
        expression=body[len('return '):-1]
        length='[](const void* pointer) -> std::size_t { '+pre+'return OCCTBinding::CheckedViewLength('+expression+'); }'
    else:length='[](const void*) -> std::size_t { return '+str(rule['length']['fixed'])+'ULL; }'
    return rule['native_type']+'::Create($self, '+reader+', '+writer+', '+length+')'

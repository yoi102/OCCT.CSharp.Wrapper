"""Re-extract inline literal returns from already successful, frozen raw ASTs."""
from pathlib import Path
import gzip
import json
from dataclasses import asdict

from .clang_index import AstReader
from .model import read_json,sha256
from .type_names import TypeNames


def candidates(index):
    result={}
    groups=[(r['qualified_name'],r['header'],r['module'],r['methods']) for r in index['records']
            if not r.get('template') and not r.get('concrete_template')]
    groups += [(r['name'],None,r['module'],r['methods']) for r in index.get('scopes',[])]
    for owner,header,module,methods in groups:
        for method in methods:
            if (method.get('access','public')!='public' or method.get('template') or method.get('deleted')
                    or not method.get('definition_available') or not method.get('native_symbol')
                    or method.get('immutable_cstring_origin') or method['name']=='ExceptionType'
                    or ''.join((method.get('canonical_result') or method['result']).split()) not in ('constchar*','charconst*')):
                continue
            result[method['native_symbol']]={'owner':owner,'header':header,'module':module,'method':method}
    return result


def choose_batches(index,bindings):
    wanted=candidates(index)
    headers={}
    # Free functions can be declared in several headers; preserve their indexed
    # scope header inventory rather than guessing a name-derived source path.
    for symbol,row in wanted.items():
        names=[row['header']] if row['header'] else next(s['headers'] for s in index['scopes']
            if s['name']==row['owner'] and s['module']==row['module'])
        for header in names:headers.setdefault(header,set()).add(symbol)
    available=[]
    for path in sorted((bindings/'translation-units').glob('*/command.json')):
        receipt=read_json(path)
        if receipt.get('exit_code')!=0 or receipt.get('status') not in ('indexed','replayed_ast'):continue
        symbols=set().union(*(headers.get(h['include'],set()) for h in receipt['headers']))
        if symbols:available.append((path,symbols))
    remaining=set(wanted)
    chosen=[]
    while remaining:
        best=max(available,key=lambda row:len(row[1]&remaining),default=None)
        if best is None or not best[1]&remaining:raise ValueError('Successful raw AST coverage is incomplete for inline C strings')
        chosen.append((best[0],sorted(best[1]&remaining)))
        remaining-=best[1]
        available.remove(best)
    return wanted,chosen


def verify_declarations(prior,current,replayed):
    """Keep positional declaration identity, including colliding template text.

    Uninstantiated template overloads can have identical printed signatures.
    They are not the same declaration and must not overwrite each other in a
    signature-keyed audit dictionary.
    """
    if set(prior)!=set(current) or any(prior[key]!=current[key] for key in prior if key not in ('records','scopes')):
        raise ValueError('Original non-declaration index observations changed')
    for collection in ('records','scopes'):
        if len(prior.get(collection,[]))!=len(current.get(collection,[])):
            raise ValueError('Original declaration container count changed')
        for before,after in zip(prior.get(collection,[]),current.get(collection,[])):
            if (set(before)!=set(after) or any(before[key]!=after[key] for key in before if key!='methods')
                    or len(before['methods'])!=len(after['methods'])):
                raise ValueError('Original declaration owner/storage changed')
            for original,actual in zip(before['methods'],after['methods']):
                expected={**original}
                if original.get('native_symbol') in replayed:
                    expected['immutable_cstring_origin']=replayed[original['native_symbol']]['origin']
                if actual!=expected:
                    raise ValueError('Original declaration changed outside extracted literal evidence: '+original['signature'])


def extract_batch(index,receipt_path,symbols):
    receipt=read_json(receipt_path)
    command=receipt['command']
    if receipt.get('exit_code')!=0 or '-fsyntax-only' not in command or '-ast-dump=json' not in command:
        raise ValueError('Inline C-string replay needs an original successful raw AST command')
    ast=receipt_path.parent/receipt['ast']
    if ast.name!='ast.json.gz' or sha256(ast)!=receipt['ast_sha256']:
        raise ValueError('Original compressed AST changed')
    source=Path(command[-1])
    if not source.is_file():raise ValueError('Original AST TU source is missing')
    installed=[arg[2:] for arg in command if arg.startswith('-I') and 'occt-install' in arg]
    if len(installed)!=1:raise ValueError('Original installed-header context is ambiguous')
    for header in receipt['headers']:
        if (sha256(Path(header['path']))!=header['sha256']
                or sha256(Path(installed[0])/header['include'])!=header['sha256']):
            raise ValueError('Original source/installed AST header changed: '+header['include'])
    wanted=candidates(index)
    if not set(symbols)<=wanted.keys():raise ValueError('Unknown inline C-string symbol requested')
    names=TypeNames(index.get('aliases',[]),[r['qualified_name'] for r in index['records']]+[r['name'] for r in index.get('enums',[])])
    with gzip.open(ast,'rt',encoding='utf-8') as stream:tree=json.load(stream)
    reader=AstReader({},instance_literals=True)
    reader.prepare_locations(tree)
    found={}
    stack=[tree]
    while stack:
        node=stack.pop()
        symbol=node.get('mangledName')
        if symbol in symbols and any(c.get('kind')=='CompoundStmt' for c in node.get('inner',[])):
            row=wanted[symbol]
            expected=row['method']
            actual=reader.method(node,expected.get('access','public'),row['owner'])
            for key in ('signature','native_symbol','kind','static','const','virtual_method','ref_qualifier','parameters'):
                if asdict(actual)[key]!=expected.get(key):raise ValueError('Original inline method identity changed: '+expected['signature']+' '+key)
            if names.resolve(actual.result,row['owner'])!=names.resolve(expected.get('canonical_result') or expected['result'],row['owner']):
                raise ValueError('Original inline C-string result changed')
            value={'signature':actual.signature,'native_symbol':symbol,'origin':actual.immutable_cstring_origin}
            if symbol in found and found[symbol]!=value:raise ValueError('Conflicting inline C-string definitions')
            found[symbol]=value
        stack.extend(reversed(node.get('inner',[])))
    if set(found)!=set(symbols):raise ValueError('Original raw AST omitted requested inline definitions')
    return {'status':'passed_original_raw_AST_extraction_only','execution':'no_compiler_invocation',
        'original_command':{'path':str(receipt_path),'sha256':sha256(receipt_path)},
        'raw_AST':{'path':str(ast),'sha256':receipt['ast_sha256']},
        'source':{'path':str(source),'sha256':sha256(source)},'methods':list(found.values())}

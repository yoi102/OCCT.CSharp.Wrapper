"""Reuse original complete AST bytes for an entire inline C-string category."""
from pathlib import Path
import argparse
import subprocess
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.inline_cstrings import choose_batches,extract_batch

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--index',type=Path,required=True)
parser.add_argument('--bindings',type=Path)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--extract',type=Path)
parser.add_argument('--symbols',nargs='*')
parser.add_argument('--reuse',type=Path,help='Reuse exact completed raw-AST batch outputs after identity/hash checks')
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
index=read_json(args.index)
if args.extract:
    if root.exists():raise ValueError('Do not overwrite extracted raw AST evidence')
    write_json(root,extract_batch(index,args.extract,args.symbols))
else:
    root.mkdir(exist_ok=False)
    state={'status':'in_progress','started_at':now(),'execution':'no_Clang_SWIG_or_binary_compilation',
        'base_index':{'path':str(args.index),'sha256':sha256(args.index)},'batches':[]}
    write_json(root/'checks.json',state)
    try:
        wanted,chosen=choose_batches(index,args.bindings.resolve(strict=True))
        state.update(candidate_declarations=len(wanted),batches_planned=len(chosen))
        write_json(root/'checks.json',state)
        matched=set()
        for number,(receipt,symbols) in enumerate(chosen):
            output=root/('batch-'+str(number).zfill(3)+'.json')
            # One Python process per large AST releases its full JSON/location
            # caches on exit. No new Clang parse, object, bridge or C# build.
            command=[sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'--index',str(args.index),
                '--output',str(output),'--extract',str(receipt),'--symbols',*symbols]
            reused=None
            if args.reuse:
                prior=read_json(args.reuse/'checks.json')
                if prior['base_index']['sha256']!=state['base_index']['sha256']:raise ValueError('Raw replay reuse base index changed')
                for evidence in prior['batches']:
                    if sha256(Path(evidence['path']))!=evidence['sha256']:raise ValueError('Prior raw replay batch changed')
                    batch=read_json(Path(evidence['path']))
                    if (Path(batch['original_command']['path'])==receipt
                            and {r['native_symbol'] for r in batch['methods']}==set(symbols)):
                        for key in ('original_command','raw_AST','source'):
                            if sha256(Path(batch[key]['path']))!=batch[key]['sha256']:raise ValueError('Prior raw AST provenance changed')
                        reused={**batch,'reused_from':evidence}
                        break
            if reused:write_json(output,reused)
            else:subprocess.run(command,cwd=workspace,check=True)
            result=read_json(output)
            for row in result['methods']:
                wanted[row['native_symbol']]['method']['immutable_cstring_origin']=row['origin']
                matched.add(row['native_symbol'])
            state['batches'].append({'path':str(output),'sha256':sha256(output)})
            state.update(declarations_replayed=len(matched),literal_declarations=sum(bool(r['method'].get('immutable_cstring_origin')) for r in wanted.values()))
            write_json(root/'checks.json',state)
            print(f'inline-C-string-raw-AST={number+1}/{len(chosen)} symbols={len(matched)}/{len(wanted)}',flush=True)
        if matched!=wanted.keys():raise ValueError('Whole inline C-string category replay is incomplete')
        write_json(root/'index.json',index)
        state.update(status='passed_original_inline_cstring_AST_replay_only',output_index={'path':str(root/'index.json'),'sha256':sha256(root/'index.json')})
    except BaseException as error:
        state.update(status='failed',error=type(error).__name__+': '+str(error))
        raise
    finally:
        state['finished_at']=now()
        write_json(root/'checks.json',state)

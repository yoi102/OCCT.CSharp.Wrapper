"""Retain exact reviewed semantic-index diagnostics, without suppression."""
from pathlib import Path
import re
from .model import read_json,sha256
from .provenance import fingerprint


def verify_replay(actual, recorded):
    """Allow a source-only workspace copy, while retaining both manifest hashes."""
    if len(actual)!=len(recorded):
        raise ValueError('C-string source diagnostic review changed')
    for current,old in zip(actual,recorded):
        if (sha256(Path(old['review_manifest']))!=old['review_manifest_sha256']
                or {k:v for k,v in current.items() if k!='review_manifest'}
                != {k:v for k,v in old.items() if k!='review_manifest'}):
            raise ValueError('C-string source diagnostic review changed')


def placeholders(workspace,config,command):
    """Location prefixes that differ between isolated workspaces and runs, longest first.

    Only where things live is replaced. Flags, file names, line numbers and
    every warning text stay exact, and file contents are checked by hash.
    """
    pairs=[]
    install=config.get('install_root')
    if install:
        # artifacts/production/<rid>/<run-id>/occt-install -> the run's artifact root
        pairs.append((str((Path(workspace)/install).parent),'<run>'))
    for row in config.get('occt_feature_inputs',{}).get('dependencies',[]):
        pairs.append((str(row['install_root']),'<dep:'+row['id']+'>'))
    pairs.append((str(Path(command[0]).parent),'<clang>'))
    pairs.append((str(Path(workspace)),'<workspace>'))
    return sorted(pairs,key=lambda pair:-len(pair[0]))


def normalize(text,pairs):
    for prefix,token in pairs:
        prefix=str(Path(prefix).resolve()) if Path(prefix).is_absolute() else prefix
        for spelling in {prefix,prefix.replace('\\','/'),prefix.replace('/','\\'),prefix.replace('\\','\\\\')}:
            text=re.sub(re.escape(spelling),lambda _:token,text,flags=re.I if '\\' in prefix or ':' in prefix else 0)
    return text


def template_fingerprints(workspace,config,command,diagnostics):
    pairs=placeholders(workspace,config,command)
    normalized_command=[normalize(part,pairs) for part in command]
    normalized_log=normalize(diagnostics.read_bytes().decode('utf-8'),pairs)
    return fingerprint(normalized_command),fingerprint(normalized_log),pairs


def resolve_template(path,pairs):
    for prefix,token in pairs:
        if path.startswith(token):
            return Path(prefix)/path[len(token):].lstrip('/\\')
    return Path(path)


def review(workspace,config,subject,command,diagnostics):
    if diagnostics.stat().st_size==0:return []
    manifest=config.get('semantic_diagnostic_reviews')
    if not manifest:raise ValueError('Semantic source diagnostics require an exact recorded review')
    path=workspace/manifest
    rows=read_json(path)['reviews']
    command_template,log_template,pairs=template_fingerprints(workspace,config,command,diagnostics)
    exact=[r for r in rows if r['subject']==subject and r['rid']==config['rid']
           and r.get('command_fingerprint')==fingerprint(command)]
    # A template row binds the same flags/source/diagnostics independently of the
    # isolated workspace, run artifact and dependency install locations.
    templated=[r for r in rows if r['subject']==subject and r['rid']==config['rid']
               and r.get('command_template_fingerprint')==command_template]
    candidates=exact or templated
    if len(candidates)!=1:raise ValueError('No unique review for these semantic source diagnostics')
    row=candidates[0]
    diagnostics_match=(sha256(diagnostics)==row['diagnostics_sha256'] if exact
                       else log_template==row['diagnostics_template_fingerprint'])
    if (not diagnostics_match or sha256(Path(command[0]))!=row['clang_sha256']
            or sha256(Path(command[-1]))!=row['source_sha256']):
        raise ValueError('Reviewed semantic source, compiler or diagnostic bytes changed')
    text=diagnostics.read_text(encoding='utf-8')
    warnings=re.findall(r'^.+?:\d+:\d+: warning: (.+)$',text,re.M)
    if warnings!=row['warning_messages'] or re.search(r'\b(?:fatal )?error:',text):
        raise ValueError('Semantic diagnostic review does not cover every actual warning/error')
    for source in row['sources'] if exact else row['template_sources']:
        if sha256(resolve_template(source['path'],pairs))!=source['sha256']:
            raise ValueError('Reviewed diagnostic origin header changed')
    return [{'subject':subject,'kind':row['kind'],'count':len(warnings),'messages':warnings,
             'review_manifest':str(path),'review_manifest_sha256':sha256(path),
             'diagnostics_sha256':row['diagnostics_sha256'],'policy':'retain_original_diagnostics_no_suppression',
             'reason':row['reason']}]

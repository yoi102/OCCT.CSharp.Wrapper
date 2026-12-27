from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import write_json,sha256
from occtwrap.provenance import fingerprint
from occtwrap.semantic_diagnostics import review,verify_replay


class SemanticDiagnostics(unittest.TestCase):
    def fixture(self,root):
        compiler,source,header,log=[root/name for name in ('compiler.exe','source.cxx','third.hxx','diagnostics.log')]
        compiler.write_bytes(b'frozen compiler');source.write_text('source');header.write_text('pragma origin')
        log.write_text(str(header)+":1:1: warning: unknown warning group '-W4244', ignored [-Wunknown-warning-option]\n")
        command=[str(compiler),'-fsyntax-only',str(source)]
        row={'subject':'Subject','rid':'win-x64','command_fingerprint':fingerprint(command),'clang_sha256':sha256(compiler),
             'source_sha256':sha256(source),'diagnostics_sha256':sha256(log),
             'warning_messages':["unknown warning group '-W4244', ignored [-Wunknown-warning-option]"],
             'sources':[{'path':str(header),'sha256':sha256(header)}],'kind':'reviewed_pragma','reason':'exact input review'}
        write_json(root/'review.json',{'reviews':[row]})
        return {'rid':'win-x64','semantic_diagnostic_reviews':'review.json'},command,log,header,compiler,source

    def test_exact_review_keeps_warning_text_and_never_changes_the_command_or_log(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config,command,log,header,compiler,source=self.fixture(root)
            before=log.read_bytes();result=review(root,config,'Subject',command,log)
            self.assertEqual(1,result[0]['count']);self.assertEqual('retain_original_diagnostics_no_suppression',result[0]['policy'])
            self.assertEqual(before,log.read_bytes())

    def test_changed_additional_or_unreviewed_diagnostics_and_inputs_are_rejected(self):
        for mutation in ('log','header','compiler','source','command','subject','missing_review'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);config,command,log,header,compiler,source=self.fixture(root)
                if mutation=='log':log.write_text(log.read_text()+'new warning\n')
                elif mutation=='header':header.write_text('changed')
                elif mutation=='compiler':compiler.write_bytes(b'changed')
                elif mutation=='source':source.write_text('changed')
                elif mutation=='command':command.insert(1,'-DCHANGED')
                elif mutation=='missing_review':config.pop('semantic_diagnostic_reviews')
                with self.assertRaises(ValueError):review(root,config,'Other' if mutation=='subject' else 'Subject',command,log)

    def template_fixture(self,root,workspace_name,run,dependency_name):
        """Same compiler, flags, source and pragma header in a different workspace/run/dependency location."""
        workspace=root/workspace_name;dependency=root/dependency_name/'rapidjson';clang=root/'llvm'/'bin'
        for folder in (workspace/'src',workspace/'artifacts/production/win-x64'/run/'occt-install/include',dependency/'include',clang):
            folder.mkdir(parents=True,exist_ok=True)
        compiler=clang/'clang++.exe';compiler.write_bytes(b'frozen compiler')
        source=workspace/'src'/'Subject.cxx';source.write_text('source')
        header=dependency/'include'/'document.h';header.write_text('pragma origin')
        log=workspace/'diagnostics.log'
        log.write_text('In file included from '+str(source)+':1:\n'+str(header).replace('/','\\')+
                       ":2:3: warning: unknown warning group '-W4244', ignored [-Wunknown-warning-option]\n")
        include=workspace/'artifacts/production/win-x64'/run/'occt-install/include'
        command=[str(compiler),'-I'+str(include),'-I'+str(dependency/'include'),'-fsyntax-only',str(source)]
        config={'rid':'win-x64','semantic_diagnostic_reviews':'review.json',
                'install_root':'artifacts/production/win-x64/'+run+'/occt-install',
                'occt_feature_inputs':{'dependencies':[{'id':'rapidjson','install_root':str(dependency)}]}}
        return workspace,config,command,log,header,compiler,source

    def test_template_review_matches_another_workspace_run_and_dependency_location(self):
        from occtwrap.semantic_diagnostics import template_fingerprints
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            first=self.template_fixture(root,'ws-a','run-a','deps-a')
            workspace,config,command,log,header,compiler,source=first
            command_template,log_template,_=template_fingerprints(workspace,config,command,log)
            row={'subject':'Subject','rid':'win-x64','command_template_fingerprint':command_template,
                 'diagnostics_template_fingerprint':log_template,'clang_sha256':sha256(compiler),'source_sha256':sha256(source),
                 'diagnostics_sha256':sha256(log),
                 'warning_messages':["unknown warning group '-W4244', ignored [-Wunknown-warning-option]"],
                 'sources':[],'template_sources':[{'path':'<dep:rapidjson>/include/document.h','sha256':sha256(header)}],
                 'kind':'reviewed_pragma','reason':'template review'}
            second=self.template_fixture(root,'ws-b','run-b','deps-b')
            for workspace,config,command,log,*_ in (first,second):
                write_json(workspace/'review.json',{'reviews':[row]})
                self.assertEqual(1,review(workspace,config,'Subject',command,log)[0]['count'])
            workspace,config,command,log,header,compiler,source=second
            for mutation in ('flag','warning','line','header','source'):
                with self.subTest(mutation=mutation):
                    changed=list(command);original=(log.read_text(),header.read_text(),source.read_text())
                    if mutation=='flag':changed.insert(1,'-w')
                    elif mutation=='warning':log.write_text(original[0]+'x.h:1:1: warning: other\n')
                    elif mutation=='line':log.write_text(original[0].replace(':2:3:',':9:3:'))
                    elif mutation=='header':header.write_text('changed')
                    elif mutation=='source':source.write_text('changed')
                    with self.assertRaises(ValueError):review(workspace,config,'Subject',changed,log)
                    log.write_text(original[0]);header.write_text(original[1]);source.write_text(original[2])

    def test_replay_allows_identical_manifest_copy_and_rejects_changed_original_or_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config,command,log,*_=self.fixture(root)
            original=review(root,config,'Subject',command,log)
            copied=root/'copy';copied.mkdir();(copied/'review.json').write_bytes((root/'review.json').read_bytes())
            current=review(copied,config,'Subject',command,log)
            verify_replay(current,original)
            altered=[{**original[0],'count':2}]
            with self.assertRaises(ValueError):verify_replay(current,altered)
            with self.assertRaises(ValueError):verify_replay(current,[])
            (root/'review.json').write_text('changed original')
            with self.assertRaises(ValueError):verify_replay(current,original)

from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.projects import emit_native_plan
from occtwrap.linkage import export_candidates

class NativeBridgeLinks(unittest.TestCase):
    def test_unique_owner_export_and_dependent_bridge_link_follow_the_module_dag(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'modules.cmake'
            plan={'modules':[{'name':'Foundation','toolkits':[],'depends_on':[]},
                             {'name':'Rendering','toolkits':[],'depends_on':['Foundation'],'native_exports':['??1Axis@Owner@@QEAA@XZ']},
                             {'name':'D3DHost','toolkits':[],'depends_on':['Rendering']}]}
            emit_native_plan(target,plan,{'headers':[]})
            text=target.read_text()
            self.assertEqual(1,text.count('/EXPORT:??1Axis@Owner@@QEAA@XZ'))
            self.assertIn('target_link_options(OCCT.Wrapper.Rendering.Native PRIVATE',text)
            self.assertIn('target_link_libraries(OCCT.Wrapper.D3DHost.Native PRIVATE OCCT.Wrapper.Rendering.Native)',text)
            self.assertNotIn('target_link_libraries(OCCT.Wrapper.Rendering.Native PRIVATE OCCT.Wrapper.D3DHost.Native)',text)

    def test_absent_or_self_native_dependency_is_rejected(self):
        for dependency in ('Missing','Rendering'):
            with self.subTest(dependency=dependency),tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(ValueError,'Native bridge dependency'):
                    emit_native_plan(Path(tmp)/'modules.cmake',{'modules':[{'name':'Rendering','toolkits':[],'depends_on':[dependency]}]},{'headers':[]})

    def test_reviewed_window_check_is_linked_only_into_the_owning_bridge(self):
        # OCCT's Standard_Macro.hxx defines NOUSER, so IsWindow is compiled apart (D174, p62).
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'modules.cmake'
            plan={'modules':[{'name':'Foundation','toolkits':[],'depends_on':[]},
                             {'name':'Modeling','toolkits':[],'depends_on':['Foundation']},
                             {'name':'Visualization','toolkits':[],'depends_on':['Modeling']}],
                  'reviewed_input_contracts':{'window_handles':[{'module':'Visualization'}],'operation_masks':[{'module':'DataExchange'}]}}
            emit_native_plan(target,plan,{'headers':[]})
            text=target.read_text()
            self.assertEqual(1,text.count('BindingWin32Window.cxx'))
            self.assertIn('target_sources(OCCT.Wrapper.Visualization.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingWin32Window.cxx")',text)
            self.assertIn('target_link_libraries(OCCT.Wrapper.Visualization.Native PRIVATE user32)',text)
            self.assertNotIn('Modeling.Native PRIVATE user32',text)

    def test_private_nested_complete_destructor_uses_the_observed_msvc_candidate(self):
        method={'kind':'CXXDestructorDecl','native_symbol':'??_DAxis@OpenGl_GraduatedTrihedron@@QEAAXXZ'}
        self.assertIn('??1Axis@OpenGl_GraduatedTrihedron@@QEAA@XZ',export_candidates(method))
        self.assertNotIn('??1OpenGl_GraduatedTrihedron@@UEAA@XZ',export_candidates(method))

    def test_native_plan_relocates_run_local_include_directories_for_identical_regeneration(self):
        from occtwrap.delivery import compare_generated
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = {}
            # Choose workspace names that sort on opposite sides of external/deps paths.
            for label, run_id in (('a106', 'p106'), ('z106', 'r106')):
                ws = root / label / 'workspace'
                install = ws / 'artifacts' / 'production' / 'win-x64' / run_id / 'occt-install'
                occt_build = ws / 'artifacts' / 'production' / 'win-x64' / run_id / 'occt-build'
                cfg = {
                    'install_root': f'artifacts/production/win-x64/{run_id}/occt-install',
                    'compile_commands': f'artifacts/production/win-x64/{run_id}/occt-build/compile_commands.json',
                }
                plan = {
                    'modules': [{
                        'name': 'Foundation',
                        'toolkits': ['TKernel'],
                        'depends_on': [],
                        'native_compilation': {
                            'include_directories': [
                                str(root / 'deps' / 'freetype' / 'include'),
                                str(occt_build / 'include' / 'opencascade'),
                                str(install / 'include' / 'opencascade'),
                                str(ws / 'external' / 'OCCT' / 'src'),
                            ],
                            'definitions': ['HAVE_FREETYPE'],
                        },
                    }]
                }
                gen = root / f'gen-{label}'
                emit_native_plan(gen / 'modules.cmake', plan, {'headers': []}, workspace=ws, config=cfg)
                (gen / 'csharp/Foundation').mkdir(parents=True)
                (gen / 'cpp/Foundation').mkdir(parents=True)
                (gen / 'csharp/Foundation/gp_Pnt.cs').write_text('class gp_Pnt {}', encoding='utf-8')
                (gen / 'cpp/Foundation/Foundation_wrap.cxx').write_text('int x = 1;', encoding='utf-8')
                outputs[label] = gen
            left_text = (outputs['a106'] / 'modules.cmake').read_text(encoding='utf-8')
            right_text = (outputs['z106'] / 'modules.cmake').read_text(encoding='utf-8')
            self.assertEqual(left_text, right_text)
            self.assertIn('"${WRAPPER_OCCT_INSTALL_ROOT}/include/opencascade"', left_text)
            self.assertIn('"${WRAPPER_OCCT_BUILD_ROOT}/include/opencascade"', left_text)
            self.assertIn('"${CMAKE_SOURCE_DIR}/external/OCCT/src"', left_text)
            self.assertNotIn('p106', left_text)
            self.assertNotIn('r106', right_text)
            self.assertTrue(compare_generated(outputs['a106'], outputs['z106'], root / 'compare'))

if __name__=='__main__':unittest.main()

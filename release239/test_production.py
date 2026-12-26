import ast,sys,unittest,types
from pathlib import Path
from production_patch import ACCOUNT,VERSION,NOTES
root=Path(sys.argv.pop(1));src=(root/'aurora.py').read_text(encoding='utf-8');tree=ast.parse(src);names={'_whats_new_version','_whats_new_needed'};ns={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'notice','exec'),ns);need=ns['_whats_new_needed']
class Tests(unittest.TestCase):
    def test_account(self):
        assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SUPPORT_ACCOUNT' for t in n.targets));self.assertEqual(ast.literal_eval(assignment.value),ACCOUNT);self.assertEqual(ACCOUNT,'40817810600154785203');self.assertEqual(len(ACCOUNT),20);self.assertNotIn('40817810100149053738',src)
    def test_channels(self):
        d=(root/'drive.py').read_text(encoding='utf-8');u=(root/'updater.py').read_text(encoding='utf-8');self.assertIn('TAG="ect-perevody"',d);self.assertNotIn('ect-perevody-beta',d);self.assertIn('MANIFEST=BASE+"update.json"',u);self.assertNotIn('beta-update.json',u);self.assertNotIn('ECT_Perevody_Beta',src);self.assertIn('name="ECT_Perevody"',src);self.assertNotIn('_Beta_Setup.exe',u);self.assertIn('/releases/latest',src)
    def test_notice_upgrade_only(self):
        m={'from':'2.2.3','to':VERSION};self.assertTrue(need(m,VERSION,None,'ECT_Perevody'));self.assertFalse(need(m,VERSION,VERSION,'ECT_Perevody'));self.assertFalse(need(m,VERSION,None,'ECT_Perevody_Beta'));self.assertFalse(need(None,VERSION,None,'ECT_Perevody'));self.assertFalse(need({'from':VERSION,'to':VERSION},VERSION,None,'ECT_Perevody'));self.assertFalse(need({'from':'9.0.0','to':VERSION},VERSION,None,'ECT_Perevody'));self.assertFalse(need({'from':'2..2','to':VERSION},VERSION,None,'ECT_Perevody'))
    def test_release_notes(self):self.assertIn('Исправлена читаемость списка файлов',str(NOTES));self.assertIn('SHA-256',str(NOTES));self.assertIn('добровольная',src.lower())
    def test_no_payment_action(self):
        support=ast.get_source_segment(src,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_support_dialog'));self.assertNotIn('openUrl',support);self.assertNotIn('requests',support);self.assertIn('put_text(SUPPORT_ACCOUNT',support)
if __name__=='__main__':unittest.main(verbosity=2)


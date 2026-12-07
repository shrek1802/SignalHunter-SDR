import io,json,hashlib,zipfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import updater as u
class UpdateTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup); self.base=Path(self.temp.name); self.app=self.base/'app'; self.app.mkdir(); self.data=self.base/'data';self.data.mkdir(); self.work=self.base/'work'
  for k,v in dict(BASE=self.base,APP=self.app,DATA=self.data,WORK=self.work,REQUEST=self.data/'request.json',STATUS=self.data/'status.json').items():
   p=patch.object(u,k,v);p.start();self.addCleanup(p.stop)
  self.make(self.app,'0.5.2'); (self.data/'config.json').write_text('{"username":"admin","password":"test"}'); import sqlite3
  with sqlite3.connect(self.data/'signals.db') as c:c.execute('create table t(x)');c.execute('insert into t values(7)')
 def make(self,p,v):
  for f in ('radar.py','recognition.py','updater.py','server.py','web/index.html','web/app.js','web/radar.js','web/style.css'):
   q=p/f;q.parent.mkdir(exist_ok=True,parents=True);q.write_text("result={}\nresult['version']='"+v+"'\n" if f=='server.py' else '')
 def package(self,extra=None):
  root=self.base/'source';self.make(root,'0.5.3');b=io.BytesIO()
  with zipfile.ZipFile(b,'w') as z:
   for p in root.rglob('*'):
    if p.is_file():z.write(p,'signalhunter/'+str(p.relative_to(root)))
   if extra:z.writestr(extra,'bad')
  return b.getvalue()
 def test_version_and_release(self):
  self.assertGreater(u.version('v0.10.0'),u.version('0.9.9'))
  n='SignalHunter-SDR-v0.5.3.zip'; pre='https://github.com/'+u.REPO+'/releases/download/v0.5.3/'
  j={'tag_name':'v0.5.3','assets':[{'name':x,'browser_download_url':pre+x} for x in [n,n+'.sha256']]}
  with patch.object(u,'request_url',return_value=json.dumps(j).encode()):self.assertTrue(u.release('0.5.2')['available'])
 def test_unsafe_zip(self):
  with self.assertRaises(ValueError):u.unpack(self.package('signalhunter/../oops'),'0.5.3',self.work)
 def test_checksum_fail(self):
  u.queue('0.5.3','0.5.2');r={'available':True,'version':'0.5.3','checksum':'c','package':'p'}
  with patch.object(u,'release',return_value=r),patch.object(u,'request_url',side_effect=[b'0'*64,self.package()]):
   with self.assertRaisesRegex(ValueError,'checksum mismatch'):u.prepare()
  u.cleanup();self.assertFalse(u.pending());self.assertEqual(u.installed(),'0.5.2')
 def test_apply_rollback(self):
  u.queue('0.5.3','0.5.2');data=self.package();r={'available':True,'version':'0.5.3','checksum':'c','package':'p'}
  with patch.object(u,'release',return_value=r),patch.object(u,'request_url',side_effect=[hashlib.sha256(data).hexdigest().encode(),data]):u.prepare()
  u.apply();self.assertEqual(u.installed(),'0.5.3');u.cleanup();self.assertEqual(u.installed(),'0.5.2');self.assertFalse(u.pending());import sqlite3
  with sqlite3.connect(self.data/'signals.db') as c:self.assertEqual(c.execute('select x from t').fetchone()[0],7)
 def test_successful_install(self):
  u.queue('0.5.3','0.5.2');data=self.package();r={'available':True,'version':'0.5.3','checksum':'c','package':'p'}
  with patch.object(u,'release',return_value=r),patch.object(u,'request_url',side_effect=[hashlib.sha256(data).hexdigest().encode(),data]):u.prepare()
  u.apply()
  with patch.object(u.urllib.request,'urlopen',return_value=io.BytesIO(b'{"version":"0.5.3"}')):u.verify()
  self.assertEqual(u.installed(),'0.5.3');self.assertFalse(u.pending());self.assertEqual(u.status()['phase'],'complete')
if __name__=='__main__':unittest.main()

class Upgrade070Tests(unittest.TestCase):
 def test_incomplete_new_package_rejected(self):
  test=UpdateTests();test.setUp()
  try:
   test.make(test.base/'newsource','0.7.0');b=io.BytesIO()
   with zipfile.ZipFile(b,'w') as z:
    for p in (test.base/'newsource').rglob('*'):
     if p.is_file():z.write(p,'signalhunter/'+str(p.relative_to(test.base/'newsource')))
   with self.assertRaisesRegex(ValueError,'Missing application files'):u.unpack(b.getvalue(),'0.7.0',test.base/'out')
  finally:test.doCleanups()

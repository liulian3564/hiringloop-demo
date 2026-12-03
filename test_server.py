import io
import json
import os
import unittest
from unittest.mock import patch
import server

class HostedDemoTests(unittest.TestCase):
    def request(self, path='/', method='GET', body=None, **extra):
        raw=json.dumps(body or {}).encode()
        env={'PATH_INFO':path,'REQUEST_METHOD':method,'HTTP_HOST':'example.onrender.com',
             'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw)}
        env.update(extra); self.status=''
        def start(status, headers): self.status=status;self.headers=dict(headers)
        return b''.join(server.application(env,start))
    def setUp(self):
        self.env=patch.dict(os.environ,{},clear=True);self.env.start()
    def tearDown(self):self.env.stop()
    def test_public_access_without_credentials(self):
        for path in ('/', '/api/config'):
            self.request(path);self.assertTrue(self.status.startswith('200'));self.assertNotIn('WWW-Authenticate',self.headers)
    def test_live_search_without_login_uses_real_backend(self):
        with patch.object(server,'action',return_value={'result':{'strategy':'test boundary'}}) as call:
            self.request('/api/search','POST',body={'mode':'live'})
        self.assertTrue(self.status.startswith('200'));call.assert_called_once_with('search',{'mode':'live'})
    def test_health_without_auth(self):
        self.assertEqual(json.loads(self.request('/healthz')),{'ok':True})
    def test_page_and_config(self):
        self.assertIn(b'HiringLoop V4', self.request());self.assertEqual(self.headers['Cache-Control'],'no-store')
        cfg=json.loads(self.request('/api/config'));self.assertEqual(list(cfg['jobs']),['ai']);self.assertNotIn('COSENS_API_KEY',cfg)
    def test_offline_search(self):
        result=json.loads(self.request('/api/search','POST',body={'mode':'offline','job':'ai'}));self.assertTrue(result['result']['candidates']);self.assertTrue(self.status.startswith('200'))
    def test_csrf_and_content_type(self):
        self.request('/api/search','POST',HTTP_ORIGIN='https://other.example');self.assertTrue(self.status.startswith('403'))
        self.request('/api/search','POST',CONTENT_TYPE='text/plain');self.assertTrue(self.status.startswith('415'))
    def test_large_body_and_unknown_action(self):
        self.request('/api/search','POST',CONTENT_LENGTH='2000001');self.assertTrue(self.status.startswith('413'))
        self.request('/api/eval','POST');self.assertTrue(self.status.startswith('404'))
    def test_secrets_redacted(self):
        os.environ['COSENS_API_KEY']='test-only-secret'
        with patch.object(server,'action',side_effect=RuntimeError('test-only-secret')):
            result=self.request('/api/search','POST',body={'mode':'live'})
        self.assertNotIn(b'test-only-secret',result);self.assertIn(b'REDACTED',result)
    def test_no_live_fallback(self):
        result=json.loads(self.request('/api/search','POST',body={'mode':'live','memory':True}))
        self.assertTrue(self.status.startswith('400'));self.assertIn('error',result);self.assertNotIn('result',result)

if __name__=='__main__':unittest.main()

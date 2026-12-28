from unittest import TestCase, main
from unittest.mock import patch
import httpx
import live

@patch.dict('os.environ',{'GLPI_URL':'https://example.invalid','GLPI_ACCESS_TOKEN':'dummy'})
class ApiTest(TestCase):
    def client(self, handler):
        factory=httpx.Client
        return patch.object(live.httpx,'Client',side_effect=lambda **kwargs: factory(transport=httpx.MockTransport(handler),**kwargs))

    def test_paging_and_minimization(self):
        def respond(req):
            assert req.method=='GET' and req.headers['authorization']=='Bearer dummy'
            i=int(req.url.params['start'])
            return httpx.Response(206 if i==0 else 200,headers={'Content-Range':f'{i}-{i}/2'},
                json=[dict(id=i+1,status={'id':i+1},content='private',priority=5,
                           resolution_date=None if i else '2020-01-01T00:00:00Z')])
        with self.client(respond):
            summary,rows=live.snapshot()
        self.assertEqual((summary['active_without_deadline'],summary['overdue']),(1,1))
        self.assertNotIn('private',str(rows))

    def test_denied_and_redirect(self):
        for code in (401,403,302):
            with self.client(lambda req:httpx.Response(code,text='private')):
                with self.assertRaisesRegex(ValueError,str(code)): live.snapshot()

    def test_bad_page(self):
        with self.client(lambda req:httpx.Response(206,json=[{'id':1}])):
            with self.assertRaisesRegex(ValueError,'pagination'): live.snapshot()

    def test_plain_http(self):
        with patch.dict('os.environ',{'GLPI_URL':'http://example.invalid'}):
            with self.assertRaisesRegex(ValueError,'HTTPS'): live.snapshot()

if __name__=='__main__': main()

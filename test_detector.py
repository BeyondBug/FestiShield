import unittest, json, re, pathlib, subprocess
from detector import scan,handler

class Tests(unittest.TestCase):
    def test_examples(self):
        samples=re.findall(r"^(\w+):'([^']+)'",pathlib.Path('index.html').read_text(),re.M)
        self.assertEqual(len(samples),6)
        for label,message in samples:
            with self.subTest(label=label):
                self.assertEqual(scan(message)['level'],'Few indicators' if label=='Routine' else 'High risk')
    def test_contrast(self):
        for message in ['Happy Christmas at home','Never share your OTP','Donate blankets at school']:
            self.assertEqual(scan(message)['level'],'Few indicators')
        for message in ['Send your O\u200bTP','रिफंड के लिए ओटीपी भेजें','enter ＰＩＮ for refund','Never share PIN. Send OTP here']:
            self.assertEqual(scan(message)['level'],'High risk')
    def test_uncertainty(self):
        for message in ['🛍','https://tinyurl.com/example','x'*4000]:
            self.assertEqual(scan(message)['level'],'Review carefully')
    def test_input(self):
        for message in [None, [],'  ','\u200b','x'*4001,9]:
            self.assertIn('error',handler({'message':message},None))
    def test_model(self):
        self.assertEqual(scan('URGENT! You have won a £1000 cash prize. Call 080000000 to claim now!')['model'],'Scam-like')
        self.assertEqual(scan('See you at the winter market')['model'],'Routine-like')
    def test_packaging(self):
        subprocess.run(['python3','build.py'],check=True)
        code=json.loads(pathlib.Path('packaged.json').read_text())['Resources']['Detector']['Properties']['Code']['ZipFile']
        self.assertIn("def sms_vote",code)
        scope={}
        exec(code,scope)
        self.assertEqual(scope["scan"]("Claim reward"),scan("Claim reward"))
        compile(code,'index.py','exec')
    def test_local_invocation(self):
        import app,io
        from unittest.mock import patch
        class Connection:
            def __init__(self,path,body):
                self.response=b''
                self.request=(f'POST {path} HTTP/1.0\r\nHost: localhost:8080\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n').encode()+body
            def makefile(self,*args): return io.BytesIO(self.request)
            def sendall(self,b): self.response+=b
        def post(server,path,data):
            conn=Connection(path,data)
            app.Server(conn,('127.0.0.1',1),server)
            return conn.response.split(b'\r\n\r\n')[1]
        def invoke(args,input,**kwargs):
            self.assertIn('--no-sign-request',args)
            response=post(app.runtime,'/2015-03-31/functions/festishield/invocations',input)
            pathlib.Path(args[args.index('--payload')+2]).write_bytes(response)
        with patch.object(app,'runtime',create=True),patch.object(app.subprocess,'run',invoke):
            res=post(object(),'/scan',b'{"message":"send OTP"}')
            self.assertEqual(json.loads(res)['level'],'High risk')

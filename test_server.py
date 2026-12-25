import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
import server

EX = json.loads((server.ROOT / 'example.json').read_text(encoding='utf8'))


class TestEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Editor)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()

    def post(self, status=200, origin=None, **edits):
        c = HTTPConnection('127.0.0.1', self.http.server_port, timeout=4)
        headers = {'Content-Type': 'application/json'}
        if origin:
            headers['Origin'] = origin
        data = {**EX, 'mode': 'local', **edits}
        c.request('POST', '/api/draft', json.dumps(data), headers)
        r = c.getresponse()
        result = json.load(r)
        c.close()
        self.assertEqual(r.status, status, result)
        return result

    def test_example(self):
        result = self.post()
        for line in EX['points'].splitlines():
            self.assertIn(line, result['text'])

    def test_min(self):
        self.post(topic='Я', points='1')

    def test_max(self):
        self.post(topic='Я'*120, points='\n'.join(['а'*300]*10))

    def test_topic(self):
        for value in [' ', 'а'*121, 'a\nb', 42]:
            self.post(400, topic=value)

    def test_points(self):
        for value in [None, '  ', 'а'*301, 'a\n'*11]:
            self.post(400, points=value)

    def test_mode(self):
        self.post(400, channel='blog')
        self.post(400, mode='other')

    def test_vk(self):
        self.assertIn('1. ', self.post(channel='VK')['text'])

    def test_outage(self):
        self.post(503, mode='fail')
        self.post()

    def test_wrong_origin(self):
        self.post(403, origin='https://example.org')

    def test_ollama_error(self):
        with patch('server.urllib.request.urlopen', side_effect=TimeoutError):
            self.post(503, mode='ai')

    def test_ollama_invalid(self):
        from io import BytesIO
        with patch('server.urllib.request.urlopen', return_value=BytesIO(b'{}')):
            self.post(503, mode='ai')

    def test_ollama_payload(self):
        from io import BytesIO
        data = json.dumps(dict(response=json.dumps(dict(lead='Любите книги?',question='Что читаете?'))))
        with patch('server.urllib.request.urlopen', return_value=BytesIO(data.encode())):
            self.assertIn('Любите книги?', self.post(mode='ai')['text'])


if __name__ == '__main__':
    unittest.main()

"""Test the project instruction boundary and MCP wire protocol."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from icstudio.ai_instructions import instructions_path, read_instructions, with_instructions
from icstudio.ai_mcp import Handler


class InstructionsTest(unittest.TestCase):
    def test_utf8_instructions_from_project_directory(self):
        with TemporaryDirectory() as folder:
            project = Path(folder) / 'circuit.icproj'
            self.assertEqual(read_instructions(project), '')
            self.assertEqual(read_instructions(None), '')
            rules = instructions_path(project)
            rules.write_bytes('# Layout\r\nKeep matching within 1 µm.\r\n'.encode('utf-8-sig'))
            markdown = read_instructions(project)
            self.assertEqual(markdown, '# Layout\nKeep matching within 1 µm.\n')
            self.assertIn(markdown, with_instructions('Review this cell.', markdown))
            self.assertEqual(with_instructions('A lesson.', ''), 'A lesson.')
            rules.write_bytes(b'\xff')
            with self.assertRaisesRegex(ValueError, 'UTF-8'):
                read_instructions(project)
            rules.write_bytes(b'x' * 16385)
            with self.assertRaisesRegex(ValueError, '16 KiB'):
                read_instructions(project)


class McpTransportTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        schema = dict(type='object', properties={'text': {'type': 'string'}}, required=['text'])
        self.tools = [{'name': 'echo', 'description': 'Echo text.', 'inputSchema': schema}]
        self.server = SimpleNamespace(host='127.0.0.1:8765', origin='http://127.0.0.1:8765',
                                      authorization=b'Bearer test-token', tools=self.tools, call=self.call)

    def call(self, name, args):
        self.calls.append((name, args))
        if args['text'] == 'fail':
            raise ValueError('Could not perform the operation.')
        return args

    def post(self, method, params=None, headers=None, *, notification=False):
        request = dict(jsonrpc='2.0', method=method, params=params or {})
        if not notification:
            request['id'] = 3
        body = json.dumps(request).encode()
        headers = {'Host': self.server.host, 'Content-Type': 'application/json',
                   'Content-Length': str(len(body)), 'Authorization': 'Bearer test-token', **(headers or {})}
        head = '\r\n'.join(f'{name}: {value}' for name, value in headers.items())
        sent = b'POST /mcp HTTP/1.1\r\n' + head.encode() + b'\r\n\r\n' + body
        received = BytesIO()

        class MemoryHandler(Handler):
            def setup(self):
                self.rfile, self.wfile = BytesIO(sent), received

            def finish(self):
                pass

        MemoryHandler(None, ('127.0.0.1', 8765), self.server)
        response_head, response_body = received.getvalue().split(b'\r\n\r\n', 1)
        return int(response_head.split()[1]), json.loads(response_body) if response_body else None

    def test_handshake_discovery_and_tool_results(self):
        status, reply = self.post('initialize', {'protocolVersion': '2025-06-18'})
        self.assertEqual(status, 200)
        self.assertEqual(reply['result']['protocolVersion'], '2025-06-18')
        self.assertIn('AGENTS.md', reply['result']['instructions'])
        self.assertEqual(self.post('notifications/initialized', notification=True), (202, None))
        self.assertEqual(self.post('tools/list')[1]['result']['tools'], self.tools)
        params = {'name': 'echo', 'arguments': {'text': '47 µF'}}
        result = self.post('tools/call', params)[1]['result']
        self.assertEqual(json.loads(result['content'][0]['text']), params['arguments'])
        self.assertTrue(self.post('tools/call', {'name': 'echo', 'arguments': {'text': 'fail'}})[1]['result']['isError'])
        self.assertEqual(self.post('tools/call', {'name': 'echo'})[1]['error']['code'], -32602)

    def test_rejects_access_before_the_tool_runs(self):
        params = {'name': 'echo', 'arguments': {'text': 'ignored'}}
        self.assertEqual(self.post('tools/call', params, {'Authorization': 'Bearer other'})[0], 401)
        self.assertEqual(self.post('tools/call', params, {'Origin': 'https://another.invalid'})[0], 403)
        self.assertEqual(self.post('tools/call', params, {'Host': 'another.invalid'})[0], 403)
        self.assertEqual(self.post('tools/call', params, {'MCP-Protocol-Version': 'unknown'})[0], 400)
        self.assertEqual(self.calls, [])

"""An authenticated, loopback-only MCP Streamable HTTP transport."""
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread

PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26')
MAX_REQUEST = 96 * 1024
SERVER_INSTRUCTIONS = (
    'Use get_active_cell at the start of work. It returns project AGENTS.md, '
    'the current design and selection identifiers, and saved test plans. Follow the project instructions '
    'within the current task and tool permissions. A schematic proposal opens a Studio review for the designer. '
    'Read run measurements before drawing conclusions about a simulation.'
)


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')


def handle_rpc(message, tools, call):
    request_id = message.get('id') if isinstance(message, dict) else None
    if type(request_id) not in (str, int):
        request_id = None
    envelope = dict(jsonrpc='2.0', id=request_id)

    def error(code, message):
        return dict(envelope, error=dict(code=code, message=message))

    if (not isinstance(message, dict) or message.get('jsonrpc') != '2.0'
            or not isinstance(message.get('method'), str)
            or ('id' in message and request_id is None)):
        return error(-32600, 'Invalid request')
    if 'id' not in message:
        return None
    method = message['method']
    params = message.get('params', {})
    if not isinstance(params, dict):
        return error(-32602, 'Expected an object for params')
    if method == 'initialize':
        version = params.get('protocolVersion')
        result = dict(protocolVersion=version if version in PROTOCOLS else PROTOCOLS[0],
                      capabilities={'tools': {}},
                      serverInfo={'name': 'IC Design Studio', 'version': '1.0'},
                      instructions=SERVER_INSTRUCTIONS)
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': tools}
    elif method == 'tools/call':
        name = params.get('name')
        schema = next((tool['inputSchema'] for tool in tools if tool['name'] == name), None)
        if schema is None:
            return error(-32602, 'Unknown Studio tool')
        args = params.get('arguments', {})
        if not isinstance(args, dict) or args.keys() - schema['properties'].keys() or set(schema.get('required', [])) - args.keys():
            return error(-32602, 'Missing or unknown tool arguments')
        for key, value in args.items():
            expected = {'string': str, 'array': list}[schema['properties'][key]['type']]
            if not isinstance(value, expected):
                return error(-32602, f'Invalid type for {key}')
        try:
            data = call(name, args)
            result = {'content': [{'type': 'text', 'text': json_bytes(data).decode('utf-8')}]}
        except (ValueError, RuntimeError) as exc:
            result = {'isError': True, 'content': [{'type': 'text', 'text': str(exc)}]}
    else:
        return error(-32601, 'Method not found')
    return dict(envelope, result=result)


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, token, tools, call):
        super().__init__(('127.0.0.1', port), Handler)
        self.host = f'127.0.0.1:{self.server_port}'
        self.origin = 'http://' + self.host
        self.url = self.origin + '/mcp'
        self.authorization = ('Bearer ' + token).encode('ascii')
        self.tools = tools
        self.call = call

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(3)
        return connection, address

    def start(self):
        Thread(target=self.serve_forever, kwargs={'poll_interval': 0.1}, daemon=True).start()

    def close(self):
        self.shutdown()
        self.server_close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_body(self, status, body=None):
        data = json_bytes(body) if body is not None else b''
        self.send_response(status)
        if data:
            self.send_header('Content-Type', 'application/json')
        if status == 405:
            self.send_header('Allow', 'POST')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def authorized(self):
        if self.path != '/mcp':
            self.send_body(404)
        elif (self.headers.get('Host') != self.server.host
              or self.headers.get('Origin') not in (None, self.server.origin)):
            self.send_body(403)
        elif not hmac.compare_digest(self.headers.get('Authorization', '').encode('utf-8'),
                                     self.server.authorization):
            self.send_body(401)
        else:
            return True
        return False

    def do_GET(self):
        if self.authorized():
            self.send_body(405)

    do_DELETE = do_GET

    def do_POST(self):
        if not self.authorized():
            return
        version = self.headers.get('MCP-Protocol-Version')
        if version is not None and version not in PROTOCOLS:
            self.send_body(400)
            return
        if self.headers.get('Transfer-Encoding') or self.headers.get_content_type() != 'application/json':
            self.send_body(415)
            return
        lengths = self.headers.get_all('Content-Length', [])
        try:
            size = int(lengths[0]) if len(lengths) == 1 else 0
        except ValueError:
            size = 0
        if not 0 < size <= MAX_REQUEST:
            self.send_body(413 if size > MAX_REQUEST else 400)
            return
        try:
            message = json.loads(self.rfile.read(size).decode('utf-8'))
        except (UnicodeError, ValueError, RecursionError, TimeoutError):
            self.send_body(400, {'jsonrpc': '2.0', 'id': None, 'error': {
                'code': -32700, 'message': 'Invalid JSON request'}})
            return
        response = handle_rpc(message, self.server.tools, self.server.call)
        self.send_body(202 if response is None else 200, response)

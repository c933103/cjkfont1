from http.server import HTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
class Handler(SimpleHTTPRequestHandler):
 def do_POST(self):
  if self.path != '/results': self.send_error(404);return
  payload=self.rfile.read(int(self.headers['Content-Length']))
  Path('firefox162-results.json').write_bytes(payload)
  self.send_response(200);self.end_headers()
HTTPServer(('127.0.0.1',18581),Handler).serve_forever()

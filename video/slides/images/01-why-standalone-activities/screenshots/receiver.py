"""A stand-in email provider for the screenshots. It accepts every email
except those to the addresses in DOWN_FOR, which get 503 Service Unavailable,
as if the provider were having an outage for them. POST /recover ends the
outage for amy@example.com, so her retrying job completes on its next attempt."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

DOWN_FOR = {"amy@example.com", "grace@example.com"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        return

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/recover":
            DOWN_FOR.discard("amy@example.com")
            code = 200
        else:
            body = json.loads(raw or b"{}")
            code = 503 if body.get("to") in DOWN_FOR else 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")


HTTPServer(("localhost", 9099), H).serve_forever()

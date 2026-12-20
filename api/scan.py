import json
from http.server import BaseHTTPRequestHandler

from detector import handler as scan_handler


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 60000:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError
            if "messages" in payload:
                messages = payload["messages"]
                if (not isinstance(messages, list) or not 2 <= len(messages) <= 5
                    or not all(isinstance(item, str) and item.strip() for item in messages)
                    or sum(map(len, messages)) > 4000):
                    raise ValueError
                data = {"messages": messages}
            else:
                message = payload.get("message")
                if not isinstance(message, str) or len(message) > 4000:
                    raise ValueError
                data = {"message": message}
            result, status = scan_handler(data, None), 200
        except (ValueError, TypeError, json.JSONDecodeError):
            result, status = {"error": "Invalid input."}, 400
        body = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

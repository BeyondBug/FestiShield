import json, subprocess, tempfile, os, threading, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from detector import handler
import mimetypes

cloud = "--cloud" in sys.argv
aws_local = "--aws-local" in sys.argv
lite = "--lite" in sys.argv
if sum((aws_local, cloud, lite)) > 1:
    raise SystemExit("Select either local or cloud execution.")
endpoint = None
slots = threading.BoundedSemaphore(4)
# One Runtime Interface Emulator process accepts one invocation at a time.
invocations = threading.BoundedSemaphore(1) if aws_local else slots


class Server(BaseHTTPRequestHandler):
    timeout = 15

    def end_headers(self):
        for name, value in {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        }.items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, *args):
        pass

    def send(self, data, status=200, html=False):
        body = data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header(
            "Content-Type",
            ("text/html" if html else "application/json") + "; charset=utf-8",
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; object-src 'none'; form-action 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") not in ("127.0.0.1:8080", "localhost:8080"):
            return self.send({}, 403)
        if self.server is not runtime and self.path.startswith("/assets/"):
            base = Path(__file__).resolve().parent / "assets"
            asset = (base / self.path[8:]).resolve()
            if (
                asset.is_relative_to(base)
                and asset.is_file()
                and asset.suffix in {".woff2", ".webp", ".svg", ".css", ".js"}
            ):
                body = asset.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(asset)[0])
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
        if self.server is runtime or self.path != "/":
            return self.send({}, 404)
        self.send(
            Path(__file__)
            .with_name("index.html")
            .read_bytes()
            .replace(
                b"LOCAL MODE",
                b"AWS LAMBDA"
                if cloud
                else b"AWS LOCAL"
                if aws_local
                else b"TEXT ONLY" if lite else b"LOCAL MODE",
            ),
            html=True,
        )

    def do_POST(self):
        try:
            if (
                self.headers.get("Transfer-Encoding")
                or len(self.headers.get_all("Content-Length", [])) != 1
            ):
                raise ValueError
            n = int(self.headers.get("Content-Length", "0"))
            if self.server is not runtime:
                host = self.headers.get("Host")
                if (
                    host not in ("127.0.0.1:8080", "localhost:8080")
                    or self.headers.get("Origin", "http://" + host) != "http://" + host
                ):
                    return self.send({}, 403)
                if self.path in ("/extract/qr", "/extract/image"):
                    if lite:
                        return self.send({"error": "Paste text in text-only mode."}, 409)
                    from extract import extract

                    if not 0 < n <= 6000000 or self.headers.get_content_type() not in (
                        "image/png",
                        "image/jpeg",
                        "image/webp",
                    ):
                        return self.send(
                            {"error": "Choose a PNG, JPG or WebP up to 6 MB."}, 400
                        )
                    with slots:
                        try:
                            return self.send(
                                {
                                    "text": extract(
                                        self.rfile.read(n), self.path.split("/")[-1]
                                    )
                                }
                            )
                        except ValueError as e:
                            return self.send({"error": str(e)}, 400)
                        except (OSError, subprocess.SubprocessError):
                            return self.send(
                                {
                                    "error": "Local image reader unavailable. Try pasting the text."
                                },
                                503,
                            )
            if not 0 < n <= 60000 or (
                self.server is not runtime
                and self.headers.get_content_type() != "application/json"
            ):
                raise ValueError
            payload = self.rfile.read(n)
            event = json.loads(payload)
            if self.server is runtime:
                if self.path != "/2015-03-31/functions/festishield/invocations":
                    return self.send({}, 404)
                return self.send(handler(event, None))
            if self.path not in ("/scan", "/watch") or self.headers.get("Host") not in (
                "127.0.0.1:8080",
                "localhost:8080",
            ):
                raise ValueError
            if not isinstance(event, dict):
                raise ValueError
            if self.path == "/watch":
                if not aws_local:
                    return self.send(
                        {"error": "Private watch requires the local AWS stack."}, 409
                    )
                data = {k: event.get(k) for k in ("watch", "scope", "fingerprint")}
            elif "messages" in event:
                messages = event["messages"]
                if (
                    not isinstance(messages, list)
                    or not 2 <= len(messages) <= 5
                    or not all(isinstance(m, str) and m.strip() for m in messages)
                    or sum(map(len, messages)) > 4000
                ):
                    return self.send(
                        {
                            "error": "Enter 2–5 items with up to 4,000 characters in total."
                        },
                        400,
                    )
                data = {"messages": messages}
            else:
                if (
                    not isinstance(event.get("message"), str)
                    or len(event["message"]) > 4000
                ):
                    raise ValueError
                data = {"message": event["message"]}
            if lite:
                with slots:
                    return self.send(handler(data, None))
            with invocations, tempfile.TemporaryDirectory() as d:
                outfile = d + "/result"
                args = [
                    "aws",
                    "lambda",
                    "invoke",
                    "--function-name",
                    "function" if aws_local else "festishield",
                    "--region",
                    "ap-south-1",
                    "--payload",
                    "fileb:///dev/stdin",
                    outfile,
                ]
                if not cloud:
                    args += [
                        "--no-sign-request",
                        "--endpoint-url",
                        endpoint
                        if aws_local
                        else f"http://127.0.0.1:{runtime.server_port}",
                    ]
                # Local mode uses no profile, user CLI history or credential helpers.
                env = (
                    os.environ.copy()
                    if cloud
                    else {
                        "PATH": os.environ["PATH"],
                        "HOME": d,
                        "AWS_EC2_METADATA_DISABLED": "true",
                        "AWS_CONFIG_FILE": os.devnull,
                        "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
                        "LANG": "C.UTF-8",
                    }
                )
                subprocess.run(
                    args,
                    input=json.dumps(data).encode(),
                    capture_output=True,
                    check=True,
                    timeout=12,
                    env={
                        **env,
                        "AWS_MAX_ATTEMPTS": "1",
                        "AWS_PAGER": "",
                        "NO_PROXY": "127.0.0.1",
                        "AWS_CLI_AUTO_PROMPT": "off",
                    },
                )
                result = json.loads(Path(outfile).read_bytes())
                if (
                    "level" not in result
                    and "error" not in result
                    and "health" not in result
                    and "entries" not in result
                ):
                    raise OSError
                self.send(result)
        except (ValueError, RecursionError):
            self.send({"error": "Invalid input."}, 400)
        except (OSError, subprocess.SubprocessError):
            self.send(
                {"error": "Scan unavailable. Check AWS CLI and the selected endpoint."},
                503,
            )


if __name__ == "__main__":
    runtime = None
    if aws_local:
        from local_stack import local_endpoint

        endpoint = local_endpoint()
    elif not cloud and not lite:
        runtime = ThreadingHTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=runtime.serve_forever, daemon=True).start()
    print("http://127.0.0.1:8080", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8080), Server).serve_forever()

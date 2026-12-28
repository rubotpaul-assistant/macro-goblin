"""Exercise Caddy 2.10.2 against loopback upstreams without Railway or Clerk credentials."""

import json
import os
import shutil
import socket
import subprocess
import time
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

PRODUCTS = ("freedom", "gumption", "habit", "mood", "shoppin", "wavelength", "drain")
PILOT_HOST = "ingress.example.test"
CONFIG = Path(__file__).parents[1] / "deploy" / "ingress" / "Caddyfile"


@contextmanager
def upstream(product):
    class Echo(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps([product, self.path, self.headers["Host"]]).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Echo) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        try:
            yield f"127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def get(port, path, host=PILOT_HOST):
    client = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        client.request("GET", path, headers={"Host": host})
        response = client.getresponse()
        return response.status, response.read()
    finally:
        client.close()


@pytest.mark.skipif(shutil.which("caddy") is None, reason="install Caddy to test ingress")
@pytest.mark.parametrize("enabled", [False, True])
def test_workshop_ingress(enabled):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    with ExitStack() as stack:
        env = {**os.environ, "PORT": str(port), "MCP_HOST": PILOT_HOST}
        for product in PRODUCTS:
            env[f"{product.upper()}_UPSTREAM"] = stack.enter_context(upstream(product))
            env[f"{product.upper()}_ENABLED"] = "1" if enabled else "0"

        caddy = shutil.which("caddy")
        assert caddy is not None
        process = subprocess.Popen([caddy, "run", "--config", CONFIG], env=env)  # noqa: S603
        stack.callback(process.wait, timeout=5)
        stack.callback(process.terminate)
        for _ in range(100):
            try:
                if get(port, "/healthz") == (200, b"ok"):
                    break
            except OSError:
                pass
            assert process.poll() is None
            time.sleep(0.03)
        assert get(port, "/healthz") == (200, b"ok")
        for product in PRODUCTS:
            endpoint = f"/workshop/{product}-goblin/mcp"
            for prefix in ("", "/.well-known/oauth-protected-resource"):
                path = f"{prefix}{endpoint}"
                status, body = get(port, path)
                assert status == (200 if enabled else 404)
                if enabled:
                    assert json.loads(body) == [product, path, "geoffe-gallinger.com"]
            assert get(port, endpoint, host="other.example.test")[0] == 404
            assert get(port, endpoint + "/unknown")[0] == 404
        assert get(port, "/workshop/unknown-goblin/mcp")[0] == 404

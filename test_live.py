"""Checks for the live refresh's downloads. Run: python test_live.py"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

import score_live


def serve(replies):
    """Local server giving one reply per request: "stall" hangs, a number is the status code sent."""
    left = list(replies)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            reply = left.pop(0)
            if reply == "stall":
                time.sleep(1)
                return
            self.send_response(reply)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}", left


def test_recovers():
    url, left = serve(["stall", 429, 503, 200])
    assert score_live.get(url, timeout=0.3, waits=(0, 0, 0, 0)).text == "ok"
    assert not left


def test_gives_up():
    for replies, error in ((["stall", "stall"], requests.Timeout), ([503, 503], requests.HTTPError)):
        url, _ = serve(replies)
        try:
            score_live.get(url, timeout=0.3, waits=(0, 0))
        except error:
            continue
        raise AssertionError(f"{replies} should end in {error.__name__}")


def test_bad_request_not_retried():
    url, left = serve([400, 200])
    try:
        score_live.get(url, timeout=0.3, waits=(0, 0))
    except requests.HTTPError:
        assert left == [200]
        return
    raise AssertionError("a 400 should raise")


if __name__ == "__main__":
    for f in [test_recovers, test_gives_up, test_bad_request_not_retried]:
        f()
    print("all checks passed")

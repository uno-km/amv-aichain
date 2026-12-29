# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""The Python server under unusual requests and many clients."""
import http.client
import json
import socket
import threading
import time

import pytest

from amv_aichain.serve.server import AgentServer


class Echo:
    def invoke(self, value):
        return value


@pytest.fixture
def server():
    server = AgentServer(Echo(), port=0, api_key="schlüssel")
    server.start_background()
    yield server
    server.stop()


def _post(server, token):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
    connection.request("POST", "/invoke", json.dumps({"input": "x"}), {"Authorization": f"Bearer {token}".encode("utf-8")})
    status = connection.getresponse().status
    connection.close()
    return status


def test_key_with_other_than_ascii_characters(server):
    assert _post(server, "wröng") == 401
    assert _post(server, "schlüssel") == 200


def test_a_refused_request_gets_its_answer_although_the_body_was_not_read(server):
    """The body is large and arrives late, so without care the connection is reset before the 401."""
    for _ in range(5):
        with socket.create_connection(("127.0.0.1", server.server_address[1]), timeout=10) as client:
            client.sendall(b"POST /invoke HTTP/1.1\r\nHost: x\r\nContent-Length: 300000\r\n\r\n")
            time.sleep(0.05)
            client.sendall(b"x" * 300000)
            time.sleep(0.05)
            assert client.recv(100).startswith(b"HTTP/1.0 401")


def test_fifty_clients_at_once(server):
    results = []
    threads = [threading.Thread(target=lambda: results.append(_post(server, "schlüssel"))) for _ in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(20)
    assert results == [200] * 50


def test_a_port_in_use_is_a_message(monkeypatch, capsys):
    from amv_aichain import cli

    def busy(*args, **kwargs):
        raise OSError("address in use")

    monkeypatch.setattr(cli, "serve", busy)
    with pytest.raises(SystemExit) as stop:
        cli.cmd_serve(8080, "127.0.0.1")
    assert stop.value.code == 1 and "address in use" in capsys.readouterr().err


def _ask(address, path, given):
    connection = http.client.HTTPConnection("127.0.0.1", address, timeout=10)
    connection.request("POST", path, json.dumps({"input": given}))
    response = connection.getresponse()
    text = response.read().decode()
    connection.close()
    return response.status, text


@pytest.mark.parametrize("path", ["/invoke", "/stream"])
def test_unusable_input_is_400_and_a_failing_chain_500(path):
    from amv_aichain import PromptTemplate, serve

    def fail(text):
        raise RuntimeError("the model is gone")

    server = serve(PromptTemplate.from_template("{topic} {place}") | fail, port=0, block=False)
    try:
        port = server.server_address[1]
        status, text = _ask(port, path, {"topic": "a"})
        assert status == 400 and "place" in text
        assert _ask(port, path, 5)[0] == 400
        assert _ask(port, path, {"topic": "a", "place": "b"})[0] == 500
    finally:
        server.stop()


def test_serve_answers_with_a_model_server(monkeypatch, capsys):
    """The command line server in front of a stand-in for llama-server."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from amv_aichain import cli, serve
    asked = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            asked.append((self.path, body["messages"]))
            if body["stream"]:
                text = 'data: {"choices": [{"delta": {"content": "Paris"}}]}\n\ndata: [DONE]\n\n'
            else:
                text = json.dumps({"choices": [{"message": {"role": "assistant", "content": "Paris"}, "finish_reason": "stop"}]})
            self.send_response(200)
            self.end_headers()
            self.wfile.write(text.encode())

    model = HTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    running = []
    monkeypatch.setattr(cli, "serve", lambda chain, block, **kw: running.append(serve(chain, block=False, **kw)))
    cli.cmd_serve(0, "127.0.0.1", endpoint="http://127.0.0.1:%d" % model.server_address[1])
    cli.cmd_serve(0, "127.0.0.1")
    assert "No model" in capsys.readouterr().out  # the second one says that it only repeats
    try:
        port = running[0].server_address[1]
        assert "Paris" in _ask(port, "/invoke", "Capital of France?")[1]
        status, text = _ask(port, "/stream", {"messages": [{"role": "user", "content": "hi"}]})
        assert status == 200 and "Paris" in text and "[DONE]" in text
        assert asked[0] == ("/v1/chat/completions", [{"role": "user", "content": "Capital of France?"}])
        assert _ask(port, "/invoke", {"messages": "hi"})[0] == 400
        assert "Your input was: hi" in _ask(running[1].server_address[1], "/invoke", "hi")[1]
    finally:
        for server in running:
            server.stop()
        model.shutdown()
        model.server_close()


def test_deep_nesting_does_not_end_the_process(server):
    for body in ("[" * 200000, '{"a":' * 200000):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        connection.request("POST", "/invoke", body, {"Authorization": "Bearer schlüssel".encode("utf-8")})
        assert connection.getresponse().status == 400
        connection.close()

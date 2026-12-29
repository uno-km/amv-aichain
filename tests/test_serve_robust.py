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

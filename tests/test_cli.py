# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
Unit tests for amv_aichain CLI module runtime & execution health
"""
import os
import sys
import pytest
import urllib.error
from pathlib import Path

def test_cli_module_imports():
    import amv_aichain.cli
    assert amv_aichain.cli is not None

def test_cmd_status_stopped(capsys, monkeypatch):
    from amv_aichain.cli import cmd_status
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(urllib.error.URLError("offline"))
    )
    cmd_status()
    out = capsys.readouterr().out
    assert "stopped" in out

def test_cmd_stop_with_empty_lock_dir(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    from amv_aichain.cli import cmd_stop
    cmd_stop()
    out = capsys.readouterr().out
    assert "No active managed server" in out

def test_cmd_models_listing(capsys):
    from amv_aichain.cli import cmd_models
    cmd_models()
    out = capsys.readouterr().out
    assert "Verified On-Device GGUF Models" in out
    assert "qwen-2.5-1.5b" in out

def test_cmd_stop_stale_pid_does_not_kill_unrelated_process(tmp_path, monkeypatch, capsys):
    # Lock file with a mismatched startIdentity on a non-existent PID
    lock_dir = tmp_path / "amv-aichain"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_file = lock_dir / "managed_8080.lock"
    lock_file.write_text('{"schemaVersion": 1, "pid": 999999, "startIdentity": "forged-or-old-identity", "executablePath": "/bin/sh"}', encoding="utf-8")

    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    from amv_aichain.cli import cmd_stop
    cmd_stop()
    out = capsys.readouterr().out
    assert "Quarantined unverifiable lock files" in out
    assert not lock_file.exists()

def test_cmd_stop_live_unrelated_process_is_never_killed(tmp_path, monkeypatch, capsys):
    import os
    current_pid = os.getpid()
    lock_dir = tmp_path / "amv-aichain"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_file = lock_dir / "managed_8080.lock"
    # Forge a lock file pointing to the current test runner PID but with a fake/old startIdentity
    lock_file.write_text(f'{{"schemaVersion": 1, "pid": {current_pid}, "startIdentity": "fake-old-time-9999", "executablePath": "/bin/sh"}}', encoding="utf-8")

    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    from amv_aichain.cli import cmd_stop
    cmd_stop()
    out = capsys.readouterr().out
    assert "Quarantined unverifiable lock files" in out
    # Current test runner must still be alive!
    assert os.getpid() == current_pid

def test_download_verified_model_mismatch_raises_and_cleans_tmp(tmp_path, monkeypatch):
    import urllib.request
    import io
    from amv_aichain.cli import download_verified_model, MODELS_REGISTRY

    monkeypatch.setattr("os.path.expanduser", lambda p: str(tmp_path))

    # Fake response with corrupted data (magic header correct, but sha mismatch)
    corrupted_data = b"GGUF_CORRUPTED_MODEL_PAYLOAD_HERE"
    class FakeResp:
        def read(self, size):
            nonlocal corrupted_data
            d = corrupted_data
            corrupted_data = b""
            return d
        def __enter__(self): return self
        def __exit__(self, *args): pass

    monkeypatch.setattr("urllib.request.urlopen", lambda req: FakeResp())

    with pytest.raises(ValueError, match="Model SHA-256 integrity verification failed"):
        download_verified_model("qwen-2.5-1.5b", force=True)

    # Temporary file must be deleted on failure
    tmp_files = list(tmp_path.glob("*.tmp"))
    assert len(tmp_files) == 0

def test_cmd_run_rejects_incompatible_server(monkeypatch, tmp_path, capsys):
    from amv_aichain.cli import cmd_run
    class FakeHealthResp:
        status = 200
        def read(self, size): return b'{"status":"ok","service":"amv-aichain","protocolVersion":"1.0","model":{"id":"different.gguf"}}'
        def __enter__(self): return self
        def __exit__(self, *args): pass

    class FakeOpener:
        def open(self, *args, **kwargs): return FakeHealthResp()

    monkeypatch.setattr("urllib.request.build_opener", lambda *args: FakeOpener())

    # Create dummy valid GGUF model
    m = tmp_path / "target.gguf"
    m.write_bytes(b"GGUF_TEST_DATA")
    with pytest.raises(SystemExit) as stop:  # a failed run is not exit code 0
        cmd_run(str(m), replace=False)
    assert stop.value.code == 1
    out = capsys.readouterr().out
    assert "occupied by an incompatible server" in out

def test_cmd_run_newly_started_server_is_identity_verified(monkeypatch, tmp_path, capsys):
    import urllib.error
    from amv_aichain.cli import cmd_run
    from amv_aichain.core.providers.local_server import LocalServerManager

    # 1. Initial check: server is not alive (ServerConnectionRefusedError)
    call_count = 0
    class DynamicOpener:
        def open(self, req, *args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Pre-spawn probe -> Offline
                raise urllib.error.URLError("connection refused")
            else:
                # Post-spawn probe -> Online but reporting WRONG model identity
                class FakePostSpawnResp:
                    status = 200
                    def read(self, size): return b'{"status":"ok","service":"llama-server","model":{"id":"hijacked-or-wrong.gguf"}}'
                    def __enter__(self): return self
                    def __exit__(self, *args): pass
                return FakePostSpawnResp()

    monkeypatch.setattr("urllib.request.build_opener", lambda *args: DynamicOpener())
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: DynamicOpener().open(None))
    monkeypatch.setattr("shutil.which", lambda name: f"/fake/{name}")
    monkeypatch.setattr("amv_aichain.cli._port_in_use", lambda port: False)
    stopped_called = False
    monkeypatch.setattr(LocalServerManager, "start", lambda self, **kwargs: None)
    def mock_stop(self):
        nonlocal stopped_called
        stopped_called = True
    monkeypatch.setattr(LocalServerManager, "stop", mock_stop)

    # Valid model file
    m = tmp_path / "expected_model.gguf"
    m.write_bytes(b"GGUF_VALID_HEADER_DATA")

    with pytest.raises(SystemExit) as stop:  # a failed run is not exit code 0
        cmd_run(str(m), replace=False)
    assert stop.value.code == 1
    out = capsys.readouterr().out
    assert "Server startup/verification failed" in out
    assert "Model ID mismatch" in out
    assert stopped_called is True

def test_cmd_info_includes_tts_and_vision(capsys):
    from amv_aichain.cli import cmd_info
    cmd_info()
    out = capsys.readouterr().out
    assert "amv-tts" in out
    assert "amv-vision" in out

def test_cmd_setup_includes_tts_and_vision(capsys, monkeypatch):
    from amv_aichain.cli import cmd_setup
    cmd_setup()
    out = capsys.readouterr().out
    assert "amv-tts" in out
    assert "amv-vision" in out

def test_cmd_install_target_options(capsys, monkeypatch):
    from amv_aichain.cli import cmd_install, ECOSYSTEM_MODULES
    assert "tts" in ECOSYSTEM_MODULES
    assert "vision" in ECOSYSTEM_MODULES
    assert ECOSYSTEM_MODULES["tts"]["pypi"] == "amv-tts"
    assert ECOSYSTEM_MODULES["vision"]["pypi"] == "amv-vision"

def test_failed_pull_and_run_exit_with_1(monkeypatch, capsys):
    from amv_aichain import cli

    def fail(*args, **kwargs):
        raise OSError("no network")

    monkeypatch.setattr(cli, "download_verified_model", fail)
    for call in (lambda: cli.cmd_pull("qwen-2.5-0.5b"), lambda: cli.cmd_run("qwen-2.5-0.5b"), lambda: cli.cmd_run("no-such-model")):
        with pytest.raises(SystemExit) as stop:
            call()
        assert stop.value.code == 1


def test_models_are_pinned_to_a_revision_with_a_checksum():
    import re
    from amv_aichain.cli import MODELS_REGISTRY

    for name, info in MODELS_REGISTRY.items():
        assert re.search(r"/resolve/[0-9a-f]{40}/" + re.escape(info["filename"]) + "$", info["url"]), name
        assert re.fullmatch(r"[0-9a-f]{64}", info["sha256"]), name


def test_run_keeps_the_path_and_stops_the_server_that_it_started(monkeypatch, tmp_path, capsys):
    from amv_aichain import cli
    from amv_aichain.core import local_agent

    model = tmp_path / "Model-A.gguf"
    model.write_bytes(b"GGUF")
    calls = []

    class Manager:
        def __init__(self, config):
            calls.append(config.model_path)

        def start(self, **kwargs):
            calls.append("start")

        def stop(self):
            calls.append("stop")

    def verify(**kwargs):
        if "start" not in calls:
            raise local_agent.ServerConnectionRefusedError("nothing there")

    monkeypatch.setattr(cli, "LocalServerManager", Manager)
    monkeypatch.setattr(cli.shutil, "which", lambda name: name)
    monkeypatch.setattr(cli, "_port_in_use", lambda port: False)
    monkeypatch.setattr(local_agent.ServerIdentityVerifier, "verify", staticmethod(verify))
    monkeypatch.setattr("builtins.input", lambda *a: "exit")
    cli.cmd_run(str(model))
    assert calls == [str(model), "start", "stop"]


def test_local_agent_uses_the_endpoint_keyword():
    from amv_aichain import LocalAgent

    assert "127.0.0.1:9999" in str(LocalAgent(endpoint="http://127.0.0.1:9999").chat_model.base_url)


def _runnable(monkeypatch, tmp_path, answer):
    """A `run` whose server and model are stand-ins; returns the model path and what happened."""
    from amv_aichain import cli, LocalAgent
    from amv_aichain.core import local_agent

    model = tmp_path / "m.gguf"
    model.write_bytes(b"GGUF")
    calls = []

    class Manager:
        def __init__(self, config):
            pass

        def start(self, **kwargs):
            calls.append(("start", kwargs.get("end_with_program")))

        def stop(self):
            calls.append("stop")

    def verify(**kwargs):
        if not calls:
            raise local_agent.ServerConnectionRefusedError("nothing there")

    monkeypatch.setattr(cli, "LocalServerManager", Manager)
    monkeypatch.setattr(cli, "_port_in_use", lambda port: False)
    monkeypatch.setattr(cli.shutil, "which", lambda name: name)
    monkeypatch.setattr(local_agent.ServerIdentityVerifier, "verify", staticmethod(verify))
    monkeypatch.setattr("builtins.input", lambda *a: "hello")
    monkeypatch.setattr(LocalAgent, "run", answer)
    return str(model), calls


def test_ctrl_c_during_an_answer_stops_the_server_and_exits_with_130(monkeypatch, tmp_path, capsys):
    from amv_aichain import cli

    seen = []

    def answer(self, text):
        seen.append(self.tools)
        raise KeyboardInterrupt

    model, calls = _runnable(monkeypatch, tmp_path, answer)
    monkeypatch.setattr("sys.argv", ["amv-aichain", "run", model])
    with pytest.raises(SystemExit) as stop:
        cli.main()
    assert stop.value.code == 130
    assert calls == [("start", True), "stop"]
    assert seen == [[]]  # a plain chat, no device tools
    assert "Traceback" not in capsys.readouterr().err


def test_sigterm_stops_the_server_and_puts_the_handler_back(monkeypatch, tmp_path):
    import signal
    from amv_aichain import cli

    before = signal.getsignal(signal.SIGTERM)

    def answer(self, text):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)

    model, calls = _runnable(monkeypatch, tmp_path, answer)
    with pytest.raises(SystemExit) as stop:
        cli.cmd_run(model)
    assert stop.value.code == 143
    assert calls == [("start", True), "stop"]
    assert signal.getsignal(signal.SIGTERM) is before


def test_run_says_that_another_program_uses_the_port(monkeypatch, tmp_path, capsys):
    from amv_aichain import cli

    model, calls = _runnable(monkeypatch, tmp_path, lambda self, text: "")
    monkeypatch.setattr(cli, "_port_in_use", lambda port: True)
    with pytest.raises(SystemExit) as stop:
        cli.cmd_run(model)
    assert stop.value.code == 1 and calls == []
    assert "Port 8080 is in use" in capsys.readouterr().err


def test_an_interrupted_download_leaves_no_partial_file(monkeypatch, tmp_path):
    from amv_aichain import cli

    class Response:
        sent = False

        def read(self, size):
            if self.sent:
                raise KeyboardInterrupt
            self.sent = True
            return b"GGUF"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(cli.os.path, "expanduser", lambda path: str(tmp_path))
    monkeypatch.setattr(cli.urllib.request, "urlopen", lambda *a, **k: Response())
    with pytest.raises(KeyboardInterrupt):
        cli.download_verified_model("qwen-2.5-0.5b")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(not sys.platform.startswith(("linux", "android")), reason="needs Linux or Android")
@pytest.mark.parametrize("name", ["SIGKILL", "SIGTERM", "SIGHUP"])
def test_the_server_ends_with_the_program(tmp_path, name):
    """Real processes: a killed program leaves no server behind."""
    import signal
    import subprocess
    import time

    model = tmp_path / "m.gguf"
    model.write_bytes(b"GGUF")
    note = tmp_path / "pid"
    engine = tmp_path / "llama-server"
    engine.write_text(f"#!{sys.executable}\nimport os, time\nopen({str(note)!r}, 'w').write(str(os.getpid()))\ntime.sleep(60)\n")
    engine.chmod(0o755)
    code = ("import sys; from amv_aichain import cli; cli._port_in_use = lambda port: False; "
            "sys.argv = ['amv-aichain', 'run', sys.argv[1]]; cli.main()")
    env = dict(os.environ, PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    program = subprocess.Popen([sys.executable, "-c", code, str(model)], env=env, stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if note.exists() and note.read_text():
                break
            time.sleep(0.1)
        engine_pid = int(note.read_text())
        program.send_signal(getattr(signal, name))
        code = program.wait(timeout=10)
        assert code == {"SIGKILL": -9, "SIGTERM": 143, "SIGHUP": 129}[name]
        for _ in range(50):
            state = open(f"/proc/{engine_pid}/stat").read().rsplit(")", 1)[1].split()[0] if os.path.exists(f"/proc/{engine_pid}") else "gone"
            if state in ("gone", "Z"):
                break
            time.sleep(0.1)
        assert state in ("gone", "Z")
    finally:
        program.kill()
        program.wait()

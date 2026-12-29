# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
Unit tests for amv_aichain.device (Termux Android hardware tools)
"""
import json
import pytest
from amv_aichain.device.tools import (
    get_battery_status,
    get_sensor_data,
    get_device_location,
    record_speech_to_text,
    vibrate_device,
    send_notification,
    speak_tts,
    execute_shell,
    get_default_device_tools
)

def test_battery_status_tool():
    res = get_battery_status()
    assert isinstance(res, str)
    data = json.loads(res)
    assert "percentage" in data or "level" in data or "error" in data

def test_sensor_data_tool():
    res = get_sensor_data("accel")
    assert isinstance(res, str)
    data = json.loads(res)
    assert "accelerometer" in data or "sensor" in data or "error" in data

def test_location_tool():
    res = get_device_location("last")
    assert isinstance(res, str)
    data = json.loads(res)
    assert "latitude" in data or "longitude" in data or "error" in data

def test_stt_tool():
    res = record_speech_to_text()
    assert isinstance(res, str) and len(res) > 0
    data = json.loads(res) if res.startswith("{") else {}
    assert "error" in data or len(res) > 0

def test_vibrate_tool():
    res = vibrate_device(duration_ms=100)
    assert isinstance(res, str)
    data = json.loads(res) if res.startswith("{") else {}
    assert "status" in data or "error" in data

def test_notification_tool():
    res = send_notification(title="Test Title", content="Test Content")
    assert isinstance(res, str)
    data = json.loads(res) if res.startswith("{") else {}
    assert "status" in data or "error" in data

def test_shell_tool():
    # 1. Non-allowed command rejection
    res_rejected = execute_shell("rm -rf /")
    assert "COMMAND_NOT_ALLOWED" in res_rejected

    # 2. Injection rejection
    res_injection = execute_shell("uname; rm -rf /")
    assert "INJECTION_ATTEMPT_REJECTED" in res_injection

    # 3. Allowed tokenized command
    res_allowed = execute_shell("uname -a")
    assert isinstance(res_allowed, str)

def test_default_device_tools():
    tools = get_default_device_tools()
    # Shell is excluded from default tools
    assert len(tools) == 7
    tool_names = [t.name for t in tools]
    assert "termux_shell_exec" not in tool_names
    assert "termux_vibrate" in tool_names
    assert "termux_location" in tool_names
    assert "termux_speech_to_text" in tool_names
    assert "termux_vibrate" in tool_names
    assert "termux_notification" in tool_names
    assert "termux_tts_speak" in tool_names


def test_failed_actions_are_not_reported_as_success(monkeypatch):
    import subprocess
    from amv_aichain.device import tools

    monkeypatch.setattr(tools.shutil, "which", lambda name: name)
    monkeypatch.setattr(tools.subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 1, "", "no API app"))
    for result in (tools.send_notification("a", "b"), tools.speak_tts("a")):
        assert "no API app" in json.loads(result)["message"]
        assert "error" in json.loads(result)

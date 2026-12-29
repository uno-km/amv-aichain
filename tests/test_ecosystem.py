# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
Unit tests for amv_aichain.device.ecosystem (BitNet, STT, Diffusion, Playwright edge integrations)
"""
import json
import pytest
from amv_aichain.device.ecosystem import (
    infer_bitnet_llm,
    transcribe_speech,
    generate_diffusion_image,
    browse_web_headless,
    synthesize_speech,
    speak_text,
    analyze_image_vlm,
    detect_faces,
    detect_edges_canny,
    get_ecosystem_tools
)

@pytest.fixture(autouse=True)
def nothing_installed(monkeypatch):
    """These tests must never start a real program: one would make a picture, another record the microphone."""
    monkeypatch.setattr("amv_aichain.device.ecosystem.shutil.which", lambda name: None)


def test_infer_bitnet_llm():
    res = infer_bitnet_llm(prompt="Hello", max_tokens=10)
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "text" in data

def test_transcribe_speech():
    res = transcribe_speech(duration_sec=2)
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "text" in data

def test_generate_diffusion_image():
    res = generate_diffusion_image("A futuristic phone on a desk", output_path="/tmp/test_diff.png")
    assert isinstance(res, str)
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "status" in data

def test_browse_web_headless():
    res = browse_web_headless(url="https://example.com", query="header")
    assert isinstance(res, str)
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "content" in data

def test_synthesize_speech():
    res = synthesize_speech("안녕하세요", output_path="/tmp/test_tts.wav", lang="ko", speed=1.0)
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "status" in data

def test_speak_text():
    res = speak_text("음성 테스트", lang="ko", stream="MUSIC")
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "status" in data

def test_analyze_image_vlm():
    res = analyze_image_vlm("/tmp/test_img.png", prompt="What is in this image?")
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "text" in data

def test_detect_faces():
    res = detect_faces("/tmp/test_img.png", output_path="/tmp/test_face.jpg")
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "status" in data

def test_detect_edges_canny():
    res = detect_edges_canny("/tmp/test_img.png", output_path="/tmp/test_edges.png", low=40.0, high=120.0)
    assert isinstance(res, str) and len(res) > 0
    if res.startswith("{"):
        data = json.loads(res)
        assert "error" in data or "status" in data

def test_get_ecosystem_tools():
    tools = get_ecosystem_tools()
    assert len(tools) == 9
    names = [t.name for t in tools]
    assert "amv_bitnet_infer" in names
    assert "amv_stt_transcribe" in names
    assert "amv_diffusion_generate" in names
    assert "amv_playwright_browse" in names
    assert "amv_tts_synth" in names
    assert "termux_tts_speak" in names
    assert "amv_vision_vlm" in names
    assert "amv_vision_detect_face" in names
    assert "amv_vision_canny" in names


@pytest.fixture
def commands(monkeypatch):
    """The command lines that the tools start, without starting them."""
    from amv_aichain.device import ecosystem
    seen = []
    monkeypatch.setattr(ecosystem.shutil, "which", lambda name: name)
    monkeypatch.setattr(ecosystem, "_safe_exec", lambda args, timeout: seen.append(args) or "ok")
    return seen


def test_tools_use_the_commands_of_the_packages(commands, tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"RIFF")
    infer_bitnet_llm(prompt="-n 5", max_tokens=7)
    transcribe_speech(audio_path=str(audio))
    transcribe_speech(duration_sec=2)
    generate_diffusion_image("--help", output_path="o.png")
    browse_web_headless(url="https://example.com", query="h1")
    assert commands == [
        ["amv-bitnet", "run", "--prompt=-n 5", "--n-predict", "7"],
        ["amv-stt", "transcribe", "--lang=auto", "--", str(audio)],
        ["amv-stt", "listen", "--lang=auto", "--duration", "2"],
        ["amv-diffusion", "generate", "--output=o.png", "--", "--help"],
        ["amv-playwright", "crawl", "--selector=h1", "--", "https://example.com"],
    ]


def test_a_wrong_audio_path_never_starts_the_microphone(commands):
    assert json.loads(transcribe_speech(audio_path="/no/such/file.wav"))["error"] == "AUDIO_FILE_NOT_FOUND"
    assert json.loads(transcribe_speech(duration_sec=0))["error"] == "INVALID_DURATION"
    assert commands == []


def test_default_results_go_to_the_temporary_folder(commands, monkeypatch, tmp_path):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    generate_diffusion_image("a tree")
    assert commands[0][2] == f"--output={tmp_path / 'output.png'}"

# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
==============================================================================
amv-aichain Device Ecosystem: Integrations with uno-km Edge Projects
==============================================================================
Provides standard Tool interfaces for uno-km sovereign edge modules:
- amv-bitnet (1.58-bit On-Device LLM)
- amv-stt (Speech-to-Text)
- amv-diffusion (Device Resource-based Image Generation)
- amv-playwright (Headless Browser Automation)
Each tool runs the command line program of the package and returns its output, or a JSON error.
"""

from __future__ import annotations
import os
import json
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional
from amv_aichain.graph.agent import Tool, tool

class SubprocessExecutionError(RuntimeError):
    """Raised when an ecosystem CLI tool fails execution with transparent diagnostics."""
    def __init__(self, cmd: List[str], returncode: int, stdout: str, stderr: str):
        self.cmd = cmd
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        super().__init__(f"Command '{' '.join(cmd)}' failed (code {returncode}): {stderr.strip() or stdout.strip()}")


def _default_file(name: str) -> str:
    """A file in the temporary folder of this system; Termux has no writable /tmp."""
    return os.path.join(tempfile.gettempdir(), name)


def _safe_exec(args: List[str], timeout: float = 15.0) -> str:
    """Executes ecosystem CLI and returns stdout, raising SubprocessExecutionError with full stderr on failure."""
    try:
        res = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
        raise SubprocessExecutionError(args, res.returncode, res.stdout, res.stderr)
    except subprocess.TimeoutExpired as exc:
        raise SubprocessExecutionError(args, -1, "", f"Command timed out after {timeout}s") from exc
    except FileNotFoundError as exc:
        raise SubprocessExecutionError(args, -2, "", f"Executable not found: {exc}") from exc


@tool(
    name="amv_bitnet_infer",
    description="Invokes on-device 1.58-bit BitNet LLM engine for fast local text generation.",
    parameters={
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "Input prompt for BitNet LLM"},
            "max_tokens": {"type": "integer", "description": "Maximum tokens to generate (default: 128)"}
        },
        "required": ["prompt"]
    }
)
def infer_bitnet_llm(prompt: str, max_tokens: int = 128) -> str:
    """Invokes amv-bitnet CLI or returns explicit error status."""
    bitnet_bin = shutil.which("amv-bitnet")
    if not bitnet_bin:
        return json.dumps({
            "error": "TERMUX_BITNET_NOT_FOUND",
            "message": "amv-bitnet CLI is not installed in PATH. Install via 'pip install amv-bitnet' or 'amv-aichain install bitnet'."
        })

    try:
        return _safe_exec([bitnet_bin, "run", f"--prompt={prompt}", "--n-predict", str(int(max_tokens))], timeout=600.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "BITNET_INFERENCE_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_stt_transcribe",
    description="Transcribes live microphone audio or audio files to text using local device STT engine.",
    parameters={
        "type": "object",
        "properties": {
            "audio_path": {"type": "string", "description": "Optional WAV audio file path (if omitted, captures microphone)"},
            "duration_sec": {"type": "integer", "description": "Recording duration in seconds (default: 5)"},
            "language": {"type": "string", "description": "Spoken language as a two-letter code, for example 'en' or 'ko' (default: detected)"}
        },
        "required": []
    }
)
def transcribe_speech(audio_path: Optional[str] = None, duration_sec: int = 5, language: str = "auto") -> str:
    """Invokes amv-stt CLI or returns explicit error status."""
    stt_bin = shutil.which("amv-stt")
    if not stt_bin:
        return json.dumps({
            "error": "TERMUX_STT_NOT_FOUND",
            "message": "amv-stt CLI is not installed in PATH. Install via 'pip install amv-stt' or clone uno-km/amv-stt."
        })

    if audio_path:
        # A wrong path is an error. It must not turn into a recording of the room.
        if not os.path.isfile(audio_path):
            return json.dumps({"error": "AUDIO_FILE_NOT_FOUND", "message": f"No such audio file: {audio_path}"})
        cmd = [stt_bin, "transcribe", f"--lang={language}", "--", audio_path]
    else:
        if int(duration_sec) <= 0:
            return json.dumps({"error": "INVALID_DURATION", "message": "duration_sec must be greater than 0."})
        cmd = [stt_bin, "listen", f"--lang={language}", "--duration", str(int(duration_sec))]

    try:
        return _safe_exec(cmd, timeout=1800.0 if audio_path else float(duration_sec + 300))
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "TRANSCRIPTION_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_diffusion_generate",
    description="Generates an image from a text prompt using available mobile device resources (CPU/GPU).",
    parameters={
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "Text description for image generation"},
            "output_path": {"type": "string", "description": "Target image file path (default: a file in the temporary folder)"}
        },
        "required": ["prompt"]
    }
)
def generate_diffusion_image(prompt: str, output_path: Optional[str] = None) -> str:
    """Invokes amv-diffusion CLI or returns explicit error status."""
    output_path = output_path or _default_file("output.png")
    diff_bin = shutil.which("amv-diffusion")
    if not diff_bin:
        return json.dumps({
            "error": "TERMUX_DIFFUSION_NOT_FOUND",
            "message": "amv-diffusion CLI is not installed in PATH. Install via 'pip install amv-diffusion' or clone uno-km/amv-diffusion."
        })

    try:
        return _safe_exec([diff_bin, "generate", f"--output={output_path}", "--", prompt], timeout=1800.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "IMAGE_GENERATION_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_playwright_browse",
    description="Automates headless mobile web browser to extract text content or search results from target URL.",
    parameters={
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "Target HTTP/HTTPS URL"},
            "query": {"type": "string", "description": "CSS selector of the element to read (default: the page)"}
        },
        "required": ["url"]
    }
)
def browse_web_headless(url: str, query: str = "") -> str:
    """Invokes amv-playwright CLI or returns explicit error status."""
    play_bin = shutil.which("amv-playwright")
    if not play_bin:
        return json.dumps({
            "error": "TERMUX_PLAYWRIGHT_NOT_FOUND",
            "message": "amv-playwright CLI is not installed in PATH. Install via 'pip install amv-playwright' or clone uno-km/amv-playwright."
        })

    cmd = [play_bin, "crawl"]
    if query:
        cmd.append(f"--selector={query}")
    cmd.extend(["--", url])
    try:
        return _safe_exec(cmd, timeout=120.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "BROWSE_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_tts_synth",
    description="Synthesizes text into high-quality WAV audio file using an on-device neural voice.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Input text to synthesize into speech"},
            "output_path": {"type": "string", "description": "Target audio WAV output file path (default: a file in the temporary folder)"},
            "lang": {"type": "string", "description": "Language code: 'ko' (Korean) or 'en' (English) (default: ko)"},
            "speed": {"type": "number", "description": "Speech speed multiplier between 0.5 and 2.0 (default: 1.0)"},
            "engine": {"type": "string", "description": "Synthesis engine, for example 'auto', 'neural' or 'kokoro' (default: auto)"}
        },
        "required": ["text"]
    }
)
def synthesize_speech(
    text: str,
    output_path: Optional[str] = None,
    lang: str = "ko",
    speed: float = 1.0,
    engine: str = "auto"
) -> str:
    """Invokes amv-tts synth CLI or returns explicit error status."""
    tts_bin = shutil.which("amv-tts")
    if not tts_bin:
        return json.dumps({
            "error": "TERMUX_TTS_NOT_FOUND",
            "message": "amv-tts CLI is not installed in PATH. Install via 'pip install amv-tts' or 'amv-aichain install tts'."
        })

    cmd = [
        tts_bin, "synth",
        f"--text={text}",
        "-o", output_path or _default_file("output.wav"),
        "-l", lang,
        "-s", str(float(speed)),
        "-e", engine
    ]
    try:
        return _safe_exec(cmd, timeout=300.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "TTS_SYNTHESIS_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="termux_tts_speak",
    description="Speaks text aloud directly through Android native speaker output.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Input text to speak aloud"},
            "lang": {"type": "string", "description": "Language code (e.g. 'ko', 'en') (default: ko)"},
            "stream": {"type": "string", "description": "Audio stream: 'MUSIC', 'NOTIFICATION', or 'ALARM' (default: MUSIC)"}
        },
        "required": ["text"]
    }
)
def speak_text(text: str, lang: str = "ko", stream: str = "MUSIC") -> str:
    """Invokes amv-tts speak CLI or returns explicit error status."""
    tts_bin = shutil.which("amv-tts")
    if not tts_bin:
        return json.dumps({
            "error": "TERMUX_TTS_NOT_FOUND",
            "message": "amv-tts CLI is not installed in PATH. Install via 'pip install amv-tts' or 'amv-aichain install tts'."
        })

    cmd = [tts_bin, "speak", f"--text={text}", "-l", lang, "-s", stream]
    try:
        return _safe_exec(cmd, timeout=30.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "TTS_SPEAK_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_vision_vlm",
    description="Analyzes and describes an image or answers questions about an image using on-device Vision-Language Model (VLM).",
    parameters={
        "type": "object",
        "properties": {
            "image_path": {"type": "string", "description": "Target image file path (PNG/JPEG)"},
            "prompt": {"type": "string", "description": "Text query or prompt asking about the image (default: 'Describe this image in detail.')"},
            "model": {"type": "string", "description": "Optional model ID (e.g., 'smolvlm-500m-q4') or custom .gguf path"}
        },
        "required": ["image_path"]
    }
)
def analyze_image_vlm(image_path: str, prompt: str = "Describe this image in detail.", model: Optional[str] = None) -> str:
    """Invokes amv-vision vlm CLI or returns explicit error status."""
    vision_bin = shutil.which("amv-vision")
    if not vision_bin:
        return json.dumps({
            "error": "TERMUX_VISION_NOT_FOUND",
            "message": "amv-vision CLI is not installed in PATH. Install via 'pip install amv-vision' or 'amv-aichain install vision'."
        })

    cmd = [vision_bin, "vlm", image_path, f"--prompt={prompt}"]
    if model:
        cmd.extend(["-m", model])
    try:
        return _safe_exec(cmd, timeout=1800.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "VISION_VLM_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_vision_detect_face",
    description="Detects faces in an image using the on-device face detector and extracts the cropped face.",
    parameters={
        "type": "object",
        "properties": {
            "image_path": {"type": "string", "description": "Target input image file path"},
            "output_path": {"type": "string", "description": "Target output file path for cropped face (default: a file in the temporary folder)"}
        },
        "required": ["image_path"]
    }
)
def detect_faces(image_path: str, output_path: Optional[str] = None) -> str:
    """Invokes amv-vision detect-face CLI or returns explicit error status."""
    vision_bin = shutil.which("amv-vision")
    if not vision_bin:
        return json.dumps({
            "error": "TERMUX_VISION_NOT_FOUND",
            "message": "amv-vision CLI is not installed in PATH. Install via 'pip install amv-vision' or 'amv-aichain install vision'."
        })

    cmd = [vision_bin, "detect-face", image_path, "-o", output_path or _default_file("face_crop.jpg")]
    try:
        return _safe_exec(cmd, timeout=30.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "VISION_FACE_DETECT_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

@tool(
    name="amv_vision_canny",
    description="Applies on-device 5-stage Canny Edge Detection to an image.",
    parameters={
        "type": "object",
        "properties": {
            "image_path": {"type": "string", "description": "Target input image file path"},
            "output_path": {"type": "string", "description": "Target output file path for edge image (default: a file in the temporary folder)"},
            "low": {"type": "number", "description": "Low hysteresis threshold (default: 40.0)"},
            "high": {"type": "number", "description": "High hysteresis threshold (default: 120.0)"}
        },
        "required": ["image_path"]
    }
)
def detect_edges_canny(
    image_path: str,
    output_path: Optional[str] = None,
    low: float = 40.0,
    high: float = 120.0
) -> str:
    """Invokes amv-vision canny CLI or returns explicit error status."""
    vision_bin = shutil.which("amv-vision")
    if not vision_bin:
        return json.dumps({
            "error": "TERMUX_VISION_NOT_FOUND",
            "message": "amv-vision CLI is not installed in PATH. Install via 'pip install amv-vision' or 'amv-aichain install vision'."
        })

    cmd = [vision_bin, "canny", image_path, "-o", output_path or _default_file("edges.png"), "--low", str(float(low)), "--high", str(float(high))]
    try:
        return _safe_exec(cmd, timeout=30.0)
    except SubprocessExecutionError as err:
        return json.dumps({
            "error": "VISION_CANNY_FAILED",
            "command": " ".join(err.cmd),
            "returncode": err.returncode,
            "stderr": err.stderr,
            "message": str(err)
        })

def get_ecosystem_tools() -> List[Tool]:
    """Returns the suite of uno-km edge ecosystem tools."""
    return [
        infer_bitnet_llm,
        transcribe_speech,
        generate_diffusion_image,
        browse_web_headless,
        synthesize_speech,
        speak_text,
        analyze_image_vlm,
        detect_faces,
        detect_edges_canny,
    ]
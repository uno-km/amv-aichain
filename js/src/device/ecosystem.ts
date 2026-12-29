/**
 * Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0 OR Commercial-License
 */
/**
 * ==============================================================================
 * amv-aichain Device Ecosystem: Integrations with uno-km Edge Projects (TS ESM)
 * ==============================================================================
 * Provides standard Tool interfaces for uno-km sovereign edge modules:
 * - amv-bitnet (1.58-bit On-Device LLM)
 * - amv-stt (Speech-to-Text)
 * - amv-diffusion (Device Resource-based Image Generation)
 * - amv-playwright (Headless Browser Automation)
 * - amv-tts (DSP / ONNX Neural & Native Voice Synthesis)
 * - amv-vision (On-Device Computer Vision & VLM Multimodal Engine)
 * Zero external heavy dependencies - Pure Node.js 18+ standard library.
 */

import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { tool, Tool } from "../graph/agent.js";

const execFileAsync = promisify(execFile);

async function safeExec(cmd: string, args: string[] = [], timeout: number = 30000): Promise<string> {
  try {
    const { stdout } = await execFileAsync(cmd, args, { timeout });
    return stdout.trim();
  } catch (err: any) {
    throw new Error(`Command '${cmd} ${args.join(" ")}' failed: ${err.stderr || err.message}`);
  }
}

export const inferBitnetLlm: Tool = tool(
  {
    name: "amv_bitnet_infer",
    description: "Invokes on-device 1.58-bit BitNet LLM engine for fast local text generation.",
    parameters: {
      type: "object",
      properties: {
        prompt: { type: "string", description: "Input prompt for BitNet LLM" },
        max_tokens: { type: "integer", description: "Maximum tokens to generate (default: 128)" }
      },
      required: ["prompt"]
    }
  },
  async (args?: { prompt: string; max_tokens?: number }) => {
    const prompt = args?.prompt ?? "";
    const maxTokens = args?.max_tokens ?? 128;
    try {
      return await safeExec("amv-bitnet", ["run", `--prompt=${prompt}`, "--n-predict", String(maxTokens)], 600000);
    } catch (err: any) {
      return JSON.stringify({
        error: "BITNET_INFERENCE_FAILED",
        message: err.message
      });
    }
  }
);

export const transcribeSpeech: Tool = tool(
  {
    name: "amv_stt_transcribe",
    description: "Transcribes live microphone audio or audio files to text using local device STT engine.",
    parameters: {
      type: "object",
      properties: {
        audio_path: { type: "string", description: "Optional WAV audio file path" },
        duration_sec: { type: "integer", description: "Recording duration in seconds (default: 5)" }
      },
      required: []
    }
  },
  async (args?: { audio_path?: string; duration_sec?: number }) => {
    const duration = args?.duration_sec ?? 5;
    const audio = args?.audio_path;
    // A wrong path is an error. It must not turn into a recording of the room.
    if (audio && !existsSync(audio)) {
      return JSON.stringify({ error: "AUDIO_FILE_NOT_FOUND", message: `No such audio file: ${audio}` });
    }
    if (!audio && !(duration > 0)) {
      return JSON.stringify({ error: "INVALID_DURATION", message: "duration_sec must be greater than 0." });
    }
    const cmdArgs = audio ? ["transcribe", "--", audio] : ["listen", "--duration", String(Math.ceil(duration))];
    try {
      return await safeExec("amv-stt", cmdArgs, audio ? 1800000 : (duration + 300) * 1000);
    } catch (err: any) {
      return JSON.stringify({
        error: "TRANSCRIPTION_FAILED",
        message: err.message
      });
    }
  }
);

export const generateDiffusionImage: Tool = tool(
  {
    name: "amv_diffusion_generate",
    description: "Generates an image from a text prompt using available mobile device resources (CPU/GPU).",
    parameters: {
      type: "object",
      properties: {
        prompt: { type: "string", description: "Text description for image generation" },
        output_path: { type: "string", description: "Target image file path (default: a file in the temporary folder)" }
      },
      required: ["prompt"]
    }
  },
  async (args?: { prompt: string; output_path?: string }) => {
    const prompt = args?.prompt ?? "";
    const outPath = args?.output_path ?? join(tmpdir(), "output.png");
    try {
      return await safeExec("amv-diffusion", ["generate", `--output=${outPath}`, "--", prompt], 1800000);
    } catch (err: any) {
      return JSON.stringify({
        error: "IMAGE_GENERATION_FAILED",
        message: err.message
      });
    }
  }
);

export const browseWebHeadless: Tool = tool(
  {
    name: "amv_playwright_browse",
    description: "Automates headless mobile web browser to extract text content or search results from target URL.",
    parameters: {
      type: "object",
      properties: {
        url: { type: "string", description: "Target HTTP/HTTPS URL" },
        query: { type: "string", description: "CSS selector of the element to read (default: the page)" }
      },
      required: ["url"]
    }
  },
  async (args?: { url: string; query?: string }) => {
    const url = args?.url ?? "";
    const cmdArgs = ["crawl", ...(args?.query ? [`--selector=${args.query}`] : []), "--", url];
    try {
      return await safeExec("amv-playwright", cmdArgs, 120000);
    } catch (err: any) {
      return JSON.stringify({
        error: "BROWSE_FAILED",
        message: err.message
      });
    }
  }
);

export const synthesizeSpeech: Tool = tool(
  {
    name: "amv_tts_synth",
    description: "Synthesizes text into high-quality WAV audio file using an on-device neural voice.",
    parameters: {
      type: "object",
      properties: {
        text: { type: "string", description: "Input text to synthesize into speech" },
        output_path: { type: "string", description: "Target audio WAV output file path (default: a file in the temporary folder)" },
        lang: { type: "string", description: "Language code: 'ko' (Korean) or 'en' (English) (default: ko)" },
        speed: { type: "number", description: "Speech speed multiplier between 0.5 and 2.0 (default: 1.0)" },
        engine: { type: "string", description: "Synthesis engine, for example 'auto', 'neural' or 'kokoro' (default: auto)" }
      },
      required: ["text"]
    }
  },
  async (args?: { text: string; output_path?: string; lang?: string; speed?: number; engine?: string }) => {
    const text = args?.text ?? "";
    const outPath = args?.output_path ?? join(tmpdir(), "output.wav");
    const lang = args?.lang ?? "ko";
    const speed = String(args?.speed ?? 1.0);
    const engine = args?.engine ?? "auto";
    const cmdArgs = ["synth", `--text=${text}`, "-o", outPath, "-l", lang, "-s", speed, "-e", engine];
    try {
      return await safeExec("amv-tts", cmdArgs, 300000);
    } catch (err: any) {
      return JSON.stringify({
        error: "TTS_SYNTHESIS_FAILED",
        message: err.message
      });
    }
  }
);

export const speakText: Tool = tool(
  {
    name: "termux_tts_speak",
    description: "Speaks text aloud directly through Android native speaker output.",
    parameters: {
      type: "object",
      properties: {
        text: { type: "string", description: "Input text to speak aloud" },
        lang: { type: "string", description: "Language code (default: ko)" },
        stream: { type: "string", description: "Audio stream: 'MUSIC', 'NOTIFICATION', or 'ALARM' (default: MUSIC)" }
      },
      required: ["text"]
    }
  },
  async (args?: { text: string; lang?: string; stream?: string }) => {
    const text = args?.text ?? "";
    const lang = args?.lang ?? "ko";
    const stream = args?.stream ?? "MUSIC";
    const cmdArgs = ["speak", `--text=${text}`, "-l", lang, "-s", stream];
    try {
      return await safeExec("amv-tts", cmdArgs, 30000);
    } catch (err: any) {
      return JSON.stringify({
        error: "TTS_SPEAK_FAILED",
        message: err.message
      });
    }
  }
);

export const analyzeImageVlm: Tool = tool(
  {
    name: "amv_vision_vlm",
    description: "Analyzes and describes an image or answers questions about an image using on-device Vision-Language Model (VLM).",
    parameters: {
      type: "object",
      properties: {
        image_path: { type: "string", description: "Target image file path (PNG/JPEG)" },
        prompt: { type: "string", description: "Text query or prompt asking about the image (default: 'Describe this image in detail.')" },
        model: { type: "string", description: "Optional model ID or custom .gguf path" }
      },
      required: ["image_path"]
    }
  },
  async (args?: { image_path: string; prompt?: string; model?: string }) => {
    const imgPath = args?.image_path ?? "";
    const prompt = args?.prompt ?? "Describe this image in detail.";
    const cmdArgs = ["vlm", imgPath, `--prompt=${prompt}`];
    if (args?.model) cmdArgs.push("-m", args.model);
    try {
      return await safeExec("amv-vision", cmdArgs, 1800000);
    } catch (err: any) {
      return JSON.stringify({
        error: "VISION_VLM_FAILED",
        message: err.message
      });
    }
  }
);

export const detectFaces: Tool = tool(
  {
    name: "amv_vision_detect_face",
    description: "Detects faces in an image using the on-device face detector and extracts the cropped face.",
    parameters: {
      type: "object",
      properties: {
        image_path: { type: "string", description: "Target input image file path" },
        output_path: { type: "string", description: "Target output file path for cropped face (default: a file in the temporary folder)" }
      },
      required: ["image_path"]
    }
  },
  async (args?: { image_path: string; output_path?: string }) => {
    const imgPath = args?.image_path ?? "";
    const outPath = args?.output_path ?? join(tmpdir(), "face_crop.jpg");
    const cmdArgs = ["detect-face", imgPath, "-o", outPath];
    try {
      return await safeExec("amv-vision", cmdArgs, 30000);
    } catch (err: any) {
      return JSON.stringify({
        error: "VISION_FACE_DETECT_FAILED",
        message: err.message
      });
    }
  }
);

export const detectEdgesCanny: Tool = tool(
  {
    name: "amv_vision_canny",
    description: "Applies on-device 5-stage Canny Edge Detection to an image.",
    parameters: {
      type: "object",
      properties: {
        image_path: { type: "string", description: "Target input image file path" },
        output_path: { type: "string", description: "Target output file path for edge image (default: a file in the temporary folder)" },
        low: { type: "number", description: "Low hysteresis threshold (default: 40.0)" },
        high: { type: "number", description: "High hysteresis threshold (default: 120.0)" }
      },
      required: ["image_path"]
    }
  },
  async (args?: { image_path: string; output_path?: string; low?: number; high?: number }) => {
    const imgPath = args?.image_path ?? "";
    const outPath = args?.output_path ?? join(tmpdir(), "edges.png");
    const low = String(args?.low ?? 40.0);
    const high = String(args?.high ?? 120.0);
    const cmdArgs = ["canny", imgPath, "-o", outPath, "--low", low, "--high", high];
    try {
      return await safeExec("amv-vision", cmdArgs, 30000);
    } catch (err: any) {
      return JSON.stringify({
        error: "VISION_CANNY_FAILED",
        message: err.message
      });
    }
  }
);

export function getEcosystemTools(): Tool[] {
  return [
    inferBitnetLlm,
    transcribeSpeech,
    generateDiffusionImage,
    browseWebHeadless,
    synthesizeSpeech,
    speakText,
    analyzeImageVlm,
    detectFaces,
    detectEdgesCanny
  ];
}

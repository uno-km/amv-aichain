/**
 * Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0 OR Commercial-License
 */
/**
 * ==============================================================================
 * amv-aichain Device Toolkit: Android & Termux Native Tools (TypeScript ESM)
 * ==============================================================================
 * Zero fake simulation strings - 100% Ground Truth native execution & diagnostics.
 */
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import * as fs from "node:fs";
import { tool, Tool } from "../graph/agent.js";

const execFileAsync = promisify(execFile);

async function safeExec(cmd: string, args: string[] = [], timeout: number = 3000): Promise<string | null> {
  try {
    const { stdout } = await execFileAsync(cmd, args, { timeout });
    return stdout.trim();
  } catch {
    return null;
  }
}

export const getBatteryStatus: Tool = tool(
  {
    name: "termux_battery_status",
    description: "Gets current Android battery percentage and charging status.",
    parameters: { type: "object", properties: {}, required: [] }
  },
  async () => {
    // 1. Try termux-battery-status CLI
    const termuxRes = await safeExec("termux-battery-status");
    if (termuxRes) {
      try {
        JSON.parse(termuxRes);
        return termuxRes;
      } catch {}
    }

    // 2. Kernel sysfs fallback
    const capPath = "/sys/class/power_supply/battery/capacity";
    const statPath = "/sys/class/power_supply/battery/status";
    if (fs.existsSync(capPath)) {
      try {
        const cap = parseInt(fs.readFileSync(capPath, "utf-8").trim(), 10);
        let stat = "Discharging";
        if (fs.existsSync(statPath)) {
          stat = fs.readFileSync(statPath, "utf-8").trim();
        }
        return JSON.stringify({ percentage: cap, status: stat, source: "kernel_sysfs" });
      } catch {}
    }

    return JSON.stringify({
      error: "BATTERY_DATA_UNAVAILABLE",
      message: "Neither termux-battery-status nor kernel sysfs /sys/class/power_supply/battery is accessible."
    });
  }
);

export const getSensorData: Tool = tool(
  {
    name: "termux_sensor_data",
    description: "Reads current Android physical sensors (accelerometer, light, gyro).",
    parameters: {
      type: "object",
      properties: { sensor: { type: "string", description: "Sensor type: 'all', 'accel', 'light'" } },
      required: []
    }
  },
  async (args?: { sensor?: string }) => {
    const sensorType = args?.sensor ?? "all";
    const cmdArgs = ["-n", "1"];
    if (sensorType !== "all") cmdArgs.push("-s", sensorType);
    const res = await safeExec("termux-sensor", cmdArgs, 3000);
    if (res) return res;

    return JSON.stringify({
      error: "SENSOR_UNAVAILABLE",
      message: "termux-sensor is not available or timed out. Install termux-api and grant sensor permissions."
    });
  }
);

export const getDeviceLocation: Tool = tool(
  {
    name: "termux_location",
    description: "Gets current device GPS coordinates (latitude, longitude).",
    parameters: {
      type: "object",
      properties: { provider: { type: "string", description: "Location provider: 'gps', 'network', 'last'" } },
      required: []
    }
  },
  async (args?: { provider?: string }) => {
    const prov = args?.provider ?? "last";
    const res = await safeExec("termux-location", ["-p", prov, "-r", "last"], 4000);
    if (res) return res;

    return JSON.stringify({
      error: "LOCATION_UNAVAILABLE",
      message: "termux-location is not available. Grant location permissions and enable GPS."
    });
  }
);

export const vibrateDevice: Tool = tool(
  {
    name: "termux_vibrate",
    description: "Vibrates the device for a specified duration in milliseconds.",
    parameters: {
      type: "object",
      properties: {
        duration_ms: { type: "integer", minimum: 50, maximum: 5000, description: "Duration in ms" },
        force: { type: "boolean", description: "Force vibration" }
      },
      required: ["duration_ms"]
    }
  },
  async (args?: { duration_ms?: number; force?: boolean }) => {
    const ms = args?.duration_ms ?? 500;
    const force = args?.force ?? false;
    const cmdArgs = ["-d", String(ms)];
    if (force) cmdArgs.push("-f");
    const res = await safeExec("termux-vibrate", cmdArgs, 2000);
    if (res !== null) return "Device vibrated successfully.";

    return JSON.stringify({
      error: "VIBRATE_UNAVAILABLE",
      message: "termux-vibrate is not available or failed. Install termux-api and the Termux:API app."
    });
  }
);

export const sendNotification: Tool = tool(
  {
    name: "termux_notification",
    description: "Displays a notification in Android status bar.",
    parameters: {
      type: "object",
      properties: {
        title: { type: "string", description: "Notification title" },
        content: { type: "string", description: "Notification message" },
        priority: { type: "string", enum: ["high", "low", "default", "max", "min"] }
      },
      required: ["content"]
    }
  },
  async (args?: { title?: string; content?: string; priority?: string }) => {
    const title = args?.title ?? "AI Agent";
    const content = args?.content ?? "";
    const priority = args?.priority ?? "default";
    const cmdArgs = ["--title", title, "--content", content, "--priority", priority];
    const res = await safeExec("termux-notification", cmdArgs, 2000);
    if (res !== null) return "Notification dispatched.";

    return JSON.stringify({
      error: "NOTIFICATION_UNAVAILABLE",
      message: "termux-notification is not available or failed. Install termux-api and the Termux:API app."
    });
  }
);

export const textToSpeech: Tool = tool(
  {
    name: "termux_tts_speak",
    description: "Speaks text aloud using Android Text-to-Speech engine.",
    parameters: {
      type: "object",
      properties: {
        text: { type: "string", description: "Text to speak" },
        pitch: { type: "number", description: "Pitch modifier" },
        rate: { type: "number", description: "Rate modifier" }
      },
      required: ["text"]
    }
  },
  async (args?: { text?: string; pitch?: number; rate?: number }) => {
    const text = args?.text ?? "";
    const cmdArgs = [];
    if (args?.pitch) cmdArgs.push("-p", String(args.pitch));
    if (args?.rate) cmdArgs.push("-r", String(args.rate));
    cmdArgs.push(text);
    const res = await safeExec("termux-tts-speak", cmdArgs, 5000);
    if (res !== null) return "Spoken successfully.";

    return JSON.stringify({
      error: "TTS_UNAVAILABLE",
      message: "termux-tts-speak is not available or failed. Install termux-api and the Termux:API app."
    });
  }
);

// The same list as in the Python package.
const SAFE_COMMANDS = new Set([
  "termux-battery-status", "termux-sensor", "termux-location", "termux-speech-to-text", "termux-vibrate",
  "termux-notification", "termux-tts-speak", "termux-torch", "termux-volume",
  "uname", "uptime", "whoami", "pwd", "date", "ps",
]);

export const executeShellCommand: Tool = tool(
  {
    name: "termux_shell_exec",
    description: "Runs one command of a fixed list (no shell). Only for agents that need it: it is not in the default tools.",
    parameters: {
      type: "object",
      properties: {
        command: { type: "string", description: "Command and arguments, for example 'uname -a' or 'termux-torch on'" },
        timeout_ms: { type: "integer", description: "Execution timeout in ms" }
      },
      required: ["command"]
    }
  },
  async (args?: { command?: string; timeout_ms?: number }) => {
    const cmd = String(args?.command ?? "").trim();
    const tokens: string[] = (cmd.match(/"[^"]*"|'[^']*'|[^\s"']+/g) ?? []).map((part) => part.replace(/^(["'])(.*)\1$/s, "$2"));
    if (/[;|&`$<>\n\r]/.test(cmd)) {
      return JSON.stringify({ error: "INJECTION_ATTEMPT_REJECTED", message: "Shell characters are not allowed." });
    }
    if (!SAFE_COMMANDS.has(tokens[0] ?? "")) {
      return JSON.stringify({ error: "COMMAND_NOT_ALLOWED", message: `Allowed: ${[...SAFE_COMMANDS].join(", ")}` });
    }
    const timeout = args?.timeout_ms ?? 5000;
    try {
      const { stdout, stderr } = await execFileAsync(tokens[0], tokens.slice(1), { timeout });
      return (stdout || stderr || "Command executed with no output.").trim();
    } catch (e: any) {
      return `Shell Execution Error: ${e.message}`;
    }
  }
);

export function getDefaultDeviceTools(): Tool[] {
  return [
    getBatteryStatus,
    getSensorData,
    getDeviceLocation,
    vibrateDevice,
    sendNotification
  ];
}
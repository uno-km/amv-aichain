/**
 * Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0 OR Commercial-License
 */
import test from "node:test";
import assert from "node:assert";
import { getDefaultDeviceTools, getBatteryStatus, getSensorData } from "../js/esm/device/tools.js";

test("Node.js: Device tools default suite", async () => {
  const tools = getDefaultDeviceTools();
  assert.strictEqual(tools.length, 5);
  assert.strictEqual(tools[0].name, "termux_battery_status");

  const batRes = await tools[0].func();
  const parsed = JSON.parse(batRes);
  assert.ok("percentage" in parsed || "error" in parsed);

  const sensorRes = await tools[1].func({ sensor: "accel" });
  const parsedSensor = JSON.parse(sensorRes);
  assert.ok("accelerometer" in parsedSensor || "error" in parsedSensor);
});

test("device tools report what did not happen", async () => {
  const { vibrateDevice, sendNotification, textToSpeech, executeShellCommand } = await import("../js/esm/device/tools.js");
  const path = process.env.PATH;
  process.env.PATH = "";
  try {
    for (const [tool, args] of [[vibrateDevice, { duration_ms: 100 }], [sendNotification, { content: "x" }], [textToSpeech, { text: "x" }]]) {
      assert.match(JSON.parse(await tool.func(args)).error, /_UNAVAILABLE$/);
    }
  } finally {
    process.env.PATH = path;
  }
  for (const command of ["rm -rf x", "uname; id", "sh -c id", "", "$(id)", "/bin/date"]) {
    assert.ok(JSON.parse(await executeShellCommand.func({ command })).error, command);
  }
});

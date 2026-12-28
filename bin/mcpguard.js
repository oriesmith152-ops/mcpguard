#!/usr/bin/env node
"use strict";

const { spawnSync } = require("child_process");
const path = require("path");

const cliPath = path.join(__dirname, "..", "cli.py");
const userArgs = process.argv.slice(2);
const args = userArgs.length > 0 ? userArgs : ["scan"];

function findPython() {
  const candidates = process.platform === "win32" ? ["python", "python3"] : ["python3", "python"];
  for (const bin of candidates) {
    const probe = spawnSync(bin, ["--version"], { stdio: "ignore" });
    if (!probe.error && probe.status === 0) {
      return bin;
    }
  }
  return null;
}

const py = findPython();
if (!py) {
  console.error("[MCPGuard] Python 3.9+ is required to run the local scanner. Please install Python 3 and retry.");
  process.exit(1);
}

const res = spawnSync(py, [cliPath, ...args], { stdio: "inherit" });
if (res.error) {
  console.error(`[MCPGuard] Failed to launch local scanner: ${res.error.message}`);
  process.exit(1);
}
process.exit(res.status === null ? 1 : res.status);

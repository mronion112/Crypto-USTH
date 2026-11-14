const path = require("path");
const { spawnSync } = require("child_process");

const script = path.join(__dirname, "build-report.py");
const result = spawnSync("python3", [script, "--html-only"], { stdio: "inherit" });

if (result.error) throw result.error;
if (result.status !== 0) process.exit(result.status ?? 1);

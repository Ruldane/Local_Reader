/** `node scripts/python.mjs reader -m pytest`: Python with the packages of one part. */
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { ROOT } from "./app.mjs";
import { pythonSettings } from "./programs.mjs";
import { prepareEnvironment, pythonOf } from "./setup.mjs";

const SOURCES = { reader: "backend", engine: "engine" };
const [name, ...words] = process.argv.slice(2);
await prepareEnvironment(name, { withTools: true });
const done = spawnSync(pythonOf(name), words, {
  cwd: join(ROOT, SOURCES[name]),
  env: pythonSettings(SOURCES[name]),
  stdio: "inherit",
});
process.exitCode = done.status ?? 1;

/** Runs in the background after `npm start`: starts the programs, and starts again what stops. */
import { randomUUID } from "node:crypto";
import { mkdirSync, openSync } from "node:fs";
import { join } from "node:path";
import { homeOf, portOf, readSettings, ROOT } from "./app.mjs";
import { freePort, startAgents, startEngine, startReader, stopAll } from "./programs.mjs";
import { pause, readRun } from "./running.mjs";
import { isReady } from "./setup.mjs";

const SHORT_LIFE = 10_000;
const MOST_TRIES = 5;

const settings = readSettings();
const home = homeOf(settings);
const run = process.argv[2];
const app = {
  home,
  settings,
  port: portOf(settings),
  site: join(ROOT, "frontend", "dist"),
  engine: isReady("engine") ? { port: await freePort(), key: randomUUID() } : null,
};

const running = new Map();
let isStopping = false;

async function keep(name, start, { mayEnd = false } = {}) {
  const output = openSync(join(home, "logs", `${name}.log`), "w");
  for (let tries = 0; tries < MOST_TRIES && !isStopping; tries += 1) {
    const began = Date.now();
    const child = start(app, output);
    running.set(name, child);
    await new Promise((resolve) => child.once("exit", resolve));
    if (mayEnd) return;
    if (Date.now() - began > SHORT_LIFE) tries = 0;
    await pause(1_000);
  }
}

mkdirSync(join(home, "logs"), { recursive: true });
keep("reader", startReader);
if (app.engine) keep("engine", startEngine);
keep("agents", startAgents, { mayEnd: true }); // ends at once when no agent is installed

for (;;) {
  await pause(500);
  const found = readRun(home);
  if (found === undefined || found?.run === run) continue;
  isStopping = true;
  await stopAll([...running.values()]);
  process.exit();
}

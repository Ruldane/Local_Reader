/** `npm run dev`: the real library, with a server and an interface that follow every change. */
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { homeOf, readSettings, ROOT } from "./app.mjs";
import { freePort, readerSettings, startEngine, stopTree } from "./programs.mjs";
import { prepareEnvironment, preparePackages, pythonOf } from "./setup.mjs";

const PORT = process.env.READER_API_PORT ?? "4401";

const withTools = { withTools: true };
await Promise.all([
  prepareEnvironment("reader", withTools),
  prepareEnvironment("engine", withTools),
  preparePackages(),
]);

const settings = readSettings();
const app = {
  home: homeOf(settings),
  settings,
  engine: { port: await freePort(), key: randomUUID() },
};
const source = join(ROOT, "backend", "src");
const words = ["-m", "uvicorn", "reader.main:create_app", "--factory", "--port", PORT];
const children = [
  startEngine(app, "inherit"),
  spawn(pythonOf("reader"), [...words, "--reload", "--reload-dir", source], {
    env: readerSettings(app),
    stdio: "inherit",
  }),
  spawn(process.execPath, ["node_modules/vite/bin/vite.js"], {
    cwd: join(ROOT, "frontend"),
    env: { ...process.env, READER_API_URL: `http://127.0.0.1:${PORT}` },
    stdio: "inherit",
  }),
];

const end = () => {
  children.forEach(stopTree);
  process.exit();
};
process.on("SIGINT", end).on("SIGTERM", end);
children.forEach((child) => child.on("exit", end));

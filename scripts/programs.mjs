/** The programs that make the app, how each one is started, and how each one is stopped. */
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { createServer, connect } from "node:net";
import { delimiter, join } from "node:path";
import { ROOT } from "./app.mjs";
import { pythonOf } from "./setup.mjs";

const SERVER = join(ROOT, "scripts", "serve.py");

/**
 * Started from inside an agent, a new one would believe it belongs to that conversation.
 * And with a key in sight it would send a bill, when the app promised the subscription.
 */
const KEPT_BACK =
  /^(CLAUDECODE$|CLAUDE_CODE_(?!OAUTH_TOKEN|GIT_BASH_PATH)|ANTHROPIC_|OPENAI_|CODEX_API_KEY$)/i;
export const cleaned = (variables) =>
  Object.fromEntries(Object.entries(variables).filter(([name]) => !KEPT_BACK.test(name)));

/** Everything a Python program of this project gets, and no key. */
export const pythonSettings = (source) => ({
  ...cleaned(process.env),
  PYTHONPATH: [join(ROOT, source, "src")].join(delimiter),
  PYTHONHOME: undefined,
  PYTHONUTF8: "1",
  PYTHONUNBUFFERED: "1",
});

/** `engine` is where voices and translation answer, and the word that opens the door. */
export const readerSettings = ({ home, settings, engine, site }) => ({
  ...pythonSettings("backend"),
  READER_LIBRARY: join(home, "library"),
  READER_SITE: site ?? "",
  READER_ENGINE_URL: engine ? `http://127.0.0.1:${engine.port}` : "",
  READER_ENGINE_KEY: engine?.key ?? "",
  READER_DRIVE: settings.READER_DRIVE ?? "",
  // The only program that sees a key. A key alone sends nothing: see Settings in the app.
  ANTHROPIC_API_KEY: settings.ANTHROPIC_API_KEY ?? "",
  OPENAI_API_KEY: settings.OPENAI_API_KEY ?? "",
});

export const engineSettings = ({ home, engine }) => ({
  ...pythonSettings("engine"),
  ENGINE_PACKS: join(home, "packs"),
  ENGINE_KEY: engine.key,
});

export const startReader = ({ port, ...app }, output) =>
  start(pythonOf("reader"), [SERVER, "reader.main:create_app", port], readerSettings(app), output);

export const startEngine = (app, output) =>
  start(
    pythonOf("engine"),
    [SERVER, "engine.app:create_app", app.engine.port],
    engineSettings(app),
    output,
  );

export const startAgents = ({ port }, output) =>
  start(
    process.execPath,
    [join(ROOT, "scripts", "agents.mjs"), "--until-closed"],
    { ...process.env, READER_PORT: String(port) },
    output,
  );

function start(program, words, env, output) {
  const child = spawn(program, words.map(String), {
    cwd: ROOT,
    env,
    stdio: ["pipe", output, output],
    windowsHide: true,
  });
  child.stdin.on("error", () => {});
  child.on("error", () => child.emit("exit", 1));
  return child;
}

/** Each program ends by itself when its line closes. The slow ones are ended. */
export async function stopAll(children, patience = 8_000) {
  const running = children.filter((child) => child.exitCode === null && child.signalCode === null);
  const ends = running.map((child) => once(child, "exit"));
  running.forEach((child) => child.stdin?.end());
  const timer = setTimeout(() => running.forEach(stopTree), patience);
  await Promise.all(ends);
  clearTimeout(timer);
}

/** A program and everything it started. */
export function stopTree(child) {
  if (child.exitCode !== null) return;
  if (process.platform === "win32")
    spawnSync("taskkill", ["/pid", String(child.pid), "/t", "/f"], { windowsHide: true });
  else child.kill();
}

export async function freePort() {
  const server = createServer().listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address();
  server.close();
  await once(server, "close");
  return port;
}

export const isTaken = (port) =>
  new Promise((resolve) => {
    const line = connect(port, "127.0.0.1");
    const answer = (found) => {
      line.destroy();
      resolve(found);
    };
    line.on("connect", () => answer(true)).on("error", () => answer(false));
  });

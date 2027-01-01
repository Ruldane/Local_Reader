/** Prepares what the app needs to run on this PC without Docker. Does nothing when it is ready. */
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join, relative } from "node:path";
import { ROOT } from "./app.mjs";

const MADE = join(ROOT, ".runtime");
const IS_WINDOWS = process.platform === "win32";

/** Two Python environments, because voices come with packages the reader never needs. */
const FOLDERS = { reader: join(ROOT, "backend"), engine: join(ROOT, "engine") };

const CHECK =
  "import sys, sqlite3, venv, ensurepip; " +
  "sys.exit(not ((3, 13) <= sys.version_info[:2] <= (3, 14) and sqlite3.sqlite_version_info >= (3, 43)))";
const PYTHONS = [
  ...(IS_WINDOWS
    ? [
        ["py", "-3.14"],
        ["py", "-3.13"],
      ]
    : []),
  ...["python", "python3", "python3.14", "python3.13"].map((name) => [name]),
];
const NO_PYTHON = `Python 3.13 or 3.14 was not found on this PC.
Install it, open a new terminal, then run npm start again:
  Windows  winget install --id Python.Python.3.14
  macOS    brew install python@3.14
Or start the app with Docker: npm run docker`;

const works = ([program, ...words]) =>
  spawnSync(program, [...words, "-I", "-c", CHECK], { stdio: "ignore", windowsHide: true })
    .status === 0;

function findPython() {
  const chosen = process.env.READER_PYTHON;
  const found = (chosen ? [[chosen]] : PYTHONS).find(works);
  if (!found) throw new Error(NO_PYTHON);
  return found;
}

export const pythonOf = (name) =>
  join(MADE, name, ...(IS_WINDOWS ? ["Scripts", "python.exe"] : ["bin", "python"]));

/** A file next to each thing made says what it was made from. */
const stampOf = (name) => join(MADE, `${name}.made-from`);
const isMadeFrom = (name, source) =>
  existsSync(stampOf(name)) && readFileSync(stampOf(name), "utf8") === source;

export const isReady = (name) => existsSync(stampOf(name));

export async function prepareEnvironment(name, { withTools = false } = {}) {
  const needed = [["requirements.txt", name]];
  if (withTools) needed.push(["requirements-dev.txt", `${name}-tools`]);
  for (const [file, stamp] of needed) {
    const list = join(FOLDERS[name], file);
    const source = fingerprint([list]);
    if (isMadeFrom(stamp, source) && works([pythonOf(name)])) continue;
    console.log(`Installing ${stamp === name ? `the ${name}` : `the tools of the ${name}`}...`);
    rmSync(stampOf(stamp), { force: true });
    if (stamp === name) {
      rmSync(stampOf(`${name}-tools`), { force: true });
      const [python, ...words] = findPython();
      await run(python, [...words, "-I", "-m", "venv", "--clear", join(MADE, name)]);
    }
    // Only the exact files named in the list, and nothing that runs code to install itself.
    await run(pythonOf(name), [
      ...["-I", "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-input"],
      ...["--require-hashes", "--only-binary", ":all:", "--no-deps", "-r", list],
    ]);
    writeFileSync(stampOf(stamp), source);
  }
}

export async function prepareInterface() {
  const folder = join(ROOT, "frontend");
  await preparePackages();
  const parts = ["src", "scripts", "index.html", "package.json", "package-lock.json"];
  const source = fingerprint(
    [...parts, "tsconfig.json", "vite.config.ts"].map((p) => join(folder, p)),
  );
  if (isMadeFrom("interface", source) && existsSync(join(folder, "dist", "index.html"))) return;
  console.log("Building the interface...");
  await npm(["--prefix", folder, "run", "build", "--silent", "--", "--logLevel", "warn"]);
  writeFileSync(stampOf("interface"), source);
}

export async function preparePackages() {
  const folder = join(ROOT, "frontend");
  const source = fingerprint([join(folder, "package-lock.json")]);
  if (isMadeFrom("packages", source) && existsSync(join(folder, "node_modules"))) return;
  console.log("Downloading what the interface is built with...");
  await npm(["--prefix", folder, "ci", "--no-audit", "--no-fund", "--silent"]);
  mkdirSync(MADE, { recursive: true });
  writeFileSync(stampOf("packages"), source);
}

/** Changes when a name or a byte changes. */
export function fingerprint(paths) {
  const digest = createHash("sha256");
  const add = (path) => {
    digest.update(relative(ROOT, path));
    if (statSync(path).isDirectory())
      for (const name of readdirSync(path).sort()) add(join(path, name));
    else digest.update(readFileSync(path));
  };
  paths.forEach(add);
  return digest.digest("hex");
}

/** Several run side by side, so what they say is kept, and shown only when one fails. */
function run(program, words, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(program, words, { windowsHide: true, ...options });
    let said = "";
    for (const stream of [child.stdout, child.stderr]) stream.on("data", (data) => (said += data));
    child.stdin.end();
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) return resolve();
      const command = [program, ...words].join(" ");
      return reject(new Error(`This did not work: ${command}\n${said.trim().slice(-3_000)}`));
    });
  });
}

/** The npm that started this script, or the one of the PC when node was started by hand. */
function npm(words) {
  const own = process.env.npm_execpath;
  if (own?.endsWith(".js")) return run(process.execPath, [own, ...words]);
  return run(
    "npm",
    words.map((word) => `"${word}"`),
    { shell: true },
  );
}

/**
 * `npm run languages`: what is installed on this PC, and what can be.
 * `npm run languages install <id> [<id>...]`, or `all`: download, and wait until it is ready.
 * The same packs as in Settings, for a person or an agent at a terminal.
 */
import { pathToFileURL } from "node:url";
import { appAddress } from "./app.mjs";

const USAGE = "Use: npm run languages, or npm run languages install <id> [<id>...], or install all";
const EVERY = 1_000;
const REPORT_EVERY = 5;

const megabytes = (bytes) => `${Math.round(bytes / 1_000_000)} MB`;

export function describe(pack) {
  const kind = pack.kind === "voice" ? "voice" : "translation";
  const state = pack.state === "ready" ? "installed" : progressOf(pack);
  return `${pack.id.padEnd(18)} ${kind.padEnd(12)} ${pack.name.padEnd(18)} ${state}`;
}

function progressOf(pack) {
  if (pack.state === "downloading")
    return `${megabytes(pack.downloaded)} of ${megabytes(pack.size)}`;
  if (pack.state === "preparing") return "downloaded, being prepared";
  if (pack.state === "failed") return `failed: ${pack.problem}`;
  return `not installed, ${megabytes(pack.size)} to download`;
}

/** The packs asked for. An unknown name stops everything before the first download. */
export function choose(packs, names) {
  if (!names.length) throw new Error(USAGE);
  if (names.includes("all")) return packs;
  const unknown = names.filter((name) => !packs.some((pack) => pack.id === name));
  if (unknown.length)
    throw new Error(
      `Unknown: ${unknown.join(", ")}. Choose from: ${packs.map((pack) => pack.id).join(", ")}`,
    );
  return packs.filter((pack) => names.includes(pack.id));
}

async function call(path, method = "GET") {
  const address = appAddress();
  let reply;
  try {
    reply = await fetch(`${address}/api/engine${path}`, { method });
  } catch {
    throw new Error(`Local Reader does not answer at ${address}. Run: npm start`);
  }
  const body = await reply.json().catch(() => null);
  if (!reply.ok) throw new Error(body?.detail ?? `Local Reader answered ${reply.status}.`);
  return body;
}

async function readPacks() {
  const { is_running: isRunning, packs } = await call("");
  if (!isRunning) throw new Error("The engine is stopped. Run: npm start");
  return packs;
}

async function install(names) {
  const wanted = choose(await readPacks(), names).filter((pack) => pack.state !== "ready");
  for (const pack of wanted) await call(`/packs/${pack.id}/install`, "POST");
  const ids = wanted.map((pack) => pack.id);
  for (let turn = 0; ; turn += 1) {
    const packs = (await readPacks()).filter((pack) => ids.includes(pack.id));
    const isOver = packs.every((pack) => ["ready", "failed"].includes(pack.state));
    if (isOver) return packs.every((pack) => pack.state === "ready");
    if (turn % REPORT_EVERY === 0) packs.forEach((pack) => console.log(describe(pack)));
    await new Promise((resolve) => setTimeout(resolve, EVERY));
  }
}

async function main([action, ...names]) {
  if (action && action !== "install") throw new Error(USAGE);
  const isComplete = action ? await install(names) : true;
  (await readPacks()).forEach((pack) => console.log(describe(pack)));
  if (!isComplete) process.exitCode = 1;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href)
  await main(process.argv.slice(2)).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });

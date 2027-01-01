/** What every program in this folder has to know: the settings, where data lives, the address. */
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseEnv } from "node:util";

export const ROOT = fileURLToPath(new URL("..", import.meta.url));

/** What the optional `.env` file says. It may hold keys: pass them to the reader, to nobody else. */
export const settingsIn = (text) => parseEnv(text.replace(/^\uFEFF/, ""));

export function readSettings() {
  const file = join(ROOT, ".env");
  return existsSync(file) ? settingsIn(readFileSync(file, "utf8")) : {};
}

export function portOf(settings) {
  const port = process.env.READER_PORT || settings.READER_PORT || "4400";
  if (!/^\d{1,5}$/.test(port)) throw new Error(`READER_PORT must be a number, not "${port}".`);
  return Number(port);
}

/** The library, outside this folder: deleting or updating the code never touches a book. */
export function homeOf(settings) {
  const chosen = process.env.READER_HOME || settings.READER_HOME;
  return chosen ? resolve(ROOT, chosen) : join(homedir(), "LocalReader");
}

export const appAddress = () => `http://127.0.0.1:${portOf(readSettings())}`;

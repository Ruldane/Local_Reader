/**
 * The file that says the app is running. Its keeper stops everything when the file goes away or
 * names another run, so nobody ever has to end a program by its number.
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { isTaken } from "./programs.mjs";

const fileIn = (home) => join(home, "running.json");

export function readRun(home) {
  if (!existsSync(fileIn(home))) return null;
  try {
    return JSON.parse(readFileSync(fileIn(home), "utf8"));
  } catch {
    return undefined; // being written at this very moment
  }
}

export function writeRun(home, run) {
  mkdirSync(home, { recursive: true });
  writeFileSync(fileIn(home), JSON.stringify(run));
}

export const forgetRun = (home) => rmSync(fileIn(home), { force: true });

/** True when an app was running. Returns once its address is free again. */
export async function stopRun(home) {
  const run = readRun(home);
  forgetRun(home);
  if (!run || !(await isTaken(run.port))) return false;
  for (let turn = 0; turn < 60; turn += 1) {
    if (!(await isTaken(run.port))) return true;
    await pause(250);
  }
  throw new Error(`The app at port ${run.port} does not stop.`);
}

export const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));

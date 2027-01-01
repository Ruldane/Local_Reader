/** Where the app answers, for the small programs in this folder. */
import { existsSync, readFileSync } from "node:fs";

/** Only the port is read from `.env`. The keys next to it are none of these programs' business. */
export const portIn = (text) => text.match(/^\s*READER_PORT\s*=\s*["']?(\d+)/m)?.[1] ?? "4400";

const settingsFile = () => {
  const file = new URL("../.env", import.meta.url);
  return existsSync(file) ? readFileSync(file, "utf8") : "";
};

export const appAddress = () =>
  `http://127.0.0.1:${process.env.READER_PORT ?? portIn(settingsFile())}`;

/** `npm run packages`: after a change of Python packages. Needs uv, which nobody else needs. */
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { ROOT } from "./app.mjs";

const EXPORT = ["export", "--quiet", "--frozen", "--no-emit-project", "--no-header"];
const LISTS = [
  ["lock"],
  [...EXPORT, "--no-dev", "--output-file", "requirements.txt"],
  [...EXPORT, "--only-group", "dev", "--output-file", "requirements-dev.txt"],
];

for (const folder of ["backend", "engine"])
  for (const words of LISTS) {
    const done = spawnSync("uv", words, {
      cwd: join(ROOT, folder),
      stdio: ["ignore", "ignore", "inherit"],
    });
    if (done.status !== 0) throw new Error(`uv ${words.join(" ")} did not work in ${folder}.`);
  }
console.log("The lists of packages are up to date.");

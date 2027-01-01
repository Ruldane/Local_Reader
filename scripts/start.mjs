/** `npm start`: the app on this PC, without Docker. Run it again after an update. */
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { homeOf, portOf, readSettings, ROOT } from "./app.mjs";
import { cleaned, isTaken } from "./programs.mjs";
import { forgetRun, pause, stopRun, writeRun } from "./running.mjs";
import { prepareEnvironment, prepareInterface } from "./setup.mjs";

const LONGEST = 90;

async function main() {
  const settings = readSettings();
  const home = homeOf(settings);
  const port = portOf(settings);
  const address = `http://127.0.0.1:${port}`;

  await stopRun(home);
  if (await isTaken(port))
    throw new Error(`Port ${port} is already used on this PC.
If it is Local Reader in Docker, stop it first: npm run docker:stop
If it is another program, write READER_PORT=4500 in the .env file.`);

  const voices = prepareEnvironment("engine").catch((error) =>
    console.error(`${error.message}\nThe app starts without natural voices and translation.`),
  );
  await Promise.all([prepareEnvironment("reader"), prepareInterface(), voices]);

  const run = randomUUID();
  writeRun(home, { run, port });
  const keeper = spawn(process.execPath, [join(ROOT, "scripts", "keep-running.mjs"), run], {
    cwd: ROOT,
    env: cleaned(process.env),
    detached: true,
    stdio: "ignore",
    windowsHide: true,
  });
  keeper.unref();

  for (let second = 0; second < LONGEST; second += 0.5) {
    if (await answers(address)) {
      console.log(`Local Reader is ready: ${address}`);
      console.log(`Books and notes are in ${home}. To stop it: npm stop`);
      return;
    }
    await pause(500);
  }
  forgetRun(home);
  const log = join(home, "logs", "reader.log");
  const said = existsSync(log) ? readFileSync(log, "utf8").slice(-2_000) : "";
  throw new Error(`Local Reader did not start. ${log} says:\n${said}`);
}

const answers = (address) =>
  fetch(`${address}/api/health`).then(
    (reply) => reply.ok,
    () => false,
  );

await main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});

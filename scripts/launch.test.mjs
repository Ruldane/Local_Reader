import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { test } from "node:test";
import { homeOf, portOf, ROOT, settingsIn } from "./app.mjs";
import { engineSettings, pythonSettings, readerSettings } from "./programs.mjs";
import { forgetRun, readRun, stopRun, writeRun } from "./running.mjs";

const read = (name) => readFileSync(join(ROOT, name), "utf8").replaceAll("\r\n", "\n");

test("the settings file gives the port and the folder", () => {
  delete process.env.READER_PORT;
  delete process.env.READER_HOME;
  assert.equal(portOf({}), 4400);
  assert.equal(portOf(settingsIn("\uFEFFREADER_PORT=4500\n")), 4500);
  assert.equal(portOf(settingsIn("# READER_PORT=4500")), 4400);
  assert.throws(() => portOf({ READER_PORT: "here" }), /must be a number/);
  assert.equal(homeOf({}), join(homedir(), "LocalReader"));
  assert.equal(homeOf({ READER_HOME: "../books" }), resolve(ROOT, "../books"));
});

test("only the reader sees a key, and only the one of the settings file", () => {
  process.env.ANTHROPIC_API_KEY = "of the PC";
  const app = {
    home: "home",
    settings: { OPENAI_API_KEY: "of the file" },
    engine: { port: 1, key: "word" },
  };
  const reader = readerSettings(app);
  assert.equal(reader.ANTHROPIC_API_KEY, "");
  assert.equal(reader.OPENAI_API_KEY, "of the file");
  for (const others of [engineSettings(app), pythonSettings("backend")])
    assert.ok(!Object.keys(others).some((name) => name.endsWith("API_KEY")));
  assert.equal(reader.READER_ENGINE_KEY, engineSettings(app).ENGINE_KEY);
});

test("stopping an app that is gone forgets it", async () => {
  const home = mkdtempSync(join(tmpdir(), "local-reader-test-"));
  try {
    assert.equal(readRun(home), null);
    writeRun(home, { run: "a", port: 1 });
    assert.equal(readRun(home).run, "a");
    assert.equal(await stopRun(home), false);
    assert.equal(readRun(home), null);
    forgetRun(home);
  } finally {
    rmSync(home, { recursive: true });
  }
});

/** `npm start` installs the lists, Docker installs the lock. Both must be the same versions. */
for (const folder of ["backend", "engine"])
  test(`the package lists of ${folder} match its lock`, () => {
    const lock = [
      ...read(`${folder}/uv.lock`).matchAll(
        /^name = "(.+)"\nversion = "(.+)"\nsource = \{ registry/gm,
      ),
    ];
    const lists = ["requirements.txt", "requirements-dev.txt"].map((name) =>
      read(`${folder}/${name}`),
    );
    const listed = [...lists.join("\n").matchAll(/^([\w.-]+)==([^\s;]+)/gm)];
    const names = (found) =>
      [...new Set(found.map(([, name, version]) => `${name} ${version}`))].sort();
    assert.deepEqual(names(listed), names(lock), "Run: npm run packages");
  });

test("in Docker, only this PC can reach the app, and nothing reaches the engine", () => {
  const ports = [...read("compose.yaml").matchAll(/^ +ports: \["(.+?)"\]/gm)];
  assert.deepEqual(
    ports.map(([, port]) => port),
    ["127.0.0.1:${READER_PORT:-4400}:8000"],
  );
});

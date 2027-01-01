import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const read = (name) =>
  readFileSync(new URL(`../${name}`, import.meta.url), "utf8").replaceAll("\r\n", "\n");

/** They share one library. A folder made by one must be writable by the other. */
test("the app and the development API write as the same user", () => {
  const app = read("Dockerfile").match(/useradd .*--uid (\d+) reader/)?.[1];
  const api = read("compose.dev.yaml").match(/\n  api:\n[\s\S]*?\n    user: "(\d+)"/)?.[1];
  assert.ok(app);
  assert.equal(api, app);
});

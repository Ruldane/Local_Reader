import assert from "node:assert/strict";
import { test } from "node:test";
import { portIn } from "./app.mjs";
import { choose, describe } from "./languages.mjs";

const PACKS = [
  { id: "voice-fr-siwis", kind: "voice", name: "Siwis", size: 63_228_353, state: "ready" },
  {
    id: "translate-en-fr",
    kind: "translation",
    name: "English to French",
    size: 278_401_790,
    state: "absent",
  },
];

test("the port comes from the settings file", () => {
  assert.equal(portIn(""), "4400");
  assert.equal(portIn("ANTHROPIC_API_KEY=x\nREADER_PORT=4500\n"), "4500");
  assert.equal(portIn("# READER_PORT=4500"), "4400");
});

test("the size is shown before anything is downloaded", () => {
  assert.match(describe(PACKS[0]), /installed$/);
  assert.match(describe(PACKS[1]), /not installed, 278 MB to download$/);
});

test("one unknown name stops the whole request", () => {
  assert.deepEqual(choose(PACKS, ["all"]), PACKS);
  assert.deepEqual(choose(PACKS, ["translate-en-fr"]), [PACKS[1]]);
  assert.throws(() => choose(PACKS, ["translate-en-fr", "french"]), /Unknown: french/);
  assert.throws(() => choose(PACKS, []), /npm run languages/);
});

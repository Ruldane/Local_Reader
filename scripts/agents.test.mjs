import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { AGENTS, cleaned, lastLine, portIn, taskFor } from "./agents.mjs";

test("Claude Code gets the tools of Local Reader and no other", () => {
  const folder = mkdtempSync(join(tmpdir(), "agents-test-"));
  try {
    const words = AGENTS["claude-code"].arguments("http://127.0.0.1:4400", folder);
    assert.equal(words[words.indexOf("--tools") + 1], "");
    assert.equal(words[words.indexOf("--allowedTools") + 1], "mcp__local_reader");
    assert.ok(words.includes("--strict-mcp-config"));
    const settings = JSON.parse(readFileSync(join(folder, "mcp.json"), "utf8"));
    assert.equal(settings.mcpServers.local_reader.url, "http://127.0.0.1:4400/mcp");
  } finally {
    rmSync(folder, { recursive: true });
  }
});

test("Codex cannot write on this PC or look on the web", () => {
  const words = AGENTS.codex.arguments("http://127.0.0.1:4400");
  assert.equal(words[words.indexOf("--sandbox") + 1], "read-only");
  assert.equal(words[words.indexOf("--web-search") + 1], "disabled");
  assert.ok(words.includes("--ignore-user-config"));
});

test("the task names the request", () => assert.match(taskFor("abc"), /request_id abc/));

test("an agent never inherits a conversation, or a key that would send a bill", () => {
  const kept = cleaned({
    PATH: "p",
    CLAUDECODE: "1",
    CLAUDE_CODE_ENTRYPOINT: "cli",
    ANTHROPIC_API_KEY: "a",
    OPENAI_API_KEY: "b",
  });
  assert.deepEqual(kept, { PATH: "p" });
});

test("the helper finds the port the app was given", () => {
  assert.equal(portIn(""), "4400");
  assert.equal(portIn("ANTHROPIC_API_KEY=x\nREADER_PORT=4500\n"), "4500");
  assert.equal(portIn("# READER_PORT=4500"), "4400");
});

test("the last thing said is the useful one", () => {
  assert.equal(lastLine("one\ntwo\n\n"), "two");
  assert.equal(lastLine(""), "");
});

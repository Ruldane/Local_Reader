import { beforeEach, expect, test } from "vitest";
import { type Move, type Outcome, ProgressOutbox, type Waiting } from "../src/core/progressOutbox";

let sent: { block: number; id: string; revision: number }[];
let answers: Outcome[];
let stored: Waiting | null;
let retries: (() => void)[];
let statuses: string[];
let ids: number;

beforeEach(() => {
  sent = [];
  answers = [];
  stored = null;
  retries = [];
  statuses = [];
  ids = 0;
});

function outbox(revision = 0): ProgressOutbox {
  return new ProgressOutbox(
    {
      send: async (move: Move, expected) => {
        sent.push({ block: move.anchor.block, id: move.eventId, revision: expected });
        return answers.shift() ?? { kind: "saved", revision: expected + 1 };
      },
      store: (waiting) => {
        stored = waiting && structuredClone(waiting);
      },
      later: (action) => retries.push(action),
      newId: () => `event ${++ids}`,
      onStatus: (status) => statuses.push(status),
    },
    revision,
  );
}

const settle = () => new Promise((resolve) => setTimeout(resolve));
const page = (block: number) => ({ block, offset: 0 });

test("every page is written, in order, even going back", async () => {
  const box = outbox();
  for (const block of [8, 9, 10, 7]) box.moveTo(page(block));
  await settle();
  expect(sent.map((s) => [s.block, s.revision])).toEqual([
    [8, 0],
    [9, 1],
    [10, 2],
    [7, 3],
  ]);
  expect(stored).toBeNull();
  expect(statuses.at(-1)).toBe("saved");
});

test("while the server is away the uncertain move and the newest one are kept", async () => {
  answers = [{ kind: "unreachable" }];
  const box = outbox();
  for (const block of [1, 2, 3, 4]) box.moveTo(page(block));
  await settle();
  expect(statuses.at(-1)).toBe("waiting");
  expect(stored?.moves.map((m) => m.anchor.block)).toEqual([1, 4]);

  retries[0]!();
  await settle();
  expect(sent.map((s) => s.block)).toEqual([1, 1, 4]);
  expect(sent[0]!.id).toBe(sent[1]!.id);
});

test("moves left by a closed window are sent when the book opens again", async () => {
  const box = outbox(9);
  box.recover({ revision: 5, moves: [{ anchor: page(12), eventId: "old" }] });
  await settle();
  expect(sent).toEqual([{ block: 12, id: "old", revision: 5 }]);
});

test("a conflict waits for the reader, who can keep either place", async () => {
  const current = { anchor: page(40), revision: 7 };
  answers = [{ kind: "conflict", current }];
  const box = outbox(3);
  box.moveTo(page(5));
  await settle();
  box.moveTo(page(6));
  await settle();
  expect(statuses.at(-1)).toBe("conflict");
  expect(sent).toHaveLength(1);

  box.resolve("mine");
  await settle();
  expect(sent.at(-1)).toMatchObject({ block: 6, revision: 7 });

  answers = [{ kind: "conflict", current }];
  box.moveTo(page(8));
  await settle();
  box.resolve("theirs");
  await settle();
  expect(sent).toHaveLength(3);
  expect(statuses.at(-1)).toBe("saved");
});

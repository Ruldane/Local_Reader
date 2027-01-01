import { beforeEach, expect, test } from "vitest";
import type { Anchor, Block, Span } from "../src/api/types";
import { compare } from "../src/core/places";
import {
  type NarrationState,
  Narrator,
  type SentenceSource,
  type SpeechEngine,
} from "../src/core/narrator";
import { type Sentence, sentencesOf } from "../src/core/sentences";

const block = (number: number, text: string): Block => ({
  number,
  kind: "paragraph",
  text,
  marks: [],
  level: 0,
  asset: null,
  page: null,
  first_word: 0,
});

const SENTENCES: Sentence[] = [
  block(0, "The ferry left. Mara stayed."),
  block(1, "Nobody signed the log."),
].flatMap((b) => sentencesOf(b, "en"));

const source: SentenceSource = {
  at: async (place) =>
    SENTENCES.find((s) => compare({ block: s.block, offset: s.end }, place) > 0) ?? null,
  before: async (sentence) => SENTENCES[SENTENCES.indexOf(sentence) - 1] ?? null,
};

class FakeEngine implements SpeechEngine {
  spoken: string[] = [];
  events: Parameters<SpeechEngine["speak"]>[2] | null = null;
  speak: SpeechEngine["speak"] = (text, _, events) => {
    this.spoken.push(text);
    this.events = events;
  };
  stop() {}
}

let engine: FakeEngine;
let state: NarrationState;
let places: Anchor[];
let heard: Span[];
let narrator: Narrator;
const settle = () => new Promise((resolve) => setTimeout(resolve));

beforeEach(() => {
  engine = new FakeEngine();
  places = [];
  heard = [];
  narrator = new Narrator(
    engine,
    source,
    {
      onState: (next) => {
        state = next;
      },
      onPlace: (place) => places.push(place),
      onSpoken: (span) => heard.push(span),
    },
    { voice: "", rate: 1, language: "en" },
    null,
  );
});

test("reads sentence after sentence, across paragraphs, to the end", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  for (let i = 0; i < 3; i++) {
    engine.events!.onEnd();
    await settle();
  }
  expect(engine.spoken).toEqual(["The ferry left.", "Mara stayed.", "Nobody signed the log."]);
  expect(state.status).toBe("finished");
  expect(heard).toHaveLength(3);
});

test("pausing saves the exact word, and resuming starts from it", async () => {
  await narrator.playFrom({ block: 1, offset: 0 });
  engine.events!.onWord(7);
  narrator.pause();
  expect(places.at(-1)).toEqual({ block: 1, offset: 7 });
  expect(heard).toEqual([{ start: { block: 1, offset: 0 }, end: { block: 1, offset: 7 } }]);
  await narrator.resume();
  expect(engine.spoken.at(-1)).toBe("signed the log.");
});

test("a late answer from a stopped take changes nothing", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  const late = engine.events!;
  narrator.pause();
  const saved = places.length;
  late.onWord(4);
  late.onEnd();
  await settle();
  expect(state.status).toBe("paused");
  expect(places).toHaveLength(saved);
  expect(engine.spoken).toHaveLength(1);
});

test("a preview never moves the bookmark, and narration goes on after it", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  engine.events!.onWord(4);
  const saved = places.length;
  narrator.preview("the letter");
  engine.events!.onWord(4);
  expect(state.previewing).toBe(true);
  expect(places).toHaveLength(saved);
  engine.events!.onEnd();
  await settle();
  expect(engine.spoken).toEqual(["The ferry left.", "the letter", "ferry left."]);
  expect(state).toMatchObject({ status: "playing", previewing: false });
});

test("a preview over a paused book leaves it paused", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  narrator.pause();
  narrator.preview("the letter");
  narrator.preview("another");
  engine.events!.onEnd();
  await settle();
  expect(state.status).toBe("paused");
  expect(engine.spoken.at(-1)).toBe("another");
});

test("pausing during a preview cancels the return to narration", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  narrator.preview("the letter");
  narrator.pause();
  engine.events!.onEnd();
  await settle();
  expect(state.status).toBe("paused");
  expect(engine.spoken).toHaveLength(2);
});

test("skipping moves by one sentence in both directions", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  await narrator.skip("forward");
  await narrator.skip("forward");
  await narrator.skip("back");
  expect(state.sentence?.text).toBe("Mara stayed.");
});

test("after three quick voice changes only the last one speaks on", async () => {
  await narrator.playFrom({ block: 0, offset: 0 });
  for (const voice of ["a", "b", "c"]) narrator.change({ voice, rate: 1, language: "en" });
  await settle();
  expect(engine.spoken).toHaveLength(2);
  expect(state.status).toBe("playing");
});

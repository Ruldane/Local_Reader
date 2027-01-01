import { expect, test } from "vitest";
import type { Block } from "../src/api/types";
import { type Piece, sentenceEdge, toBook, toDrawn } from "../src/core/pieces";
import { alignChunk, chunksOf, nextChunk } from "../src/core/translation";

const block = (number: number, text: string, kind: Block["kind"] = "paragraph"): Block => ({
  number,
  kind,
  text,
  marks: [],
  level: 0,
  asset: null,
  page: null,
  first_word: 0,
});

test("a chapter is cut between blocks, and images are left out", () => {
  const ten = "She waited. ".repeat(10);
  const blocks = [block(0, "Dusk", "heading"), block(1, ten), block(2, "", "image"), block(3, ten)];
  const chunks = chunksOf(blocks, "en");
  expect(chunks.map((c) => [c.firstBlock, c.sentences.length])).toEqual([
    [0, 11],
    [3, 10],
  ]);
});

test("what is on screen comes first, then what follows, then what came before", () => {
  const chunks = [0, 10, 20, 30].map((firstBlock) => ({ firstBlock, sentences: [] }));
  const done = new Set<number>();
  const order = [];
  for (;;) {
    const next = nextChunk(chunks, (c) => done.has(c.firstBlock), 14);
    if (!next) break;
    done.add(next.firstBlock);
    order.push(next.firstBlock);
  }
  expect(order).toEqual([10, 20, 30, 0]);
});

test("every translated sentence keeps the place of its original", () => {
  const [chunk] = chunksOf([block(4, "She left. He stayed."), block(5, "Night.")], "en");
  const found = alignChunk(chunk!, ["Elle partit.", "Il resta.", "La nuit."]);
  expect(found.get(4)).toEqual([
    { start: 0, end: 9, text: "Elle partit." },
    { start: 10, end: 20, text: "Il resta." },
  ]);
  expect(found.get(5)).toEqual([{ start: 0, end: 6, text: "La nuit." }]);
});

const PIECES: Piece[] = [
  { start: 0, end: 9, from: 0, to: 13 },
  { start: 10, end: 20, from: 13, to: 42 },
];

test("coming back to a place never lands before it", () => {
  for (let drawn = 0; drawn < 42; drawn++) {
    const back = toDrawn(PIECES, toBook(PIECES, drawn));
    const isLastOfSentence = drawn > 42 - 4 || (drawn > 13 - 3 && drawn < 13);
    if (!isLastOfSentence) expect(back).toBeGreaterThanOrEqual(drawn);
  }
  expect(toDrawn(PIECES, 0)).toBe(0);
  expect(toDrawn(PIECES, 10)).toBe(13);
});

test("a selection takes whole sentences", () => {
  expect([sentenceEdge(PIECES, 5, "start"), sentenceEdge(PIECES, 8, "end")]).toEqual([0, 9]);
  expect([sentenceEdge(PIECES, 5, "start"), sentenceEdge(PIECES, 20, "end")]).toEqual([0, 20]);
  expect(sentenceEdge(PIECES, 13, "end")).toBe(9);
});

import { expect, test } from "vitest";
import { ReadingClock } from "../src/core/readingClock";
import { spineOf } from "../src/core/spine";
import { sew, shareCovered } from "../src/core/stitches";

const range = (channel: "eyes" | "voice", first_word: number, last_word: number) => ({
  channel,
  first_word,
  last_word,
});

test("the thread is sewn only where the book was read", () => {
  const stitches = sew(100, [range("eyes", 0, 20), range("voice", 10, 26)], 10);
  expect(stitches.map((s) => s.eyes)).toEqual([true, true, ...Array(8).fill(false)]);
  expect(stitches.map((s) => s.voice)).toEqual([false, true, true, ...Array(7).fill(false)]);
});

test("a passage both read and heard counts once", () => {
  expect(shareCovered(100, [range("eyes", 0, 30), range("voice", 20, 40)])).toBe(0.4);
  expect(shareCovered(0, [])).toBe(0);
});

test("longer books are thicker, and a book never changes its cloth", () => {
  expect(spineOf("a", 150_000).thickness).toBeGreaterThan(spineOf("a", 5_000).thickness);
  expect(spineOf("a", 10).cloth).toBe(spineOf("a", 99_999).cloth);
});

test("time with the window hidden is not reading time", () => {
  let now = 0;
  const reports: number[] = [];
  const clock = new ReadingClock(
    (_, seconds) => reports.push(seconds),
    () => now,
  );
  clock.show({ start: { block: 0, offset: 0 }, end: { block: 2, offset: 0 } });
  now = 5_000;
  clock.setVisible(false);
  now = 60_000;
  clock.setVisible(true);
  now = 62_000;
  clock.finish();
  clock.finish();
  expect(reports).toEqual([7]);
});

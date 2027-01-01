import { expect, test } from "vitest";
import { coveredPart, orderedSpan, toCodePoints, toUtf16 } from "../src/core/places";
import { cutIntoSegments } from "../src/core/segments";

test("offsets survive emoji, which take two units in JavaScript", () => {
  const text = "a📚b";
  expect(toCodePoints(text, 3)).toBe(2);
  expect(toUtf16(text, 2)).toBe(3);
});

test("a selection made backwards is put in order, and an empty one is refused", () => {
  const a = { block: 2, offset: 4 };
  const b = { block: 1, offset: 9 };
  expect(orderedSpan(a, b)).toEqual({ start: b, end: a });
  expect(orderedSpan(a, a)).toBeNull();
});

test("a span over three blocks covers the middle one whole", () => {
  const span = { start: { block: 1, offset: 3 }, end: { block: 3, offset: 2 } };
  expect(coveredPart(span, 1, 10)).toEqual({ start: 3, end: 10 });
  expect(coveredPart(span, 2, 10)).toEqual({ start: 0, end: 10 });
  expect(coveredPart(span, 3, 10)).toEqual({ start: 0, end: 2 });
  expect(coveredPart(span, 4, 10)).toBeNull();
});

test("overlapping decorations never lose or repeat a letter", () => {
  const text = "She left 📚 the letter";
  const segments = cutIntoSegments(text, [
    { start: 4, end: 12, kind: "highlight", id: "a" },
    { start: 9, end: 16, kind: "highlight", id: "b" },
    { start: 5, end: 5, kind: "em" },
  ]);
  expect(segments.map((segment) => segment.text).join("")).toBe(text);
  expect(segments.find((segment) => segment.start === 9)?.layers.map((l) => l.id)).toEqual([
    "a",
    "b",
  ]);
});

/**
 * Places in a book. See `backend/src/reader/domain/anchors.py`: both sides count Unicode
 * code points, while JavaScript strings count UTF-16 units, so offsets are converted here.
 */
import type { Anchor, Chapter, Span } from "../api/types";

export const START: Anchor = { block: 0, offset: 0 };

export function compare(a: Anchor, b: Anchor): number {
  return a.block - b.block || a.offset - b.offset;
}

export function isInside(place: Anchor, span: Span): boolean {
  return compare(place, span.start) >= 0 && compare(place, span.end) < 0;
}

export function orderedSpan(a: Anchor, b: Anchor): Span | null {
  const order = compare(a, b);
  if (order === 0) return null;
  return order < 0 ? { start: a, end: b } : { start: b, end: a };
}

/** The part of a block that a span covers, in code points, or null. */
export function coveredPart(
  span: Span,
  block: number,
  length: number,
): { start: number; end: number } | null {
  if (block < span.start.block || block > span.end.block) return null;
  const start = block === span.start.block ? span.start.offset : 0;
  const end = block === span.end.block ? Math.min(span.end.offset, length) : length;
  return start < end ? { start, end } : null;
}

export function chapterAt(chapters: Chapter[], block: number): Chapter {
  return chapters.findLast((chapter) => chapter.first_block <= block) ?? chapters[0]!;
}

export function toCodePoints(text: string, utf16Offset: number): number {
  let count = 0;
  for (let i = 0; i < utf16Offset && i < text.length; count++) {
    i += (text.codePointAt(i) ?? 0) > 0xffff ? 2 : 1;
  }
  return count;
}

export function toUtf16(text: string, codePoints: number): number {
  let index = 0;
  for (let count = 0; count < codePoints && index < text.length; count++) {
    index += (text.codePointAt(index) ?? 0) > 0xffff ? 2 : 1;
  }
  return index;
}

export const lengthOf = (text: string) => toCodePoints(text, text.length);

export function countWords(text: string): number {
  return text.split(/\s+/).filter(Boolean).length;
}

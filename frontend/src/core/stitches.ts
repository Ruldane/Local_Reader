/**
 * The binding thread. The book is divided into equal stitches, and a stitch is sewn
 * when at least half of its words were read, heard, or both.
 */
import type { Channel, WordRange } from "../api/types";

export interface Stitch {
  eyes: boolean;
  voice: boolean;
}

const ENOUGH = 0.5;

export function sew(wordCount: number, coverage: WordRange[], count: number): Stitch[] {
  const size = wordCount / count;
  const sewn = (index: number, channel: Channel) =>
    size > 0 && coveredWords(coverage, channel, index * size, (index + 1) * size) >= size * ENOUGH;
  return Array.from({ length: count }, (_, index) => ({
    eyes: sewn(index, "eyes"),
    voice: sewn(index, "voice"),
  }));
}

function coveredWords(coverage: WordRange[], channel: Channel, from: number, to: number): number {
  return coverage
    .filter((range) => range.channel === channel)
    .reduce(
      (sum, r) => sum + Math.max(0, Math.min(to, r.last_word) - Math.max(from, r.first_word)),
      0,
    );
}

/** The share of the book that was read or heard, from 0 to 1, counting overlaps once. */
export function shareCovered(wordCount: number, coverage: WordRange[]): number {
  if (wordCount === 0) return 0;
  let covered = 0;
  let reached = 0;
  for (const range of [...coverage].sort((a, b) => a.first_word - b.first_word)) {
    covered += Math.max(0, range.last_word - Math.max(range.first_word, reached));
    reached = Math.max(reached, range.last_word);
  }
  return Math.min(1, covered / wordCount);
}

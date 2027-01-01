/** How a book looks lying on the pile. The same book always gets the same cloth. */

export const CLOTHS = ["bottle", "oxblood", "mustard", "slate", "plum", "rust", "teal"] as const;
export type Cloth = (typeof CLOTHS)[number];

export interface Spine {
  cloth: Cloth;
  /** Pixels. Longer books are thicker, with limits so every title stays readable. */
  thickness: number;
  /** Percent of the pile width, and how far the book sticks out, for a hand made pile. */
  width: number;
  shift: number;
}

const THINNEST = 58;
const THICKEST = 104;
const LONG_BOOK = 200_000;

export function spineOf(id: string, wordCount: number): Spine {
  const seed = hash(id);
  const width = 90 + (seed % 9);
  return {
    cloth: CLOTHS[seed % CLOTHS.length]!,
    thickness: Math.round(
      THINNEST + (THICKEST - THINNEST) * Math.sqrt(Math.min(1, wordCount / LONG_BOOK)),
    ),
    width,
    shift: ((seed >>> 8) % 100) * 0.01 * (100 - width),
  };
}

function hash(text: string): number {
  let value = 2166136261;
  for (const character of text) value = Math.imul(value ^ character.charCodeAt(0), 16777619);
  return value >>> 0;
}

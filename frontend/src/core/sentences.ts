/** Sentences of a block, as the voice speaks them. */
import type { Anchor, Block } from "../api/types";
import { toCodePoints, toUtf16 } from "./places";

export interface Sentence {
  block: number;
  /** Code points inside the block, end excluded. */
  start: number;
  end: number;
  text: string;
  /** What the voice says instead, when the reader listens to the translation. */
  spoken?: string;
}

const SPOKEN = new Set(["heading", "paragraph", "quote", "item"]);

export function sentencesOf(block: Block, language: string): Sentence[] {
  if (!SPOKEN.has(block.kind)) return [];
  const segmenter = new Intl.Segmenter(safeLocale(language), { granularity: "sentence" });
  return [...segmenter.segment(block.text)]
    .filter((part) => /[\p{L}\p{N}]/u.test(part.segment))
    .map((part) => {
      const text = part.segment.trimEnd();
      const start = toCodePoints(block.text, part.index);
      return { block: block.number, start, end: start + toCodePoints(text, text.length), text };
    });
}

/** Sentences of any text, such as a selection that covers several blocks. */
export function splitSentences(text: string, language: string): string[] {
  return text.split("\n").flatMap((line) => {
    const segmenter = new Intl.Segmenter(safeLocale(language), { granularity: "sentence" });
    return [...segmenter.segment(line)].map((part) => part.segment.trim()).filter(Boolean);
  });
}

/** What remains to say when speech starts in the middle of a sentence. */
export function remainder(sentence: Sentence, from: Anchor): string {
  const isInside = from.block === sentence.block && from.offset > sentence.start;
  if (!isInside) return sentence.text;
  return sentence.text.slice(toUtf16(sentence.text, from.offset - sentence.start));
}

function safeLocale(language: string): string {
  try {
    return Intl.getCanonicalLocales(language)[0] ?? "en";
  } catch {
    return "en";
  }
}

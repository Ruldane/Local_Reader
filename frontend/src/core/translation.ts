/** Translating a chapter piece by piece, always starting with what is on screen. */
import type { Block } from "../api/types";
import { type Sentence, sentencesOf } from "./sentences";

/** A translated sentence, and the place of the original it stands for, in code points. */
export interface TranslatedSentence {
  start: number;
  end: number;
  text: string;
}

/** By block number. A block is there once all its sentences are translated. */
export type Translations = ReadonlyMap<number, TranslatedSentence[]>;

/** Whole blocks that are translated together. */
export interface Chunk {
  firstBlock: number;
  sentences: Sentence[];
}

const SENTENCES_PER_CHUNK = 16;

/** The same chapter always gives the same chunks, so the page and the voice share them. */
export function chunksOf(blocks: Block[], language: string): Chunk[] {
  const chunks: Chunk[] = [];
  let open: Chunk | null = null;
  for (const block of blocks) {
    const sentences = sentencesOf(block, language);
    if (!sentences.length) continue;
    if (!open || open.sentences.length + sentences.length > SENTENCES_PER_CHUNK) {
      open = { firstBlock: block.number, sentences: [] };
      chunks.push(open);
    }
    open.sentences.push(...sentences);
  }
  return chunks;
}

/** The chunk the reader needs first: the one at this block, those after it, then those before. */
export function nextChunk(chunks: Chunk[], isDone: (c: Chunk) => boolean, block: number) {
  const here = Math.max(
    0,
    chunks.findLastIndex((chunk) => chunk.firstBlock <= block),
  );
  return [...chunks.slice(here), ...chunks.slice(0, here).reverse()].find((c) => !isDone(c));
}

export function alignChunk(chunk: Chunk, texts: string[]): Map<number, TranslatedSentence[]> {
  const found = new Map<number, TranslatedSentence[]>();
  chunk.sentences.forEach(({ block, start, end }, index) => {
    const sentences = found.get(block) ?? [];
    sentences.push({ start, end, text: texts[index]! });
    found.set(block, sentences);
  });
  return found;
}

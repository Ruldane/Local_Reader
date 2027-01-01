/** Translated pieces of a chapter, kept in memory and by the server, so each is made once. */
import type { QueryClient } from "@tanstack/react-query";
import { type Language, translate } from "../../api/engine";
import type { BookDetails } from "../../api/types";
import { chapterAt } from "../../core/places";
import type { Sentence } from "../../core/sentences";
import { alignChunk, type Chunk, chunksOf } from "../../core/translation";
import { loadChapter } from "../reader/useChapter";

export const chapterChunks = async (queries: QueryClient, details: BookDetails, chapter: number) =>
  chunksOf(await loadChapter(queries, details.book.id, chapter), details.book.language);

export function translateChunk(queries: QueryClient, book: string, target: Language, chunk: Chunk) {
  return queries.ensureQueryData({
    queryKey: ["translation", book, target, chunk.firstBlock],
    queryFn: async () => {
      const texts = chunk.sentences.map((sentence) => sentence.text);
      return alignChunk(chunk, (await translate(book, target, texts)).sentences);
    },
    staleTime: Number.POSITIVE_INFINITY,
  });
}

/** What the voice says for one sentence of the book. */
export async function translatedText(
  queries: QueryClient,
  details: BookDetails,
  target: Language,
  sentence: Sentence,
): Promise<string> {
  const chapter = chapterAt(details.chapters, sentence.block).number;
  const chunks = await chapterChunks(queries, details, chapter);
  const chunk = chunks.findLast((candidate) => candidate.firstBlock <= sentence.block)!;
  const found = await translateChunk(queries, details.book.id, target, chunk);
  const text = found.get(sentence.block)?.find((s) => s.start === sentence.start)?.text;
  if (!text) throw new Error("This chapter is not translated yet. Ask for it in the Look panel.");
  return text;
}

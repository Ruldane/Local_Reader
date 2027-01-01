/** Finds sentences anywhere in the book, loading chapters only when the voice needs them. */
import type { QueryClient } from "@tanstack/react-query";
import type { Anchor, BookDetails } from "../../api/types";
import type { SentenceSource } from "../../core/narrator";
import { chapterAt, compare } from "../../core/places";
import { type Sentence, sentencesOf } from "../../core/sentences";
import { loadChapter } from "../reader/useChapter";

/** `say` gives the words of the voice when they are not those of the book. */
export function sentenceSource(
  queries: QueryClient,
  details: BookDetails,
  say: (sentence: Sentence) => Promise<string> | null,
): SentenceSource {
  const { book, chapters } = details;
  const sentencesIn = async (chapter: number) =>
    (await loadChapter(queries, book.id, chapter)).flatMap((b) => sentencesOf(b, book.language));

  return {
    async at(place: Anchor) {
      const isNotOver = (s: Sentence) => compare({ block: s.block, offset: s.end }, place) > 0;
      for (let n = chapterAt(chapters, place.block).number; n < chapters.length; n++) {
        const found = (await sentencesIn(n)).find(isNotOver);
        if (!found) continue;
        const spoken = await say(found);
        return spoken ? { ...found, spoken } : found;
      }
      return null;
    },
    async before(sentence: Sentence) {
      const here = { block: sentence.block, offset: sentence.start };
      for (let n = chapterAt(chapters, sentence.block).number; n >= 0; n--) {
        const found = (await sentencesIn(n)).findLast(
          (s) => compare({ block: s.block, offset: s.start }, here) < 0,
        );
        if (found) return found;
      }
      return null;
    },
  };
}

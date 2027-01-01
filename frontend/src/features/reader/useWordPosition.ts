/** How many words come before a place. Null until its chapter is loaded. */
import type { Anchor, BookDetails } from "../../api/types";
import { chapterAt, countWords, toUtf16 } from "../../core/places";
import { useChapter } from "./useChapter";

export function useWordPosition(details: BookDetails, place: Anchor | null): number | null {
  const chapter = chapterAt(details.chapters, place?.block ?? 0);
  const { data: blocks } = useChapter(details.book.id, chapter.number);
  if (!place || !blocks) return null;
  const block = blocks.find((candidate) => candidate.number === place.block);
  if (!block) return chapter.first_word;
  return block.first_word + countWords(block.text.slice(0, toUtf16(block.text, place.offset)));
}

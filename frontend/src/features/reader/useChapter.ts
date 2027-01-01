/** The text of a chapter. Book text never changes, so it is fetched once. */
import { type QueryClient, queryOptions, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { readChapter } from "../../api/reading";

const chapterQuery = (book: string, chapter: number) =>
  queryOptions({
    queryKey: ["chapter", book, chapter],
    queryFn: () => readChapter(book, chapter),
    staleTime: Number.POSITIVE_INFINITY,
  });

export const useChapter = (book: string, chapter: number) => useQuery(chapterQuery(book, chapter));

export const loadChapter = (queries: QueryClient, book: string, chapter: number) =>
  queries.ensureQueryData(chapterQuery(book, chapter));

/** Keep the chapters on both sides ready, so turning into them is instant. */
export function useNeighbors(book: string, chapter: number, chapterCount: number): void {
  const queries = useQueryClient();
  useEffect(() => {
    for (const neighbor of [chapter + 1, chapter - 1]) {
      if (neighbor >= 0 && neighbor < chapterCount) {
        void queries.prefetchQuery(chapterQuery(book, neighbor));
      }
    }
  }, [queries, book, chapter, chapterCount]);
}

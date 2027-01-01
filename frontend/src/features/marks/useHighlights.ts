/** The highlights of a book, and every way to change them. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addHighlight, changeHighlight, listHighlights, removeHighlight } from "../../api/reading";
import type { Highlight, HighlightColor, Span } from "../../api/types";

const NONE: Highlight[] = [];

export const COLORS: HighlightColor[] = ["saffron", "rose", "sage", "lilac"];

export function useHighlights(book: string) {
  const queries = useQueryClient();
  const key = ["highlights", book];
  const query = useQuery({ queryKey: key, queryFn: () => listHighlights(book) });
  const refresh = () =>
    Promise.all([
      queries.invalidateQueries({ queryKey: key }),
      queries.invalidateQueries({ queryKey: ["session", book] }), // they go in the next note
    ]);

  const add = useMutation({
    mutationFn: ({ span, color }: { span: Span; color: HighlightColor }) =>
      addHighlight(book, span, color),
    onSuccess: refresh,
  });
  const change = useMutation({
    mutationFn: ({ id, color, note }: Pick<Highlight, "id" | "color" | "note">) =>
      changeHighlight(id, color, note),
    onSuccess: refresh,
  });
  const remove = useMutation({ mutationFn: removeHighlight, onSuccess: refresh });
  return {
    list: query.data ?? NONE,
    add,
    change,
    remove,
    error: query.error ?? add.error ?? change.error ?? remove.error,
  };
}

export type Highlights = ReturnType<typeof useHighlights>;

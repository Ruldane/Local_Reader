/** Saves who writes one task, and leaves the other task as it is. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { WriterChoice, WriterOptions } from "../../api/types";
import { chooseWriters } from "../../api/writing";

const KEY = ["options"];

export function useChooseWriter(task: keyof WriterChoice, onSaved: () => void) {
  const queries = useQueryClient();
  return useMutation({
    // One at a time: both tasks are saved together, so each choice starts from the last one.
    scope: { id: "writers" },
    mutationFn: async (id: string) => {
      const { translate_with, summarize_with } = queries.getQueryData<WriterOptions>(KEY)!;
      const saved = await chooseWriters({ translate_with, summarize_with, [task]: id });
      // A regular check that left before this choice must not bring the old one back.
      await queries.cancelQueries({ queryKey: KEY });
      queries.setQueryData(KEY, saved);
      return saved;
    },
    onSuccess: onSaved,
  });
}

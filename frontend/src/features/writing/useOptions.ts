/** Who the reader chose to write summaries and translations. */
import { useQuery } from "@tanstack/react-query";
import type { Writer, WriterChoice, WriterOptions } from "../../api/types";
import { readOptions } from "../../api/writing";

const HELPER_CHECK = 3_000;

const usesAgent = (options: WriterOptions) =>
  options.writers.some(
    ({ id, service }) =>
      service === "agent" && (id === options.translate_with || id === options.summarize_with),
  );

/** `isWatched` while the reader may be starting the helper, or adding a key, right now. */
export function useOptions(isWatched = false) {
  const { data } = useQuery({
    queryKey: ["options"],
    queryFn: readOptions,
    refetchInterval: (query) =>
      isWatched || (query.state.data && usesAgent(query.state.data)) ? HELPER_CHECK : false,
  });
  return data;
}

/** The chosen writer, or null when this PC does the work alone. */
export function useWriter(task: keyof WriterChoice): Writer | null {
  const options = useOptions();
  const writer = options?.writers.find(({ id }) => id === options[task]);
  return writer && writer.service !== "this_pc" ? writer : null;
}

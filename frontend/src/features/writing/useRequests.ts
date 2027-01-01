/** Follows what was asked of another writer, and puts each answer in its place. */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { listNotes } from "../../api/reading";
import type { WritingRequest } from "../../api/types";
import { listRequests } from "../../api/writing";
import { isOpen, justDone } from "../../core/writers";
import { openNotesFolder } from "../../platform/notesFolder";

const NONE: WritingRequest[] = [];

export function useRequests(book: string) {
  const queries = useQueryClient();
  const { data: requests = NONE } = useQuery({
    queryKey: ["requests", book],
    queryFn: () => listRequests(book),
    refetchInterval: (query) => (query.state.data?.some(isOpen) ? 1_500 : false),
  });
  const before = useRef(requests);
  const [translationVersion, setTranslationVersion] = useState(0);

  useEffect(() => {
    const done = justDone(before.current, requests);
    before.current = requests;
    if (done.some((request) => request.chapter !== null)) {
      queries.removeQueries({ queryKey: ["translation", book] });
      setTranslationVersion((version) => version + 1);
    }
    const notes = done.flatMap((request) => request.note_id ?? []);
    if (notes.length) void showNotes(notes);

    async function showNotes(ids: string[]) {
      const all = await listNotes(book);
      queries.setQueryData(["notes", book], all);
      // The browser may want a click first. The note then keeps its Save to Obsidian button.
      const folder = await openNotesFolder().catch(() => null);
      for (const note of all) if (ids.includes(note.id)) await folder?.keep(note).catch(() => null);
    }
  }, [queries, book, requests]);

  return { requests, translationVersion };
}

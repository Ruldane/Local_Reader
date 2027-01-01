/** The reading session: what was covered, and the English note it ends with. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { finishSession, listNotes, readSession } from "../../api/reading";
import type { Note } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
import { type OpenFolder, openNotesFolder } from "../../platform/notesFolder";
import { NoteView } from "./NoteView";
import styles from "./SessionPanel.module.css";

interface Props {
  book: string;
  /** Count the page on screen before the note is written. */
  beforeFinish(): Promise<void>;
  onClose(): void;
}

export function SessionPanel({ book, beforeFinish, onClose }: Props) {
  const queries = useQueryClient();
  const session = useQuery({ queryKey: ["session", book], queryFn: () => readSession(book) });
  const notes = useQuery({ queryKey: ["notes", book], queryFn: () => listNotes(book) });
  const finishing = useMutation({
    mutationFn: async () => {
      // The folder comes first, while the click still counts.
      const folder = await openNotesFolder().catch((refusal: Error) => refusal);
      await beforeFinish();
      const note = await finishSession(book, localDay());
      return folder && sendTo(folder, note);
    },
    onSuccess: () =>
      Promise.all([
        queries.invalidateQueries({ queryKey: ["session", book] }),
        queries.invalidateQueries({ queryKey: ["notes", book] }),
      ]),
  });

  const minutes = session.data?.minutes ?? 0;
  return (
    <SidePanel title="Session" onClose={onClose}>
      <div className={styles.now}>
        <p>
          {session.data?.number
            ? `Session ${session.data.number}, ${minutes < 1 ? "less than a minute" : `${minutes} min`} so far.`
            : "A session starts with the first page you really read."}
        </p>
        <p className={styles.explain}>
          The note lists what you read and skipped, key sentences taken from those pages, your
          highlights, and where to resume. It is written by rules on this PC, without AI.
        </p>
        <Button look="primary" disabled={finishing.isPending} onClick={() => finishing.mutate()}>
          Finish and write the note
        </Button>
        <p role="status">{finishing.data}</p>
        {finishing.isError && <Problem error={finishing.error} />}
      </div>
      {notes.data && notes.data.length > 0 && (
        <section className={styles.notes}>
          <h3>Notes</h3>
          {notes.data.map((note, index) => (
            <NoteView key={note.id} note={note} isOpen={index === 0 && finishing.isSuccess} />
          ))}
        </section>
      )}
    </SidePanel>
  );
}

/** The note is already kept by the server, so a folder problem is told, not thrown. */
async function sendTo(folder: OpenFolder | Error, note: Note): Promise<string> {
  const again = "The note is written. Use Save to Obsidian below to send it.";
  if (folder instanceof Error) return `${folder.message} ${again}`;
  try {
    const { fileName } = await folder.keep(note);
    return `Saved in ${folder.name} as ${fileName}.`;
  } catch {
    return `${folder.name} could not be reached. ${again}`;
  }
}

/** The reader's own date, which can differ from the server's. */
function localDay(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
}

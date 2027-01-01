/** The reading session: what was covered, and the English note it ends with. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { finishSession, listNotes, readSession } from "../../api/reading";
import type { Note } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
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
      await beforeFinish();
      return finishSession(book, localDay());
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

function NoteView({ note, isOpen }: { note: Note; isOpen: boolean }) {
  const [copied, setCopied] = useState(false);
  return (
    <details className={styles.note} open={isOpen}>
      <summary>{note.title}</summary>
      <div className={styles.tools}>
        <Button
          onClick={() =>
            void navigator.clipboard.writeText(note.markdown).then(() => setCopied(true))
          }
        >
          {copied ? "Copied" : "Copy Markdown"}
        </Button>
        <Button onClick={() => download(note)}>Download .md</Button>
      </div>
      <pre tabIndex={0}>{note.markdown}</pre>
    </details>
  );
}

function download(note: Note): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([note.markdown], { type: "text/markdown" }));
  link.download = note.file_name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1_000);
}

/** The reader's own date, which can differ from the server's. */
function localDay(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
}

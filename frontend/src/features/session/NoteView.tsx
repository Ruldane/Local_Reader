/** One session note: read it, copy it, download it, or send it to Obsidian. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { Note, WritingRequest } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { canChooseFolder, chooseNotesFolder, openNotesFolder } from "../../platform/notesFolder";
import { SummaryCard } from "../writing/SummaryCard";
import { NoteText } from "./NoteText";
import styles from "./SessionPanel.module.css";

interface Props {
  note: Note;
  isOpen: boolean;
  /** The last summary asked for this note, if any. */
  request: WritingRequest | undefined;
}

export function NoteView({ note, isOpen, request }: Props) {
  const [copied, setCopied] = useState(false);
  const queries = useQueryClient();
  const sending = useMutation({
    mutationFn: async () => {
      let folder = await openNotesFolder();
      if (!folder && (await chooseNotesFolder())) folder = await openNotesFolder();
      return folder?.keep(note);
    },
    onSuccess: () => queries.invalidateQueries({ queryKey: ["notesFolder"] }),
  });
  const card = <SummaryCard note={note} request={request} />;
  return (
    <details className={styles.note} open={isOpen}>
      <summary>{note.title}</summary>
      {!note.written_by && card}
      <div className={styles.tools}>
        {canChooseFolder() && (
          <Button disabled={sending.isPending} onClick={() => sending.mutate()}>
            {sending.data ? "In Obsidian" : "Save to Obsidian"}
          </Button>
        )}
        <Button
          onClick={() =>
            void navigator.clipboard.writeText(note.markdown).then(() => setCopied(true))
          }
        >
          {copied ? "Copied" : "Copy Markdown"}
        </Button>
        <Button onClick={() => download(note)}>Download .md</Button>
      </div>
      {sending.isError && <Problem error={sending.error} />}
      <NoteText markdown={note.markdown} />
      {note.written_by && card}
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

/** One session note: read it, copy it, download it, or send it to Obsidian. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { Note } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { canChooseFolder, chooseNotesFolder, openNotesFolder } from "../../platform/notesFolder";
import styles from "./SessionPanel.module.css";

export function NoteView({ note, isOpen }: { note: Note; isOpen: boolean }) {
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
  return (
    <details className={styles.note} open={isOpen}>
      <summary>{note.title}</summary>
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

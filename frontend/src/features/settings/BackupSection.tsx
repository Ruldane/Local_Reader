/** Downloading the library as one file, and adding back what is missing from it. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef } from "react";
import { backupUrl, restoreBackup } from "../../api/backup";
import type { RestoreReport } from "../../api/types";
import { Button, buttonClass, Problem } from "../../design/controls";
import { actionsClass, Section } from "./Section";

export function BackupSection() {
  const queries = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const restoring = useMutation({
    mutationFn: restoreBackup,
    onSuccess: () => queries.invalidateQueries(),
  });
  return (
    <Section
      title="Backup"
      about="One file with your books, bookmarks, highlights, notes and choices. Keep it on another disk, or take it to another PC. Restoring only adds what is missing."
    >
      <div className={actionsClass}>
        <a className={buttonClass("primary")} href={backupUrl} download>
          Download a backup
        </a>
        <input
          ref={input}
          type="file"
          hidden
          accept=".zip"
          aria-label="Backup file"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) restoring.mutate(file);
            event.target.value = "";
          }}
        />
        <Button disabled={restoring.isPending} onClick={() => input.current?.click()}>
          {restoring.isPending ? "Restoring" : "Restore a backup"}
        </Button>
      </div>
      <p role="status">{restoring.data && describe(restoring.data)}</p>
      {restoring.isError && <Problem error={restoring.error} />}
    </Section>
  );
}

function describe({ added, already_there }: RestoreReport): string {
  const books = (count: number) => (count === 1 ? "1 book" : `${count} books`);
  if (!added) return "Nothing was missing. Your library already has every book of this backup.";
  const kept = already_there ? ` ${books(already_there)} already here, left as they are.` : "";
  return `${books(added)} restored.${kept}`;
}

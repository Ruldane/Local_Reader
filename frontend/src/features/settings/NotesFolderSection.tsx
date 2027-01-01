/** Choosing the folder where every session note arrives by itself. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, Problem } from "../../design/controls";
import {
  canChooseFolder,
  chooseNotesFolder,
  forgetNotesFolder,
  notesFolderName,
} from "../../platform/notesFolder";
import { actionsClass, Section } from "./Section";

export function NotesFolderSection() {
  const queries = useQueryClient();
  const folder = useQuery({ queryKey: ["notesFolder"], queryFn: notesFolderName });
  const refresh = () => queries.invalidateQueries({ queryKey: ["notesFolder"] });
  const choosing = useMutation({ mutationFn: chooseNotesFolder, onSuccess: refresh });
  const forgetting = useMutation({ mutationFn: forgetNotesFolder, onSuccess: refresh });
  if (!canChooseFolder())
    return (
      <Section
        title="Obsidian"
        about="This browser cannot write to a folder. Open Local Reader in Chrome or Edge to send notes to Obsidian, or download each note from the Session panel."
      />
    );
  return (
    <Section
      title="Obsidian"
      about="Choose a folder inside your vault. Each time you finish a session, its note is saved there as a Markdown file. Files already in the folder are never changed. If the vault syncs, the notes sync with it."
    >
      {folder.data && (
        <p>
          Notes go to <strong>{folder.data}</strong>.
        </p>
      )}
      <div className={actionsClass}>
        <Button onClick={() => choosing.mutate()}>
          {folder.data ? "Choose another folder" : "Choose a folder"}
        </Button>
        {folder.data && (
          <Button look="plain" onClick={() => forgetting.mutate()}>
            Stop sending notes
          </Button>
        )}
      </div>
      {choosing.isError && <Problem error={choosing.error} />}
    </Section>
  );
}

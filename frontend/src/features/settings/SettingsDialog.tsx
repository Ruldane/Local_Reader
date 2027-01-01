/** What concerns the whole library rather than one book. */
import { Dialog } from "../../design/Dialog";
import { BackupSection } from "./BackupSection";
import { NotesFolderSection } from "./NotesFolderSection";

export function SettingsDialog({ onClose }: { onClose(): void }) {
  return (
    <Dialog title="Settings" onClose={onClose}>
      <NotesFolderSection />
      <BackupSection />
    </Dialog>
  );
}

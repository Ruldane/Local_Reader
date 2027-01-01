/** What concerns the whole library rather than one book. */
import { Dialog } from "../../design/Dialog";
import { BackupSection } from "./BackupSection";
import { EngineSection } from "./EngineSection";
import { NotesFolderSection } from "./NotesFolderSection";

export function SettingsDialog({ onClose }: { onClose(): void }) {
  return (
    <Dialog title="Settings" onClose={onClose}>
      <EngineSection />
      <NotesFolderSection />
      <BackupSection />
    </Dialog>
  );
}

/** Adding a book that is in Google Drive, without downloading it by hand. */
import { useState } from "react";
import type { Space } from "../../api/types";
import { Button } from "../../design/controls";
import { DriveDialog } from "./DriveDialog";

export function FromDrive({ space }: { space: Space }) {
  const [isOpen, setOpen] = useState(false);
  return (
    <>
      <Button onClick={() => setOpen(true)}>From Drive</Button>
      {isOpen && <DriveDialog space={space} onClose={() => setOpen(false)} />}
    </>
  );
}

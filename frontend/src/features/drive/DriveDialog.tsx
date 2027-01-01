/** What Google Drive holds that Local Reader can open. The list fills while Drive is searched. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useDeferredValue, useEffect, useState } from "react";
import { addFromDrive, lookInDrive, readDrive } from "../../api/drive";
import type { DriveFile, Space } from "../../api/types";
import { chooseFiles, sizeOf } from "../../core/driveFiles";
import { SPACES } from "../../core/spaces";
import { Button, Field, Problem } from "../../design/controls";
import { Dialog } from "../../design/Dialog";
import styles from "./DriveDialog.module.css";

const MOST_SHOWN = 100;

export function DriveDialog({ space, onClose }: { space: Space; onClose(): void }) {
  const looking = useMutation({ mutationFn: lookInDrive });
  const { mutate: look } = looking;
  useEffect(() => look(), [look]);
  const drive = useQuery({
    queryKey: ["drive"],
    queryFn: readDrive,
    enabled: looking.isSuccess,
    refetchInterval: ({ state }) => (state.data?.is_looking ? 700 : false),
    gcTime: 0,
  });
  const error = looking.error ?? drive.error;
  return (
    <Dialog title="From Google Drive" onClose={onClose}>
      {error && <Problem error={error} />}
      {drive.data && !drive.data.is_here && <NoDrive />}
      {drive.data?.is_here && (
        <Files files={drive.data.files} isLooking={drive.data.is_looking} space={space} />
      )}
      {!error && !drive.data && <p role="status">Opening Google Drive</p>}
    </Dialog>
  );
}

function NoDrive() {
  return (
    <div className={styles.about}>
      <p>
        Google Drive was not found on this PC. Install Google Drive for desktop and sign in to it.
        It shows your Drive as a folder, and Local Reader reads that folder. Then open this window
        again.
      </p>
      <p>
        If Local Reader runs in Docker, it cannot see that folder. Use the other button, and choose
        Google Drive in the window that opens.
      </p>
    </div>
  );
}

interface FilesProps {
  files: DriveFile[];
  isLooking: boolean;
  space: Space;
}

function Files({ files, isLooking, space }: FilesProps) {
  const [query, setQuery] = useState("");
  const [showsAll, setShowsAll] = useState(false);
  const found = chooseFiles(files, { space, showsAll, query: useDeferredValue(query) });
  const shown = found.slice(0, MOST_SHOWN);
  return (
    <>
      <p className={styles.about}>
        Choose a file and Local Reader keeps its own copy, to read and listen without internet.
        Nothing changes in your Drive.
      </p>
      <Field
        label="Name or folder"
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <div className={styles.line}>
        <p role="status">
          {`${found.length} ${found.length === 1 ? "file" : "files"}`}
          {isLooking && ", still looking"}
          {found.length > MOST_SHOWN && `. The latest ${MOST_SHOWN} are shown`}
        </p>
        <label>
          <input
            type="checkbox"
            checked={showsAll}
            onChange={(event) => setShowsAll(event.target.checked)}
          />
          Every kind of file
        </label>
      </div>
      {shown.length > 0 && (
        <ul className={styles.files}>
          {shown.map((file) => (
            <FileLine key={file.id} file={file} space={space} />
          ))}
        </ul>
      )}
    </>
  );
}

function FileLine({ file, space }: { file: DriveFile; space: Space }) {
  const queries = useQueryClient();
  const adding = useMutation({
    mutationFn: () => addFromDrive(file.id, space),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["books"] }),
  });
  const isElsewhere = adding.data && adding.data.space !== space;
  return (
    <li className={styles.file}>
      <div className={styles.words}>
        <strong>{file.name}</strong>
        <span>
          {file.folder}, {sizeOf(file.size)}
        </span>
        {isElsewhere && (
          <span>Already in {SPACES[adding.data.space].name}. Its card can move it here.</span>
        )}
        {adding.isError && <Problem error={adding.error} />}
      </div>
      <Button
        disabled={adding.isPending || adding.isSuccess}
        aria-label={`Add ${file.name}`}
        onClick={() => adding.mutate()}
      >
        {adding.isSuccess ? "Added" : adding.isPending ? "Adding" : "Add"}
      </Button>
    </li>
  );
}

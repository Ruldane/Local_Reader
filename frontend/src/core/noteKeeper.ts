/** Putting a note in a folder without ever replacing a file that is already there. */

export interface NotesFolder {
  read(fileName: string): Promise<string | null>;
  create(fileName: string, text: string): Promise<void>;
}

export interface KeptNote {
  fileName: string;
  isNew: boolean;
}

interface NoteFile {
  file_name: string;
  markdown: string;
}

const MOST_COPIES = 50;

/**
 * `before` is the file this note went to last time. If it still exists the note is there,
 * even when its text was edited by hand since.
 */
export async function keepNote(
  folder: NotesFolder,
  note: NoteFile,
  before?: string,
): Promise<KeptNote> {
  if (before && (await folder.read(before)) !== null) return { fileName: before, isNew: false };
  for (let copy = 1; copy <= MOST_COPIES; copy++) {
    const fileName = copy === 1 ? note.file_name : numbered(note.file_name, copy);
    const found = await folder.read(fileName);
    if (found === note.markdown) return { fileName, isNew: false };
    if (found === null) {
      await folder.create(fileName, note.markdown);
      return { fileName, isNew: true };
    }
  }
  throw new Error("This folder already has too many files with this name.");
}

const numbered = (name: string, copy: number) => name.replace(/(\.md)?$/, ` ${copy}$1`);

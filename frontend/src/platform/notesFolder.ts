/**
 * The folder the reader chose for notes, usually inside an Obsidian vault.
 *
 * The browser gives access to that one folder and nothing else. The server never sees it.
 * Chrome and Edge can do this. Firefox and Safari cannot, and offer the download instead.
 */
import { keepNote, type KeptNote, type NotesFolder } from "../core/noteKeeper";

interface Folder extends FileSystemDirectoryHandle {
  queryPermission(options: { mode: "readwrite" }): Promise<PermissionState>;
  requestPermission(options: { mode: "readwrite" }): Promise<PermissionState>;
}

type Picker = (options: { id: string; mode: "readwrite" }) => Promise<Folder>;

const picker = () => (window as unknown as { showDirectoryPicker?: Picker }).showDirectoryPicker;

export const canChooseFolder = () => picker() !== undefined;

/** Ask for a folder. Null when the reader closed the window without choosing. */
export async function chooseNotesFolder(): Promise<string | null> {
  try {
    const folder = await picker()!({ id: "notes", mode: "readwrite" });
    await write("folder", folder);
    return folder.name;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return null;
    throw error;
  }
}

export const notesFolderName = async () => (await read<Folder>("folder"))?.name ?? null;

export const forgetNotesFolder = () => write("folder", undefined);

/**
 * Get the folder ready to write. Call it first in a click: the browser may have to ask the
 * reader again, and only does so right after one. Null when no folder was chosen.
 */
export async function openNotesFolder(): Promise<OpenFolder | null> {
  const folder = await read<Folder>("folder");
  if (!folder) return null;
  const readwrite = { mode: "readwrite" } as const;
  const isAllowed =
    (await folder.queryPermission(readwrite)) === "granted" ||
    (await folder.requestPermission(readwrite)) === "granted";
  if (!isAllowed) throw new Error(`The browser was not allowed to write in ${folder.name}.`);
  return new OpenFolder(folder);
}

export class OpenFolder implements NotesFolder {
  constructor(private readonly folder: FileSystemDirectoryHandle) {}

  get name(): string {
    return this.folder.name;
  }

  async keep(note: { id: string; file_name: string; markdown: string }): Promise<KeptNote> {
    // A summary written later is another text, so it gets a file of its own.
    const key = `note:${note.id}:${await fingerprint(note.markdown)}`;
    const kept = await keepNote(this, note, await read<string>(key));
    await write(key, kept.fileName);
    return kept;
  }

  async read(fileName: string): Promise<string | null> {
    try {
      const file = await this.folder.getFileHandle(fileName);
      return await (await file.getFile()).text();
    } catch (error) {
      if (error instanceof DOMException && error.name === "NotFoundError") return null;
      throw error;
    }
  }

  async create(fileName: string, text: string): Promise<void> {
    const file = await this.folder.getFileHandle(fileName, { create: true });
    const output = await file.createWritable();
    await output.write(text);
    await output.close();
  }
}

async function fingerprint(text: string): Promise<string> {
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(hash).slice(0, 8)].map((byte) => byte.toString(16)).join("-");
}

/* A folder handle can only be kept in IndexedDB. */

const STORE = "notes";

async function read<T>(key: string): Promise<T | undefined> {
  return use("readonly", (store) => store.get(key) as IDBRequest<T | undefined>);
}

async function write(key: string, value: unknown): Promise<void> {
  if (value === undefined) await use("readwrite", (store) => store.delete(key));
  else await use("readwrite", (store) => store.put(value, key));
}

async function use<T>(
  mode: IDBTransactionMode,
  action: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const opening = indexedDB.open("local-reader", 1);
  opening.onupgradeneeded = () => opening.result.createObjectStore(STORE);
  const database = await done(opening);
  try {
    return await done(action(database.transaction(STORE, mode).objectStore(STORE)));
  } finally {
    database.close();
  }
}

function done<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

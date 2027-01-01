/** Which files of Google Drive are worth showing first. Most people keep far more than books. */
import type { DriveFile, Space } from "../api/types";

const USUAL: Record<Space, string[]> = {
  books: ["epub", "pdf"],
  documents: ["pdf", "docx", "md", "html", "txt"],
};

interface Wish {
  space: Space;
  query: string;
  /** Also the kinds that rarely belong in this space. */
  showsAll: boolean;
}

const plain = (text: string) => text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();

/** Every word typed has to be in the name or in the folder, in any order, accents or not. */
export function chooseFiles(files: DriveFile[], { space, query, showsAll }: Wish): DriveFile[] {
  const words = plain(query).split(/\s+/).filter(Boolean);
  const found = files.filter((file) => {
    if (!showsAll && !USUAL[space].includes(file.format)) return false;
    const where = plain(`${file.folder} ${file.name}`);
    return words.every((word) => where.includes(word));
  });
  if (space === "documents") return found;
  // An EPUB is always a book. A PDF is as often a bill or a form.
  return found.sort((a, b) => Number(b.format === "epub") - Number(a.format === "epub"));
}

export function sizeOf(bytes: number): string {
  if (bytes >= 1_000_000) return `${Math.round(bytes / 1_000_000)} MB`;
  return `${Math.max(1, Math.round(bytes / 1_000))} KB`;
}

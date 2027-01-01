/** Bookmark moves that were not confirmed yet. Written at once, so a closing window keeps them. */
import type { CursorKind } from "../api/reading";
import type { Waiting } from "../core/progressOutbox";

const keyOf = (book: string, kind: CursorKind) => `reader:waiting:${book}:${kind}`;

export function readWaiting(book: string, kind: CursorKind): Waiting | null {
  try {
    const saved = localStorage.getItem(keyOf(book, kind));
    return saved ? (JSON.parse(saved) as Waiting) : null;
  } catch {
    return null;
  }
}

export function writeWaiting(book: string, kind: CursorKind, waiting: Waiting | null): void {
  try {
    if (waiting) localStorage.setItem(keyOf(book, kind), JSON.stringify(waiting));
    else localStorage.removeItem(keyOf(book, kind));
  } catch {
    // A full or blocked storage only removes the safety net. The server copy still works.
  }
}

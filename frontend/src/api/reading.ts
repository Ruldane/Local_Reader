/** Requests made while a book is open. */
import { request } from "./http";
import type {
  Anchor,
  Block,
  Channel,
  Highlight,
  HighlightColor,
  Note,
  PreferenceChange,
  Preferences,
  Progress,
  Session,
  Span,
  WordRange,
  Unit,
} from "./types";

export const readChapter = (book: string, chapter: number) =>
  request<Block[]>("GET", `/books/${book}/chapters/${chapter}`);

export type CursorKind = "visual" | "audio";

export interface ProgressWrite {
  anchor: Anchor;
  event_id: string;
  expected_revision: number;
}

export const saveProgress = (book: string, kind: CursorKind, body: ProgressWrite) =>
  request<Progress>("PUT", `/books/${book}/progress/${kind}`, { body, keepalive: true });

export const recordReading = (book: string, span: Span, channel: Channel, seconds: number) =>
  request<{ counted: boolean }>("POST", `/books/${book}/readings`, {
    body: { span, channel, seconds },
    keepalive: true,
  });
export const readCoverage = (book: string) =>
  request<WordRange[]>("GET", `/books/${book}/coverage`);

export const listHighlights = (book: string) =>
  request<Highlight[]>("GET", `/books/${book}/highlights`);
export const addHighlight = (book: string, span: Span, color: HighlightColor) =>
  request<Highlight>("POST", `/books/${book}/highlights`, { body: { span, color, note: "" } });
export const changeHighlight = (id: string, color: HighlightColor, note: string) =>
  request<Highlight>("PATCH", `/highlights/${id}`, { body: { color, note } });
export const removeHighlight = (id: string) => request<void>("DELETE", `/highlights/${id}`);

export const readSession = (book: string) => request<Session>("GET", `/books/${book}/session`);
export const finishSession = (book: string, day: string) =>
  request<Note>("POST", `/books/${book}/session/finish`, { body: { day } });
/** What was read so far is left out of the next note. Nothing is erased. */
export const resetSession = (book: string) => request<void>("POST", `/books/${book}/session/reset`);
/** What can be summarized around a section: itself, its chapter, and the part that holds it. */
export const readUnits = (book: string, section: number) =>
  request<Unit[]>("GET", `/books/${book}/chapters/${section}/around`);
/** A note on a whole chapter, read or not. It ends the session. */
export const noteChapter = (book: string, opening: number, day: string) =>
  request<Note>("POST", `/books/${book}/chapters/${opening}/note`, { body: { day } });
export const listNotes = (book: string) => request<Note[]>("GET", `/books/${book}/notes`);

export const readPreferences = (book?: string) =>
  request<Preferences>("GET", book ? `/books/${book}/preferences` : "/preferences");

export type Target = { scope: "everywhere" } | { scope: "shelf" | "book"; id: string };

export function changePreferences(target: Target, change: PreferenceChange): Promise<void> {
  const owner = target.scope === "everywhere" ? "" : `/${scopePath[target.scope]}/${target.id}`;
  return request("PATCH", `${owner}/preferences`, { body: change });
}
const scopePath = { shelf: "shelves", book: "books" };

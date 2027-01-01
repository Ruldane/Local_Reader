/** The two bookmarks of an open book, saved through their outboxes. */
import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../../api/http";
import { type CursorKind, saveProgress } from "../../api/reading";
import type { Anchor, BookDetails, Progress } from "../../api/types";
import { START } from "../../core/places";
import { type Outcome, type OutboxStatus, ProgressOutbox } from "../../core/progressOutbox";
import { readWaiting, writeWaiting } from "../../platform/waitingMoves";

interface SaveState {
  status: OutboxStatus;
  theirs: Progress | null;
}

export interface Bookmarks {
  /** Where to open the book, and where the voice stopped. */
  eyes: Anchor;
  voice: Anchor | null;
  eyesSaving: SaveState;
  isWaiting: boolean;
  moveEyes(anchor: Anchor): void;
  moveVoice(anchor: Anchor): void;
  /** Settle a conflict. Returns the place to show when the other window wins. */
  resolve(keep: "mine" | "theirs"): Anchor | null;
}

const SAVED: SaveState = { status: "saved", theirs: null };

export function useBookmarks({ book, bookmarks }: BookDetails): Bookmarks {
  const [eyesSaving, setEyesSaving] = useState(SAVED);
  const [voiceSaving, setVoiceSaving] = useState(SAVED);
  const [eyes] = useState(() => openCursor(book.id, "visual", bookmarks.visual, setEyesSaving));
  const [voice] = useState(() => openCursor(book.id, "audio", bookmarks.audio, setVoiceSaving));

  useEffect(() => {
    eyes.recover();
    voice.recover();
  }, [eyes, voice]);

  // Two windows listening to one book is rare, and the newest sound is what matters.
  useEffect(() => {
    if (voiceSaving.status === "conflict") voice.outbox.resolve("mine");
  }, [voiceSaving, voice]);

  return {
    eyes: eyes.start ?? START,
    voice: voice.start,
    eyesSaving,
    isWaiting: eyesSaving.status === "waiting" || voiceSaving.status === "waiting",
    moveEyes: useCallback((anchor) => eyes.outbox.moveTo(anchor), [eyes]),
    moveVoice: useCallback((anchor) => voice.outbox.moveTo(anchor), [voice]),
    resolve(keep) {
      const { theirs } = eyesSaving;
      eyes.outbox.resolve(keep);
      return keep === "theirs" ? (theirs?.anchor ?? START) : null;
    },
  };
}

function openCursor(
  book: string,
  kind: CursorKind,
  saved: Progress | null | undefined,
  onChange: (state: SaveState) => void,
) {
  const outbox = new ProgressOutbox(
    {
      send: (move, expected_revision) =>
        saveProgress(book, kind, {
          anchor: move.anchor,
          event_id: move.eventId,
          expected_revision,
        }).then((reply): Outcome => ({ kind: "saved", revision: reply.revision }), toOutcome),
      store: (waiting) => writeWaiting(book, kind, waiting),
      later: (action, milliseconds) => setTimeout(action, milliseconds),
      newId: () => crypto.randomUUID(),
      onStatus: (status, theirs) => onChange({ status, theirs }),
    },
    saved?.revision ?? 0,
  );
  let waiting = readWaiting(book, kind);
  return {
    outbox,
    start: waiting?.moves.at(-1)?.anchor ?? saved?.anchor ?? null,
    recover() {
      if (waiting) outbox.recover(waiting);
      waiting = null;
    },
  };
}

function toOutcome(error: unknown): Outcome {
  if (!(error instanceof ApiError) || error.status >= 500) return { kind: "unreachable" };
  if (error.status === 409) {
    return { kind: "conflict", current: (error.body as { current: Progress | null }).current };
  }
  return { kind: "refused" };
}
